import pandas as pd
import requests
import pdfplumber
import io
import re

url = "https://asp-documents.arubanetworks.com/portals/0/el/EOS_AP-13x.pdf"
headers = {'User-Agent': 'Mozilla/5.0'}

try:
    r = requests.get(url, headers=headers)
    r.raise_for_status()
    
    with pdfplumber.open(io.BytesIO(r.content)) as pdf:
        text = ""
        for page in pdf.pages:
            text += page.extract_text() + "\n"
        
        # 1. Extract dates
        eos_date = ""
        eol_date = ""
        
        # Look for End of Sale (EOS) date: July 31, 2015
        eos_match = re.search(r"End of Sale \(EOS\) date:\s*([A-Za-z]+\s+\d{1,2},?\s+\d{4})", text, re.IGNORECASE)
        if eos_match:
            eos_date = eos_match.group(1).strip()
            
        # Look for End of Support Life (EOSL) date (hardware): July 31, 2020
        eol_match = re.search(r"End of Support Life \(EOSL\) date \(hardware\):\s*([A-Za-z]+\s+\d{1,2},?\s+\d{4})", text, re.IGNORECASE)
        if eol_match:
            eol_date = eol_match.group(1).strip()
            
        # 2. Extract products from table
        parts = []
        for page in pdf.pages:
            tables = page.extract_tables()
            for table in tables:
                for row in table:
                    # Clean up the row
                    row_clean = [str(x).replace('\n', ' ').strip() for x in row if x]
                    if len(row_clean) >= 2:
                        part_no = row_clean[0]
                        desc = row_clean[1]
                        
                        # Weak validation if it's an actual part
                        if len(part_no) > 3 and not part_no.startswith('Aruba Part') and not part_no.startswith('Number'):
                            parts.append({
                                'vendor': 'Aruba',
                                'product_id': part_no,
                                'product_family': '130 Series Campus Access Points',
                                'description': desc,
                                'end_of_support': eos_date,
                                'end_of_life': eol_date,
                                'status': 'unknown'
                            })
        
        if parts:
            df = pd.DataFrame(parts)
            BASE_DIR = Path(__file__).resolve().parent.parent.parent
            out_csv = BASE_DIR / 'EOSL_data/processed/aruba_eosl.csv'
            df.to_csv(out_csv, index=False)
            print(f"Extracted {len(parts)} Aruba parts to {out_csv}")
            print(df.head())
        else:
            print("No parts extracted.")
            
except Exception as e:
    print(f"Error: {e}")
