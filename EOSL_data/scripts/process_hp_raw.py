#!/usr/bin/env python3
"""
HP Raw JSON to Processed CSV Converter
======================================
Converts the human-readable extracted HP JSON into a normalized 
EOSL format and exports to CSV and JSON.
"""

import os
import json
import csv
import logging
from datetime import datetime, timedelta
from pathlib import Path

# Setup paths
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_PATH = BASE_DIR / "raw" / "hp_wolf_raw.json"
PROC_DIR = BASE_DIR / "processed"
PROC_DIR.mkdir(parents=True, exist_ok=True)

# Logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

def parse_date(date_str):
    if not date_str or date_str in ["-", "EOL", "TBD"]:
        return None
    try:
        return datetime.strptime(date_str.strip(), "%d %b %Y")
    except ValueError:
        return None

def process_hp_data():
    if not RAW_PATH.exists():
        log.error(f"❌ Raw file not found: {RAW_PATH}")
        return []

    with open(RAW_PATH, 'r', encoding='utf-8') as f:
        raw_data = json.load(f)

    processed = []
    today = datetime.today()

    for table in raw_data:
        title = table.get("title", "")
        product_family = "Sure Click Enterprise" if "Sure Click" in title else "Wolf Security Controller"
        
        for item in table.get("data", []):
            product_name = item.get("Product Name", "")
            if "All earlier" in product_name: continue

            launch_date_str = item.get("Launch Date", "")
            eol_date_str = item.get("EOL Date", "")
            status_hint = item.get("Status", "")

            launch_dt = parse_date(launch_date_str)
            eol_dt = parse_date(eol_date_str)

            # Rule: High frequency releases (AppPacks, Browser) - EOL is immediate on new release.
            # Rule: Controllers - EOL is 3 months after next release.
            # Rule: SCE - EOL is 6 months after release.

            if not eol_dt and launch_dt:
                if product_family == "Sure Click Enterprise":
                    eol_dt = launch_dt + timedelta(days=182)
                else:
                    # For current controller, it's active
                    pass

            # Final date strings
            eol_final = eol_dt.strftime("%Y-%m-%d") if eol_dt else "TBD"
            
            # Recalculate status
            status = "expired"
            if eol_dt:
                days_to_eol = (eol_dt - today).days
                if days_to_eol > 30:
                    status = "active"
                elif days_to_eol >= 0:
                    status = "expiring"
            elif status_hint == "Current GA":
                status = "active"

            processed.append({
                "product_id": product_name, # In HP releases, the name is the ID
                "vendor": "HP",
                "product_family": product_family,
                "description": product_name,
                "release_date": launch_date_str,
                "end_of_support": eol_final,
                "end_of_life": eol_final,
                "status": status,
                "notes": f"Status hint: {status_hint}"
            })

    return processed

def save_data(data):
    if not data:
        log.warning("⚠️ No data to save.")
        return

    json_path = PROC_DIR / "hp_eosl_processed.json"
    csv_path = PROC_DIR / "hp_eosl_processed.csv"

    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump({"generated_at": datetime.now().isoformat(), "records": data}, f, indent=2)

    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)

    log.info(f"💾 Saved {len(data)} HP records to {json_path}")
    log.info(f"💾 Saved {len(data)} HP records to {csv_path}")

if __name__ == "__main__":
    data = process_hp_data()
    save_data(data)
