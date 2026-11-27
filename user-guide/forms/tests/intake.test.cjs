const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

function fixture(spanish = false) {
  const sheets = {
    instructors: [['id', 'active'], ['I1', '1'], ['I2', '1']],
    courses: [['id', 'subject'], ['START', 'S-START'], ['END', 'S-END'], ['OTHER', 'S-OTHER']],
    subjects: [['id', 'name'], ['S-START', 'Introductory Methods'], ['S-END', 'Statistics'], ['S-OTHER', 'Laboratory Methods']],
    days: [['day', 'order'], ['Mon', '1']],
    periods: [['period', 'start', 'end'], ['1', '08:00', '09:00'], ['2', '09:00', '10:00'],
      ['3', '10:00', '11:00'], ['4', '11:00', '12:00']],
    reception: [['instructor', 'status', 'response_id', 'date', 'detail', 'allow_duplicate_subjects', 'errors']],
    availability: [['instructor', 'day', 'period', 'decision', 'response_id', 'answer']],
    eligibility: [['instructor', 'subject', 'rank', 'status', 'experience', 'response_id'],
      ['I1', 'S-START', '1', 'APPROVED', '', 'MANUAL'], ['I2', 'S-OTHER', '1', 'APPROVED', '', 'MANUAL']],
  };
  if (spanish) {
    const source = fs.readFileSync(path.join(__dirname, '..', 'Intake.gs'), 'utf8');
    const tables = JSON.parse(source.match(/const TABLE_ALIASES = (.*);/)[1]);
    const fields = JSON.parse(source.match(/const FIELD_ALIASES = (.*);/)[1]);
    const reverse = mapping => Object.fromEntries(Object.entries(mapping).map(([key, value]) => [value, key]));
    for (const name of Object.keys(sheets)) {
      const rows = sheets[name];
      rows[0] = rows[0].map(field => reverse(fields)[field] || field);
      delete sheets[name];
      sheets[reverse(tables)[name] || name] = rows;
    }
  }
  const names = Object.keys(sheets);
  const properties = new Map();
  const formList = [];
  const currentResponses = [];
  const createdSheets = [];
  let batchCalls = 0;
  const validations = [];
  const rowCapacity = new Map(names.map(name => [name, 3]));
  const workbook = {
    getId: () => 'synthetic-workbook',
    getName: () => 'Intake trial',
    toast() {},
    getSheetByName(name) {
      if (!Object.hasOwn(sheets, name)) return null;
      return {
        getDataRange: () => ({getDisplayValues() {
          const width = Math.max(1, ...sheets[name].map(row => row.length));
          return sheets[name].map(row => Array.from({length: width}, (_, index) => row[index] ?? ''));
        }}),
        getLastRow: () => sheets[name].reduce((last, row, index) =>
          row.some(value => String(value).trim()) ? index + 1 : last, 0),
        getMaxRows: () => rowCapacity.get(name),
        getSheetId: () => names.indexOf(name) + 1,
        getRange(row, column, height, width) {
          assert.deepEqual([row, column, height], [1, 1, 1]);
          return {setValues(values) {
            assert.equal(values.length, 1);
            assert.equal(values[0].length, width);
            sheets[name].splice(0, 1, Array.from(values[0]));
          }};
        },
      };
    },
    insertSheet(name) {
      assert.ok(!Object.hasOwn(sheets, name));
      sheets[name] = [];
      if (!names.includes(name)) names.push(name);
      rowCapacity.set(name, 3);
      createdSheets.push(name);
      return this.getSheetByName(name);
    },
  };

  function newForm(title, published) {
    let destination = null;
    const destinationWrites = [];
    const items = [];
    let nextId = 0;
    function makeItem() {
      const id = ++nextId;
      let rows = [], columns = [];
      const item = {
        getId: () => id,
        getRows: () => rows,
        getColumns: () => columns,
        asListItem: () => item,
        asGridItem: () => item,
        setTitle(title) { item.title = title; return item; },
        setHelpText() { return item; },
        setRequired() { return item; },
        setChoiceValues(choices) { item.choices = choices; return item; },
        setRows(values) { rows = values; return item; },
        setColumns(values) { columns = values; return item; },
      };
      items.push(item);
      return item;
    }
    const form = {
      title, published, addListItem: makeItem, addGridItem: makeItem,
      addSectionHeaderItem: makeItem, addMultipleChoiceItem: makeItem, addParagraphTextItem: makeItem,
      getId: () => 'synthetic-form',
      getDestinationType() {
        if (destination === null) throw new Error('El formulario no tiene destino de respuesta.');
        return 'SHEET';
      },
      getDestinationId() {
        if (destination === null) throw new Error('El formulario no tiene destino de respuesta.');
        return destination;
      },
      destinationWrites,
      setDestination(type, id) {
        assert.equal(type, 'SHEET');
        destinationWrites.push(id);
        destination = id;
        return form;
      },
      removeDestination() { destination = null; return form; },
      getItems: () => [...items],
      deleteItem(item) { items.splice(items.indexOf(item), 1); },
      getItemById: id => items.find(item => item.getId() === id),
      getEditUrl: () => 'https://example.test/form/edit',
      getPublishedUrl: () => 'https://example.test/form/respond',
      getResponses: () => currentResponses,
      setDescription() { return form; },
      setAllowResponseEdits() { return form; },
      setPublishingSummary() { return form; },
      setConfirmationMessage() { return form; },
    };
    formList.push(form);
    return form;
  }

  const globals = vm.createContext({
    console: {log() {}},
    SpreadsheetApp: {getActiveSpreadsheet: () => workbook},
    PropertiesService: {getDocumentProperties: () => ({
      getProperty: key => properties.get(key), setProperty: (key, value) => properties.set(key, value),
    })},
    LockService: {getScriptLock: () => ({waitLock() {}, releaseLock() {}})},
    FormApp: {create: newForm, openById: () => formList[0], DestinationType: {SPREADSHEET: 'SHEET'}},
    Utilities: {
      DigestAlgorithm: {SHA_256: 'sha256'}, Charset: {UTF_8: 'utf-8'},
      computeDigest: (algorithm, value, encoding) => crypto.createHash(algorithm).update(value, encoding).digest(),
      base64EncodeWebSafe: bytes => bytes.toString('base64url'),
    },
    Sheets: {Spreadsheets: {batchUpdate(payload, id) {
      if (payload.requests.some(request => request.updateCells)) batchCalls += 1;
      assert.equal(id, workbook.getId());
      for (const request of payload.requests) {
        if (request.appendDimension) {
          const {sheetId, length} = request.appendDimension;
          const name = names[sheetId - 1];
          rowCapacity.set(name, rowCapacity.get(name) + length);
        } else if (request.setDataValidation) {
          assert.equal(request.setDataValidation.rule.condition.type, "ONE_OF_LIST");
          validations.push(request.setDataValidation);
        } else {
          const {range, rows} = request.updateCells;
          const name = names[range.sheetId - 1];
          assert.equal(range.startRowIndex, 1);
          assert.ok(range.endRowIndex <= rowCapacity.get(name));
          sheets[name].splice(1, range.endRowIndex, ...rows.map(row =>
            row.values.map(value => value.userEnteredValue?.stringValue || '')
          ));
        }
      }
    }}},
  });
  for (const name of ['Intake.gs', 'Review.gs']) {
    const source = fs.readFileSync(path.join(__dirname, '..', name), 'utf8');
    vm.runInContext(source, globals, {filename: name});
  }
  const state = () => JSON.parse(properties.get('COURSEGRID_STUDIO_INTAKE'));
  function response(answers, {
    id = 'submission-1', duplicate = false, timestamp = '2026-01-01T18:00:00Z',
    instructor = 'I1', subject = 'S-END', experience = 'YES',
  } = {}) {
    const {questions} = state();
    const [first, second] = questions.requests;
    const chosen = [[questions.instructor, instructor], [questions.days[0].itemId, answers],
      [first.subjectItem, subject], [first.experienceItem, experience]];
    if (duplicate) chosen.push([second.subjectItem, subject]);
    return {
      getId: () => id,
      getTimestamp: () => new Date(timestamp),
      getItemResponses: () => chosen.map(([itemId, value]) => ({
        getItem: () => ({getId: () => itemId}), getResponse: () => value,
      })),
    };
  }
  return {sheets, formList, currentResponses, globals, response, state, properties,
    createdSheets, validations, batchCalls: () => batchCalls};
}

