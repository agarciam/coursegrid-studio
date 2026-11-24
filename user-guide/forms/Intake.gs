/** Create a form bound to the administrative workbook and expose its controls. */
const INTAKE_PROPERTY = 'COURSEGRID_STUDIO_INTAKE';
const FORM_ANSWERS = ['Available', 'Prefer to avoid', 'Unavailable'];
const EXPERIENCE = ['YES', 'NO', 'UNDECLARED'];
const SUBJECT_CHOICES = 5;
const CHOICE_SEPARATOR = ' | ';
const SPANISH_DAYS = {
  mon: 'lunes', monday: 'lunes', tue: 'martes', tuesday: 'martes',
  wed: 'miércoles', wednesday: 'miércoles', thu: 'jueves', thursday: 'jueves',
  fri: 'viernes', friday: 'viernes', sat: 'sábado', saturday: 'sábado',
  sun: 'domingo', sunday: 'domingo',
};
const FORM_TEXT = {
  en: {
    title: 'Instructor intake',
    description: 'Report your weekly availability and up to five subjects, in order of preference. The scheduling coordinator reviews each request.',
    confirmation: 'Your availability and subject requests have been recorded.',
    instructor: 'Instructor',
    availabilityTitle: day => 'Availability on ' + day,
    availabilityHelp: 'Choose one answer for each period.',
    availabilityChoices: FORM_ANSWERS,
    subjectHeading: 'Subjects you would like to teach',
    subjectHelp: 'Select each subject once. Rank 1 is your highest priority. Experience is optional.',
    subjectTitle: rank => 'Subject at rank ' + rank,
    experienceTitle: rank => 'Teaching experience at rank ' + rank,
    experienceChoices: EXPERIENCE,
    observations: 'Notes for the scheduling coordinator (optional)',
  },
  es: {
    title: 'Disponibilidad y preferencias docentes',
    description: 'Indica tu disponibilidad semanal y hasta cinco materias en orden de preferencia. La coordinación revisará cada solicitud.',
    confirmation: 'Tu disponibilidad y tus preferencias han quedado registradas.',
    instructor: 'Docente',
    availabilityTitle: day => 'Disponibilidad: ' + (SPANISH_DAYS[day.toLowerCase()] || day),
    availabilityHelp: 'Elige una respuesta para cada periodo.',
    availabilityChoices: ['Disponible', 'Prefiero evitarlo', 'No disponible'],
    subjectHeading: 'Materias que te gustaría impartir',
    subjectHelp: 'Elige cada materia una sola vez. La prioridad 1 es tu primera opción. La experiencia es opcional.',
    subjectTitle: rank => 'Materia con prioridad ' + rank,
    experienceTitle: rank => 'Experiencia docente en la prioridad ' + rank,
    experienceChoices: ['Sí, la he impartido', 'No la he impartido', 'Sin declarar'],
    observations: 'Observaciones para la coordinación (opcional)',
  },
};

function onOpen() {
  SpreadsheetApp.getUi().createMenu('CourseGrid Studio')
    .addItem('Set up English form', 'setupIntake')
    .addItem('Set up Spanish form', 'setupIntakeSpanish')
    .addItem('Show form links', 'showIntakeLinks')
    .addItem('Sync responses', 'syncResponses')
    .addToUi();
}

function activeWorkbook_() {
  const workbook = SpreadsheetApp.getActiveSpreadsheet();
  if (!workbook) throw new Error('Open Apps Script from the administrative spreadsheet.');
  return workbook;
}

function withIntakeLock_(operation) {
  const lock = LockService.getScriptLock();
  lock.waitLock(30000);
  try {
    return operation();
  } finally {
    lock.releaseLock();
  }
}

function table_(workbook, name, required) {
  const sheet = workbook.getSheetByName(name);
  if (!sheet) throw new Error('Missing worksheet ' + name + '.');
  const [headerRow, ...body] = sheet.getDataRange().getDisplayValues();
  const columns = headerRow.map(value => value.trim());
  if (columns.some(column => !column) || new Set(columns).size !== columns.length ||
      required.some(column => !columns.includes(column))) {
    throw new Error('Check the column names on ' + name + '. Expected ' + required.join(', ') + '.');
  }
  const rows = body
    .map(values => Object.fromEntries(columns.map((column, index) => [column, values[index].trim()])))
    .filter(row => Object.values(row).some(Boolean));
  return {sheet, columns, rows};
}

