from __future__ import annotations

import requests
from bs4 import BeautifulSoup
from typing import List, Dict
from datetime import datetime, timedelta

from jobscraper.utils import default_headers, parse_posting_date, normalize_date_yyyy_mm_dd

BASE_URL = "https://www.freshersworld.com"

CATEGORIES = [
    "engineering-jobs",
    "science-jobs",
    "it-software-engineer-jobs",  # technology
    "mba-jobs",  # sometimes overlaps; keep Engineering/Tech primary
]


def fetch_jobs(max_days: int = 45) -> List[Dict]:
    results: List[Dict] = []
    session = requests.Session()
    session.headers.update(default_headers())

    for category in CATEGORIES:
        url = f"{BASE_URL}/jobs/category/{category}"
        try:
            resp = session.get(url, timeout=30)
            resp.raise_for_status()
        except Exception:
            continue
        soup = BeautifulSoup(resp.text, "html.parser")
        cards = soup.select("div.job-container div.job-container-inner")
        for card in cards:
            title_tag = card.select_one("a.job-title")
            company_tag = card.select_one("span.company-name a") or card.select_one("span.company-name")
            location_tag = card.select_one("span.job-location")
            date_tag = card.select_one("span.job-posted")
            if not title_tag or not company_tag:
                continue
            job_title = title_tag.get_text(strip=True)
            company_name = company_tag.get_text(strip=True)
            location = location_tag.get_text(strip=True) if location_tag else "India"
            posting_date_raw = date_tag.get_text(strip=True) if date_tag else ""
            posting_dt = parse_posting_date(posting_date_raw)
            if (datetime.utcnow() - posting_dt.replace(tzinfo=None)) > timedelta(days=max_days):
                continue
            link = title_tag.get("href") or ""
            if link and not link.startswith("http"):
                link = f"{BASE_URL}{link}"
            results.append(
                {
                    "job_title": job_title,
                    "company_name": company_name,
                    "location": location,
                    "platform": "Freshersworld",
                    "posting_date": normalize_date_yyyy_mm_dd(posting_dt),
                    "application_link": link or url,
                }
            )
    return results