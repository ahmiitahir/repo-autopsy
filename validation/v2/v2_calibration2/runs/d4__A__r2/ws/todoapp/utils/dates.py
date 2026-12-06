"""Date parsing helpers."""
import re
from datetime import date, timedelta
from typing import Optional


def today() -> date:
    return date.today()


def parse_date(text: str, base: Optional[date] = None) -> date:
    """Parse YYYY-MM-DD, 'today', 'tomorrow' or '+Nd' / '+Nw'."""
    base = base or today()
    t = text.strip().lower()
    if t == "today":
        return base
    if t == "tomorrow":
        return base + timedelta(days=1)
    m = re.fullmatch(r"\+(\d+)([dw])", t)
    if m:
        n = int(m.group(1)) * (7 if m.group(2) == "w" else 1)
        return base + timedelta(days=n)
    try:
        return date.fromisoformat(t)
    except ValueError:
        raise ValueError(f"invalid date: {text!r}") from None
