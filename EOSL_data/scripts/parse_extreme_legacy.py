import pandas as pd
from pathlib import Path
import re

BASE_DIR = Path(__file__).resolve().parent.parent.parent
raw_dir = BASE_DIR / "EOSL_data/raw"
processed_dir = BASE_DIR / "EOSL_data/processed"

# The unified Extreme table structure for SQLite is:
# vendor, product_id, product_family, description, end_of_support, end_of_life, status

legacy_file = raw_dir / "extreme_legacy.csv"
if legacy_file.exists():
    df = pd.read_csv(legacy_file)
    
    # Let's inspect columns. Earlier output:
    # Product, End-of-Life Announcement, End-of-Sale, End-of-Support / End-of-Life, Replacement Product, source_table
    # Wait, tables 2-4 had headers embedded in the row for some reason? Let's clean it up.
    
    # We will just map what we can for the legacy devices
    processed_records = []
    
    for idx, row in df.iterrows():
        # Clean bad headers from pd.read_html
        product_names = [str(x) for x in row.values if isinstance(x, str) and not '/' in x and 'N/A' not in x and not x.startswith('Table_')]
        dates = [str(x) for x in row.values if isinstance(x, str) and ('/' in x or '-' in x or re.match(r'\w{3}\s\d{1,2},\s\d{4}', x))]
        
        # It's highly irregular due to Extreme's HTML tables having display:none hidden dates next to visible.
        # So we write a simple mapping if it matches the standard 5-col header
        if 'Product' in row and pd.notna(row['Product']):
            pid = str(row['Product'])
            eos = str(row.get('End-of-Sale', ''))
            eol = str(row.get('End-of-Support / End-of-Life', ''))
            
            # clean weird invisible extreme HTML spans like "2020123131-Dec-20" -> "31-Dec-20"
            if len(eos) > 8 and eos[:4] in ['201', '202']:
                eos = eos[8:]
            if len(eol) > 8 and eol[:4] in ['201', '202']:
                eol = eol[8:]
                
            processed_records.append({
                'vendor': 'Extreme Networks',
                'product_id': pid,
                'product_family': 'Legacy WLAN',
                'description': pid,
                'end_of_support': eos if eos != 'nan' else '',
                'end_of_life': eol if eol != 'nan' else '',
                'status': 'unknown'
            })

    if processed_records:
        df_out = pd.DataFrame(processed_records)
        out_csv = processed_dir / "extreme_legacy_processed.csv"
        df_out.to_csv(out_csv, index=False)
        print(f"Processed {len(df_out)} legacy Extreme records and saved to {out_csv}")
    else:
        print("No valid legacy records parsed.")
