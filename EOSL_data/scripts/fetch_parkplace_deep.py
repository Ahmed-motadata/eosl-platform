#!/usr/bin/env python3
"""
Deep Park Place Technologies Scraper
====================================
Scrapes the full End of Sale, End of Life, and End of Service Life dates 
by spidering all individual product leaf pages from the OEMs.

Outputs:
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
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "raw"
PROC_DIR = BASE_DIR / "processed"
LOG_DIR = BASE_DIR / "logs"

for d in [RAW_DIR, PROC_DIR, LOG_DIR]:
    d.mkdir(parents=True, exist_ok=True)

timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
log_file = LOG_DIR / f"fetch_parkplace_deep_{timestamp}.log"
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s",
                    handlers=[logging.FileHandler(log_file), logging.StreamHandler()])
log = logging.getLogger(__name__)

HEADERS = {"User-Agent": "Mozilla/5.0"}
BASE_URL = "https://www.parkplacetechnologies.com/eosl/"

def get_oem_list():
    res = requests.get(BASE_URL, headers=HEADERS, timeout=15)
    soup = BeautifulSoup(res.content, "html.parser")
    links = [a['href'] for a in soup.find_all('a', href=True) if '/eosl/' in a['href']]
    oems = set()
    for l in links:
        parts = l.strip('/').split('/')
        if 'eosl' in parts:
            idx = parts.index('eosl')
            if len(parts) > idx + 1:
                oem = parts[idx+1]
                if oem not in ['br', 'it', 'de', 'es', 'fr', 'pt', 'tr', 'ru', 'about', 'contact']:
                    oems.add(oem)
    return sorted(list(oems))

def get_product_links(oem):
    url = f"{BASE_URL}{oem}/"
    res = requests.get(url, headers=HEADERS, timeout=15)
    soup = BeautifulSoup(res.content, "html.parser")
    
    vendor_name = oem.replace('-', ' ').title()
    if vendor_name.lower() == "hpe": vendor_name = "HPE"
    elif "emc" in vendor_name.lower(): vendor_name = vendor_name.replace("Emc", "EMC")
    elif "ibm" in vendor_name.lower(): vendor_name = vendor_name.replace("Ibm", "IBM")
                
    links = []
    tables = soup.find_all("table")
    for table in tables:
        for row in table.find_all('tr')[1:]:
            cols = row.find_all('td')
            if len(cols) >= 1:
                a_tag = cols[0].find('a')
                if a_tag and a_tag.has_attr('href'):
                    links.append((vendor_name, a_tag['href']))
                else:
                    # fallback if no link
                    pass
    return links

def parse_product_page(vendor_name, link):
    try:
        res = requests.get(link, headers=HEADERS, timeout=10)
        if res.status_code != 200: return None
        soup = BeautifulSoup(res.content, "html.parser")
        
        main_content = soup.find('main')
        if not main_content: return None
        
        text = main_content.get_text(separator='|', strip=True)
        # Parse logic: 'Sale date|April 30, 2009|End of Life|May 14, 2016|End of Service Life|May 31, 2021'
        parts = [p.strip() for p in text.split('|')]
        
        model_name = parts[1] if len(parts) > 1 else "Unknown Model" # usually index 1
        
        # attempt to find dates
        eos_date = ""
        eol_date = ""
        
        for i, part in enumerate(parts):
            p_lower = part.lower()
            if 'end of life' == p_lower and i+1 < len(parts):
                if parts[i+1].lower() not in ['end of service life', 'request a quote']:
                    eol_date = parts[i+1]
            if 'end of service life' == p_lower and i+1 < len(parts):
                if parts[i+1].lower() not in ['request a quote', 'model']:
                    eos_date = parts[i+1]
                    
        return {
            "vendor": vendor_name,
            "product_id": model_name,
            "product_family": "Hardware",
            "description": f"{vendor_name} {model_name}",
            "end_of_support": eos_date,
            "end_of_life": eol_date,
            "status": "active" # Front end handles it
        }
    except Exception:
        return None

def main():
    oems = get_oem_list()
    log.info(f"Found {len(oems)} OEMs to scrape.")
    
    all_links = []
    # first fetch all links
    for oem in oems:
        try:
            l = get_product_links(oem)
            all_links.extend(l)
            # just some logging
        except Exception as e:
            pass
            
    log.info(f"Found {len(all_links)} total product links. Parsing deeply...")
    
    # parse deeply concurrently
    results = []
    
    # Only taking the first 10 for test
    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = {executor.submit(parse_product_page, v, l): (v, l) for v, l in all_links}
        for i, future in enumerate(as_completed(futures)):
            result = future.result()
            if result:
                results.append(result)
            if i > 0 and i % 100 == 0:
                log.info(f"Parsed {i}/{len(all_links)} products...")
                
    # Save PROCESSED CSV OVERRIDE
    processed_csv = PROC_DIR / "parkplace_all_processed.csv"
    with open(processed_csv, 'w', newline='', encoding='utf-8') as f:
        if results:
            writer = csv.DictWriter(f, fieldnames=results[0].keys())
            writer.writeheader()
            writer.writerows(results)
    log.info(f"Saved {len(results)} deep records to {processed_csv}")

if __name__ == "__main__":
    main()
