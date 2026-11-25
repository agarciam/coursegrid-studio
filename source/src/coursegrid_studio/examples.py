"""Create synthetic timetables and editable input templates."""
from .outputs import new_directory, write_inputs
from .tables import SCHEMA

WEEK = ("Mon", "Tue", "Wed", "Thu", "Fri")


def calendar(days=WEEK, starts=range(7, 15)):
    return {
        "days": [dict(day=day, order=i) for i, day in enumerate(days, 1)],
        "periods": [dict(period=i, start=f"{hour:02d}:00", end=f"{hour + 1:02d}:00")
                    for i, hour in enumerate(starts, 1)],
    }


def course(ident, group, *, instructor="", sessions=1, duration=1, room_type="*",
           subject="", distinct_days=0, max_daily="", consecutive=0, min_block=0):
    return dict(id=ident, group=group, instructor=instructor, sessions=sessions, duration=duration,
                room_type=room_type, subject=subject, distinct_days=distinct_days, max_daily=max_daily,
                consecutive=consecutive, min_block=min_block)


def _start():
    return dict(
        **calendar(("Mon",), (8, 9)),
        instructors=[dict(id="I1"), dict(id="I2")],
        groups=[dict(id="G1", size=16)],
        rooms=[dict(id="R1", capacity=24, type="classroom")],
        courses=[course("INTRO", "G1", subject="S1")],
        eligibility=[dict(instructor=f"I{i}", subject="S1", rank=i) for i in (1, 2)],
        settings=[dict(key="subject_weight", value=2)],
        preferences=[dict(entity="instructor", id="I1", day="Mon", period=1, penalty=3)],
    )


def _resource_rules():
    return dict(
        **calendar(("Mon", "Tue", "Wed"), (8, 9, 11, 12)),
        instructors=[dict(id="I1", max_daily=2, max_weekly=4),
                     dict(id="I2", max_daily=2, min_weekly=4, max_weekly=4)],
        groups=[dict(id="G1", size=18, max_daily=2)],
        rooms=[dict(id="L1", capacity=24, type="lab"), dict(id="L2", capacity=12, type="lab"),
               dict(id="R1", capacity=30, type="classroom"), dict(id="R2", capacity=24, type="classroom")],
        courses=[
            course("LAB", "G1", subject="S-LAB", sessions=2, duration=2, room_type="lab", distinct_days=1),
            course("WORK", "G1", subject="S-WORK", instructor="I1", sessions=2, room_type="classroom",
                   max_daily=2, consecutive=1, min_block=2),
        ],
        eligibility=[dict(instructor="I1", subject="S-LAB", rank=1),
                     dict(instructor="I2", subject="S-LAB", rank=2),
                     dict(instructor="I1", subject="S-WORK", rank=1)],
        blocks=[dict(entity="global", id="*", day="Tue", period="1-2"),
                dict(entity="room", id="L2", day="Mon-Wed", period="*")],
        fixed=[dict(course="LAB", session="*", day="*", period=1),
               dict(course="LAB", session=2, day="Wed", period=1, room="L1"),
               dict(course="WORK", session=1, day="Tue", period=3, room="R1")],
        preferences=[dict(entity="course", id="LAB", day="Wed", period="*", penalty=2)],
    )


def _reviewed(gap_rate, *, conflict=False):
    decisions = ("AVAILABLE", "PREFERENCE", "BLOCK", "AVAILABLE")
    inputs = dict(
        **calendar(("Mon",), (8, 9, 10, 11)),
        instructors=[dict(id="I1", gap_penalty=gap_rate), dict(id="I2", allow_no_response=1)],
        groups=[dict(id="G1", size=16), dict(id="G2", size=14)],
        rooms=[dict(id="R1", capacity=24, type="classroom"), dict(id="R2", capacity=24, type="classroom")],
        courses=[
            course("START", "G1", instructor="I1", subject="S-START"),
            course("END", "G1", subject="S-END"),
            course("OTHER", "G2", instructor="I2", subject="S-OTHER"),
        ],
        eligibility=[dict(instructor="I1", subject="S-START", rank=1, status="APPROVED", response_id="MANUAL"),
                     dict(instructor="I1", subject="S-END", rank=1, status="APPROVED", response_id="REV1"),
                     dict(instructor="I2", subject="S-END", rank=1, status="REJECTED", response_id="MANUAL"),
                     dict(instructor="I2", subject="S-OTHER", rank=1, status="REJECTED", response_id="MANUAL")],
        reception=[dict(instructor="I1", status="OK", response_id="REV1"),
                   dict(instructor="I2", status="NO_RESPONSE")],
        availability=[
            dict(instructor="I1", day="Mon", period=i, response_id="REV1", decision=decision)
            for i, decision in enumerate(decisions, 1)
        ],
        fixed=[dict(course="START", session=1, day="Mon", period=1, room="R1"),
               dict(course="OTHER", session=1, day="Mon", period=4, room="R2")],
    )
    if conflict:
        inputs["fixed"].append(dict(course="END", session=1, day="Mon", period=3))
    return inputs


def teaching_cases():
    """The examples increase from a hand-check to infeasibility diagnosis."""
    return {
        "01-start": _start(),
        "02-resources": _resource_rules(),
        "03-gap-off": dict(_reviewed(0), blocks=[], preferences=[], settings=[]),
        "04-gap-on": dict(_reviewed(5), blocks=[], preferences=[], settings=[]),
        "05-infeasible": _reviewed(5, conflict=True),
    }


def forms_intake():
    """A workbook ready to receive the synthetic instructor submission."""
    inputs = _reviewed(5)
    inputs["reception"] = []
    inputs["availability"] = []
    inputs["eligibility"] = [
        dict(instructor="I1", subject="S-START", rank=1, status="APPROVED", response_id="MANUAL"),
        dict(instructor="I2", subject="S-OTHER", rank=1, status="APPROVED", response_id="MANUAL"),
    ]
    return inputs


def template(*, reviewed=False):
    """Pre-fill a calendar, with input columns for direct or reviewed capture."""
    omitted = {"subjects"}
    if not reviewed:
        omitted.update(("reception", "availability"))
    tables = {name: [] for name in SCHEMA if name not in omitted}
    tables.update(calendar())
    return tables


def generate_examples(destination):
    with new_directory(destination) as stage:
        for name, tables in teaching_cases().items():
            write_inputs(stage / f"{name}.xlsx", tables)
        write_inputs(stage / "01-start-csv", _start())
        write_inputs(stage / "07-forms-intake.xlsx", forms_intake())
        write_inputs(stage / "template.xlsx", template())
        write_inputs(stage / "forms-template.xlsx", template(reviewed=True))
