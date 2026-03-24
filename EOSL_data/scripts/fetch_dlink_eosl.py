import requests
import pdfplumber
import io
import pandas as pd
from pathlib import Path
import time
import os
from datetime import datetime

# Config
BASE_DIR = Path(__file__).resolve().parent.parent.parent
RAW_DIR = BASE_DIR / "EOSL_data/raw"
PROCESSED_DIR = BASE_DIR / "EOSL_data/processed"
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
OUTPUT_CSV = PROCESSED_DIR / f'dlink_eosl_processed_{timestamp}.csv'

DLINK_PDFS = {
    "eos_support": {
        "url": os.getenv("DLINK_SUPPORT_URL", "https://service.dlink.co.in/resources/EOS-Product-List.pdf"),
        "output": "dlink_eos_support_raw.csv"
    },
    "eos_sale": {
        "url": os.getenv("DLINK_SALE_URL", "https://service.dlink.co.in/resources/End_of_Sale-Product-List.pdf"),
        "output": "dlink_eos_sale_raw.csv"
    },
    "eol_legacy": {
        "url": os.getenv("DLINK_LEGACY_URL", "https://service.dlink.co.in/resources/EOL-Products-Without-Service.pdf"),
        "output": "dlink_eol_legacy_raw.csv"
    }
}

def download_and_parse_pdf(url, name):
    print(f"Fetching {name}: {url}")
    
    # Priority: Local file if it matches the legacy EOL name
    local_path = None
    if "legacy" in name:
        potential_local = BASE_DIR / "EOL-Products-Without-Service.pdf"
        if os.path.exists(potential_local):
            local_path = potential_local
            print(f"Using local file: {local_path}")

    headers = {'User-Agent': 'Mozilla/5.0'}
    try:
        if local_path:
            pdf_source = local_path
        else:
            r = requests.get(url, headers=headers, timeout=60)
            r.raise_for_status()
            pdf_source = io.BytesIO(r.content)
            print(f"Successfully downloaded {name}.")

        all_data = []
        with pdfplumber.open(pdf_source) as pdf:
            print(f"Total pages: {len(pdf.pages)}")
            for i, page in enumerate(pdf.pages):
                if (i+1) % 20 == 0:
                    print(f"  Parsing page {i+1}...")
                
                # Using extract_table with settings to be more robust
                table = page.extract_table({
                    "vertical_strategy": "lines",
                    "horizontal_strategy": "lines",
                })
                
                if not table:
                    # Fallback to text strategy if lines fail
                    table = page.extract_table({
                        "vertical_strategy": "text",
                        "horizontal_strategy": "text",
                    })
                
                if table:
                    all_data.extend(table)
        
        df = pd.DataFrame(all_data)
        out_path = RAW_DIR / DLINK_PDFS[name]["output"]
        df.to_csv(out_path, index=False, header=False)
        print(f"Saved raw data to {out_path} ({len(df)} rows)")
        return df
    except Exception as e:
        print(f"Error processing {name}: {e}")
        return None

def process_eos_support(df):
    if df is None or df.empty: return None
    print("Processing EOS Support data labels...")
    records = []
    for idx, row in df.iterrows():
        # Clean row
        row = [str(x).strip() if x is not None else "" for x in row]
        if not row or len(row) < 4: continue
        
        model = row[0]
        hw_ver = row[1]
        prod_type = row[2]
        eos_date = row[3]
        service_date = row[4] if len(row) > 4 else ""
        
        # Skip header-like rows or empty models or title rows
        header_keywords = ["Model", "S. No.", "Product List", "End of Support", "End of Sale", "End of Life"]
        if any(kw in model for kw in header_keywords) or not model or model == "nan" or model == "None":
            continue
        
        records.append({
            'vendor': 'D-Link',
            'product_id': model,
            'product_family': prod_type,
            'description': f"{model} (H/W Ver: {hw_ver})",
            'end_of_support': eos_date,
            'end_of_life': service_date if service_date else eos_date,
            'status': 'unknown',
            'source': 'D-Link Support Portal',
            'source_type': 'First Party'
        })
    print(f"Created {len(records)} support records.")
    return pd.DataFrame(records)

def process_eos_sale(df):
    if df is None or df.empty: return None
    print("Processing EOS Sale data labels...")
    records = []
    for idx, row in df.iterrows():
        row = [str(x).strip() if x is not None else "" for x in row]
        if not row or len(row) < 4: continue
        
        model = row[0]
        hw_ver = row[1]
        prod_type = row[2]
        sale_date = row[3]
        
        model = row[0]
        hw_ver = row[1]
        prod_type = row[2]
        sale_date = row[3]
        
        header_keywords = ["Model", "S. No.", "Product List", "End of Support", "End of Sale", "End of Life"]
        if any(kw in model for kw in header_keywords) or not model or model == "nan" or model == "None":
            continue
        
        records.append({
            'vendor': 'D-Link',
            'product_id': model,
            'product_family': prod_type,
            'description': f"{model} (H/W Ver: {hw_ver})",
            'end_of_support': sale_date, # Sale date is start of EOS cycle
            'end_of_life': '', 
            'status': 'unknown',
            'source': 'D-Link Support Portal',
            'source_type': 'First Party'
        })
    print(f"Created {len(records)} sale records.")
    return pd.DataFrame(records)

