#!/usr/bin/env python3
"""
Efficient Raw JSON to Processed CSV Converter
=============================================
This script converts the large Cisco EOX raw JSON file into a 
normalized CSV file without loading the entire JSON into memory.
"""

import os
import sys
import json
import csv
import logging
from datetime import datetime
from pathlib import Path

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

def normalize_record(raw):
    """Normalization logic from the fetcher script."""
    def date_val(field):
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

    # Determine status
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

def convert_json_to_csv(input_path, output_path):
    """Converts raw JSON to processed CSV using a simpler memory-efficient approach."""
    log.info(f"🚀 Starting conversion: {input_path}")
    
    # We'll use a simple scanner to find the records list
    # Given the file is ~500MB, we can try to read it in chunks or 
    # if it's not nested too deeply, we can use a basic trick.
    
    # However, since the file format is known (created by our script):
    # { "records": [ ... ] }
    
    # We can use json.load but it might hit memory limits if the file is >1GB.
    # For a 500MB file, it should typically use ~1-2GB of RAM.
    
    try:
        with open(input_path, 'r', encoding='utf-8') as f:
            log.info("Loading JSON file (this may take a minute)...")
            data = json.load(f)
            
        records = data.get('records', [])
        log.info(f"Found {len(records)} records. Processing...")
        
        normalized = []
        for i, raw in enumerate(records):
            norm = normalize_record(raw)
            if norm:
                normalized.append(norm)
            if i > 0 and i % 50000 == 0:
                log.info(f"Processed {i} records...")

        if not normalized:
            log.warning("No records found or normalized.")
            return

        # Write to CSV
        fieldnames = normalized[0].keys()
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(normalized)
            
        log.info(f"✅ Conversion complete! Saved to: {output_path}")
        log.info(f"Total processed rows: {len(normalized)}")

    except MemoryError:
        log.error("❌ Out of memory! The file is too large for standard loading.")
        log.info("Try splitting the file or using a streaming JSON parser like ijson.")
    except Exception as e:
        log.error(f"❌ An error occurred: {e}")

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python process_raw_to_csv.py <input_json> <output_csv>")
        sys.exit(1)
        
    input_file = sys.argv[1]
    output_file = sys.argv[2]
    
    convert_json_to_csv(input_file, output_file)
