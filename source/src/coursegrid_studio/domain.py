"""Normalized timetable data shared by the solver, audit and interfaces."""
from dataclasses import dataclass


class InputError(ValueError):
    """An input value or reference needs correction."""


def require(condition, message):
    if not condition:
        raise InputError(message)


@dataclass(frozen=True)
class Period:
    number: int
    start: str
    end: str


@dataclass(frozen=True)
class Instructor:
    name: str
    max_daily: int
    min_weekly: int
    max_weekly: int
    gap_penalty: int


@dataclass(frozen=True)
class Group:
    name: str
    size: int
    max_daily: int


@dataclass(frozen=True)
class Room:
    name: str
    capacity: int
    type: str


@dataclass(frozen=True)
class Course:
    id: str
    name: str
    subject: str
    group: str
    sessions: int
    duration: int
    room_type: str
    distinct_days: bool
    max_daily: int
    consecutive: bool
    min_block: int
    candidates: dict[str, int]

    @property
    def demand(self):
        return self.sessions * self.duration

    @property
    def single_block(self):
        return self.consecutive or self.min_block > 0


@dataclass(frozen=True)
class Fixed:
    session: int | str
    day: str
    period: int
    room: str


@dataclass(frozen=True)
class Problem:
    days: tuple[str, ...]
    periods: tuple[Period, ...]
    instructors: dict[str, Instructor]
    groups: dict[str, Group]
    rooms: dict[str, Room]
    courses: dict[str, Course]
    fixed: dict[str, tuple[Fixed, ...]]
    blocks: frozenset[tuple[str, str, str, int]]
    preferences: dict[tuple[str, str, str, int], int]
    subject_weight: int
    time_weight: int
    review_exceptions: tuple[dict, ...]

    def touches_previous(self, period):
        return period > 1 and self.periods[period - 2].end == self.periods[period - 1].start


@dataclass(frozen=True)
class Placement:
    day: str
    period: int
    room: str
    penalty: int = 0


@dataclass(frozen=True)
class Meeting:
    course: str
    session: int
    instructor: str
    placement: Placement
