#!/usr/bin/env python3
"""
Cisco EOX API Data Fetcher
==========================
Fetches End of Life / End of Support data from Cisco's EOX Support API.

Usage:
    python fetch_cisco_eox.py [--start YYYY-MM-DD] [--end YYYY-MM-DD] [--pages N]

Output:
    raw/cisco_eox_raw_<timestamp>.json        — full raw API responses
    processed/cisco_eox_processed.json        — cleaned, normalized records
    processed/cisco_eox_processed.csv         — CSV export of cleaned data
    logs/fetch_<timestamp>.log                — run log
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

# ── Paths ─────────────────────────────────────────────────────────────
BASE_DIR    = Path(__file__).resolve().parent.parent
RAW_DIR     = BASE_DIR / "raw"
PROC_DIR    = BASE_DIR / "processed"
LOG_DIR     = BASE_DIR / "logs"

for d in [RAW_DIR, PROC_DIR, LOG_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# ── Credentials (from .env) ───────────────────────────────────────────
TOKEN_URL     = "https://id.cisco.com/oauth2/default/v1/token"
CLIENT_ID     = os.getenv("CISCO_CLIENT_ID", "")
CLIENT_SECRET = os.getenv("CISCO_CLIENT_SECRET", "")
EOX_BASE_URL  = "https://apix.cisco.com/supporttools/eox/rest/5/EOXByDates"

if not CLIENT_ID or not CLIENT_SECRET:
    # We warn but don't crash here so other imports can proceed if this is imported loosely 
    # but the get_access_token call will fail downstream.
    pass

# ── Logging ───────────────────────────────────────────────────────────
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
log_file  = LOG_DIR / f"fetch_{timestamp}.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler(sys.stdout),
    ]
)
log = logging.getLogger(__name__)


def get_access_token() -> str:
    """Fetch OAuth2 access token using client credentials flow."""
    log.info("🔐 Requesting access token from Cisco...")
    response = requests.post(
        TOKEN_URL,
        data={
            "grant_type": "client_credentials",
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=30
    )
    response.raise_for_status()
    token = response.json().get("access_token")
    if not token:
        raise ValueError(f"No access_token in response: {response.text}")
    log.info("✅ Access token obtained successfully.")
    return token


def fetch_eox_page(token: str, page_index: int, start_date: str, end_date: str) -> dict:
    """
    Fetch a single page of EOX records.
    
    Args:
        token:      OAuth bearer token
        page_index: 1-based page number
        start_date: YYYY-MM-DD
        end_date:   YYYY-MM-DD
    
    Returns:
        Parsed JSON response dict
    """
    url = f"{EOX_BASE_URL}/{page_index}/{start_date}/{end_date}"
    log.info(f"📦 Fetching page {page_index}: {url}")

    response = requests.get(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        },
        params={"responseencoding": "json"},
        timeout=60
    )

    if response.status_code == 401:
        raise PermissionError("401 Unauthorized — token may be expired.")
    if response.status_code == 429:
        log.warning("⚠️  Rate limited (429). Sleeping 60s...")
        time.sleep(60)
        return fetch_eox_page(token, page_index, start_date, end_date)

    response.raise_for_status()
    return response.json()


def fetch_all_pages(token: str, start_date: str, end_date: str, max_pages: int = None) -> list[dict]:
    """
    Fetch all (or up to max_pages) pages of EOX records.
    
    Returns:
        List of all raw EOXRecord dicts
    """
    all_records = []
    page = 1

    while True:
        if max_pages and page > max_pages:
            log.info(f"🛑 Reached max_pages limit ({max_pages}). Stopping.")
            break

        try:
            data = fetch_eox_page(token, page, start_date, end_date)
        except Exception as e:
            log.error(f"❌ Error on page {page}: {e}")
            break

        # Extract pagination info
        pagination = data.get("EOXRecord", {})
        if isinstance(data, dict):
            # Top-level keys differ slightly — handle both
            eox_records = data.get("EOXRecord", [])
            if not isinstance(eox_records, list):
                eox_records = [eox_records]
            
            pag_info = data.get("PaginationResponseRecord", {})
            last_index = int(pag_info.get("LastIndex", 1))
            total_records = int(pag_info.get("TotalRecords", 0))
            page_records  = int(pag_info.get("PageRecords", 0))

            log.info(f"   Page {page}/{last_index} — {page_records} records on this page, {total_records} total.")
            all_records.extend(eox_records)

            if page >= last_index:
                log.info("✅ All pages fetched.")
                break
        else:
            log.warning("Unexpected response structure. Stopping.")
            break

        page += 1
        time.sleep(0.5)  # polite delay

    return all_records


def normalize_record(raw: dict) -> dict | None:
    """
    Normalize a raw EOXRecord into a clean, flat dict.
    
    Returns None if the record has no useful EOL/EOS data.
    """
    def date_val(field: dict | str) -> str:
        if isinstance(field, dict):
            return field.get("value", "") or ""
        return field or ""

    product_id   = raw.get("EOLProductID", "").strip()
    description  = raw.get("ProductIDDescription", "").strip()

    if not product_id:
        return None

    end_of_sale         = date_val(raw.get("EndOfSaleDate", {}))
    end_of_sw_maint     = date_val(raw.get("EndOfSWMaintenanceReleases", {}))
    end_of_sec_support  = date_val(raw.get("EndOfSecurityVulSupportDate", {}))
    end_of_svc_contract = date_val(raw.get("EndOfServiceContractRenewal", {}))
    last_date_support   = date_val(raw.get("LastDateOfSupport", {}))
    bulletin_number     = raw.get("ProductBulletinNumber", "").strip()
    bulletin_url        = raw.get("LinkToProductBulletinURL", "").strip()
    updated             = date_val(raw.get("UpdatedTimeStamp", {}))

    migration = raw.get("EOXMigrationDetails", {})
    migration_pid  = migration.get("MigrationProductId", "").strip()
    migration_info = migration.get("MigrationInformation", "").strip()

    # Determine status from LastDateOfSupport
    today = datetime.today()
    status = "unknown"
    if last_date_support:
        try:
            lds_dt = datetime.strptime(last_date_support, "%Y-%m-%d")
            days_to_lds = (lds_dt - today).days
            if days_to_lds < 0:
                status = "expired"
            elif days_to_lds <= 365:
                status = "expiring"
            else:
                status = "active"
        except ValueError:
            pass

    return {
        "product_id":               product_id,
        "description":              description,
        "bulletin_number":          bulletin_number,
        "bulletin_url":             bulletin_url,
        "end_of_sale_date":         end_of_sale,
        "end_of_sw_maintenance":     end_of_sw_maint,
        "end_of_security_support":  end_of_sec_support,
        "end_of_service_contract":  end_of_svc_contract,
        "last_date_of_support":     last_date_support,
        "migration_product_id":     migration_pid,
        "migration_info":           migration_info,
        "updated_timestamp":        updated,
        "status":                   status,
    }


def save_raw(records: list[dict], start_date: str, end_date: str) -> Path:
    """Save the raw API records to a JSON file."""
    filename = RAW_DIR / f"cisco_eox_raw_{start_date}_to_{end_date}_{timestamp}.json"
    with open(filename, "w", encoding="utf-8") as f:
        json.dump({
            "fetched_at": datetime.now().isoformat(),
            "start_date": start_date,
            "end_date": end_date,
            "total_records": len(records),
            "records": records
        }, f, indent=2)
    log.info(f"💾 Raw data saved → {filename}")
    return filename


def save_processed(records: list[dict], start_date: str, end_date: str) -> tuple[Path, Path]:
    """Save normalized records to JSON and CSV."""
    json_path = PROC_DIR / f"cisco_eox_processed_{start_date}_to_{end_date}.json"
    csv_path  = PROC_DIR / f"cisco_eox_processed_{start_date}_to_{end_date}.csv"

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({
            "generated_at": datetime.now().isoformat(),
            "total_records": len(records),
            "records": records
        }, f, indent=2)

    if records:
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=records[0].keys())
            writer.writeheader()
            writer.writerows(records)

    log.info(f"💾 Processed JSON → {json_path}")
    log.info(f"💾 Processed CSV  → {csv_path}")
    return json_path, csv_path


def main():
    parser = argparse.ArgumentParser(description="Fetch Cisco EOX EOSL data")
    parser.add_argument("--start",  default="2001-01-01",  help="Start date (YYYY-MM-DD)")
    parser.add_argument("--end",    default="2025-12-18",  help="End date (YYYY-MM-DD)")
    parser.add_argument("--pages",  type=int, default=None, help="Max pages to fetch (default: all)")
    parser.add_argument("--test",   action="store_true",   help="Fetch only page 1 as a connectivity test")
    args = parser.parse_args()

    if args.test:
        args.pages = 1

    log.info("=" * 60)
    log.info("Cisco EOX Data Fetcher")
    log.info(f"Date range : {args.start} → {args.end}")
    log.info(f"Max pages  : {args.pages or 'all'}")
    log.info("=" * 60)

    # 1. Authenticate
    try:
        token = get_access_token()
    except Exception as e:
        log.error(f"❌ Authentication failed: {e}")
        sys.exit(1)

    # 2. Fetch data
    raw_records = fetch_all_pages(token, args.start, args.end, max_pages=args.pages)
    log.info(f"📊 Total raw records collected: {len(raw_records)}")

    if not raw_records:
        log.error("❌ No records collected. Check credentials and date range.")
        sys.exit(1)

    # 3. Save raw
    save_raw(raw_records, args.start, args.end)

    # 4. Normalize
    normalized = [r for r in (normalize_record(rec) for rec in raw_records) if r]
    log.info(f"🔧 Normalized records: {len(normalized)} (of {len(raw_records)} raw)")

    # 5. Save processed
    save_processed(normalized, args.start, args.end)

    log.info("=" * 60)
    log.info("✅ Fetch complete!")
    log.info(f"   Raw records    : {len(raw_records)}")
    log.info(f"   Clean records  : {len(normalized)}")
    log.info(f"   Log file       : {log_file}")
    log.info("=" * 60)


if __name__ == "__main__":
    main()
