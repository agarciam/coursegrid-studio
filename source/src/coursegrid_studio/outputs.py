"""Write reviewable tables and printable timetables to a fresh directory."""
from collections import defaultdict
from contextlib import contextmanager
import csv
from html import escape
import json
import os
from pathlib import Path
import shutil
import tempfile

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .rules import occupied
from .tables import headers

HELP = {
    "courses": {
        "instructor": "Leave blank to let the solver choose an approved instructor.",
        "distinct_days": "1 places at most one session of this course on each day.",
        "consecutive": "1 requires one unbroken same-room block on each occupied day.",
        "min_block": "Minimum periods on each occupied day. A positive value also enables one same-room block.",
    },
    "blocks": {
        "day": "Enter a day, an inclusive range such as Mon-Wed, or * for all days.",
        "period": "Use text. Enter a period, an inclusive range such as 2-4, or *.",
    },
    "fixed": {
        "session": "Enter a session number or * for every session of this course.",
        "period": "The start period. A rule applies in addition to all hard blocks.",
    },
    "preferences": {"penalty": "Cost per matching occupied period. Overlapping rules add."},
    "instructors": {"gap_penalty": "Cost per free catalogue period between classes on the same day."},
}

TIMETABLE_COLUMNS = ("course", "course_name", "subject", "session", "instructor", "group",
                     "day", "period", "duration", "start", "end", "room", "time_penalty")


@contextmanager
def new_directory(destination):
    """Stage a complete run and publish it while reserving the destination name."""
    path = Path(destination).absolute()
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = path.with_name(f".{path.name}.lock")
    descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    staging = None
    try:
        if path.exists():
            raise FileExistsError(f"Choose a new output folder. {path} already exists.")
        staging = Path(tempfile.mkdtemp(prefix=f".{path.name}-", dir=path.parent))
        yield staging
        if path.exists():
            raise FileExistsError(f"Output appeared during the run: {path}.")
        staging.rename(path)
    finally:
        if staging and staging.exists():
            shutil.rmtree(staging)
        os.close(descriptor)
        lock.unlink(missing_ok=True)


