from __future__ import annotations

import os
from typing import List, Dict
from datetime import datetime, timedelta
from collections import OrderedDict

from dotenv import load_dotenv

from jobscraper.scrapers.freshersworld import fetch_jobs as fetch_freshersworld
from jobscraper.scrapers.timesjobs import fetch_jobs as fetch_timesjobs
from jobscraper.scrapers.serpapi_jobs import (
    fetch_indeed,
    fetch_linkedin,
    fetch_monster,
    fetch_naukri,
)
from jobscraper.utils import normalized_key
from jobscraper.storage import upsert_jobs, get_existing_keys, count_total_jobs, StorageError
from jobscraper.notify import send_summary


def run(max_days: int = 45) -> Dict[str, int]:
    load_dotenv()

    all_rows: List[Dict] = []

    # 1) Fetch from each source
    sources = [
        ("Freshersworld", fetch_freshersworld),
        ("TimesJobs", fetch_timesjobs),
        ("Indeed", fetch_indeed),
        ("LinkedIn", fetch_linkedin),
        ("Monster", fetch_monster),
        ("Naukri", fetch_naukri),
    ]

    for name, func in sources:
        try:
            rows = func(max_days=max_days)
        except Exception:
            rows = []
        all_rows.extend(rows)

    # 2) Deduplicate across sources using normalized keys
    seen: set = set()
    unique_rows: List[Dict] = []

    for row in all_rows:
        key = normalized_key(
            row["job_title"], row["company_name"], row.get("location", "India"), row.get("application_link", "")
        )
        if key in seen:
            continue
        seen.add(key)
        unique_rows.append(row)

    # Sort newest first by posting_date (already YYYY-MM-DD)
    unique_rows.sort(key=lambda r: r.get("posting_date", ""), reverse=True)

    # 3) Filter out rows already in DB by computing existing keys (last 60 days)
    try:
        existing = get_existing_keys()
    except StorageError:
        existing = set()

    new_rows: List[Dict] = []
    for row in unique_rows:
        key = normalized_key(
            row["job_title"], row["company_name"], row.get("location", "India"), row.get("application_link", "")
        )
        if key not in existing:
            new_rows.append(row)

    # 4) Upsert to Supabase
    inserted: List[Dict] = []
    try:
        inserted = upsert_jobs(new_rows)
    except StorageError:
        # allow local runs without configured Supabase
        pass

    # 5) Prepare summary
    total_found = len(all_rows)
    new_inserted = len(inserted) if inserted else len(new_rows)

    storage_link = os.environ.get("SUPABASE_URL", "").rstrip("/") + "/project/default/table/editor?table=fresher_jobs_india"
    try:
        send_summary(total_found=total_found, new_inserted=new_inserted, storage_link=storage_link)
    except Exception:
        pass

    return {"total_found": total_found, "new_jobs": new_inserted}


if __name__ == "__main__":
    stats = run()
    print(f"Total found: {stats['total_found']}, New jobs inserted: {stats['new_jobs']}")