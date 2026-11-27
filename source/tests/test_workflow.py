"""Regression checks for input compatibility, the shared model and the row audit."""
from dataclasses import replace
from pathlib import Path
from threading import Event

import pytest

from coursegrid_studio.audit import AuditError, audit
from coursegrid_studio.domain import InputError
from coursegrid_studio.examples import teaching_cases
from coursegrid_studio.inputs import prepare
from coursegrid_studio.model import Options, solve
from coursegrid_studio.outputs import write_inputs
from coursegrid_studio.tables import headers, read_tables
from coursegrid_studio.workflow import run


def workbook(tmp_path, name, tables):
    path = tmp_path / f"{name}.xlsx"
    write_inputs(path, tables)
    return path


@pytest.mark.parametrize(("case", "status", "objective", "gaps"), [
    ("01-start", "OPTIMAL", 0, 0),
    ("02-resources", "OPTIMAL", 5, 0),
    ("03-gap-off", "OPTIMAL", 0, 2),
    ("04-gap-on", "OPTIMAL", 3, 0),
    ("05-infeasible", "INFEASIBLE", None, None),
])
def test_teaching_cases(tmp_path, case, status, objective, gaps):
    path = workbook(tmp_path, case, teaching_cases()[case])
    output = tmp_path / "run"
    report = run(path, output)
    assert report["status"] == status
    assert report["objective"] == objective
    assert report.get("idle_periods") == gaps
    assert (output / "manifest.json").is_file()
    if status == "OPTIMAL":
        assert report["audit"] == "passed"
        assert (output / "timetable.xlsx").is_file()
        assert (output / "timetable.html").is_file()
    else:
        assert any("END" in item["courses"] for item in report["diagnostics"])
        assert not (output / "timetable.csv").exists()


@pytest.mark.parametrize("case", ["03-gap-off", "04-gap-on"])
def test_gap_workbooks_match_generator_with_empty_direct_tables(tmp_path, case):
    from openpyxl import load_workbook

    source = Path(__file__).resolve().parents[2] / "user-guide" / "examples" / f"{case}.xlsx"
    generated = workbook(tmp_path, case, teaching_cases()[case])
    tables = read_tables(source)[0]
    assert tables == read_tables(generated)[0]
    earlier_tables = set(teaching_cases()["01-start"]) | set(teaching_cases()["02-resources"])
    assert earlier_tables <= tables.keys()
    book = load_workbook(source, read_only=True, data_only=True)
    try:
        for table in ("blocks", "preferences", "settings"):
            assert list(book[table].values) == [tuple(headers(table))]
            assert tables[table] == []
    finally:
        book.close()
    without_empty = {name: rows for name, rows in tables.items()
                     if name not in ("blocks", "preferences", "settings")}
    assert prepare(tables) == prepare(without_empty)


@pytest.mark.parametrize(("case", "table", "row", "objective", "time_cost", "gaps", "gap_cost"), [
    ("03-gap-off", "blocks", dict(entity="instructor", id="I1", day="Mon", period=4), 3, 3, 0, 0),
    ("04-gap-on", "preferences", dict(entity="instructor", id="I1", day="Mon", period=2, penalty=2), 5, 5, 0, 0),
    ("04-gap-on", "settings", dict(key="avoidance_penalty", value=4), 4, 4, 0, 0),
    ("04-gap-on", "blocks", dict(entity="instructor", id="I1", day="Mon", period=2), 10, 0, 2, 10),
])
def test_direct_tables_combine_with_reviewed_gap_cases(tmp_path, case, table, row,
                                                     objective, time_cost, gaps, gap_cost):
    tables = teaching_cases()[case]
    tables[table].append(row)
    report = run(workbook(tmp_path, case, tables), tmp_path / "result")
    assert (report["status"], report["audit"]) == ("OPTIMAL", "passed")
    assert (report["objective"], report["time_cost"], report["idle_periods"], report["gap_cost"]) == (
        objective, time_cost, gaps, gap_cost)


def test_grouped_and_labelled_share_model_and_objective(tmp_path):
    tables = teaching_cases()["01-start"]
    tables["courses"][0].update(sessions=2)
    path = workbook(tmp_path, "interchangeable", tables)
    problem = prepare(read_tables(path)[0])
    grouped = solve(problem, Options(grouped=True))
    labelled = solve(problem, Options(grouped=False))
    assert grouped.report["status"] == labelled.report["status"] == "OPTIMAL"
    assert grouped.report["objective"] == labelled.report["objective"] == 2
    assert 2 * grouped.report["placement_variables"] == labelled.report["placement_variables"]
    assert audit(problem, grouped)["audit"] == audit(problem, labelled)["audit"] == "passed"
    assert sorted(m.session for m in grouped.meetings) == [1, 2]
    with pytest.raises(AuditError, match="differs"):
        audit(problem, replace(grouped, report=dict(grouped.report, objective=99)))


