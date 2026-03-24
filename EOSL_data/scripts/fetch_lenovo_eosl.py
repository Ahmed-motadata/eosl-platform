#!/usr/bin/env python3
"""
Lenovo EOSL Data Fetcher
========================
Automates the lookup of End of Service (EOS) dates from Lenovo's Support API.
Sequentially traverses regions, machine types, and models to build a complete database.

Usage:
    python fetch_lenovo_eosl.py [--regions NA,EMEA,AP,LA] [--limit-mt 10]

Output:
    raw/lenovo_eosl_raw_<timestamp>.json
    processed/lenovo_api_processed_<timestamp>.csv
"""

import os
import sys
import json
import csv
import time
import logging
import argparse
import requests
from datetime import datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

# ── Paths ─────────────────────────────────────────────────────────────
BASE_DIR    = Path(__file__).resolve().parent.parent
RAW_DIR     = BASE_DIR / "raw"
PROC_DIR    = BASE_DIR / "processed"
LOG_DIR     = BASE_DIR / "logs"

for d in [RAW_DIR, PROC_DIR, LOG_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# ── API Config ────────────────────────────────────────────────────────
BASE_API_URL = "https://support.lenovo.com/in/en/api/v4/assisted/end-of-service"
DEFAULT_REGIONS = ["NA", "EMEA", "AP", "LA"]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "x-requested-with": "XMLHttpRequest",
    "Accept": "application/json",
    "Referer": "https://support.lenovo.com/in/en/solutions/ht504708-lenovo-end-of-service-dates-for-serversstoragenetworking-products"
}

# ── Logging ───────────────────────────────────────────────────────────
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
log_file  = LOG_DIR / f"fetch_lenovo_{timestamp}.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler(sys.stdout),
    ]
)
log = logging.getLogger(__name__)

def get_eos_date(session, region: str, machine_type: str, model: str):
    """Fetch the actual EOS date for a combination with retries."""
    url = f"{BASE_API_URL}?geo_code={region}&machine_type={machine_type}&model={model}"
    for attempt in range(3):
        try:
            response = session.get(url, timeout=15)
            if response.status_code == 200:
                data = response.json()
                if data.get("status") == "success":
                    return data.get("data")
            elif response.status_code == 403:
                log.warning(f"⚠️ 403 Forbidden for {machine_type}/{model}. Throttled?")
                time.sleep(5)
        except Exception:
            time.sleep(1)
    return None

def worker(session, region, mt, m):
    """Worker function for threading."""
    eos_raw = get_eos_date(session, region, mt, m)
    if not eos_raw:
        return None

    # Parse date
    eos_date = "TBD"
    status = "unknown"
    try:
        # Format: 2017-09-30T00:00:00.000+00:00 or 2017/09/30
        clean_date = eos_raw.split("T")[0].replace("/", "-")
        eos_dt = datetime.strptime(clean_date, "%Y-%m-%d")
        eos_date = clean_date
        
        today = datetime.now()
        if eos_dt < today:
            status = "expired"
        elif (eos_dt - today).days <= 365:
            status = "expiring"
        else:
            status = "active"
    except Exception:
        pass

    return {
        "product_id": f"{mt}-{m}",
        "vendor": "Lenovo",
        "product_family": f"Machine Type {mt}",
        "description": f"Lenovo System/Server MT {mt} Model {m}",
        "region": region,
        "machine_type": mt,
        "model": m,
        "end_of_support": eos_date,
        "end_of_life": eos_date,
        "status": status,
        "notes": f"Geo: {region}"
    }

def get_machine_types_local():
    """Read machine types from the JSON file extracted by the browser."""
    path = RAW_DIR / "lenovo_mt_list.json"
    if path.exists():
        with open(path, "r") as f:
            return json.load(f)
    return []

def main():
    parser = argparse.ArgumentParser(description="Fetch Lenovo EOSL data")
    parser.add_argument("--regions", default="NA", help="Comma-separated regions")
    parser.add_argument("--limit-mt", type=int, default=None, help="Limit machine types for testing")
    parser.add_argument("--start-index", type=int, default=0, help="Start index in the local MT list")
    parser.add_argument("--end-index", type=int, default=None, help="End index in the local MT list")
    parser.add_argument("--threads", type=int, default=5, help="Number of concurrent threads")
    args = parser.parse_args()

    # Use a persistent session
    session = requests.Session()
    session.headers.update(HEADERS)

    # Pre-fetch a session cookie by visiting the main page
    try:
        log.info("🌐 Initializing session...")
        session.get("https://support.lenovo.com/in/en/solutions/ht504708", timeout=30)
    except Exception as e:
        log.warning(f"⚠️ Failed to initialize session cookies: {e}")

    regions = args.regions.split(",")
    all_results = []

    log.info("=" * 60)
    log.info("Lenovo EOSL Data Fetcher (Semi-Automated)")
    log.info(f"Regions: {regions}")
    log.info(f"Range  : {args.start_index} to {args.end_index or 'End'}")
    log.info("=" * 60)

    # For now, we use the local MT list extracted for NA
    full_mt_list = get_machine_types_local()
    
    # slice the list
    start = args.start_index
    end = args.end_index if args.end_index is not None else len(full_mt_list)
    mt_list = full_mt_list[start:end]
    
    if args.limit_mt:
        mt_list = mt_list[:args.limit_mt]
    
    log.info(f"📈 Using {len(mt_list)} Machine Types from local list (indices {start}-{end})")
    
    for mt in mt_list:
        region = regions[0] # Simplification for NA
        
        # Fetch models using session
        url_models = f"{BASE_API_URL}/models?geo_code={region}&machine_type={mt}"
        models = []
        try:
            resp = session.get(url_models, timeout=30)
            data = resp.json()
            if data.get("status") == "success":
                models = [str(m) for m in data.get("data", [])]
        except Exception as e:
            log.error(f"❌ Failed to fetch models for {mt}: {e}")
            continue

        if not models:
            continue
        
        log.info(f"   MT {mt}: Fetching {len(models)} models...")
        
        with ThreadPoolExecutor(max_workers=args.threads) as executor:
            futures = [executor.submit(worker, session, region, mt, m) for m in models]
            for future in as_completed(futures):
                res = future.result()
                if res:
                    all_results.append(res)
        
        time.sleep(1) # Politeness

    # Save results
    if all_results:
        # Save JSON
        json_path = PROC_DIR / f"lenovo_api_processed_{timestamp}.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump({"total": len(all_results), "records": all_results}, f, indent=2)
        
        # Save CSV
        csv_path = PROC_DIR / f"lenovo_api_processed_{timestamp}.csv"
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            if all_results:
                writer = csv.DictWriter(f, fieldnames=all_results[0].keys())
                writer.writeheader()
                writer.writerows(all_results)
            
        log.info(f"✅ Fetch complete! Total records: {len(all_results)}")
        log.info(f"💾 Saved to {csv_path}")
    else:
        log.warning("⚠️ No records found.")

if __name__ == "__main__":
    main()
