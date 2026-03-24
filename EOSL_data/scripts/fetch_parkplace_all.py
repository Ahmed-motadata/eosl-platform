#!/usr/bin/env python3
"""
Park Place Technologies EOSL Data Fetcher (All OEMs)
====================================================
Scrapes all OEM End of Service Life (EOSL) dates from Park Place Technologies.

Outputs:
    ../raw/parkplace_all_raw.json
    ../processed/parkplace_all_processed.csv
"""

import os
import json
import csv
import time
from datetime import datetime
from pathlib import Path
import requests
from bs4 import BeautifulSoup
import logging

# ── Paths ─────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "raw"
PROC_DIR = BASE_DIR / "processed"
LOG_DIR = BASE_DIR / "logs"

for d in [RAW_DIR, PROC_DIR, LOG_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# ── Logging ───────────────────────────────────────────────────────────
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
log_file = LOG_DIR / f"fetch_parkplace_all_{timestamp}.log"
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler(log_file), logging.StreamHandler()]
)
log = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}
BASE_URL = "https://www.parkplacetechnologies.com/eosl/"

def get_oem_list():
    try:
        response = requests.get(BASE_URL, headers=HEADERS, timeout=15)
        response.raise_for_status()
    except Exception as e:
        log.error(f"Failed to fetch base URL to get OEMs: {e}")
        return []

    soup = BeautifulSoup(response.content, "html.parser")
    links = [a['href'] for a in soup.find_all('a', href=True) if '/eosl/' in a['href']]
    
    oems = set()
    for l in links:
        parts = l.strip('/').split('/')
        if 'eosl' in parts:
            idx = parts.index('eosl')
            if len(parts) > idx + 1:
                # Basic filter to ensure we don't grab weird slugs
                oem = parts[idx+1]
                # exclude non-brand routing paths (like translations br, it, pt if any, but PPT uses top level for these usually)
                if oem not in ['br', 'it', 'de', 'es', 'fr', 'pt', 'tr', 'ru']:
                    oems.add(oem)
                
    return sorted(list(oems))

def scape_oem(oem):
    url = f"{BASE_URL}{oem}/"
    log.info(f"Fetching {oem.upper()} from {url}")
    try:
        response = requests.get(url, headers=HEADERS, timeout=15)
        if response.status_code != 200:
            log.warning(f"Got status {response.status_code} for {oem}")
            return []
    except Exception as e:
        log.error(f"Error fetching {oem}: {e}")
        return []

    soup = BeautifulSoup(response.content, "html.parser")
    tables = soup.find_all("table")
    
    if not tables:
        log.warning(f"No tables found for {oem}")
        return []

    records = []
    
    for table in tables:
        for row in table.find_all('tr')[1:]: # Skip header
            cols = row.find_all('td')
            if len(cols) >= 2:
                model = cols[0].get_text(strip=True)
                eosl_date = cols[1].get_text(strip=True)
                
                # Check if third column exists (often EOS or separate dates depending on table format)
                # Park Place tables usually are: Model | EOSL Date
                if eosl_date.lower() in ['tbd', 'unknown', 'n/a', '-', '']:
                    cleaned_date = ''
                else:
                    cleaned_date = eosl_date
                    
                # Title-case OEM for display, remove hyphens
                vendor_name = oem.replace('-', ' ').title()
                if vendor_name.lower() == "hpe": vendor_name = "HPE"
                elif "emc" in vendor_name.lower(): vendor_name = vendor_name.replace("Emc", "EMC")
                elif "ibm" in vendor_name.lower(): vendor_name = vendor_name.replace("Ibm", "IBM")
                
                records.append({
                    "vendor": vendor_name,
                    "product_id": model,
                    "product_family": "Hardware",
                    "description": f"{vendor_name} {model}",
                    "end_of_support": cleaned_date,
                    "end_of_life": "",
                    "status": "active" 
                })
    return records


def main():
    oems = get_oem_list()
    log.info(f"Found {len(oems)} OEMs to scrape: {oems}")
    
    all_records = []
    for oem in oems:
        records = scape_oem(oem)
        log.info(f" -> Scraped {len(records)} records for {oem}")
        all_records.extend(records)
        time.sleep(1) # Be nice to the server

    log.info(f"Total overall records scraped: {len(all_records)}")

    # Save RAW JSON
    raw_path = RAW_DIR / f"parkplace_all_raw_{timestamp}.json"
    with open(raw_path, 'w', encoding='utf-8') as f:
        json.dump(all_records, f, indent=2)
    log.info(f"Saved raw data to {raw_path}")

    # Save PROCESSED CSV
    processed_csv = PROC_DIR / "parkplace_all_processed.csv"
    with open(processed_csv, 'w', newline='', encoding='utf-8') as f:
        if all_records:
            writer = csv.DictWriter(f, fieldnames=all_records[0].keys())
            writer.writeheader()
            writer.writerows(all_records)
    log.info(f"Saved processed CSV to {processed_csv}")

if __name__ == "__main__":
    main()
