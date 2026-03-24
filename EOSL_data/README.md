# EOSL Data Acquisition Pipeline

This directory contains the Python-based data acquisition scripts and SQLite database for End-of-Life data.

## 🏗️ Architecture
1. **Scrape**: Python scripts in `scripts/` fetch data via 1st Party vendor APIs, HTML table scraping, or PDF parsing.
2. **Normalize**: Data is converted to standardized CSV structures with a consistent schema.
3. **Import**: `import_to_sqlite.py` merges all CSVs from `processed/` into `eosl_master.sqlite`.

## 🛠️ Usage

### Running Individual Scrapers
Each vendor has a dedicated script. Most can be run stand-alone:
```bash
python scripts/fetch_cisco_eox.py
python scripts/fetch_juniper_eosl.py
python scripts/fetch_endoflife_date.py
```

### Master Database Importer
Use `scripts/import_to_sqlite.py` to aggregate all vendor data into the master database. 

**Protected Merge Strategy**: This script reads existing manual overrides from the database before performing any updates, ensuring user-curated records are **never** overwritten by automated scraping.

## 📂 Folder Structure
- `scripts/`: Source code for all scrapers and maintenance tools.
- `raw/`: Raw data downloads (JSON, HTML).
- `processed/`: Standardized CSV exports and the `eosl_master.sqlite` DB.
- `logs/`: Runtime logs for all scraping operations.

## 🔒 Security
Cisco API credentials should be stored in a `.env` file in the root directory as `CISCO_CLIENT_ID` and `CISCO_CLIENT_SECRET`. Other vendor scripts fetch data from public portals and skip authentication.

## ⚖️ Schema Details
The `eosl` table contains:
- `vendor`: Vendor name.
- `product_id`: Product part number or SKU.
- `description`: Formal product description.
- `asset_type`: Categorized assets (Hardware, OS, Software, etc.).
- `status`: Lowercase status (`active`, `expiring`, `expired`).
- `is_manual_override`: 1 (Locked) or 0 (Auto-sync enabled).
