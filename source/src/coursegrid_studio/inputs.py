"""Validate capture tables and translate decisions into hard and soft rules."""
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from itertools import product
import json
import re

from .domain import Course, Fixed, Group, InputError, Instructor, Period, Problem, Room, require


def integer(value, label, minimum=0, maximum=None):
    try:
        number = Decimal(value)
    except (ValueError, InvalidOperation):
        raise InputError(f"{label}: expected an integer, got {value!r}.") from None
    bounds = f"from {minimum} to {maximum}" if maximum is not None else f"at least {minimum}"
    require(number.is_finite() and number == number.to_integral_value() and number >= minimum
            and (maximum is None or number <= maximum),
            f"{label}: expected an integer {bounds}, got {value!r}.")
    return int(number)


def flag(value, label, *, default=False):
    return bool(integer(value or str(int(default)), label, 0, 1))


def indexed(rows, key, label, *, required=False):
    result = {}
    for row in rows:
        value = key(row)
        require(value not in result, f"{label}: duplicate key {value!r}.")
        require(value != "*", f"{label}: * is reserved.")
        result[value] = row
    require(not required or bool(result), f"{label}: enter at least one row.")
    return result


def _instructor_references(tables, roster):
    """Resolve decimal-formatted spreadsheet references to an existing instructor ID."""
    references = {
        "courses": "instructor", "reception": "instructor", "availability": "instructor",
        "eligibility": "instructor", "blocks": "id", "preferences": "id",
    }
    normalized = tables.copy()
    for table, field in references.items():
        if table not in tables:
            continue
        rows = []
        for row in tables[table]:
            if field == "instructor" or row["entity"] == "instructor":
                value = row[field]
                if value not in roster:
                    match = re.fullmatch(r"(\d+)\.0+", value)
                    if match and match[1] in roster:
                        row = {**row, field: match[1]}
            rows.append(row)
        normalized[table] = rows
    return normalized


def clock(token):
    match = re.fullmatch(r"(\d{2}):(\d{2})(?::00)?", token)
    require(match is not None, f"Invalid time {token!r}. Enter HH:MM.")
    hour, minute = map(int, match.groups())
    require(hour < 24 and minute < 60, f"Invalid time {token!r}. Enter HH:MM.")
    return f"{hour:02d}:{minute:02d}", 60 * hour + minute


def calendar(tables):
    days = indexed(tables["days"], lambda row: row["day"], "days", required=True)
    if any(row["order"] for row in days.values()):
        order = indexed(days.values(), lambda row: integer(row["order"], "days.order"), "days.order")
        days = tuple(order[i]["day"] for i in sorted(order))
    else:
        days = tuple(days)
    numbers = indexed(tables["periods"], lambda row: integer(row["period"], "periods.period", 1),
                      "periods", required=True)
    require(set(numbers) == set(range(1, len(numbers) + 1)), "periods: number the rows from 1 with no gaps.")
    periods = []
    last_end = 0
    length = None
    for number, row in sorted(numbers.items()):
        start, first = clock(row["start"])
        end, last = clock(row["end"])
        require(last_end <= first < last, f"periods: period {number} overlaps or has invalid times.")
        require(length is None or last - first == length, "periods: all periods must have equal duration.")
        length, last_end = last - first, last
        periods.append(Period(number, start, end))
    return days, tuple(periods)


def _selector(value, items, label, *, ranges):
    if not value or value == "*":
        return items
    labels = {str(item): item for item in items}
    if value in labels:
        return (labels[value],)
    if ranges:
        # Test each delimiter so a day name may itself contain a hyphen.
        splits = [(value[:i].strip(), value[i + 1:].strip()) for i, char in enumerate(value) if char == "-"]
        matches = [(first, last) for first, last in splits if first in labels and last in labels]
        if len(matches) == 1:
            lo, hi = (items.index(labels[part]) for part in matches[0])
            require(lo <= hi, f"{label}: reversed range {value!r}.")
            return items[lo:hi + 1]
    hint = " For a range, format the cell as Text before typing e.g. 2-4." if ranges else ""
    raise InputError(f"{label}: unknown selector {value!r}.{hint}")


def _time_rules(tables, identities, days, periods):
    blocked = set()
    costs = defaultdict(int)
    for name in ("blocks", "preferences"):
        seen = set()
        for row in tables.get(name, []):
            entity, ident = row["entity"], row["id"]
            require(entity in identities and ident in identities[entity], f"{name}: unknown {entity} {ident!r}.")
            selected_days = _selector(row["day"], days, f"{name}.day", ranges=name == "blocks")
            selected_periods = _selector(row["period"], periods, f"{name}.period", ranges=name == "blocks")
            signature = entity, ident, selected_days, selected_periods
            require(signature not in seen, f"{name}: duplicate rule for {entity} {ident}.")
            seen.add(signature)
            keys = ((entity, ident, day, period) for day, period in product(selected_days, selected_periods))
            if name == "blocks":
                blocked.update(keys)
            else:
                penalty = integer(row["penalty"], "preferences.penalty", maximum=1000)
                for key in keys:
                    costs[key] += penalty
    return blocked, costs


