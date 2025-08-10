#!/usr/bin/env bash
set -euo pipefail
cd /workspace
export TZ=Asia/Kolkata
# Install/upgrade deps each run to ensure environment is consistent (lightweight set)
python3 -m pip install -r /workspace/requirements.txt --no-cache-dir --upgrade --break-system-packages >/dev/null 2>&1 || true
python3 -m jobscraper.scrape_jobs