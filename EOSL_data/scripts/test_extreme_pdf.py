import pandas as pd
import requests
import pdfplumber
import io

BASE_DIR = Path(__file__).resolve().parent.parent.parent
df = pd.read_csv(BASE_DIR / 'EOSL_data/raw/extreme_bulletins.csv')

def parse_pdf_bulletin(url, name):
    print(f"Testing {name} at {url}")
    try:
        r = requests.get(url)
        r.raise_for_status()
        
        pdf_file = io.BytesIO(r.content)
        with pdfplumber.open(pdf_file) as pdf:
            print(f"Pages: {len(pdf.pages)}")
            tables_found = 0
            for i, page in enumerate(pdf.pages):
                tables = page.extract_tables()
                for table in tables:
                    tables_found += 1
                    df_table = pd.DataFrame(table[1:], columns=table[0])
                    print(f"--- Table from Page {i+1} ---")
                    print(df_table.head(3))
            print(f"Total tables: {tables_found}")
    except Exception as e:
        print(f"Error parsing {url}: {e}")
    print("="*40)

# Try a recent one
row_recent = df.iloc[0]
parse_pdf_bulletin(row_recent['bulletin_url'], row_recent['product_name'])

# Try a middle one
row_mid = df.iloc[150]
parse_pdf_bulletin(row_mid['bulletin_url'], row_mid['product_name'])
