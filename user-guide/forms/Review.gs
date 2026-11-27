/** Stage reviewed input from current Google Forms responses. */
const REVIEW_COLUMNS = {
  reception: ['instructor', 'status', 'response_id', 'date', 'detail', 'allow_duplicate_subjects', 'errors'],
  availability: ['instructor', 'day', 'period', 'decision', 'response_id', 'answer'],
  eligibility: ['instructor', 'subject', 'rank', 'status', 'experience', 'response_id'],
};

function readReviewTables_(workbook) {
  const tables = {};
  const initialize = [];
  // Validate populated sheets before creating anything; never repair by overwriting data.
  for (const [name, fields] of Object.entries(REVIEW_COLUMNS)) {
    const sheet = sheet_(workbook, name);
    if (!sheet || sheet.getLastRow() === 0) {
      initialize.push({name, fields, sheet});
      continue;
    }
    const table = table_(workbook, name, fields);
    if (table.columns.length !== fields.length) {
      throw new Error('Use the template columns on ' + name + '. Put extra notes in a separate worksheet.');
    }
    tables[name] = table;
  }
  for (const {name, fields, sheet} of initialize) {
    const target = sheet || workbook.insertSheet(name);
    target.getRange(1, 1, 1, fields.length).setValues([fields]);
    tables[name] = table_(workbook, name, fields);
  }
  return tables;
}

function key_(...fields) {
  return JSON.stringify(fields.map(String));
}

function revision_(responseId, date, submitted) {
  const digest = Utilities.computeDigest(
    Utilities.DigestAlgorithm.SHA_256,
    JSON.stringify([date, submitted]),
    Utilities.Charset.UTF_8
  );
  return responseId + '.' + Utilities.base64EncodeWebSafe(digest).replace(/=+$/g, '');
}

function parseSubmission_(response, state, instructors, subjects) {
  const answers = new Map(response.getItemResponses().map(item => [item.getItem().getId(), item.getResponse()]));
  const text = FORM_TEXT[state.language || 'en'];
  const instructor = choiceId_(answers.get(state.questions.instructor), instructors);
  const time = response.getTimestamp();
  const date = time.toISOString();
  const id = response.getId();
  const errors = [];
  const slots = state.questions.days.flatMap(({day, itemId}) => {
    const selected = answers.get(itemId);
    return state.calendar.periods.map(({number}, index) => {
      const label = Array.isArray(selected) ? selected[index] : '';
      const answer = FORM_ANSWERS[text.availabilityChoices.indexOf(label)] || '';
      if (!answer) errors.push('Missing or invalid answer: ' + day + ' ' + number);
      return {day, period: number, answer};
    });
  });
  const requests = [];
  const seen = new Set();
  for (const {rank, subjectItem, experienceItem} of state.questions.requests) {
    const subject = choiceId_(answers.get(subjectItem), subjects);
    const label = answers.get(experienceItem);
    const experience = label ? EXPERIENCE[text.experienceChoices.indexOf(label)] : 'UNDECLARED';
    if (!subject) {
      if (experience !== 'UNDECLARED') errors.push('Experience without subject at rank ' + rank);
      continue;
    }
    if (!subjects.has(subject)) {
      errors.push('Unknown subject: ' + subject);
      continue;
    }
    if (!experience) {
      errors.push('Invalid experience at rank ' + rank);
      continue;
    }
    if (seen.has(subject)) {
      errors.push('Duplicate subject: ' + subject);
      continue;
    }
    seen.add(subject);
    requests.push({subject, rank, experience});
  }
  // Hash all answers, including repeated or malformed requests, before discarding any.
  const submitted = [...answers].sort(([first], [second]) => first - second);
  return {instructor, id, time: time.getTime(), date, revision: revision_(id, date, submitted), slots, requests, errors};
}

function latestSubmissions_(responses, state, catalog) {
  const latest = new Map();
  const instructors = new Set(catalog.instructors);
  const subjects = new Set(catalog.subjects);
  for (const response of responses) {
    const result = parseSubmission_(response, state, instructors, subjects);
    if (!instructors.has(result.instructor)) continue;
    const retained = latest.get(result.instructor);
    if (!retained || retained.time < result.time || (retained.time === result.time && retained.id < result.id)) {
      latest.set(result.instructor, result);
    }
  }
  return latest;
}

function indexReview_(rows, key, sheet) {
  const indexed = new Map();
  for (const row of rows) {
    const id = key(row);
    if (indexed.has(id)) throw new Error('Remove the duplicate review entry in ' + sheet + ' for ' + row.instructor + '.');
    indexed.set(id, row);
  }
  return indexed;
}

