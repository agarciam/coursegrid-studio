"""Compile and solve the Boolean placement model used by every entry point."""
from collections import defaultdict
from dataclasses import dataclass
from threading import Event, Thread
from time import perf_counter

from ortools.sat.python import cp_model

from .domain import Meeting
from .rules import PlacementRules, occupied, resources, session_classes


@dataclass(frozen=True)
class Options:
    seconds: float = 60
    seed: int = 42
    workers: int = 1
    grouped: bool = True
    first: bool = False


@dataclass(frozen=True)
class Result:
    meetings: tuple
    instructors: dict
    report: dict


class FirstIncumbent(cp_model.CpSolverSolutionCallback):
    def __init__(self):
        super().__init__()
        self.seconds = None

    def on_solution_callback(self):
        if self.seconds is None:
            self.seconds = self.wall_time


def _course_pattern(model, problem, course, day, starts, usage, rooms):
    """Limit days and loads and, where requested, enforce one same-room block."""
    if course.distinct_days:
        model.add_at_most_one(starts)
    hours = course.duration * sum(starts)
    model.add(hours <= course.max_daily)
    if course.min_block:
        active = model.new_bool_var(f"active_{course.id}_{day}")
        model.add(hours >= course.min_block * active)
        model.add(hours <= course.demand * active)
    if not course.single_block:
        return

    room_indicators = []
    for room, variables in rooms.items():
        indicator = model.new_bool_var(f"room_{course.id}_{day}_{room}")
        model.add_max_equality(indicator, variables)
        room_indicators.append(indicator)
    model.add_at_most_one(room_indicators)
    block_starts = []
    previous = None
    for period in problem.periods:
        current = model.new_bool_var(f"occupied_{course.id}_{day}_{period.number}")
        model.add(current == sum(usage.get(period.number, ())))
        if problem.touches_previous(period.number):
            start = model.new_bool_var(f"block_start_{course.id}_{day}_{period.number}")
            model.add(start <= current)
            model.add(start <= 1 - previous)
            model.add(start >= current - previous)
            block_starts.append(start)
        else:
            block_starts.append(current)
        previous = current
    model.add_at_most_one(block_starts)


def _running_or(model, variables):
    accumulators = [variables[0]]
    for variable in variables[1:]:
        next_value = model.new_bool_var("teaches_in_span")
        model.add_max_equality(next_value, [accumulators[-1], variable])
        accumulators.append(next_value)
    return accumulators


def _gap_costs(model, problem, occupancy):
    for instructor, policy in problem.instructors.items():
        if not policy.gap_penalty or len(problem.periods) < 3:
            continue
        for day in problem.days:
            work = []
            for period in problem.periods:
                status = model.new_bool_var(f"teaches_{instructor}_{day}_{period.number}")
                model.add(status == sum(occupancy.get(("instructor", instructor, day, period.number), ())))
                work.append(status)
            before = _running_or(model, work[:-1])
            after = _running_or(model, work[:0:-1])[::-1]
            for i in range(1, len(work) - 1):
                gap = model.new_bool_var(f"gap_{instructor}_{day}_{i + 1}")
                model.add(gap <= before[i - 1])
                model.add(gap <= after[i])
                model.add(gap <= 1 - work[i])
                model.add(gap >= before[i - 1] + after[i] - work[i] - 1)
                yield policy.gap_penalty * gap