def _review(tables, active, known_ids, fixed_ids, days, period_ids, blocks, costs, avoidance):
    """Apply reviewed decisions for current responses. A manual exception is fixed-only."""
    if not {"reception", "availability"} & tables.keys():
        return None, set(), ()
    reception = indexed(tables.get("reception", []), lambda row: row["instructor"], "reception")
    require(reception.keys() <= known_ids, "reception: unknown instructor.")
    records = defaultdict(dict)
    for row in tables.get("availability", []):
        ident = row["instructor"]
        require(ident in known_ids, f"availability: unknown instructor {ident!r}.")
        if ident not in active:
            continue
        period = integer(row["period"], "availability.period", 1)
        day = row["day"]
        require(day in days and period in period_ids, f"availability: unknown slot {day} {period}.")
        require((day, period) not in records[ident], f"availability: duplicate slot for {ident}, {day} {period}.")
        records[ident][day, period] = row
    revisions, fixed_only, exceptions = {}, set(), []
    for ident, instructor_row in active.items():
        response = reception.get(ident)
        slots = records[ident]
        allow_missing = flag(instructor_row["allow_no_response"], f"{ident}.allow_no_response")
        no_response = response is None or (response["status"] == "NO_RESPONSE" and not response["response_id"])
        if allow_missing and ident in fixed_ids and no_response:
            require(not slots, f"{ident}: availability exists without a current response.")
            fixed_only.add(ident)
            continue
        require(response is not None and response["response_id"], f"{ident}: a current response is required.")
        if response["status"] == "ERROR" and flag(response["allow_duplicate_subjects"], f"{ident}.allow_duplicate_subjects"):
            try:
                errors = json.loads(response["errors"])
            except (TypeError, ValueError):
                errors = None
            require(isinstance(errors, list) and bool(errors)
                    and all(isinstance(err, str) and re.fullmatch(r"Duplicate subject: [^\s|]+", err) for err in errors),
                    f"{ident}: only a duplicate-subject error can be authorized.")
            exceptions.append(dict(instructor=ident, response_id=response["response_id"], errors=errors))
        else:
            require(response["status"] == "OK", f"{ident}: correct the reception status ({response['status']}).")
        revision = revisions[ident] = response["response_id"]
        require(len(slots) == len(days) * len(period_ids), f"{ident}: review all {len(days) * len(period_ids)} availability slots.")
        for (day, period), row in slots.items():
            decision = row["decision"]
            require(row["response_id"] == revision, f"{ident}: obsolete availability response at {day} {period}.")
            require(row["answer"] in ("", "Available", "Prefer to avoid", "Unavailable"),
                    f"{ident}: invalid availability answer at {day} {period}.")
            require(decision in ("AVAILABLE", "PREFERENCE", "BLOCK"), f"{ident}: review the decision at {day} {period}.")
            key = "instructor", ident, day, period
            if decision == "BLOCK":
                blocks.add(key)
            elif decision == "PREFERENCE":
                costs[key] += avoidance
    return revisions, fixed_only, tuple(exceptions)


def _candidates(tables, courses, subjects, instructors, known_ids, revisions, fixed_only):
    pairs = indexed(tables.get("eligibility", []), lambda row: (row["instructor"], row["subject"]), "eligibility")
    fixed_pairs = {(r["instructor"], r["subject"] or r["id"]) for r in courses.values() if r["instructor"]}
    approved = defaultdict(dict)
    costs = {}
    for (ident, subject), row in pairs.items():
        require(ident in known_ids and subject in subjects, f"eligibility: unknown pair {ident}/{subject}.")
        if ident not in instructors:
            continue
        if revisions is not None:
            revision = revisions.get(ident)
            require(row["response_id"] == "MANUAL" or (revision and row["response_id"] == revision),
                    f"eligibility: stale or missing response ID for {ident}/{subject}.")
        status = row["status"] or ("APPROVED" if revisions is None else "")
        require(status in ("APPROVED", "REJECTED") or (status == "PENDING" and (ident, subject) in fixed_pairs),
                f"eligibility: review the pair {ident}/{subject}.")
        require(row["experience"] in ("", "YES", "NO", "UNDECLARED"),
                f"eligibility: invalid experience for {ident}/{subject}.")
        cost = integer(row["rank"] or "1", f"eligibility rank {ident}/{subject}", 1, 6) - 1
        costs[ident, subject] = cost
        if status == "APPROVED" and ident not in fixed_only:
            approved[subject][ident] = cost
    options = {}
    for course, row in courses.items():
        ident, subject = row["instructor"], row["subject"] or course
        if ident:
            options[course] = {ident: costs.get((ident, subject), 5)}
        else:
            require(bool(row["subject"]), f"courses {course}: enter a subject for open staffing.")
            options[course] = dict(approved[subject])
        require(bool(options[course]), f"courses {course}: no approved active instructor for {subject}.")
    return options