function uniqueValues_(values, label) {
  if (!values.length || values.some(value => !value || value === '*') ||
      new Set(values).size !== values.length) {
    throw new Error('Enter distinct, nonempty IDs in ' + label + '.');
  }
  return values;
}

function labeledChoices_(rows) {
  const ids = new Set(rows.map(row => row.id));
  return rows.map(({id, name}) => {
    if (!name || id.includes(CHOICE_SEPARATOR)) return id;
    const label = id + CHOICE_SEPARATOR + name;
    return ids.has(label) ? id : label;
  });
}

function choiceId_(answer, knownIds) {
  const value = typeof answer === 'string' ? answer : '';
  if (knownIds.has(value)) return value;
  const separator = value.indexOf(CHOICE_SEPARATOR);
  return separator < 0 ? value : value.slice(0, separator);
}

function scheduleCatalog_(workbook) {
  const roster = table_(workbook, 'instructors', ['id']).rows;
  uniqueValues_(roster.map(row => row.id), 'instructors');
  if (roster.some(row => !['', '0', '1'].includes(row.active || ''))) {
    throw new Error('Use 0, 1 or blank in instructors.active.');
  }
  const active = roster.filter(row => row.active !== '0');
  const instructors = uniqueValues_(active.map(row => row.id), 'active instructors');
  const subjectRows = workbook.getSheetByName('subjects')
    ? table_(workbook, 'subjects', ['id']).rows
    : [...new Set(table_(workbook, 'courses', ['id']).rows.map(row => row.subject || row.id))].map(id => ({id}));
  const subjects = uniqueValues_(subjectRows.map(row => row.id), 'subjects');

  const dayRows = table_(workbook, 'days', ['day']).rows;
  if (dayRows.some(row => row.order)) {
    const order = dayRows.map(row => row.order);
    if (order.some(value => !/^\d+$/.test(value)) || new Set(order.map(Number)).size !== order.length) {
      throw new Error('Give each day a distinct integer order, or leave all orders blank.');
    }
    dayRows.sort((first, second) => Number(first.order) - Number(second.order));
  }
  const days = uniqueValues_(dayRows.map(row => row.day), 'days');
  const periods = table_(workbook, 'periods', ['period', 'start', 'end']).rows
    .map(row => ({number: Number(row.period), start: row.start, end: row.end}))
    .sort((first, second) => first.number - second.number);
  if (!periods.length || periods.some((slot, index) => slot.number !== index + 1 || !slot.start || !slot.end)) {
    throw new Error('Number periods from 1 and give the start and end time of each period.');
  }
  return {
    instructors, subjects, days, periods,
    instructorChoices: labeledChoices_(active), subjectChoices: labeledChoices_(subjectRows),
  };
}

function periodLabels_(calendar) {
  return calendar.periods.map(slot => slot.number + '  (' + slot.start + '–' + slot.end + ')');
}

function readIntake_(workbook) {
  const properties = PropertiesService.getDocumentProperties();
  const raw = properties.getProperty(INTAKE_PROPERTY) || properties.getProperty('HORARIOS_ITT_INTAKE');
  const state = raw ? JSON.parse(raw) : null;
  if (state && state.workbookId !== workbook.getId()) {
    throw new Error('This project points to a different administrative workbook.');
  }
  return state;
}

function saveIntake_(state) {
  PropertiesService.getDocumentProperties().setProperty(INTAKE_PROPERTY, JSON.stringify(state));
}

