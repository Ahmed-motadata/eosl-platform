#!/usr/bin/env python3
"""
Progress Monitor — shows current fetch progress from the log file.
Run anytime:  .venv/bin/python scripts/monitor_progress.py
"""

import re
import sys
from pathlib import Path

LOG_FILE = Path(__file__).parent.parent / "logs" / "full_fetch_stdout.log"

if not LOG_FILE.exists():
    print("❌ Log file not found. Is the fetch running?")
    sys.exit(1)

content = LOG_FILE.read_text()
lines   = content.strip().splitlines()

# Find latest page info
page_lines = [l for l in lines if "Page " in l and "/" in l and "records" in l]
if not page_lines:
    print("⏳ Fetch has not yet logged any page progress...")
    sys.exit(0)

latest = page_lines[-1]
match  = re.search(r"Page (\d+)/(\d+) — (\d+) records on this page, (\d+) total", latest)
if match:
    current_page = int(match.group(1))
    last_page    = int(match.group(2))
    per_page     = int(match.group(3))
    total        = int(match.group(4))
    fetched      = current_page * per_page
    pct          = (current_page / last_page) * 100
    remaining    = last_page - current_page

    bar_len = 40
    filled  = int(bar_len * current_page / last_page)
    bar     = "█" * filled + "░" * (bar_len - filled)

    print()
    print("=" * 55)
    print("  Cisco EOX Full Fetch — Progress Monitor")
    print("=" * 55)
    print(f"  [{bar}] {pct:.1f}%")
    print(f"  Pages    : {current_page} / {last_page}")
    print(f"  Fetched  : ~{fetched:,} records so far")
    print(f"  Total    : {total:,} records")
    print(f"  Remaining: {remaining} pages")
    print("=" * 55)
else:
    print(f"Latest log line: {latest}")

# Check if completed
if "✅ Fetch complete!" in content:
    print("\n  🎉 FETCH COMPLETE!")
elif "❌" in content:
    error_lines = [l for l in lines if "❌" in l]
    print(f"\n  ⚠️  Error detected: {error_lines[-1]}")
else:
    print("  ⏳ Still running...")
print()
