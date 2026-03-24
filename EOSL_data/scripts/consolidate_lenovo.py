#!/usr/bin/env python3
"""
Consolidate Lenovo EOSL Data
============================
Merges multiple Lenovo data sources (static tables, lookup batches, and 3rd party lists)
into a single normalized CSV and JSON file.
"""

import os
import json
import csv
import logging
from datetime import datetime
from pathlib import Path

# Setup paths
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "raw"
BASE_DIR = Path(__file__).resolve().parent.parent.parent
PROC_DIR = BASE_DIR / "EOSL_data/processed"
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
OUTPUT_MASTER_CSV = PROC_DIR / f'lenovo_eosl_processed_{timestamp}.csv'
PROC_DIR.mkdir(parents=True, exist_ok=True)

# Logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

def parse_date(date_str):
    if not date_str or date_str in ["-", "TBD"]:
        return None
    
    # Try various formats
    formats = [
        "%m/%d/%Y",       # 03/31/2028 (Park Place)
        "%Y-%m-%dT%H:%M:%S.%f%z", # 2017-09-30T00... (API)
        "%Y-%m-%d",       # 2019-09-17 (Normalized)
        "%B %d, %Y",      # May 26, 2017 (Static)
        "%b %d, %Y",
        "%Y/%m/%d"
    ]
    for fmt in formats:
        try:
            dt = datetime.strptime(date_str.strip(), fmt)
            return dt.replace(tzinfo=None) # Strip timezone for naive comparison
        except ValueError:
            continue
    return None

def main():
    consolidated = []
    today = datetime.today()

    # 1. Process Static Tables
    static_path = RAW_DIR / "lenovo_static_raw.json"
    if static_path.exists():
        with open(static_path, 'r', encoding='utf-8') as f:
            static_data = json.load(f)
            # Flatten both tables
            for table_name, rows in static_data.items():
                for row in rows:
                    name = row.get("Option Withdrawal") or row.get("LenovoEMC/Iomega NAS Storage Devices and Features Withdrawal")
                    date_val = row.get("Released Date")
                    dt = parse_date(date_val)
                    final_date = dt.strftime("%Y-%m-%d") if dt else "TBD"
                    consolidated.append({
                        "vendor": "Lenovo",
                        "product_id": name.split(" - End of")[0].split(" Withdrawal")[0] if name else "Unknown",
                        "product_family": table_name,
                        "description": name,
                        "end_of_support": final_date,
                        "end_of_life": final_date,
                        "status": "expired" if dt and dt < today else ("active" if dt else "unknown"),
                        "source": "Lenovo Support Table",
                        "source_type": "First Party"
                    })

    # 2. Process API Lookup Batches (Batch 1, 2, 3...)
    for batch_path in RAW_DIR.glob("lenovo_batch_*.json"):
        if batch_path.exists():
            with open(batch_path, 'r', encoding='utf-8') as f:
                batch_data = json.load(f)
                for item in batch_data:
                    mt = str(item.get("machine_type", "")).strip()
                    models = item.get("models") or item.get("model")
                    if isinstance(models, str):
                        models = [models]
                    elif not isinstance(models, list):
                        models = []
                    
                    date_val = item.get("eos_date")
                    dt = parse_date(date_val)
                    final_date = dt.strftime("%Y-%m-%d") if dt else (date_val if date_val else "TBD")
                    
                    for m in models:
                        m_str = str(m).strip()
                        if not m_str: continue
                        
                        consolidated.append({
                            "vendor": "Lenovo",
                            "product_id": f"{mt}-{m_str}",
                            "product_family": f"System x / ThinkSystem MT {mt}",
                            "description": f"Lenovo Machine Type {mt} Model {m_str}",
                            "end_of_support": final_date,
                            "end_of_life": final_date,
                            "status": "expired" if dt and dt < today else ("active" if dt else "unknown"),
                            "source": "Lenovo API Lookup",
                            "source_type": "First Party"
                        })

    # 3. Process Park Place Data
    pp_path = RAW_DIR / "lenovo_parkplace_raw.json"
    if pp_path.exists():
        with open(pp_path, 'r', encoding='utf-8') as f:
            pp_data = json.load(f)
            for item in pp_data:
                model = item.get("Model")
                date_val = item.get("EOSL Date")
                dt = parse_date(date_val)
                final_date = dt.strftime("%Y-%m-%d") if dt else "TBD"
                consolidated.append({
                    "vendor": "Lenovo",
                    "product_id": model,
                    "product_family": "Various (Network/Storage/Server)",
                    "description": model,
                    "end_of_support": final_date,
                    "end_of_life": final_date,
                    "status": "expired" if dt and dt < today else ("active" if dt else "unknown"),
                    "source": "ParkPlace Lenovo Data",
                    "source_type": "Third Party"
                })

    # Deduplicate by Product ID
    seen = set()
    unique_data = []
    for item in consolidated:
        if item["product_id"] not in seen:
            unique_data.append(item)
            seen.add(item["product_id"])

    # Save to files
    json_path = PROC_DIR / f"lenovo_eosl_master_{timestamp}.json"
    csv_path = OUTPUT_MASTER_CSV

    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump({"total": len(unique_data), "records": unique_data}, f, indent=2)

    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        if unique_data:
            writer = csv.DictWriter(f, fieldnames=unique_data[0].keys())
            writer.writeheader()
            writer.writerows(unique_data)

    log.info(f"✅ Consolidated {len(unique_data)} unique Lenovo records.")
    log.info(f"💾 Saved to {OUTPUT_MASTER_CSV}")

if __name__ == "__main__":
    main()
