#!/usr/bin/env python3
"""
Lenovo Static JSON to Processed CSV Converter
=============================================
Converts the human-readable extracted Lenovo JSON into a normalized 
EOSL format and exports to CSV and JSON.
"""

import os
import json
import csv
import logging
from datetime import datetime
from pathlib import Path

# Setup paths
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_PATH = BASE_DIR / "raw" / "lenovo_static_raw.json"
PROC_DIR = BASE_DIR / "processed"
PROC_DIR.mkdir(parents=True, exist_ok=True)

# Logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

def parse_date(date_str):
    if not date_str or date_str in ["-", "TBD"]:
        return None
    
    # Try various formats commonly used in the Lenovo tables
    formats = ["%B %d, %Y", "%b %d, %Y", "%Y/%m/%d", "%B %Y", "%m/%d/%Y"]
    for fmt in formats:
        try:
            return datetime.strptime(date_str.strip(), fmt)
        except ValueError:
            continue
    return None

def process_lenovo_data():
    if not RAW_PATH.exists():
        log.error(f"❌ Raw file not found: {RAW_PATH}")
        return []

    with open(RAW_PATH, 'r', encoding='utf-8') as f:
        raw_data = json.load(f)

    processed = []
    today = datetime.today()

    # Process "Option" table
    for item in raw_data.get("Option", []):
        desc = item.get("Option Withdrawal", "")
        date_str = item.get("Released Date", "")
        dt = parse_date(date_str)
        
        final_date = dt.strftime("%Y-%m-%d") if dt else "TBD"
        status = "unknown"
        if dt:
            status = "expired" if dt < today else "active"

        processed.append({
            "product_id": desc.split(" Withdrawal")[0].split(" announcement")[0],
            "vendor": "Lenovo",
            "product_family": "Options & Components",
            "description": desc,
            "release_date": "N/A",
            "end_of_support": final_date,
            "end_of_life": final_date,
            "status": status,
            "notes": "Extracted from Lenovo static EOS tables"
        })

    # Process "LenovoEMC/Iomega Storage" table
    for item in raw_data.get("LenovoEMC/Iomega Storage", []):
        desc = item.get("LenovoEMC/Iomega NAS Storage Devices and Features Withdrawal", "")
        date_str = item.get("Released Date", "")
        dt = parse_date(date_str)
        
        final_date = dt.strftime("%Y-%m-%d") if dt else "TBD"
        status = "unknown"
        if dt:
            status = "expired" if dt < today else "active"

        processed.append({
            "product_id": desc.split(" - End of Service Life")[0],
            "vendor": "Lenovo",
            "product_family": "Legacy Storage (Iomega/LenovoEMC)",
            "description": desc,
            "release_date": "N/A",
            "end_of_support": final_date,
            "end_of_life": final_date,
            "status": status,
            "notes": "Extracted from Lenovo static EOSL tables"
        })

    return processed

def save_data(data):
    if not data:
        log.warning("⚠️ No data to save.")
        return

    json_path = PROC_DIR / "lenovo_eosl_processed.json"
    csv_path = PROC_DIR / "lenovo_eosl_processed.csv"

    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump({"generated_at": datetime.now().isoformat(), "records": data}, f, indent=2)

    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)

    log.info(f"💾 Saved {len(data)} Lenovo records to {json_path}")
    log.info(f"💾 Saved {len(data)} Lenovo records to {csv_path}")

if __name__ == "__main__":
    data = process_lenovo_data()
    save_data(data)