def prepare(tables):
    """Build one validated problem for fixed-only or joint scheduling."""
    days, periods = calendar(tables)
    period_ids = tuple(p.number for p in periods)
    daily = len(periods)
    weekly = len(days) * daily
    settings = indexed(tables.get("settings", []), lambda row: row["key"], "settings")
    defaults = dict(subject_weight=1, time_weight=1, avoidance_penalty=3)
    require(settings.keys() <= defaults.keys(), "settings: unknown key.")
    weights = {key: integer(settings.get(key, {}).get("value", str(default)), f"settings.{key}", maximum=1000)
               for key, default in defaults.items()}

    roster = indexed(tables["instructors"], lambda row: row["id"], "instructors", required=True)
    tables = _instructor_references(tables, roster)
    catalog = {name: indexed(tables[name], lambda row: row["id"], name, required=True)
               for name in ("groups", "rooms", "courses")}
    active = {ident: row for ident, row in roster.items()
              if flag(row["active"], f"{ident}.active", default=True)}
    require(bool(active), "instructors: at least one instructor must be active.")
    instructors = {}
    for ident, row in active.items():
        minimum = integer(row["min_weekly"] or "0", f"{ident}.min_weekly", maximum=weekly)
        maximum = integer(row["max_weekly"] or str(weekly), f"{ident}.max_weekly", minimum, weekly)
        instructors[ident] = Instructor(
            row["name"] or ident, integer(row["max_daily"] or str(daily), f"{ident}.max_daily", maximum=daily),
            minimum, maximum, integer(row["gap_penalty"] or "0", f"{ident}.gap_penalty", maximum=1000))
    groups = {ident: Group(row["name"] or ident, integer(row["size"], f"{ident}.size", 1),
                           integer(row["max_daily"] or str(daily), f"{ident}.max_daily", maximum=daily))
              for ident, row in catalog["groups"].items()}
    rooms = {ident: Room(row["name"] or ident, integer(row["capacity"], f"{ident}.capacity", 1), row["type"])
             for ident, row in catalog["rooms"].items()}
    require(all(room.type not in ("", "*") for room in rooms.values()), "rooms: use a named type other than *.")
    courses = catalog["courses"]
    declared_subjects = {r["subject"] or c for c, r in courses.items()}
    subjects = indexed(tables["subjects"], lambda row: row["id"], "subjects") if "subjects" in tables else declared_subjects
    require(declared_subjects <= set(subjects), "courses: a subject is absent from the subjects catalog.")
    require(all(row["group"] in groups for row in courses.values()), "courses: unknown group.")
    fixed_ids = set()
    for ident, row in courses.items():
        instructor = row["instructor"]
        if instructor:
            require(instructor in instructors,
                    f"courses: {ident} names an unknown or inactive instructor {instructor!r}.")
            fixed_ids.add(instructor)
    identities = {"instructor": instructors, "group": groups, "room": rooms, "course": courses, "global": {"*"}}
    blocks, costs = _time_rules(tables, identities, days, period_ids)
    revisions, fixed_only, exceptions = _review(
        tables, active, roster.keys(), fixed_ids, days, period_ids, blocks, costs, weights["avoidance_penalty"])
    options = _candidates(tables, courses, subjects, instructors, roster.keys(), revisions, fixed_only)
    normalized = {}
    for ident, row in courses.items():
        duration = integer(row["duration"], f"{ident}.duration", 1, daily)
        sessions = integer(row["sessions"], f"{ident}.sessions", 1, weekly)
        maximum = integer(row["max_daily"] or str(daily), f"{ident}.max_daily", 1, daily)
        minimum = integer(row["min_block"] or "0", f"{ident}.min_block", maximum=min(daily, sessions * duration))
        normalized[ident] = Course(
            ident, row["name"] or ident, row["subject"] or ident, row["group"], sessions, duration,
            row["room_type"] or "*", flag(row["distinct_days"], f"{ident}.distinct_days"), maximum,
            flag(row["consecutive"], f"{ident}.consecutive"), minimum, options[ident])
    fixed = defaultdict(list)
    used = set()
    for row in tables.get("fixed", []):
        ident, session, day, room = row["course"], row["session"] or "*", row["day"] or "*", row["room"]
        require(ident in courses, f"fixed: unknown course {ident!r}.")
        require(day == "*" or day in days, f"fixed: unknown day {day!r}.")
        require(not room or room in rooms, f"fixed: unknown room {room!r}.")
        if session != "*":
            session = integer(session, f"fixed {ident}.session", 1, normalized[ident].sessions)
        require((ident, session) not in used, f"fixed: duplicate rule for {ident} session {session}.")
        used.add((ident, session))
        fixed[ident].append(Fixed(session, day, integer(row["period"], f"fixed {ident}.period", 1, daily), room))
    return Problem(days, periods, instructors, groups, rooms, normalized,
                   {key: tuple(rows) for key, rows in fixed.items()}, frozenset(blocks), dict(costs),
                   weights["subject_weight"], weights["time_weight"], exceptions)


def validate_options(seconds, seed, workers):
    from math import isfinite

    require(isfinite(seconds) and seconds > 0, "Search seconds must be positive and finite.")
    require(0 <= seed <= 2_147_483_647, "Seed must be between 0 and 2147483647.")
    require(1 <= workers <= 128, "Workers must be between 1 and 128.")
