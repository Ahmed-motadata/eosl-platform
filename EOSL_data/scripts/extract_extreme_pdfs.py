import pandas as pd
import requests
import pdfplumber
import io
import re
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
raw_dir = BASE_DIR / "EOSL_data/raw"
processed_dir = BASE_DIR / "EOSL_data/processed"

df = pd.read_csv(raw_dir / 'extreme_bulletins.csv')

# Heuristics for discovering dates in text blocks
eos_pattern = re.compile(r"End\s*of\s*Sale.*?:\s*([A-Za-z]+\s+\d{1,2},?\s+\d{4}|\d{1,2}/\d{1,2}/\d{4})", re.IGNORECASE)
eol_pattern = re.compile(r"End\s*of\s*Service\s*Life.*?:\s*([A-Za-z]+\s+\d{1,2},?\s+\d{4}|\d{1,2}/\d{1,2}/\d{4})", re.IGNORECASE)

# Alternatively, parse from tables where the first column contains the key
def find_dates_in_tables(pdf):
    eos = None
    eol = None
    for page in pdf.pages:
        tables = page.extract_tables()
        for table in tables:
            for row in table:
                if len(row) >= 2 and row[0] and row[1]:
                    key = str(row[0]).lower()
                    val = str(row[1]).strip()
                    if 'end of sale' in key and not eos:
                        eos = val
                    if 'end of service life' in key and not eol:
                        eol = val
                    if 'eosl' in key and not eol:
                        eol = val
    return eos, eol

results = []

# Only process first 10 for demonstration/speed. The user can scale.
limit = 10
print(f"Parsing first {limit} PDFs from Extreme Networks...")

for idx, row in df.head(limit).iterrows():
    url = row['bulletin_url']
    product = row['product_name']
    
    # Defaults
    eos_date = ""
    eol_date = ""
    
    if pd.isna(url) or not str(url).startswith('http'):
        continue
        
    print(f"[{idx+1}/{limit}] Fetching {product}: {url}")
    try:
        r = requests.get(url, timeout=10)
        if r.status_code == 200:
            with pdfplumber.open(io.BytesIO(r.content)) as pdf:
                # 1. Try tables
                t_eos, t_eol = find_dates_in_tables(pdf)
                
                # 2. Try regex in text
                text = ""
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
                
                rx_eos = eos_pattern.search(text)
                rx_eol = eol_pattern.search(text)
                
                eos_date = t_eos if t_eos else (rx_eos.group(1) if rx_eos else "")
                eol_date = t_eol if t_eol else (rx_eol.group(1) if rx_eol else "")
                
                # Clean up extracted strings
                if eos_date: eos_date = eos_date.replace('\n', ' ').strip()
                if eol_date: eol_date = eol_date.replace('\n', ' ').strip()
                
    except Exception as e:
        print(f"Error fetching {url}: {e}")
        
    print(f"   => EOS: {eos_date} | EOL: {eol_date}")
    time.sleep(1) # respect server limits
    
    results.append({
        'vendor': 'Extreme Networks',
        'product_id': product,
        'product_family': row['family'],
        'description': row['bulletin_title'],
        'end_of_support': eos_date,
        'end_of_life': eol_date,
        'status': 'unknown' # will be calculated in import script
    })

df_res = pd.DataFrame(results)
out_csv = processed_dir / 'extreme_eosl_heuristic_sample.csv'
df_res.to_csv(out_csv, index=False)
print(f"\nSaved {len(df_res)} heuristically parsed records to {out_csv}")