def compile_model(problem, grouped=True, cancel=None):
    """Create one model with a choice of grouped or singleton session classes."""
    model = cp_model.CpModel()
    rules = PlacementRules(problem)
    staff, placements, objective = {}, [], []
    occupancy, daily_load, weekly_load = defaultdict(list), defaultdict(list), defaultdict(list)
    labelled_count = 0
    for course in problem.courses.values():
        classes = session_classes(problem, course)
        selected_instructors = []
        starts, usage, rooms = defaultdict(list), defaultdict(lambda: defaultdict(list)), defaultdict(lambda: defaultdict(list))
        for instructor, subject_cost in course.candidates.items():
            selected = model.new_bool_var(f"staff_{course.id}_{instructor}")
            staff[course.id, instructor] = selected
            selected_instructors.append(selected)
            weekly_load[instructor].append(course.demand * selected)
            objective.append(problem.subject_weight * subject_cost * selected)

            for signature, labels in classes.items():
                if cancel and cancel.is_set():
                    raise InterruptedError
                positions = tuple(rules.placements(course, instructor, signature))
                labelled_count += len(labels) * len(positions)
                session_sets = [tuple(labels)] if grouped else [(label,) for label in labels]
                for sessions in session_sets:
                    choices = []
                    for position in positions:
                        day, start, room = position.day, position.period, position.room
                        var = model.new_bool_var(f"x_{len(placements)}")
                        placements.append((var, course.id, instructor, sessions, position))
                        choices.append(var)
                        objective.append(problem.time_weight * position.penalty * var)
                        starts[day].append(var)
                        rooms[day][room].append(var)
                        slots = occupied(start, course.duration)
                        for period in slots:
                            usage[day][period].append(var)
                        for entity, ident in resources(course, instructor, room):
                            for period in slots:
                                occupancy[entity, ident, day, period].append(var)
                            if entity != "room":
                                daily_load[entity, ident, day].append(course.duration * var)
                    # Also rules out an instructor if a mandatory class has no options.
                    model.add(sum(choices) == len(sessions) * selected)
        model.add_exactly_one(selected_instructors)
        for day in problem.days:
            _course_pattern(model, problem, course, day, starts[day], usage[day], rooms[day])

    for variables in occupancy.values():
        model.add_at_most_one(variables)
    for entity, policies in (("instructor", problem.instructors), ("group", problem.groups)):
        for ident, policy in policies.items():
            for day in problem.days:
                model.add(sum(daily_load[entity, ident, day]) <= policy.max_daily)
    for instructor, policy in problem.instructors.items():
        model.add_linear_constraint(sum(weekly_load[instructor]), policy.min_weekly, policy.max_weekly)
    model.minimize(sum(objective) + sum(_gap_costs(model, problem, occupancy)))
    return model, staff, placements, labelled_count


def _selected_meetings(problem, solver, placements):
    """Give grouped placements their original session numbers in calendar order."""
    chosen = defaultdict(list)
    for variable, course, instructor, sessions, position in placements:
        if solver.value(variable):
            chosen[course, instructor, sessions].append(position)
    day_order = {day: i for i, day in enumerate(problem.days)}
    meetings = []
    for (course, instructor, sessions), positions in chosen.items():
        positions.sort(key=lambda p: (day_order[p.day], p.period, p.room))
        meetings.extend(Meeting(course, label, instructor, position)
                        for label, position in zip(sessions, positions, strict=True))
    return tuple(sorted(meetings, key=lambda m: (
        day_order[m.placement.day], m.placement.period, m.course, m.session)))


def solve(problem, options=Options(), cancel=None):
    """Run CP-SAT and decode an incumbent, preserving one when search is stopped."""
    from .inputs import validate_options

    validate_options(options.seconds, options.seed, options.workers)
    started = perf_counter()
    try:
        model, staff, placements, labelled = compile_model(problem, options.grouped, cancel)
    except InterruptedError:
        return Result((), {}, dict(status="CANCELLED", cancelled=True, objective=None, bound=None,
                                   placement_variables=None, labelled_placement_variables=None,
                                   build_seconds=perf_counter() - started, search_seconds=0, first_seconds=None))
    build_seconds = perf_counter() - started
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = options.seconds
    solver.parameters.random_seed = options.seed
    solver.parameters.num_search_workers = options.workers
    solver.parameters.stop_after_first_solution = options.first
    first = FirstIncumbent()
    complete = Event()

    def watch_cancel():
        while not complete.is_set():
            if cancel.is_set():
                solver.stop_search()
            complete.wait(0.05)

    monitor = None
    if cancel is not None:
        solver.parameters.catch_sigint_signal = False
        monitor = Thread(target=watch_cancel, daemon=True)
        monitor.start()
    try:
        status = solver.solve(model, first)
    finally:
        complete.set()
        if monitor is not None:
            monitor.join()
    has_incumbent = status in (cp_model.OPTIMAL, cp_model.FEASIBLE)
    report = dict(status=solver.status_name(status), cancelled=bool(cancel and cancel.is_set()),
                  placement_variables=len(placements), labelled_placement_variables=labelled,
                  build_seconds=build_seconds, search_seconds=solver.wall_time, first_seconds=first.seconds,
                  objective=round(solver.objective_value) if has_incumbent else None,
                  bound=solver.best_objective_bound if status in (cp_model.OPTIMAL, cp_model.FEASIBLE, cp_model.UNKNOWN) else None)
    meetings = _selected_meetings(problem, solver, placements) if has_incumbent else ()
    instructors = {course: instructor for (course, instructor), var in staff.items() if solver.value(var)} if has_incumbent else {}
    return Result(meetings, instructors, report)