for (const setup of ['setupIntake', 'setupIntakeSpanish']) {
  test(setup + ' creates missing review sheets and supports synchronization', () => {
    const {globals, sheets, createdSheets, formList} = fixture();
    const expected = Object.fromEntries(['reception', 'availability', 'eligibility']
      .map(name => [name, [...sheets[name][0]]]));
    for (const name of Object.keys(expected)) delete sheets[name];
    delete sheets.subjects; // The shared template obtains subjects from courses.
    globals[setup]();
    assert.deepEqual(createdSheets, Object.keys(expected));
    for (const [name, header] of Object.entries(expected)) assert.deepEqual(sheets[name], [header]);
    globals[setup]();
    assert.equal(createdSheets.length, 3);
    assert.equal(formList.length, 1);
    globals.syncResponses();
    assert.equal(sheets.reception[1][1], 'NO_RESPONSE');
    assert.equal(sheets.availability.length, 1);
    assert.equal(sheets.eligibility.length, 1);
  });
}

test('creates reception and availability without changing existing manual eligibility', () => {
  const {globals, sheets, createdSheets} = fixture();
  const manual = JSON.parse(JSON.stringify(sheets.eligibility));
  delete sheets.reception;
  delete sheets.availability;
  globals.setupIntake();
  globals.setupIntake();
  assert.deepEqual(createdSheets, ['reception', 'availability']);
  assert.deepEqual(sheets.eligibility, manual);
});

