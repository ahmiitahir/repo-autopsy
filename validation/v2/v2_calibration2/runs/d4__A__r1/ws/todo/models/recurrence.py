"""Recurrence rule: every N days/weeks/months."""
from dataclasses import dataclass
from datetime import date, timedelta

from todo.utils.dates import add_months

UNITS = ("day", "week", "month")


@dataclass(frozen=True)
class Recurrence:
    interval: int
    unit: str

    def __post_init__(self):
        if self.unit not in UNITS or self.interval < 1:
            raise ValueError(f"invalid recurrence: {self.interval} {self.unit}")

    def next_after(self, d: date) -> date:
        if self.unit == "day":
            return d + timedelta(days=self.interval)
        if self.unit == "week":
            return d + timedelta(weeks=self.interval)
        return add_months(d, self.interval)

    @classmethod
    def parse(cls, text: str) -> "Recurrence":
        """Parse 'daily', 'weekly', 'monthly' or '3d', '2w', '1m'."""
        named = {"daily": (1, "day"), "weekly": (1, "week"), "monthly": (1, "month")}
        t = text.strip().lower()
        if t in named:
            return cls(*named[t])
        units = {"d": "day", "w": "week", "m": "month"}
        if len(t) > 1 and t[:-1].isdigit() and t[-1] in units:
            return cls(int(t[:-1]), units[t[-1]])
        raise ValueError(f"invalid recurrence: {text!r}")

    def __str__(self) -> str:
        return f"every {self.interval} {self.unit}(s)"
