"""Generate synthetic course offers with configurable scheduling rules."""
import random

from coursegrid_studio.examples import WEEK, calendar, course


def make_offer(seed, block_probability, lab_rooms, fixed_sessions):
    """Build an eight-course offer with at least one feasible timetable."""
    rng = random.Random(seed)
    tables = dict(**calendar(), instructors=[], groups=[], rooms=[], courses=[], eligibility=[],
                  blocks=[], preferences=[], fixed=[])
    tables["rooms"].append(dict(id="R", capacity=30, type="classroom"))
    tables["rooms"].extend(dict(id=f"L{i}", capacity=25, type="lab") for i in range(1, lab_rooms + 1))
    for i in range(4):
        instructor, group = f"I{i + 1}", f"G{i + 1}"
        lab_period, lecture_period = i + 1, 1 + (i + 1) % 4
        tables["instructors"].append(dict(id=instructor, max_daily=4, min_weekly=8, max_weekly=8))
        tables["groups"].append(dict(id=group, size=20, max_daily=6))
        for subject, rank in (("S-LAB", i + 1), ("S-LEC", 4 - i)):
            tables["eligibility"].append(dict(instructor=instructor, subject=subject, rank=rank))
        for day in WEEK:
            for number in range(1, 9):
                draw, preference = rng.random(), rng.random()
                protected = day in WEEK[:4] and number in (lab_period, lecture_period)
                rule = dict(entity="instructor", id=instructor, day=day, period=number)
                if not protected and draw < block_probability:
                    tables["blocks"].append(rule)
                elif preference < .28:
                    tables["preferences"].append(dict(rule, penalty=3))
    for i in range(8):
        index = i % 4
        course_id = f"C{i + 1}"
        subject, kind, period = ("S-LAB", "lab", index + 1) if i < 4 else ("S-LEC", "classroom", 1 + (index + 1) % 4)
        tables["courses"].append(course(course_id, f"G{index + 1}", subject=subject,
                                        sessions=4, room_type=kind, max_daily=2, consecutive=1))
        for session in rng.sample(range(4), 4)[:fixed_sessions]:
            tables["fixed"].append(dict(course=course_id, session=session + 1, day=WEEK[session], period=period))
    return tables