def process_eol_legacy(df):
    if df is None or df.empty: return None
    print("Processing EOL Legacy (Products without Service)...")
    records = []
    
    # Header keywords to skip
    header_keywords = ["Model", "End of Life", "Product List", "H/W Ver", "Product Type"]
    
    for idx, row in df.iterrows():
        # Columns: Model, H/W Ver., Product Type, Date
        # Data sample: ['DIR-LX1870', 'ALL', 'Device', '7/1/2025']
        row = [str(x).strip() if x is not None else "" for x in row]
        if not row or len(row) < 2: continue
        
        # Identify columns
        model = row[0]
        hw_ver = row[1] if len(row) > 1 else ""
        prod_type = row[2] if len(row) > 2 else ""
        date_val = row[3] if len(row) > 3 else "Expired"
        
        # Validation: Skip headers, empty models, or junk
        if any(kw in model for kw in header_keywords) or not model or model == "nan" or model == "None":
            continue
            
        # If model name looks like a S.No (just digits and very small), and H/W Ver is empty, 
        # it might be a weirdly parsed S.No column shift. 
        # However, looking at debug, Model is in col 0.
        
        records.append({
            'vendor': 'D-Link',
            'product_id': model,
            'product_family': prod_type,
            'description': f"{model} (H/W Ver: {hw_ver}) - Legacy EOL",
            'end_of_support': date_val,
            'end_of_life': date_val, 
            'status': 'expired',
            'source': 'D-Link Support Portal (Legacy PDF)',
            'source_type': 'First Party'
        })
    print(f"Created {len(records)} legacy records from PDF.")
    return pd.DataFrame(records)

def process_eol_excel(file_path):
    if not os.path.exists(file_path):
        print(f"Excel file not found at: {file_path}")
        return None
    
    print(f"Processing D-Link EOL Excel: {file_path}")
    try:
        # Based on inspection: Row 1 has headers, Data starts at Row 2
        df = pd.read_excel(file_path, header=1)
        
        # Clean columns
        df.columns = [str(c).strip() for c in df.columns]
        
        records = []
        for idx, row in df.iterrows():
            model = str(row.iloc[0]).strip()
            # Find date column - usually row has 'End of Life'
            col_names = df.columns.tolist()
            eol_date = ""
            for i, col in enumerate(col_names):
                if 'End of Life' in col or 'Date' in col:
                    eol_date = str(row.iloc[i]).strip()
                    break
            
            header_keywords = ["Model", "S. No.", "Product List", "End of Support", "End of Sale", "End of Life"]
            if any(kw in model for kw in header_keywords) or not model or model == "nan" or model == "None":
                continue
                
            records.append({
                'vendor': 'D-Link',
                'product_id': model,
                'product_family': 'Various', # Excel doesn't always have category column clearly
                'description': f"{model} (Manual Excel Import)",
                'end_of_support': eol_date,
                'end_of_life': eol_date, 
                'status': 'unknown',
                'source': 'Manual Excel Import (D-Link)',
                'source_type': 'First Party'
            })
        
        print(f"Created {len(records)} records from Excel.")
        return pd.DataFrame(records)
    except Exception as e:
        print(f"Error processing Excel: {e}")
        return None

def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    
    excel_path = BASE_DIR / 'EOL-Products-Without-Service.xlsx'
    
    # Process EOS Support (The main one for dates)
    raw_support_df = download_and_parse_pdf(DLINK_PDFS["eos_support"]["url"], "eos_support")
    clean_support_df = process_eos_support(raw_support_df)
    
    # Process EOS Sale
    raw_sale_df = download_and_parse_pdf(DLINK_PDFS["eos_sale"]["url"], "eos_sale")
    clean_sale_df = process_eos_sale(raw_sale_df)
    
    # Process EOL Legacy (PDF)
    raw_legacy_df = download_and_parse_pdf(DLINK_PDFS["eol_legacy"]["url"], "eol_legacy")
    clean_legacy_df = process_eol_legacy(raw_legacy_df)
    
    # Process EOL Excel
    clean_excel_df = process_eol_excel(excel_path)
    
    # Merge
    dfs_to_concat = []
    if clean_support_df is not None: dfs_to_concat.append(clean_support_df)
    if clean_sale_df is not None: dfs_to_concat.append(clean_sale_df)
    if clean_legacy_df is not None: dfs_to_concat.append(clean_legacy_df)
    if clean_excel_df is not None: dfs_to_concat.append(clean_excel_df)
    
    if not dfs_to_concat:
        print("No records found to merge.")
        return

    # We concatenate and then drop duplicates, keeping the Excel ones if possible (concatenated last)
    final_df = pd.concat(dfs_to_concat).drop_duplicates(subset=['product_id', 'description'], keep='last')
    
    final_df.to_csv(OUTPUT_CSV, index=False)
    print(f"Successfully processed {len(final_df)} D-Link records to {OUTPUT_CSV}")

if __name__ == "__main__":
    main()