def test_spanish_csv_reaches_same_workflow(tmp_path):
    directory = tmp_path / "spanish"
    directory.mkdir()
    for name, csv_text in {
        "dias": "dia,orden\nlunes,1\n",
        "periodos": "periodo,inicio,fin\n1,08:00,09:00\n2,09:00,10:00\n",
        "maestros": "id,nombre,max_diario\n001,Instructor,2\n",
        "grupos": "id,nombre,alumnos,max_diario\nG1,Group,16,2\n",
        "salones": "id,nombre,capacidad,tipo\nR1,Room,24,aula\n",
        "cursos": "id,nombre,maestro,grupo,sesiones,duracion,tipo_salon,dias_distintos\nC1,Course,001.0,G1,1,1,aula,0\n",
        "bloqueos": "entidad,id,dia,periodo\nmaestro,001.0,lunes,1\n",
        "preferencias": "entidad,id,dia,periodo,penalizacion\nmaestro,001.0,*,2,4\n",
    }.items():
        (directory / f"{name}.csv").write_text(csv_text, encoding="utf-8")
    output = tmp_path / "run"
    report = run(directory, output)
    assert report["assignments"] == {"C1": "001"}
    assert report["time_cost"] == 4
    assert report["audit"] == "passed"
    # The English-only interface must still accept the Spanish input schema.
    import json
    from coursegrid_studio.cli import main

    assert main(["validate", "--input", str(directory)]) == 0
    for encoding in ("grouped", "labelled"):
        cli_output = tmp_path / encoding
        assert main(["solve", "--input", str(directory), "--output", str(cli_output),
                     "--encoding", encoding, "--seconds", "10", "--workers", "1", "--seed", "42"]) == 0
        cli_report = json.loads((cli_output / "summary.json").read_text())
        assert cli_report["status"] == "OPTIMAL"
        assert cli_report["objective"] == report["objective"] == 9
        assert cli_report["time_cost"] == 4
        assert cli_report["audit"] == "passed"
        assert cli_report["assignments"] == {"C1": "001"}
    with pytest.raises(FileExistsError):
        run(directory, output)


def test_review_requires_current_availability_and_explicit_exception(tmp_path):
    tables = teaching_cases()["04-gap-on"]
    tables["availability"][1]["response_id"] = "OLD"
    with pytest.raises(InputError, match="obsolete"):
        run(workbook(tmp_path, "old", tables), mode="validate")
    tables["availability"][1]["response_id"] = "REV1"
    tables["instructors"][1]["allow_no_response"] = 0
    with pytest.raises(InputError, match="current response"):
        run(workbook(tmp_path, "missing", tables), mode="validate")
    tables["instructors"][1]["allow_no_response"] = 1
    tables["reception"][0].update(status="ERROR", allow_duplicate_subjects=1, errors='["Duplicate subject: S-END"]')
    report = run(workbook(tmp_path, "exception", tables), tmp_path / "run")
    assert report["audit"] == "passed"
    assert report["review_exceptions"][0]["instructor"] == "I1"


def test_fixed_session_cannot_cross_clock_break(tmp_path):
    tables = teaching_cases()["02-resources"]
    tables["fixed"].pop(0)
    tables["fixed"][0]["period"] = 2
    report = run(workbook(tmp_path, "cross-break", tables), tmp_path / "run")
    assert report["status"] == "INFEASIBLE"
    assert any("clock breaks" in item["message"] for item in report["diagnostics"])


def test_build_cancellation_leaves_a_report(tmp_path):
    path = workbook(tmp_path, "example", teaching_cases()["01-start"])
    cancel = Event()
    cancel.set()
    output = tmp_path / "run"
    report = run(path, output, cancel=cancel)
    assert report["status"] == "CANCELLED"
    assert report["cancelled"]
    assert (output / "summary.json").is_file()
    assert not (output / "timetable.xlsx").exists()


