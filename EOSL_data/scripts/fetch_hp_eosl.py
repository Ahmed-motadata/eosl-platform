#!/usr/bin/env python3
"""
HP Wolf Enterprise Security EOSL Scraper
=========================================
Scrapes End of Life data from the HP Enterprise Security Support page.
Calculates dates based on the '6-month mainstream support' policy.

URL: https://enterprisesecurity.hp.com/s/article/Product-Support-and-End-of-Life-Policy-EOL?language=en_US
"""

import os
import json
import csv
import logging
from datetime import datetime, timedelta
from pathlib import Path
import requests
from bs4 import BeautifulSoup

# Setup paths
BASE_DIR = Path(__file__).resolve().parent.parent
PROC_DIR = BASE_DIR / "processed"
LOG_DIR = BASE_DIR / "logs"
PROC_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)

# Logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

URL = "https://enterprisesecurity.hp.com/s/article/Product-Support-and-End-of-Life-Policy-EOL?language=en_US"

def parse_date(date_str):
    """Parses European style dates often used by HP (e.g. 09 Feb 2026)."""
    if not date_str or "TBD" in date_str:
        return None
    try:
        # Try DD MMM YYYY
        return datetime.strptime(date_str.strip(), "%d %b %Y")
    except ValueError:
        try:
            # Try YYYY-MM-DD
            return datetime.strptime(date_str.strip(), "%Y-%m-%d")
        except ValueError:
            return None

def fetch_hp_eosl():
    log.info(f"🌐 Fetching HP EOSL Policy page: {URL}")
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }
    
    try:
        response = requests.get(URL, headers=headers, timeout=30)
        response.raise_for_status()
    except Exception as e:
        log.error(f"❌ Failed to fetch HP page: {e}")
        return []

    soup = BeautifulSoup(response.text, 'html.parser')
    
    results = []
    tables = soup.find_all('table')
    log.info(f"📊 Found {len(tables)} tables on page.")

    for table in tables:
        rows = table.find_all('tr')
        if not rows: continue
        
        # Check header
        header_cols = [th.get_text(strip=True).lower() for th in rows[0].find_all(['td', 'th'])]
        
        # We are looking for tables with 'release date' or 'version'
        if not any(k in header_cols for k in ['version', 'release date', 'eol', 'end of life']):
            continue

        log.info(f"🔍 Processing table with headers: {header_cols}")
        
        for row in rows[1:]:
            cols = [td.get_text(strip=True) for td in row.find_all('td')]
            if len(cols) < 2: continue
            
            # Map columns based on headers
            version = ""
            release_date_str = ""
            eol_date_str = ""
            
            for i, h in enumerate(header_cols):
                if i >= len(cols): break
                if 'version' in h or 'product' in h:
                    version = cols[i]
                elif 'release date' in h:
                    release_date_str = cols[i]
                elif 'eol' in h or 'end of life' in h:
                    eol_date_str = cols[i]

            release_dt = parse_date(release_date_str)
            eol_dt = parse_date(eol_date_str)
            
            # Calculate EOL if missing but release date exists (6 month policy)
            if release_dt and not eol_dt:
                eol_dt = release_dt + timedelta(days=182) # approx 6 months
                eol_date_str = eol_dt.strftime("%Y-%m-%d")

            if version:
                # Status calc
                status = "unknown"
                if eol_dt:
                    today = datetime.today()
                    days_to_eol = (eol_dt - today).days
                    if days_to_eol < 0:
                        status = "expired"
                    elif days_to_eol <= 30: # Tight window for security software
                        status = "expiring"
                    else:
                        status = "active"

                results.append({
                    "vendor": "HP",
                    "product_family": "Wolf Security",
                    "product_name": "Sure Click Enterprise / Security Controller",
                    "version": version,
                    "release_date": release_date_str,
                    "end_of_support": eol_date_str, # In HP policy, these are the same
                    "end_of_life": eol_date_str,
                    "status": status,
                    "notes": "Based on HP Fixed Life Cycle Policy (6-month mainstream support)"
                })

    return results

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

    log.info(f"💾 Saved {len(data)} records to {json_path}")
    log.info(f"💾 Saved {len(data)} records to {csv_path}")

if __name__ == "__main__":
    hp_data = fetch_hp_eosl()
    save_data(hp_data)
