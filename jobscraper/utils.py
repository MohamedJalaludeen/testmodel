from __future__ import annotations

import hashlib
import re
from datetime import datetime, timedelta, timezone
from dateutil import parser as dateparser
import pytz

INDIA_TZ = pytz.timezone("Asia/Kolkata")


def parse_posting_date(raw: str) -> datetime:
    """Parse human-readable posting dates into a timezone-aware datetime in UTC.

    Supports formats like '2025-08-10', '10 Aug 2025', '3 days ago', 'Posted today', 'Just now'.
    Defaults to now() when parsing fails, but callers should treat unknowns carefully.
    """
    if not raw:
        return datetime.now(timezone.utc)

    text = raw.strip().lower()

    # Relative formats
    if "just now" in text or "today" in text:
        return datetime.now(timezone.utc)

    ago_match = re.search(r"(\d+)\s+(day|days|hour|hours|minute|minutes|week|weeks)\s+ago", text)
    if ago_match:
        value = int(ago_match.group(1))
        unit = ago_match.group(2)
        now = datetime.now(timezone.utc)
        if unit.startswith("minute"):
            return now - timedelta(minutes=value)
        if unit.startswith("hour"):
            return now - timedelta(hours=value)
        if unit.startswith("day"):
            return now - timedelta(days=value)
        if unit.startswith("week"):
            return now - timedelta(weeks=value)

    # Absolute dates
    try:
        dt = dateparser.parse(raw)
        if dt is None:
            raise ValueError("Unable to parse date")
        if dt.tzinfo is None:
            dt = INDIA_TZ.localize(dt).astimezone(timezone.utc)
        else:
            dt = dt.astimezone(timezone.utc)
        return dt
    except Exception:
        return datetime.now(timezone.utc)


def normalize_date_yyyy_mm_dd(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%d")


def normalized_key(title: str, company: str, location: str, application_link: str) -> str:
    compound = f"{title.strip().lower()}|{company.strip().lower()}|{location.strip().lower()}|{application_link.strip().lower()}"
    return hashlib.sha256(compound.encode("utf-8")).hexdigest()


def default_headers() -> dict[str, str]:
    return {
        "User-Agent": (
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/126.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "en-US,en;q=0.9",
        "Cache-Control": "no-cache",
    }