@pytest.mark.parametrize("active", [0, 1])
def test_decimal_instructor_reference_respects_active_roster(tmp_path, active):
    tables = teaching_cases()["01-start"]
    tables["instructors"][0].update(id="723", active=active)
    for row in tables["courses"]:
        row["instructor"] = "723.0"
    tables.pop("preferences", None)
    tables.pop("eligibility", None)
    path = workbook(tmp_path, "decimal-instructor", tables)
    if active:
        problem = prepare(read_tables(path)[0])
        assert all("723" in course.candidates for course in problem.courses.values())
    else:
        with pytest.raises(InputError, match="unknown or inactive instructor '723'"):
            run(path, mode="validate")


@pytest.mark.parametrize('grouped', [True, False])
def test_shared_template_supports_direct_and_reviewed_input(tmp_path, grouped):
    """The documented minimal trial works before and after Forms review."""
    source = Path(__file__).resolve().parents[2] / 'user-guide/examples/template.xlsx'
    tables = read_tables(source)[0]
    from coursegrid_studio.examples import template
    from coursegrid_studio.tables import CORE

    assert tables == read_tables(workbook(tmp_path, 'generated-template', template()))[0]
    assert set(tables) == set(CORE)
    assert len(tables['days']) == 1 and len(tables['periods']) == 2
    assert all(len(tables[name]) == 1 for name in CORE if name not in ('days', 'periods'))
    assert run(source, mode='validate')['status'] == 'VALIDATED'
    options = Options(grouped=grouped)
    direct = run(workbook(tmp_path, 'direct', tables), tmp_path / 'direct-result', options=options)
    assert (direct['status'], direct['objective'], direct['audit']) == ('OPTIMAL', 5, 'passed')
    tables['reception'] = [dict(instructor='I1', status='OK', response_id='REV1')]
    tables['availability'] = [dict(instructor='I1', day='Mon', period=i,
                                   decision='AVAILABLE', response_id='REV1', answer='Available')
                              for i in (1, 2)]
    tables['eligibility'] = [dict(instructor='I1', subject='S1', rank=1,
                                 status='APPROVED', response_id='REV1')]
    reviewed = run(workbook(tmp_path, 'reviewed', tables), tmp_path / 'reviewed-result', options=options)
    assert (reviewed['status'], reviewed['objective'], reviewed['audit']) == ('OPTIMAL', 0, 'passed')
    tables['courses'][0]['instructor'] = ''
    open_staffing = run(workbook(tmp_path, 'open', tables), tmp_path / 'open-result', options=options)
    assert (open_staffing['status'], open_staffing['objective'], open_staffing['audit']) == (
        'OPTIMAL', 0, 'passed')


def test_spanish_templates_and_mixed_header_review(tmp_path):
    from coursegrid_studio.examples import template, write_spanish_template
    from coursegrid_studio.localized import VALUES
    from openpyxl import load_workbook
    spanish = tmp_path / 'spanish.xlsx'
    write_spanish_template(spanish)
    english = workbook(tmp_path, 'english', template())
    assert read_tables(spanish)[0] == read_tables(english)[0]
    assert run(spanish, tmp_path / 'es')['objective'] == run(english, tmp_path / 'en')['objective']
    # Spanish dropdown values must normalize even on the original English template.
    data = teaching_cases()['04-gap-on']
    data['instructors'][0]['id'] = '001'
    for rows in data.values():
        for row in rows:
            if row.get('instructor') == 'I1':
                row['instructor'] = '001'
    canonical = workbook(tmp_path, 'review-en', data)
    for rows in data.values():
        for row in rows:
            for field, value in list(row.items()):
                reverse = {v: k for k, v in VALUES.get(field, {}).items()}
                row[field] = reverse.get(value, value)
    localized = workbook(tmp_path, 'review-es', data)
    assert read_tables(canonical)[0] == read_tables(localized)[0]
    assert '001' in prepare(read_tables(localized)[0]).instructors
    first = run(canonical, tmp_path / 'review-en-result')
    second = run(localized, tmp_path / 'review-es-result')
    assert (first['status'], first['objective']) == (second['status'], second['objective'])


def test_apps_script_localization_matches_importer():
    import json
    import re
    from coursegrid_studio.localized import COMMON, TABLES, VALUES
    script = (Path(__file__).resolve().parents[2] / 'user-guide/forms/Intake.gs').read_text()
    for name, expected in [('TABLE_ALIASES', TABLES), ('FIELD_ALIASES', COMMON), ('VALUE_ALIASES', VALUES)]:
        assert json.loads(re.search(r'const ' + name + r' = (.*);', script)[1]) == expected
