"""Candidate placements and local rule checks, independent of OR-Tools."""
from collections import defaultdict
from dataclasses import dataclass
from itertools import product

from .domain import Placement, Problem


def occupied(start, duration):
    return range(start, start + duration)


def resources(course, instructor, room):
    return ("instructor", instructor), ("group", course.group), ("room", room)


def session_classes(problem, course):
    """Use the applicable fixed-rule signature as a class key."""
    groups = defaultdict(list)
    for number in range(1, course.sessions + 1):
        signature = tuple(sorted(
            (rule.day, rule.period, rule.room)
            for rule in problem.fixed.get(course.id, ()) if rule.session in ("*", number)
        ))
        groups[signature].append(number)
    return groups


@dataclass
class PlacementRules:
    problem: Problem

    def __post_init__(self):
        self.starts = {}
        self.eligible_rooms = {}
        for course in self.problem.courses.values():
            if course.duration not in self.starts:
                self.starts[course.duration] = tuple(
                    start for start in range(1, len(self.problem.periods) - course.duration + 2)
                    if all(self.problem.touches_previous(p) for p in occupied(start + 1, course.duration - 1))
                )
            self.eligible_rooms[course.id] = tuple(
                ident for ident, room in self.problem.rooms.items()
                if course.room_type in ("*", room.type)
                and self.problem.groups[course.group].size <= room.capacity
            )

    def _entries(self, course, instructor, day, start, room):
        scopes = (*resources(course, instructor, room), ("course", course.id), ("global", "*"))
        return ((kind, ident, day, period) for kind, ident in scopes for period in occupied(start, course.duration))

    def violations(self, course, instructor, signature, day, start, room):
        """Report rule families that exclude one candidate start and room."""
        if day not in self.problem.days or start not in self.starts[course.duration]:
            yield "day, duration or clock break"
        if room not in self.eligible_rooms[course.id]:
            yield "room type or capacity"
        if any(d not in ("*", day) or p != start or (r and r != room) for d, p, r in signature):
            yield "fixed rule"
        if any(key in self.problem.blocks for key in self._entries(course, instructor, day, start, room)):
            yield "hard block"

    def penalty(self, course, instructor, day, start, room):
        return sum(self.problem.preferences.get(key, 0)
                   for key in self._entries(course, instructor, day, start, room))

    def placements(self, course, instructor, signature):
        calendar = product(self.problem.days, self.starts[course.duration], self.eligible_rooms[course.id])
        for day, start, room in calendar:
            issues = self.violations(course, instructor, signature, day, start, room)
            if next(issues, None) is None:
                yield Placement(day, start, room, self.penalty(course, instructor, day, start, room))
