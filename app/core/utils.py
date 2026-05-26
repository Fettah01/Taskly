"""app/core/utils.py — Shared parsing utilities."""

import re
from datetime import datetime, timedelta
from typing import Optional, Tuple

from app.bot.constants import DATE_FORMATS, WEEKDAYS


def parse_deadline(text: str) -> Tuple[Optional[str], Optional[str]]:
    """Parse a free-text deadline into an ISO string.

    Returns (iso_string, None) on success, (None, error_hint) on failure.
    """
    text = text.strip().lower()
    now  = datetime.utcnow()

    if text == "today":
        return now.replace(hour=9, minute=0, second=0, microsecond=0).isoformat(), None
    if text == "tomorrow":
        return (now + timedelta(days=1)).replace(hour=9, minute=0, second=0, microsecond=0).isoformat(), None
    if text == "next week":
        return (now + timedelta(weeks=1)).replace(hour=9, minute=0, second=0, microsecond=0).isoformat(), None

    m = re.match(r"in\s+(\d+)\s+(hour|hours|day|days|week|weeks)", text)
    if m:
        n, unit = int(m.group(1)), m.group(2)
        if "hour" in unit:
            return (now + timedelta(hours=n)).replace(second=0, microsecond=0).isoformat(), None
        if "day" in unit:
            return (now + timedelta(days=n)).replace(hour=9, minute=0, second=0, microsecond=0).isoformat(), None
        if "week" in unit:
            return (now + timedelta(weeks=n)).replace(hour=9, minute=0, second=0, microsecond=0).isoformat(), None

    for i, day in enumerate(WEEKDAYS):
        if text.startswith(f"next {day}") or text == day:
            days_ahead = (i - now.weekday() + 7) % 7 or 7
            return (now + timedelta(days=days_ahead)).replace(hour=9, minute=0, second=0, microsecond=0).isoformat(), None

    for fmt in DATE_FORMATS:
        try:
            dt = datetime.strptime(text.strip(), fmt)
            if "%H" not in fmt:
                dt = dt.replace(hour=9, minute=0, second=0)
            return dt.isoformat(), None
        except ValueError:
            continue

    return None, (
        "I couldn't understand that date\\. Try:\n"
        "`2026-03-15 14:30` \\| `tomorrow` \\| `in 3 days` \\| `next monday`"
    )