test('initializes existing empty sheets and recreates a missing sheet during sync', () => {
  const {globals, sheets, createdSheets} = fixture();
  const expected = [...sheets.reception[0]];
  sheets.reception = [];
  sheets.availability = [['', '']];
  globals.setupIntake();
  assert.deepEqual(sheets.reception, [expected]);
  assert.deepEqual(createdSheets, []);
  delete sheets.availability;
  globals.syncResponses();
  assert.deepEqual(createdSheets, ['availability']);
  assert.equal(sheets.availability[0][0], 'instructor');
});

test('rejects malformed populated review sheets before creating missing sheets', () => {
  const {globals, sheets, createdSheets, formList} = fixture();
  delete sheets.reception;
  sheets.eligibility[0].push('notes');
  const before = JSON.stringify(sheets);
  assert.throws(() => globals.setupIntake(), /template columns on eligibility/);
  assert.equal(JSON.stringify(sheets), before);
  assert.deepEqual(createdSheets, []);
  assert.equal(formList.length, 0);
});

test('still requires populated core catalogs', () => {
  const {globals, sheets, createdSheets, formList} = fixture();
  delete sheets.instructors;
  delete sheets.reception;
  assert.throws(() => globals.setupIntake(), /Missing worksheet instructors/);
  assert.deepEqual(createdSheets, []);
  assert.equal(formList.length, 0);
});

test('creates one linked draft form with a full period grid and five ranked choices', () => {
  const {globals, formList, sheets, state, properties} = fixture();
  globals.setupIntake();
  const ids = state().questions;
  assert.equal(formList[0].published, false);
  assert.equal(state().language, 'en');
  assert.equal(formList[0].getDestinationId(), 'synthetic-workbook');
  assert.equal(ids.requests.length, 5);
  assert.equal(formList[0].getItemById(ids.days[0].itemId).getRows().length, 4);
  sheets.instructors.push(['I3', '1']);
  globals.setupIntake();
  assert.equal(formList.length, 1);
  assert.deepEqual(JSON.parse(JSON.stringify(state().questions)), ids);
  assert.ok(formList[0].getItemById(ids.instructor).choices.includes('I3'));
  const {language, ...previousState} = state();
  properties.delete('COURSEGRID_STUDIO_INTAKE');
  properties.set('HORARIOS_ITT_INTAKE', JSON.stringify(previousState));
  globals.setupIntake();
  assert.equal(formList.length, 1);
  assert.equal(state().language, 'en');
  assert.deepEqual(state().questions, ids);
  sheets.periods[1][1] = '08:15';
  assert.throws(() => globals.setupIntake(), /period times changed/);
});

