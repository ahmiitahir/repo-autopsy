"""Date helpers."""
from datetime import date, timedelta
import calendar


def parse_date(text: str, today: date | None = None) -> date:
    """Parse YYYY-MM-DD, 'today', 'tomorrow' or '+Nd'."""
    today = today or date.today()
    t = text.strip().lower()
    if t == "today":
        return today
    if t == "tomorrow":
        return today + timedelta(days=1)
    if t.startswith("+") and t.endswith("d") and t[1:-1].isdigit():
        return today + timedelta(days=int(t[1:-1]))
    try:
        return date.fromisoformat(t)
    except ValueError:
        raise ValueError(f"invalid date: {text!r}") from None


def add_months(d: date, months: int) -> date:
    idx = d.month - 1 + months
    year, month = d.year + idx // 12, idx % 12 + 1
    day = min(d.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)
