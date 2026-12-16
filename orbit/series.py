"""Personal time series. No assumed source, interpolation or sample data."""

import csv
import io
from bisect import bisect_right
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from .dates import parse_day
from .maths import number

MAX_ROWS = 50_000
MAX_BYTES = 5_000_000


def read_csv(data: bytes) -> list[tuple[date, Decimal]]:
    if len(data) > MAX_BYTES:
        raise ValueError("The CSV must be at most 5 MB.")
    rows = {}
    try:
        for line, cols in enumerate(csv.reader(io.StringIO(data.decode("utf-8-sig")), strict=True), 1):
            if not cols:
                continue
            if not rows and [col.lower().strip() for col in cols] == ["date", "value"]:
                continue
            try:
                if len(cols) != 2:
                    raise ValueError
                day = parse_day(cols[0].strip())
                value = number(cols[1])
            except ValueError:
                raise ValueError(
                    f"Line {line} needs a date and number, e.g. 2020-07-27,42.5."
                ) from None
            if day in rows:
                raise ValueError(f"Duplicate date on line {line}.")
            rows[day] = value
            if len(rows) > MAX_ROWS:
                raise ValueError("Use at most 50,000 dates per series.")
    except (UnicodeError, csv.Error):
        raise ValueError("Expected a UTF-8 CSV file.") from None
    if not rows:
        raise ValueError("No observations found.")
    return sorted(rows.items())


def csv_text(points):
    return "date,value\n" + "".join(f"{d.isoformat()},{v}\n" for d, v in points)


@dataclass(frozen=True)
class Comparison:
    start: date
    before: Decimal
    end: date
    after: Decimal

    @property
    def delta(self):
        return self.after - self.before

    @property
    def percent(self):
        if self.before:
            return self.delta / abs(self.before) * 100
        return None


class Trace:
    """Binary search dates and retain the actual dates used for each comparison."""

    def __init__(self, points):
        self.points = tuple(points)
        self.dates = tuple(day for day, _ in self.points)

    def at(self, day: date):
        i = bisect_right(self.dates, day)
        return self.points[i - 1] if i else None

    def compare(self, a: date, b: date):
        left = self.at(a)
        right = self.at(b)
        if left and right:
            return Comparison(*left, *right)
        return None

    def outline(self, width: int):
        """Preserve peaks, troughs and their order when viewing a long series."""
        if len(self.points) <= width * 2:
            return self.points
        buckets = {}
        start = self.dates[0]
        span = max(1, (self.dates[-1] - start).days)
        for i, (day, v) in enumerate(self.points):
            slot = (day - start).days * width // span
            lo, hi = buckets.get(slot, (i, i))
            buckets[slot] = (i if v < self.points[lo][1] else lo, i if v > self.points[hi][1] else hi)
        ids = {i for pair in buckets.values() for i in pair}
        ids.update((0, len(self.points) - 1))
        return tuple(self.points[i] for i in sorted(ids))