test('creates a Spanish questionnaire and preserves localized review decisions', () => {
  const {globals, formList, sheets, state, currentResponses, response} = fixture();
  sheets.instructors[0].push('name');
  sheets.instructors[1].push('Example Instructor');
  sheets.instructors[2].push('Second Instructor');
  globals.setupIntakeSpanish();
  const form = formList[0];
  const {questions, language} = state();
  const answers = ['Disponible', 'Prefiero evitarlo', 'No disponible', 'Disponible'];
  assert.equal(language, 'es');
  assert.match(form.title, /Disponibilidad y preferencias docentes/);
  assert.equal(form.getItemById(questions.instructor).title, 'Docente');
  assert.equal(form.getItemById(questions.days[0].itemId).title, 'Disponibilidad: lunes');
  assert.deepEqual(Array.from(form.getItemById(questions.days[0].itemId).getColumns()), answers.slice(0, 3));
  assert.match(form.getItemById(questions.observations).title, /Observaciones/);
  const selections = {
    instructor: 'I1 | Example Instructor', subject: 'S-END | Statistics', experience: 'Sí, la he impartido',
  };
  assert.ok(form.getItemById(questions.instructor).choices.includes(selections.instructor));
  assert.ok(form.getItemById(questions.requests[0].subjectItem).choices.includes(selections.subject));
  currentResponses.push(response(answers, selections));
  globals.syncResponses();
  assert.equal(sheets.reception[1][1], 'OK');
  assert.deepEqual(sheets.availability.slice(1).map(row => row[5]), [
    'Available', 'Prefer to avoid', 'Unavailable', 'Available',
  ]);
  assert.deepEqual(sheets.eligibility[3].slice(0, 5), ['I1', 'S-END', '1', 'PENDIENTE', 'YES']);

  const revision = sheets.reception[1][2];
  sheets.availability.slice(1).forEach((row, index) => {
    row[3] = ['DISPONIBLE', 'PREFERENCIA', 'BLOQUEO', 'DISPONIBLE'][index];
  });
  sheets.eligibility[3][3] = 'APROBADO';
  sheets.instructors[1][2] = 'Updated display name';
  globals.setupIntakeSpanish();
  globals.syncResponses();
  assert.equal(formList.length, 1);
  assert.deepEqual(state().questions, questions);
  assert.equal(sheets.reception[1][2], revision);
  assert.equal(sheets.eligibility[3][3], 'APROBADO');
  assert.throws(() => globals.setupIntake(), /form in another language/);

  const output = process.env.COURSEGRID_STUDIO_SPANISH_REVIEW_JSON;
  if (output) fs.writeFileSync(output, JSON.stringify(Object.fromEntries(
    ['reception', 'availability', 'eligibility'].map(name => [name, sheets[name]])
  )), 'utf8');
});

test('synchronizes the review tables and verifies revision and deletion handling', () => {
  const {globals, sheets, currentResponses, response, batchCalls} = fixture();
  const submitted = ['Available', 'Prefer to avoid', 'Unavailable', 'Available'];
  globals.setupIntake();
  currentResponses.push(response(submitted));
  globals.syncResponses();
  assert.equal(batchCalls(), 1);
  assert.equal(sheets.reception[1][1], 'OK');
  assert.equal(sheets.reception[2][1], 'NO_RESPONSE');
  assert.equal(sheets.availability.length, 5);
  assert.equal(sheets.eligibility[3][1], 'S-END');
  assert.ok(sheets.availability.slice(1).every(row => row[3] === 'PENDING'));
  assert.equal(sheets.eligibility[3][3], 'PENDING');

  const revision = sheets.reception[1][2];
  sheets.availability.slice(1).forEach((row, index) => {
    row[3] = ['AVAILABLE', 'PREFERENCE', 'BLOCK', 'AVAILABLE'][index];
  });
  sheets.eligibility[3][3] = 'APPROVED';
  globals.syncResponses();
  assert.equal(sheets.reception[1][2], revision);
  assert.equal(sheets.availability[3][3], 'BLOCK');
  assert.equal(sheets.eligibility[3][3], 'APPROVED');

  const output = process.env.COURSEGRID_STUDIO_REVIEW_JSON;
  if (output) fs.writeFileSync(output, JSON.stringify(Object.fromEntries(
    ['reception', 'availability', 'eligibility'].map(name => [name, sheets[name]])
  )), 'utf8');

  currentResponses.push(response(submitted, {id: 'earlier-submission', timestamp: '2026-01-01T17:00:00Z'}));
  currentResponses[0] = response(['Available', 'Unavailable', 'Unavailable', 'Available']);
  globals.syncResponses();
  assert.notEqual(sheets.reception[1][2], revision);
  assert.ok(sheets.availability.slice(1).every(row => row[3] === 'PENDING'));
  assert.equal(sheets.eligibility[3][3], 'PENDING');
  assert.ok(sheets.eligibility.slice(1, 3).every(row => row[5] === 'MANUAL'));

  currentResponses[0] = response(submitted, {duplicate: true});
  globals.syncResponses();
  assert.equal(sheets.reception[1][1], 'ERROR');
  assert.equal(sheets.reception[1][6], '["Duplicate subject: S-END"]');
  currentResponses.splice(0);
  globals.syncResponses();
  assert.equal(sheets.reception[1][1], 'NO_RESPONSE');
  assert.equal(sheets.availability.length, 1);
  assert.equal(sheets.eligibility.length, 3);
});

