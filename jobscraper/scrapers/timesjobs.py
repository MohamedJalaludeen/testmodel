from __future__ import annotations

import requests
from bs4 import BeautifulSoup
from typing import List, Dict
from datetime import datetime, timedelta

from jobscraper.utils import default_headers, parse_posting_date, normalize_date_yyyy_mm_dd

BASE_URL = "https://www.timesjobs.com"
SEARCH_URL = (
    "https://www.timesjobs.com/candidate/job-search.html?searchType=Home_Search&from=submit"
    "&txtKeywords=fresher%20(engineering%20OR%20science%20OR%20technology%20OR%20mathematics)&luceneResultSize=25"
    "&postWeek=45&txtLocation=India"
)


def fetch_jobs(max_days: int = 45) -> List[Dict]:
    results: List[Dict] = []
    session = requests.Session()
    session.headers.update(default_headers())

    try:
        resp = session.get(SEARCH_URL, timeout=30)
        resp.raise_for_status()
    except Exception:
        return results

    soup = BeautifulSoup(resp.text, "html.parser")
    cards = soup.select("ul.new-joblist li.clearfix")
    for card in cards:
        title_tag = card.select_one("h3 a")
        company_tag = card.select_one("h3 span.company-name") or card.select_one("h3 a.org-name")
        location_tag = card.select_one("ul.top-jd-dtl li span[title]")
        date_tag = card.select_one("span.sim-posted span")

        if not title_tag or not company_tag:
            continue
        job_title = title_tag.get_text(strip=True)
        company_name = company_tag.get_text(strip=True)
        location = location_tag.get("title").strip() if location_tag and location_tag.has_attr("title") else "India"
        posting_date_raw = date_tag.get_text(strip=True) if date_tag else ""
        posting_dt = parse_posting_date(posting_date_raw)
        if (datetime.utcnow() - posting_dt.replace(tzinfo=None)) > timedelta(days=max_days):
            continue
        link = title_tag.get("href") or SEARCH_URL
        if link and not link.startswith("http"):
            link = f"{BASE_URL}{link}"
        results.append(
            {
                "job_title": job_title,
                "company_name": company_name,
                "location": location,
                "platform": "TimesJobs",
                "posting_date": normalize_date_yyyy_mm_dd(posting_dt),
                "application_link": link,
            }
        )
    return results