function makeQuestions_(form, catalog, text) {
  form.setDescription(text.description)
    .setAllowResponseEdits(true)
    .setPublishingSummary(false)
    .setConfirmationMessage(text.confirmation);
  const instructor = form.addListItem().setTitle(text.instructor)
    .setChoiceValues(catalog.instructorChoices).setRequired(true).getId();
  const days = catalog.days.map(day => {
    const item = form.addGridItem().setTitle(text.availabilityTitle(day))
      .setHelpText(text.availabilityHelp)
      .setRows(periodLabels_(catalog)).setColumns(text.availabilityChoices).setRequired(true);
    return {day, itemId: item.getId()};
  });
  form.addSectionHeaderItem().setTitle(text.subjectHeading).setHelpText(text.subjectHelp);
  const requests = Array.from({length: SUBJECT_CHOICES}, (_, offset) => {
    const rank = offset + 1;
    const subjectItem = form.addListItem().setTitle(text.subjectTitle(rank))
      .setChoiceValues(catalog.subjectChoices).getId();
    const experienceItem = form.addMultipleChoiceItem().setTitle(text.experienceTitle(rank))
      .setChoiceValues(text.experienceChoices).getId();
    return {rank, subjectItem, experienceItem};
  });
  const observations = form.addParagraphTextItem().setTitle(text.observations).setRequired(false).getId();
  return {instructor, days, requests, observations};
}

function assertGrids_(form, state) {
  const wanted = JSON.stringify(periodLabels_(state.calendar));
  const choices = FORM_TEXT[state.language || 'en'].availabilityChoices;
  for (const {day, itemId} of state.questions.days) {
    const item = form.getItemById(itemId);
    if (!item) throw new Error('The configured availability grid for ' + day + ' is missing.');
    const grid = item.asGridItem();
    if (JSON.stringify(grid.getRows()) !== wanted ||
        JSON.stringify(grid.getColumns()) !== JSON.stringify(choices)) {
      throw new Error('Restore the configured period rows and answer choices on the ' + day + ' grid.');
    }
  }
}

function setupIntake() {
  return configureIntake_('en');
}

function setupIntakeSpanish() {
  return configureIntake_('es');
}

/** Refresh the choices on the linked form in its configured language. */
function configureIntake_(language) {
  return withIntakeLock_(() => {
    const workbook = activeWorkbook_();
    const catalog = scheduleCatalog_(workbook);
    readReviewTables_(workbook);
    let state = readIntake_(workbook);
    const text = FORM_TEXT[language];
    const calendar = {days: catalog.days, periods: catalog.periods};
    if (state && state.questions && (state.language || 'en') !== language) {
      throw new Error('This workbook is linked to a form in another language. Use a new intake workbook to create a different form.');
    }
    if (state && state.questions && JSON.stringify(state.calendar) !== JSON.stringify(calendar)) {
      throw new Error('The day grid or period times changed. Start that calendar in a new workbook and form.');
    }
    let form;
    if (state) {
      form = FormApp.openById(state.formId);
    } else {
      form = FormApp.create(workbook.getName() + CHOICE_SEPARATOR + text.title, false);
      state = {formId: form.getId(), workbookId: workbook.getId(), language};
      saveIntake_(state);
    }
    if (state.questions) {
      assertGrids_(form, state);
      form.getItemById(state.questions.instructor).asListItem().setChoiceValues(catalog.instructorChoices);
      for (const {subjectItem} of state.questions.requests) {
        form.getItemById(subjectItem).asListItem().setChoiceValues(catalog.subjectChoices);
      }
    } else {
      // An interrupted setup retains the ID of the unpublished form.
      for (const item of form.getItems().reverse()) form.deleteItem(item);
      state.calendar = calendar;
      state.questions = makeQuestions_(form, catalog, text);
    }
    if (form.getDestinationId() !== workbook.getId()) {
      form.setDestination(FormApp.DestinationType.SPREADSHEET, workbook.getId());
    }
    state.language = language;
    saveIntake_(state);
    const links = links_(form);
    console.log(links);
    return links;
  });
}

function links_(form) {
  return 'Edit and control access: ' + form.getEditUrl() +
    '\nRespondent link: ' + form.getPublishedUrl();
}

function showIntakeLinks() {
  const state = readIntake_(activeWorkbook_());
  if (!state || !state.questions) throw new Error('Set up an English or Spanish form first.');
  const links = links_(FormApp.openById(state.formId));
  console.log(links);
  SpreadsheetApp.getUi().alert(links);
}