for (const setup of ['setupIntake', 'setupIntakeSpanish']) {
  test(setup + ' links a new form and repairs removed or changed destinations', () => {
    const {globals, formList, state} = fixture();
    globals[setup]();
    const form = formList[0];
    assert.equal(form.getDestinationId(), 'synthetic-workbook');
    const questions = state().questions;
    globals[setup]();
    assert.equal(form.destinationWrites.length, 1);
    form.removeDestination();
    globals[setup]();
    assert.equal(form.getDestinationId(), 'synthetic-workbook');
    assert.equal(form.destinationWrites.length, 2);
    form.setDestination('SHEET', 'other-workbook');
    globals[setup]();
    assert.equal(form.getDestinationId(), 'synthetic-workbook');
    assert.equal(form.destinationWrites.length, 4);
    assert.equal(formList.length, 1);
    assert.deepEqual(state().questions, questions);
  });

  test(setup + ' resumes interrupted setup without creating another form', () => {
    const {globals, formList, state} = fixture();
    const create = globals.FormApp.create;
    globals.FormApp.create = (...args) => {
      const form = create(...args);
      const setDestination = form.setDestination;
      let interrupted = false;
      form.setDestination = (...values) => {
        if (!interrupted) {
          interrupted = true;
          throw new Error('Destination linking interrupted');
        }
        return setDestination(...values);
      };
      return form;
    };
    assert.throws(() => globals[setup](), /Destination linking interrupted/);
    assert.equal(formList.length, 1);
    assert.equal(state().questions, undefined);
    globals[setup]();
    assert.equal(formList.length, 1);
    assert.equal(formList[0].getDestinationId(), 'synthetic-workbook');
    assert.equal(state().questions.requests.length, 5);
  });
}

for (const setup of ['setupIntake', 'setupIntakeSpanish']) {
  test(setup + ' reports linking errors when destination getters throw', () => {
    const {globals, formList, state} = fixture();
    const create = globals.FormApp.create;
    globals.FormApp.create = (...args) => {
      const form = create(...args);
      form.setDestination = () => { throw new Error('Permission denied while linking'); };
      return form;
    };
    assert.throws(() => globals[setup](), /Permission denied while linking/);
    assert.equal(formList.length, 1);
    assert.equal(state().questions, undefined);
  });
}

for (const [setup, choices] of [
  ['setupIntake', ['PENDING', 'AVAILABLE', 'PREFERENCE', 'BLOCK']],
  ['setupIntakeSpanish', ['PENDIENTE', 'DISPONIBLE', 'PREFERENCIA', 'BLOQUEO']],
]) {
  test(setup + ' installs only administrative dropdowns across future rows', () => {
    const {globals, validations} = fixture();
    globals[setup]();
    assert.equal(validations.length, 3);
    const availability = validations.find(value => value.range.sheetId === 7);
    assert.ok(availability);
    assert.equal(availability.range.startColumnIndex, 3);
    assert.equal(availability.range.startRowIndex, 1);
    assert.equal(availability.range.endRowIndex, undefined);
    assert.deepEqual(Array.from(availability.rule.condition.values, item => item.userEnteredValue), choices);
    globals.syncResponses();
    assert.equal(validations.length, 6);
  });
}

test('Spanish worksheet and header aliases support setup, repeated review and IDs', () => {
  const {globals, sheets, currentResponses, response, createdSheets} = fixture(true);
  sheets.maestros[1][0] = '001';
  globals.setupIntakeSpanish();
  currentResponses.push(response(['Disponible', 'Prefiero evitarlo', 'No disponible', 'Disponible'],
    {instructor: '001', experience: 'Sí, la he impartido'}));
  globals.syncResponses();
  sheets.disponibilidad[1][3] = 'DISPONIBLE';
  globals.setupIntakeSpanish();
  globals.syncResponses();
  assert.equal(sheets.disponibilidad[1][0], '001');
  assert.equal(sheets.disponibilidad[1][3], 'DISPONIBLE');
  assert.equal(sheets.disponibilidad.length, 5);
  assert.equal(createdSheets.length, 0);
});
