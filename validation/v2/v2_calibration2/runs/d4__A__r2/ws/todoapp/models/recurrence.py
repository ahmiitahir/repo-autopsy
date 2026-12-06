"""Recurrence rules: daily / weekly / monthly with an interval."""
import calendar
import re
from dataclasses import dataclass
from datetime import date, timedelta

UNITS = {"d": "days", "w": "weeks", "m": "months"}
ALIASES = {"daily": "1d", "weekly": "1w", "monthly": "1m"}


@dataclass(frozen=True)
class Recurrence:
    interval: int
    unit: str  # 'd', 'w' or 'm'

    @classmethod
    def parse(cls, text: str) -> "Recurrence":
        t = ALIASES.get(text.strip().lower(), text.strip().lower())
        m = re.fullmatch(r"(\d+)([dwm])", t)
        if not m or int(m.group(1)) < 1:
            raise ValueError(f"invalid recurrence: {text!r} (use daily, weekly, monthly, 3d, 2w, 1m)")
        return cls(int(m.group(1)), m.group(2))

    def next_date(self, d: date) -> date:
        if self.unit == "d":
            return d + timedelta(days=self.interval)
        if self.unit == "w":
            return d + timedelta(weeks=self.interval)
        idx = d.year * 12 + (d.month - 1) + self.interval
        year, month = divmod(idx, 12)
        month += 1
        day = min(d.day, calendar.monthrange(year, month)[1])
        return date(year, month, day)

    def __str__(self) -> str:
        return f"{self.interval}{self.unit}"