def write_csv(path, columns, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_book(path, tables):
    workbook = Workbook()
    workbook.remove(workbook.active)
    for name, (fields, records) in tables.items():
        sheet = workbook.create_sheet(name)
        sheet.append(list(fields))
        for field_index, cell in enumerate(sheet[1], start=1):
            cell.fill = PatternFill("solid", fgColor="245342")
            cell.font = Font(color="FFFFFF", bold=True)
            cell.alignment = Alignment(vertical="center")
            note = HELP.get(name, {}).get(cell.value)
            if note:
                cell.comment = Comment(note, "CourseGrid Studio")
            column = sheet.column_dimensions[get_column_letter(field_index)]
            column.width = max(14, len(cell.value) + 4)
            column.number_format = "@"
        sheet.row_dimensions[1].height = 22
        for record in records:
            sheet.append([record.get(field) for field in fields])
            for cell in sheet[sheet.max_row]:
                if isinstance(cell.value, str):
                    cell.data_type = "s"
                    cell.number_format = "@"
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
    workbook.save(path)
    workbook.close()


def write_inputs(path, tables):
    if path.suffix.lower() == ".xlsx":
        write_book(path, {name: (headers(name), rows) for name, rows in tables.items()})
    else:
        path.mkdir()
        for name, rows in tables.items():
            write_csv(path / f"{name}.csv", headers(name), rows)


def _table_rows(problem, meetings):
    for meeting in meetings:
        course = problem.courses[meeting.course]
        pos = meeting.placement
        start = problem.periods[pos.period - 1].start
        end = problem.periods[pos.period + course.duration - 2].end
        yield dict(course=course.id, course_name=course.name, subject=course.subject,
                   session=meeting.session, instructor=meeting.instructor, group=course.group,
                   day=pos.day, period=pos.period, duration=course.duration, start=start, end=end,
                   room=pos.room, time_penalty=pos.penalty)


def _html(problem, rows):
    lines = ['<!doctype html><html lang="en"><head><meta charset="utf-8">',
             '<meta name="viewport" content="width=device-width,initial-scale=1"><title>Weekly timetable</title>',
             """<style>body{font:16px system-ui;max-width:1100px;margin:2rem auto;padding:0 1rem;color:#18382e}
table{border-collapse:collapse;width:100%;table-layout:fixed}td,th{border:1px solid #bccbc1;
padding:.55rem;text-align:left;overflow-wrap:anywhere}th{background:#e9f2ee}section{margin:2rem 0}
nav ul{display:flex;gap:1.4rem;flex-wrap:wrap}a{color:#215c46}
@media print{section{break-after:page} nav{display:none}}</style></head><body>""",
             '<h1>Weekly timetable</h1><nav aria-label="Timetable views"><ul>',
             *[f'<li><a href="#{name}">{name.title()}</a></li>' for name in ("groups", "instructors", "rooms")],
             "</ul></nav>"]
    for entity, catalog in (("group", problem.groups), ("instructor", problem.instructors), ("room", problem.rooms)):
        lines.append(f'<h2 id="{entity}s">{entity.title()}s</h2>')
        cells = defaultdict(dict)
        for row in rows:
            label = f"{row['course']} · {row['instructor']} · {row['group']} · {row['room']}"
            for period in occupied(row["period"], row["duration"]):
                cells[row[entity]][row["day"], period] = escape(label)
        for ident, item in catalog.items():
            title = ident if ident == item.name else f"{ident} · {item.name}"
            lines.append(f"<section><h3>{escape(title)}</h3><table><thead><tr><th scope='col'>Period</th>")
            lines.extend(f"<th scope='col'>{escape(day)}</th>" for day in problem.days)
            lines.append("</tr></thead><tbody>")
            for period in problem.periods:
                lines.append(f"<tr><th scope='row'>{period.start}–{period.end}</th>")
                lines.extend(f"<td>{cells[ident].get((day, period.number), '')}</td>" for day in problem.days)
                lines.append("</tr>")
            lines.append("</tbody></table></section>")
    return "\n".join([*lines, "</body></html>"])


def write_outputs(destination, problem, result, report, manifest):
    with new_directory(destination) as staging:
        write_json(staging / "summary.json", report)
        write_json(staging / "manifest.json", manifest)
        if "diagnostics" in report:
            messages = []
            for finding in report["diagnostics"]:
                messages.append(f"- {finding['message']}")
                for rule in finding["fixed"]:
                    messages.append(
                        f"  Fixed {rule['course']} session {rule['session']} on {rule['day']} "
                        f"starting at {rule['period']}, room {rule['room'] or 'any'}.")
            heading = f"Timetable diagnostic ({report['status']})"
            summary = "These checks look for necessary-condition failures. Only the solver can certify this run's status."
            if not messages:
                messages.append("No contradiction detected by these checks. Feasibility remains unresolved by the diagnostic.")
            (staging / "diagnostic.txt").write_text("\n\n".join((heading, summary, "\n".join(messages))) + "\n", encoding="utf-8")
        if not result or not result.meetings:
            return
        rows = list(_table_rows(problem, result.meetings))
        write_csv(staging / "timetable.csv", TIMETABLE_COLUMNS, rows)
        assignments = (dict(course=cid, instructor=ident) for cid, ident in sorted(result.instructors.items()))
        write_csv(staging / "assignments.csv", ("course", "instructor"), assignments)
        tables = {"timetable": (TIMETABLE_COLUMNS, rows)}
        for entity in ("instructor", "group", "room"):
            tables[f"by_{entity}"] = TIMETABLE_COLUMNS, sorted(rows, key=lambda row: row[entity])
        write_book(staging / "timetable.xlsx", tables)
        (staging / "timetable.html").write_text(_html(problem, rows), encoding="utf-8")
