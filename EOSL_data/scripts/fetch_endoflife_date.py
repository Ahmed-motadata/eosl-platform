#!/usr/bin/env python3
"""
endoflife.date API Fetcher
==========================
Fetches End of Life and Support dates for key OS and Software
from the open source endoflife.date API.

Outputs:
    ../raw/endoflife_date_raw.json
    ../processed/endoflife_date_processed.csv
"""

import os
import json
import csv
import time
from datetime import datetime
from pathlib import Path
import requests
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
log_file = LOG_DIR / f"fetch_endoflife_date_{timestamp}.log"
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler(log_file), logging.StreamHandler()]
)
log = logging.getLogger(__name__)

HEADERS = {"Accept": "application/json"}
BASE_URL = "https://endoflife.date/api"

# Instead of a hardcoded list, we will fetch the definitive list of all products dynamically.
def main():
    log.info("Fetching products from endoflife.date API...")
    
    all_data = []
    
    try:
        log.info(f"Fetching full product list from {BASE_URL}/all.json")
        all_req = requests.get(f"{BASE_URL}/all.json", headers=HEADERS, timeout=10)
        all_req.raise_for_status()
        products = all_req.json()
        log.info(f"Discovered {len(products)} products to sync.")
    except Exception as e:
        log.error(f"Failed to fetch product list. Aborting: {e}")
        return

    for product in products:
        url = f"{BASE_URL}/{product}.json"
        try:
            response = requests.get(url, headers=HEADERS, timeout=10)
            if response.status_code == 200:
                cycles = response.json()
                for cycle in cycles:
                    # End of life date (when no further updates/patches are provided)
                    eol = cycle.get('eol', '')
                    if isinstance(eol, bool):
                        eol = str(eol)  # Sometimes boolean (False means no EOL yet, True means EOL)
                    
                    # End of Support / active support date
                    eos = cycle.get('support', '')
                    if isinstance(eos, bool):
                        eos = str(eos)
                        
                    # Standardize fields to match eosl_master
                    all_data.append({
                        "vendor": "Software", # General bucket
                        "product_id": f"{product} {cycle.get('cycle', '')}",
                        "product_family": product,
                        "description": f"{product.capitalize()} Version {cycle.get('cycle', '')}",
                        "end_of_support": eos,
                        "end_of_life": eol, 
                        "status": "Active" # Front-end or sqlite import will adjust based on dates
                    })
                log.info(f"Fetched {len(cycles)} cycles for {product}")
            else:
                log.warning(f"Failed to fetch {product}: {response.status_code}")
        except Exception as e:
            log.error(f"Error fetching {product}: {e}")
            
        time.sleep(0.5) # Gentle polling

    # Save RAW
    raw_path = RAW_DIR / f"endoflife_date_raw_{timestamp}.json"
    with open(raw_path, 'w', encoding='utf-8') as f:
        json.dump(all_data, f, indent=2)
    log.info(f"Saved raw data to {raw_path}")

    # Save PROCESSED
    processed_csv = PROC_DIR / f"endoflife_date_processed_{timestamp}.csv"
    with open(processed_csv, 'w', newline='', encoding='utf-8') as f:
        if all_data:
            writer = csv.DictWriter(f, fieldnames=all_data[0].keys())
            writer.writeheader()
            writer.writerows(all_data)
    log.info(f"Saved processed CSV to {processed_csv}")

if __name__ == "__main__":
    main()
