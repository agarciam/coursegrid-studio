"""Explain contradictions using optimistic capacity bounds."""
from collections import Counter, defaultdict
from dataclasses import asdict

from .rules import PlacementRules, occupied, session_classes


def diagnose(problem):
    """Find necessary-condition failures without changing or running the scheduler the model."""
    rules = PlacementRules(problem)
    findings = []
    mandatory = defaultdict(list)
    possible = defaultdict(list)

    def report(message, courses):
        course_ids = sorted(courses)
        findings.append(dict(
            message=message, courses=course_ids,
            fixed=[dict(course=cid, **asdict(rule)) for cid in course_ids for rule in problem.fixed.get(cid, ())]
        ))

    def capacity(slots, limit):
        totals = Counter(day for day, _ in slots)
        return sum(min(limit, n) for n in totals.values())

    def continuous_capacity(slots_by_room, course, limit):
        best_by_day = Counter()
        for _, slots in slots_by_room.items():
            for day in problem.days:
                run = 0
                for period in problem.periods:
                    p = period.number
                    if (day, p) in slots:
                        run = run + 1 if problem.touches_previous(p) else 1
                        best_by_day[day] = max(best_by_day[day], min(run, limit))
                    else:
                        run = 0
        return sum(n for n in best_by_day.values() if n >= course.min_block)

    for course in problem.courses.values():
        slots, rooms = set(), defaultdict(set)
        missing = {}
        for instructor in course.candidates:
            teaching_slots, missing_labels = set(), []
            for signature, sessions in session_classes(problem, course).items():
                placements = tuple(rules.placements(course, instructor, signature))
                if not placements:
                    missing_labels.extend(sessions)
                for placement in placements:
                    available = {(placement.day, p) for p in occupied(placement.period, course.duration)}
                    teaching_slots.update(available)
                    rooms[placement.room].update(available)
            if missing_labels:
                missing[instructor] = sorted(missing_labels)
            possible[instructor].append((course, teaching_slots))
            slots.update(teaching_slots)
        if len(missing) == len(course.candidates):
            report(f"{course.id} has no instructor with a legal placement for all session classes. "
                   f"Sessions with no placement by instructor {missing}. "
                   "Review fixed rules, time blocks, clock breaks and room requirements.", [course.id])
        limit = min(course.max_daily, course.duration) if course.distinct_days else course.max_daily
        bound = continuous_capacity(rooms, course, limit) if course.single_block else capacity(slots, limit)
        min_sessions = max(1, (course.min_block + course.duration - 1) // course.duration)
        max_sessions = limit // course.duration
        if not any(days * min_sessions <= course.sessions <= days * max_sessions
                   for days in range(1, len(problem.days) + 1)):
            report(f"{course.id} cannot split {course.sessions} sessions across days with its daily rules. "
                   f"Each active day needs {min_sessions} to {max_sessions} sessions.", [course.id])
        if course.demand > bound:
            report(f"{course.id} needs {course.demand} periods and has an upper capacity of {bound}.", [course.id])
        mandatory["group", course.group].append((course, slots))
        if len(course.candidates) == 1:
            mandatory["instructor", next(iter(course.candidates))].append((course, slots))
        if len(rooms) == 1:
            mandatory["room", next(iter(rooms))].append((course, slots))

    for (kind, ident), entries in mandatory.items():
        policies = {"group": problem.groups, "instructor": problem.instructors}
        policy = policies.get(kind, {}).get(ident)
        limit = policy.max_daily if policy else len(problem.periods)
        demand = sum(course.demand for course, _ in entries)
        bound = capacity(set().union(*(slots for _, slots in entries)), limit)
        if kind == "instructor":
            bound = min(bound, policy.max_weekly)
        if demand > bound:
            report(f"{kind.title()} {ident} needs {demand} periods from mandatory courses "
                   f"and has an upper capacity of {bound}.", [course.id for course, _ in entries])

    total = sum(course.demand for course in problem.courses.values())
    minimum = sum(p.min_weekly for p in problem.instructors.values())
    maximum = sum(p.max_weekly for p in problem.instructors.values())
    if not minimum <= total <= maximum:
        report(f"Total demand {total} falls outside combined instructor loads {minimum} to {maximum}.", [])
    for instructor, policy in problem.instructors.items():
        entries = possible[instructor]
        bound = min(sum(course.demand for course, _ in entries),
                    capacity(set().union(*(slots for _, slots in entries)), policy.max_daily))
        if policy.min_weekly > bound:
            report(f"Instructor {instructor} needs {policy.min_weekly} periods and can teach at most {bound}.",
                   [course.id for course, _ in entries])
    return findings
