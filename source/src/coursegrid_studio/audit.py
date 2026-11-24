"""Reconstruct coverage, hard constraints and objective from decoded rows."""
from collections import Counter, defaultdict

from .rules import PlacementRules, occupied, resources, session_classes


class AuditError(RuntimeError):
    """A decoded schedule failed a check and must not be published."""


def check(condition, explanation):
    if not condition:
        raise AuditError(explanation)


def audit(problem, result):
    """Verify an incumbent without querying any CP-SAT Boolean variables."""
    rules = PlacementRules(problem)
    fixed = {course.id: {s: signature for signature, labels in session_classes(problem, course).items() for s in labels}
             for course in problem.courses.values()}
    seen = set()
    uses = set()
    daily = Counter()
    weekly = Counter()
    course_periods = defaultdict(set)
    course_rooms = defaultdict(set)
    course_starts = Counter()
    instructor_periods = defaultdict(set)
    subject_cost = time_cost = 0
    check(result.instructors.keys() == problem.courses.keys(), "Instructor assignment coverage is incomplete.")
    for course_id, instructor in result.instructors.items():
        course = problem.courses[course_id]
        check(instructor in course.candidates, f"{course_id}: instructor {instructor} is not eligible.")
        subject_cost += course.candidates[instructor]
    for meeting in result.meetings:
        course = problem.courses.get(meeting.course)
        check(course is not None, f"Unknown course {meeting.course}.")
        instructor = meeting.instructor
        check(instructor == result.instructors[course.id], f"{course.id}: inconsistent instructor.")
        key = course.id, meeting.session
        check(meeting.session in fixed[course.id] and key not in seen, f"Invalid or duplicate session {key}.")
        seen.add(key)

        day, start, room = meeting.placement.day, meeting.placement.period, meeting.placement.room
        issues = list(rules.violations(course, instructor, fixed[course.id][meeting.session], day, start, room))
        check(not issues, f"{key}: {', '.join(issues)}.")
        cost = rules.penalty(course, instructor, day, start, room)
        check(cost == meeting.placement.penalty, f"{key}: incorrect time penalty.")
        time_cost += cost
        slots = occupied(start, course.duration)
        for kind, ident in resources(course, instructor, room):
            daily[kind, ident, day] += course.duration
            for number in slots:
                usage = kind, ident, day, number
                check(usage not in uses, f"Collision for {kind} {ident} at {day} period {number}.")
                uses.add(usage)
        weekly[instructor] += course.duration
        course_starts[course.id, day] += 1
        course_periods[course.id, day].update(slots)
        course_rooms[course.id, day].add(room)
        instructor_periods[instructor, day].update(slots)

    check(len(seen) == sum(c.sessions for c in problem.courses.values()), "Some course sessions are missing.")
    for instructor, policy in problem.instructors.items():
        check(policy.min_weekly <= weekly[instructor] <= policy.max_weekly, f"{instructor}: weekly load.")
        for day in problem.days:
            check(daily["instructor", instructor, day] <= policy.max_daily, f"{instructor} {day}: daily load.")
    for group, policy in problem.groups.items():
        for day in problem.days:
            check(daily["group", group, day] <= policy.max_daily, f"{group} {day}: daily load.")
    for (course_id, day), slots in course_periods.items():
        course = problem.courses[course_id]
        check(len(slots) <= course.max_daily, f"{course_id} {day}: course daily maximum.")
        check(not course.distinct_days or course_starts[course_id, day] == 1, f"{course_id} {day}: distinct days.")
        check(len(slots) >= course.min_block, f"{course_id} {day}: minimum occupied block.")
        if course.single_block:
            starts = sum(p - 1 not in slots or not problem.touches_previous(p) for p in slots)
            check(starts == 1 and len(course_rooms[course_id, day]) == 1, f"{course_id} {day}: one same-room block.")

    gap_cost = gap_count = 0
    gaps = []
    for (instructor, day), slots in sorted(instructor_periods.items()):
        internal = [p for p in range(min(slots) + 1, max(slots)) if p not in slots]
        if internal:
            rate = problem.instructors[instructor].gap_penalty
            amount = rate * len(internal)
            gap_count += len(internal)
            gap_cost += amount
            gaps.append(dict(instructor=instructor, day=day, periods=internal, rate=rate, cost=amount))
    objective = problem.subject_weight * subject_cost + problem.time_weight * time_cost + gap_cost
    check(objective == result.report["objective"], "The recomputed objective differs from the solver incumbent.")
    return dict(audit="passed", subject_cost=subject_cost, time_cost=time_cost, idle_periods=gap_count,
                gap_cost=gap_cost, gaps=gaps)
