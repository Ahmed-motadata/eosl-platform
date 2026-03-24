"""
fetch_checkpoint_eosl.py
------------------------
Parse raw Check Point lifecycle JSON (scraped via Playwright) and insert
normalized records into the master SQLite database.

Input:  EOSL_data/raw/checkpoint_raw.json
Output: EOSL_data/processed/checkpoint_eosl.csv
        Appended rows into EOSL_data/processed/eosl_master.sqlite (table: eosl)
"""

import json
import re
import sqlite3
import pandas as pd
from pathlib import Path
from datetime import datetime

# ── Paths ──────────────────────────────────────────────────────────────────────
BASE   = Path(__file__).resolve().parent.parent.parent
RAW    = BASE / "EOSL_data/raw/checkpoint_raw.json"
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
OUT_CSV = BASE / f"EOSL_data/processed/checkpoint_eosl_processed_{timestamp}.csv"
DB_PATH = BASE / "EOSL_data/processed/eosl_master.sqlite"

TODAY = datetime.today()

# ── Date normalisation ─────────────────────────────────────────────────────────
MONTH_MAP = {
    'jan':'01','feb':'02','mar':'03','apr':'04','may':'05','jun':'06',
    'jul':'07','aug':'08','sep':'09','oct':'10','nov':'11','dec':'12',
    'sept':'09',
}

def parse_date(raw: str) -> str:
    """Convert various date strings to YYYY-MM-DD or YYYY-MM."""
    if not raw:
        return ''
    raw = raw.strip()

    # Already ISO
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}', raw):
        return raw

    # "Month YYYY"  e.g. "Dec 2025", "September 2022"
    m = re.match(r'([A-Za-z]+)\s+(\d{4})', raw)
    if m:
        mon = MONTH_MAP.get(m.group(1).lower()[:4], None)
        if mon:
            return f"{m.group(2)}-{mon}-01"

    # "MM/DD/YYYY"
    m = re.match(r'(\d{1,2})/(\d{1,2})/(\d{4})', raw)
    if m:
        return f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}"

    # "YYYY" only
    m = re.fullmatch(r'(\d{4})', raw)
    if m:
        return f"{m.group(1)}-01-01"

    return ''  # unparseable


def classify_status(eos_date: str, eol_date: str) -> str:
    """Determine status based on end_of_support/end_of_life dates."""
    ref_date_str = eol_date or eos_date
    if not ref_date_str:
        return 'unknown'
    try:
        ref = datetime.fromisoformat(ref_date_str)
        diff = (ref - TODAY).days
        if diff < 0:
            return 'expired'
        elif diff <= 180:
            return 'expiring'
        else:
            return 'active'
    except ValueError:
        return 'unknown'


# ── Section classifiers ────────────────────────────────────────────────────────
# Maps fragments of section titles to a product_family label
SECTION_FAMILY_MAP = [
    ('endpoint',            'Endpoint Security'),
    ('software',            'Software'),
    ('cloudguard',          'CloudGuard'),
    ('harmony',             'Harmony'),
    ('capsule',             'Capsule'),
    ('mobile',              'Mobile Security'),
    ('chassis',             'Chassis / Scalable Platform'),
    ('scalable',            'Chassis / Scalable Platform'),
    ('appliance',           'Appliance'),
    ('smart-1',             'Smart-1 Management'),
    ('smart_',              'Smart-1 Management'),
    ('management',          'Management Appliance'),
    ('threat emulation',    'Threat Emulation Appliance'),
    ('quantum spark',       'Quantum Spark'),
    ('quantum edge',        'Quantum Edge'),
    ('infinity',            'Infinity NDR'),
    ('announcement',        'Appliance'),
]

def guess_family(section: str) -> str:
    sl = section.lower()
    for key, family in SECTION_FAMILY_MAP:
        if key in sl:
            return family
    return 'Check Point Product'


# ── Row parsers ────────────────────────────────────────────────────────────────

def col_index(headers: list, *candidates) -> int:
    """Return first matching header index (case-insensitive), or -1."""
    hl = [h.lower() for h in headers]
    for c in candidates:
        for i, h in enumerate(hl):
            if c.lower() in h:
                return i
    return -1


def parse_section(section: dict) -> list:
    """Turn a raw section dict into a list of normalised record dicts."""
    rows  = []
    hdrs  = section.get('headers', [])
    sec   = section.get('section', 'General')
    family = guess_family(sec)

    # Column detection
    prod_idx  = col_index(hdrs, 'product', 'version', 'major version', 'model', 'release')
    eos_idx   = col_index(hdrs, 'end of sale', 'eos', 'sale')
    eol_idx   = col_index(hdrs, 'end of support', 'support until', 'eol', 'eosl', 'end-of-support')
    ga_idx    = col_index(hdrs, 'general availability', 'ga date', 'release date')

    for raw_row in section.get('rows', []):
        # Skip blank / header-repeat rows
        if not any(raw_row):
            continue

        def get(idx, fallback=''):
            try:
                v = raw_row[idx] if idx >= 0 else ''
                return v if v not in ('', 'N/A', 'n/a', '-', '—') else fallback
            except IndexError:
                return fallback

        product_id  = get(prod_idx, get(0))
        eos_raw     = get(eos_idx)
        eol_raw     = get(eol_idx)
        ga_raw      = get(ga_idx)

        # Skip rows that are clearly notes / headers
        if not product_id or len(product_id) < 2:
            continue
        if product_id.lower() in ('product', 'model', 'version', 'major version'):
            continue

        eos_date = parse_date(eos_raw)
        eol_date = parse_date(eol_raw)
        ga_date  = parse_date(ga_raw)

        # For software rows with only GA + support_until
        if ga_date and not eos_date:
            eos_date = ga_date   # treat GA as effective "release / start of sale"

        status = classify_status(eos_date, eol_date)

        rows.append({
            'vendor':          'Check Point',
            'product_id':      product_id,
            'product_family':  family,
            'description':     f"{sec} — {product_id}",
            'end_of_support':  eos_date,
            'end_of_life':     eol_date,
            'status':          status,
            'source':          'Check Point Lifecycle Policy',
            'source_type':     'First Party',
        })

    return rows


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    print(f"Loading {RAW} ...")
    with open(RAW) as f:
        raw_data = json.load(f)

    print(f"Loaded {len(raw_data)} table sections from Check Point page.")

    all_records = []
    for section in raw_data:
        parsed = parse_section(section)
        all_records.extend(parsed)
        if parsed:
            print(f"  [{section['section'][:60]}] → {len(parsed)} records")

    print(f"\nTotal raw records: {len(all_records)}")

    df = pd.DataFrame(all_records)
    df = df.drop_duplicates(subset=['product_id', 'end_of_life'])
    print(f"After dedup: {len(df)} records")

    df.to_csv(OUT_CSV, index=False)
    print(f"Saved CSV → {OUT_CSV}")


if __name__ == '__main__':
    main()