/** Keep approvals only for matching response revisions and preserve manual pairs. */
function reviewedRows_(latest, roster, tables) {
  const receptionKey = row => key_(row.instructor, row.response_id);
  const slotKey = row => key_(row.instructor, row.day, row.period, row.response_id);
  const pairKey = row => key_(row.instructor, row.subject);
  const intakePairKey = row => key_(row.instructor, row.subject, row.response_id);
  const priorReception = indexReview_(tables.reception.rows, receptionKey, 'reception');
  const priorSlots = indexReview_(tables.availability.rows, slotKey, 'availability');
  const priorPairs = indexReview_(tables.eligibility.rows, intakePairKey, 'eligibility');
  const manual = tables.eligibility.rows.filter(row => row.response_id === 'MANUAL');
  const manualPairs = indexReview_(manual, pairKey, 'eligibility');
  const data = {reception: [], availability: [], eligibility: [...manual]};
  for (const instructor of roster) {
    const result = latest.get(instructor);
    if (!result) {
      data.reception.push({instructor, status: 'NO_RESPONSE'});
      continue;
    }
    const response_id = result.revision;
    const prior = priorReception.get(receptionKey({instructor, response_id}));
    data.reception.push({
      instructor, response_id, date: result.date, status: result.errors.length ? 'ERROR' : 'OK',
      detail: prior?.detail || '', allow_duplicate_subjects: prior?.allow_duplicate_subjects || '',
      errors: result.errors.length ? JSON.stringify(result.errors) : '',
    });
    for (const slot of result.slots) {
      const row = {instructor, ...slot, response_id};
      data.availability.push({...row, decision: priorSlots.get(slotKey(row))?.decision || 'PENDING'});
    }
    for (const request of result.requests) {
      const row = {instructor, ...request, response_id};
      if (!manualPairs.has(pairKey(row))) {
        data.eligibility.push({...row, status: priorPairs.get(intakePairKey(row))?.status || 'PENDING'});
      }
    }
  }
  return data;
}

function writeReviews_(workbook, tables, data, language = 'en') {
  const requests = [];
  for (const [name, table] of Object.entries(tables)) {
    const {sheet, columns} = table;
    const sheetId = sheet.getSheetId();
    const endRowIndex = Math.max(sheet.getLastRow(), data[name].length + 1);
    const length = endRowIndex - sheet.getMaxRows();
    if (length > 0) requests.push({appendDimension: {sheetId, dimension: 'ROWS', length}});
    if (endRowIndex === 1) continue;
    requests.push({updateCells: {
      range: {sheetId, startRowIndex: 1, endRowIndex, startColumnIndex: 0, endColumnIndex: columns.length},
      fields: 'userEnteredValue',
      rows: data[name].map(row => ({values: columns.map(column =>
        row[column] === '' || row[column] == null ? {} : {userEnteredValue: {stringValue: String(displayReview_(name, column, row[column], language))}}
      )})),
    }});
  }
  if (requests.length) Sheets.Spreadsheets.batchUpdate({requests}, workbook.getId());
}

/** Rebuild the three intake tables together from the current form responses. */
function syncResponses() {
  return withIntakeLock_(() => {
    const workbook = activeWorkbook_();
    const state = readIntake_(workbook);
    if (!state || !state.questions) throw new Error('Set up an English or Spanish form first.');
    const catalog = scheduleCatalog_(workbook);
    if (JSON.stringify(state.calendar) !== JSON.stringify({days: catalog.days, periods: catalog.periods})) {
      throw new Error('The workbook day grid or period times differ from the form.');
    }
    const tables = readReviewTables_(workbook);
    const form = FormApp.openById(state.formId);
    assertGrids_(form, state);
    const latest = latestSubmissions_(form.getResponses(), state, catalog);
    const data = reviewedRows_(latest, catalog.instructors, tables);
    writeReviews_(workbook, tables, data, state.language || 'en');
    applyReviewDropdowns_(workbook, tables, state.language || 'en');
    const message = 'Current instructor responses: ' + latest.size + ' of ' + catalog.instructors.length + '.';
    workbook.toast(message, 'CourseGrid Studio');
    console.log(message);
    return message;
  });
}

// Reception status, response revisions and respondent metadata remain generated.
const REVIEW_CHOICES = {
  reception: {allow_duplicate_subjects: ['0', '1']},
  availability: {decision: ['PENDING', 'AVAILABLE', 'PREFERENCE', 'BLOCK']},
  eligibility: {status: ['PENDING', 'APPROVED', 'REJECTED']},
};
function displayReview_(name, field, value, language) {
  if (language !== 'es' || !REVIEW_CHOICES[name][field]) return value;
  const alias = Object.entries(VALUE_ALIASES[field] || {}).find(([, canonical]) => canonical === value);
  return alias ? alias[0] : value;
}
function applyReviewDropdowns_(workbook, tables, language) {
  const requests = [];
  for (const [name, fields] of Object.entries(REVIEW_CHOICES)) {
    const {sheet, columns} = tables[name];
    for (const [field, choices] of Object.entries(fields)) {
      const column = columns.indexOf(field);
      if (column < 0) continue;
      requests.push({setDataValidation: {
        range: {sheetId: sheet.getSheetId(), startRowIndex: 1,
          startColumnIndex: column, endColumnIndex: column + 1},
        rule: {condition: {type: 'ONE_OF_LIST', values: choices.map(value =>
          ({userEnteredValue: displayReview_(name, field, value, language)}))},
          strict: false, showCustomUi: true},
      }});
    }
  }
  if (requests.length) Sheets.Spreadsheets.batchUpdate({requests}, workbook.getId());
}
