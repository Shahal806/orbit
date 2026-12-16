"""Calendar arithmetic in civil dates. The dial never crosses a time zone."""

import re
from calendar import monthrange
from dataclasses import dataclass
from datetime import date, timedelta

FIRST = date(1600, 1, 1)
LAST = date(2400, 12, 31)
TAG = re.compile(r"@(\d{4}-\d{2}-\d{2})(?!\d)")


def parse_day(value: str) -> date:
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("Expected YYYY-MM-DD.")
    day = date.fromisoformat(value)
    if not FIRST <= day <= LAST:
        raise ValueError("Choose a year from 1600 to 2400.")
    return day


def links(text: str) -> set[date]:
    days = set()
    for token in TAG.findall(text):
        try:
            days.add(parse_day(token))
        except ValueError:
            continue
    return days


def shift_months(day: date, steps: int, preferred: int | None = None) -> date:
    year, month = divmod(day.year * 12 + day.month - 1 + steps, 12)
    month += 1
    if year < FIRST.year:
        return FIRST
    if year > LAST.year:
        return LAST
    return date(year, month, min(preferred or day.day, monthrange(year, month)[1]))


@dataclass
class Cursor:
    """Keep the intended day when turning through a shorter month or year."""

    day: date
    preferred: int = 0

    def __post_init__(self):
        self.select(self.day)

    def select(self, value: date):
        self.day = min(LAST, max(FIRST, value))
        self.preferred = self.day.day

    def turn(self, months: int):
        index = (self.day.year - FIRST.year) * 12 + self.day.month - 1 + months
        if 0 <= index < (LAST.year - FIRST.year + 1) * 12:
            self.day = shift_months(self.day, months, self.preferred)

    def move(self, days: int):
        self.select(self.day + timedelta(days=days))


def distance(a: date, b: date) -> tuple[int, int, int]:
    """Whole years and months count from the earlier original day, clamped at month end."""
    start, end = sorted([a, b])
    months = (end.year - start.year) * 12 + end.month - start.month
    if shift_months(start, months) > end:
        months -= 1
    return (*divmod(months, 12), (end - shift_months(start, months)).days)


def duration(start: int, end: int, days: int = 0) -> int:
    """Clock seconds with an optional number of full days and one implicit midnight."""
    if not (0 <= start < 86400 and 0 <= end < 86400 and days >= 0):
        raise ValueError("Invalid clock time.")
    return (end - start) % 86400 + days * 86400
