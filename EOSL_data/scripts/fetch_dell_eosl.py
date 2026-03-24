#!/usr/bin/env python3
"""
Dell EOSL Data Fetcher
======================
Scrapes Dell hardware (servers, storage, etc.) End of Service Life (EOSL) 
dates from third-party maintainer public databases (Park Place Technologies).

Outputs:
    ../raw/dell_eosl_raw.json
    ../processed/dell_eosl_processed.csv
"""

import os
import json
import csv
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
log_file = LOG_DIR / f"fetch_dell_{timestamp}.log"
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler(log_file), logging.StreamHandler()]
)
log = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

def main():
    url = "https://www.parkplacetechnologies.com/eosl/dell/"
    log.info(f"Fetching Dell EOSL data from: {url}")
    
    try:
        response = requests.get(url, headers=HEADERS, timeout=15)
        response.raise_for_status()
    except Exception as e:
        log.error(f"Failed to fetch data: {e}")
        return

    soup = BeautifulSoup(response.content, "html.parser")
    tables = soup.find_all("table")
    
    if not tables:
        log.error("No tables found on the page.")
        return
        
    table = tables[0]
    headers = [th.get_text(strip=True) for th in table.find('tr').find_all('th')]
    
    records = []
    
    for row in table.find_all('tr')[1:]:
        cols = row.find_all('td')
        if len(cols) >= 2:
            model = cols[0].get_text(strip=True)
            eosl_date = cols[1].get_text(strip=True)
            
            # Simple cleaning for dates
            if eosl_date.lower() in ['tbd', 'unknown', 'n/a', '-']:
                cleaned_date = ''
                status = 'Active' # or unknown
            else:
                cleaned_date = eosl_date
                # Assuming if there's a date, it might be past EOSL, but we can refine logic later
                status = '' 
                
            records.append({
                "vendor": "Dell",
                "product_id": model,
                "product_family": "Hardware",
                "description": f"Dell {model}",
                "end_of_support": cleaned_date,
                "end_of_life": "", # usually synonymous in this context
                "status": "Active" # To be computed correctly by sqlite/front-end logic later
            })
            
    log.info(f"Successfully scraped {len(records)} Dell products.")

    # Save RAW JSON
    raw_path = RAW_DIR / f"dell_eosl_raw_{timestamp}.json"
    with open(raw_path, 'w', encoding='utf-8') as f:
        json.dump(records, f, indent=2)
    log.info(f"Saved raw data to {raw_path}")

    # Save PROCESSED CSV
    processed_csv = PROC_DIR / "dell_eosl_processed.csv"
    with open(processed_csv, 'w', newline='', encoding='utf-8') as f:
        if records:
            writer = csv.DictWriter(f, fieldnames=records[0].keys())
            writer.writeheader()
            writer.writerows(records)
    log.info(f"Saved processed CSV to {processed_csv}")

if __name__ == "__main__":
    main()
