import requests
import pandas as pd
from bs4 import BeautifulSoup
import os
import json

URL = "https://www.extremenetworks.com/support/end-of-sale-and-end-of-support-products"
BASE_DIR = Path(__file__).resolve().parent.parent.parent
RAW_DIR = str(BASE_DIR / "EOSL_data/raw")
PROCESSED_DIR = str(BASE_DIR / "EOSL_data/processed")

def get_table_data():
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/100.0.4896.127 Safari/537.36'
    }
    print(f"Fetching {URL}...")
    response = requests.get(URL, headers=headers)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, 'html.parser')
    tables = soup.find_all('table')
    
    print(f"Found {len(tables)} tables.")
    
    # We will use StringIO to avoid pandas warnings for passing literal HTML directly
    from io import StringIO

    for i, table in enumerate(tables):
        html_io = StringIO(str(table))
        try:
            df = pd.read_html(html_io)[0]
            print(f"Table {i} columns: {df.columns.tolist()[:5]}")
            print(df.head(2))
            
            raw_csv_path = os.path.join(RAW_DIR, f"extreme_raw_table_{i}.csv")
            df.to_csv(raw_csv_path, index=False)
            print(f"Saved raw table {i} to {raw_csv_path}\n")
        except Exception as e:
            print(f"Failed to parse table {i}: {e}")

if __name__ == '__main__':
    get_table_data()
