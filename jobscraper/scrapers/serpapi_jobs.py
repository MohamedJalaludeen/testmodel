from __future__ import annotations

import os
import requests
from typing import List, Dict
from datetime import datetime, timedelta

from jobscraper.utils import parse_posting_date, normalize_date_yyyy_mm_dd

SERPAPI_KEY = os.environ.get("SERPAPI_KEY", "")


def _search_serpapi(engine: str, q: str, location: str = "India") -> List[Dict]:
    if not SERPAPI_KEY:
        return []
    params = {
        "engine": engine,
        "q": q,
        "location": location,
        "api_key": SERPAPI_KEY,
        "num": 100,
    }
    try:
        resp = requests.get("https://serpapi.com/search", params=params, timeout=60)
        resp.raise_for_status()
        return resp.json()  # let callers map fields
    except Exception:
        return []


def _map_results(items: List[dict], platform_name: str, max_days: int) -> List[Dict]:
    rows: List[Dict] = []
    now = datetime.utcnow()
    for item in items or []:
        title = item.get("title") or item.get("job_title") or ""
        company = item.get("company_name") or item.get("company") or ""
        location = item.get("location") or "India"
        link = item.get("link") or item.get("job_link") or item.get("apply_link") or item.get("apply_options", [{}])[0].get("link") if isinstance(item.get("apply_options"), list) else None
        date_raw = item.get("detected_extensions", {}).get("posted_at") or item.get("posted_at") or item.get("extensions", ["", ""])[-1]
        dt = parse_posting_date(str(date_raw))
        if (now - dt.replace(tzinfo=None)) > timedelta(days=max_days):
            continue
        if title and company and link:
            rows.append(
                {
                    "job_title": title.strip(),
                    "company_name": company.strip(),
                    "location": location.strip(),
                    "platform": platform_name,
                    "posting_date": normalize_date_yyyy_mm_dd(dt),
                    "application_link": link,
                }
            )
    return rows


def fetch_indeed(max_days: int = 45) -> List[Dict]:
    data = _search_serpapi(
        engine="google_jobs", q="fresher OR entry level (engineering OR science OR technology OR mathematics) site:indeed.com"
    )
    items = data.get("jobs_results", []) if isinstance(data, dict) else []
    return _map_results(items, "Indeed", max_days)


def fetch_linkedin(max_days: int = 45) -> List[Dict]:
    data = _search_serpapi(
        engine="google_jobs", q="fresher OR entry level (engineering OR science OR technology OR mathematics) site:linkedin.com/jobs"
    )
    items = data.get("jobs_results", []) if isinstance(data, dict) else []
    return _map_results(items, "LinkedIn", max_days)


def fetch_monster(max_days: int = 45) -> List[Dict]:
    data = _search_serpapi(
        engine="google_jobs", q="fresher OR entry level (engineering OR science OR technology OR mathematics) site:monsterindia.com OR site:monster.com"
    )
    items = data.get("jobs_results", []) if isinstance(data, dict) else []
    return _map_results(items, "Monster", max_days)


def fetch_naukri(max_days: int = 45) -> List[Dict]:
    data = _search_serpapi(
        engine="google_jobs", q="fresher OR entry level (engineering OR science OR technology OR mathematics) site:naukri.com"
    )
    items = data.get("jobs_results", []) if isinstance(data, dict) else []
    return _map_results(items, "Naukri", max_days)