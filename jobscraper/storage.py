from __future__ import annotations

import os
from typing import List, Dict, Tuple
from datetime import datetime, timezone

import requests

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "")
TABLE_NAME = "fresher_jobs_india"


class StorageError(Exception):
    pass


def _rest_headers() -> dict:
    if not SUPABASE_KEY:
        raise StorageError("SUPABASE_KEY not set")
    return {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
        "Prefer": "resolution=merge-duplicates,return=representation",
    }


def ensure_supabase_env() -> None:
    if not SUPABASE_URL or not SUPABASE_KEY:
        raise StorageError("Supabase env missing. Set SUPABASE_URL and SUPABASE_KEY")


def upsert_jobs(rows: List[Dict]) -> List[Dict]:
    """Upsert rows and return the inserted/updated representations.

    Requires a unique index on (lower(job_title), lower(company_name), lower(location), lower(application_link)).
    """
    ensure_supabase_env()
    if not rows:
        return []
    url = f"{SUPABASE_URL}/rest/v1/{TABLE_NAME}?on_conflict=job_title,company_name,location,application_link"
    resp = requests.post(url, headers=_rest_headers(), json=rows, timeout=60)
    if resp.status_code >= 300:
        raise StorageError(f"Supabase upsert failed: {resp.status_code} {resp.text}")
    return resp.json()


def count_total_jobs() -> int:
    ensure_supabase_env()
    url = f"{SUPABASE_URL}/rest/v1/{TABLE_NAME}?select=id&limit=1"
    headers = _rest_headers().copy()
    headers["Prefer"] = "count=exact"
    resp = requests.get(url, headers=headers, timeout=30)
    if resp.status_code >= 300:
        raise StorageError(f"Supabase count failed: {resp.status_code} {resp.text}")
    return int(resp.headers.get("content-range", "0-0/0").split("/")[-1])


def get_existing_keys() -> set:
    """Fetch existing normalized keys to avoid duplicates before upsert.

    This reduces payload and avoids 409s. We derive a key on the client.
    """
    ensure_supabase_env()
    # Pull last 45 days only; table might be large. We filter by posting_date >= today - 60 days for safety.
    from_date = (datetime.now(timezone.utc)).date().toordinal() - 60
    # Using RPC would be cleaner; we page with range headers.
    headers = _rest_headers()
    page_size = 1000
    offset = 0
    keys: set = set()
    while True:
        range_header = {"Range": f"{offset}-{offset+page_size-1}"}
        resp = requests.get(
            f"{SUPABASE_URL}/rest/v1/{TABLE_NAME}?select=job_title,company_name,location,application_link",
            headers={**headers, **range_header},
            timeout=60,
        )
        if resp.status_code == 206 or resp.status_code == 200:
            chunk = resp.json()
            if not chunk:
                break
            for row in chunk:
                title = row.get("job_title", "")
                company = row.get("company_name", "")
                location = row.get("location", "")
                link = row.get("application_link", "")
                from jobscraper.utils import normalized_key

                keys.add(normalized_key(title, company, location, link))
            if len(chunk) < page_size:
                break
            offset += page_size
        else:
            break
    return keys