from __future__ import annotations

import os
from typing import List, Dict
from datetime import datetime
import requests

WEBHOOK_URL = os.environ.get("NOTIFY_WEBHOOK_URL", "")


def send_summary(total_found: int, new_inserted: int, storage_link: str) -> None:
    if not WEBHOOK_URL:
        # No-op if not configured
        return
    text = (
        f"Fresher Jobs India scrape completed at {datetime.now().isoformat(timespec='seconds')}\n"
        f"Total found: {total_found}\n"
        f"New jobs inserted: {new_inserted}\n"
        f"Results: {storage_link}"
    )
    try:
        resp = requests.post(WEBHOOK_URL, json={"text": text}, timeout=15)
        resp.raise_for_status()
    except Exception:
        pass