import requests
from bs4 import BeautifulSoup
import pandas as pd
import re
from pathlib import Path

# Config
URL = "https://www.dell.com/en-in/lp/networking-warranty"
BASE_DIR = Path(__file__).resolve().parent.parent.parent
PROCESSED_DIR = BASE_DIR / 'EOSL_data/processed'
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36'
}

def parse_dell_date(date_str):
    if not date_str or date_str.lower() in ['n/a', 'tbd', 'none', '-', 'refer to', 'refer', 'lifetime']:
        return ""
    # Remove notes like (Do Not Extend)
    date_clean = re.sub(r'\(.*?\)', '', date_str).strip()
    if not date_clean:
        return ""
    
    # DD-MMM-YYYY -> YYYY-MM-DD
    # E.g., 31-Jan-2024
    month_map = {
        'Jan': '01', 'Feb': '02', 'Mar': '03', 'Apr': '04', 'May': '05', 'Jun': '06',
        'Jul': '07', 'Aug': '08', 'Sep': '09', 'Oct': '10', 'Nov': '11', 'Dec': '12'
    }
    try:
        match = re.search(r'(\d{1,2})[-/\s]([A-Za-z]{3})[-/\s](\d{4})', date_clean)
        if match:
            d, m, y = match.groups()
            m_num = month_map.get(m.capitalize())
            if m_num:
                return f"{y}-{m_num}-{int(d):02d}"
    except:
        pass
    return date_clean

def scrape_dell_networking_eol():
    print(f"Starting Dell Networking EOL scrape from {URL}")
    response = requests.get(URL, headers=HEADERS, timeout=30)
    if response.status_code != 200:
        print(f"Failed to fetch {URL}: {response.status_code}")
        return

    soup = BeautifulSoup(response.text, 'html.parser')
    
    # Find all h3 or IDs associated with tabs if possible, or just all tables
    # The subagent said tables are present.
    tables = soup.find_all('table')
    print(f"Found {len(tables)} tables")
    
    all_records = []
    
    for i, table in enumerate(tables):
        rows = table.find_all('tr')
        if not rows: continue
        
        # Check headers to identify if it's the right table
        first_row = rows[0].find_all(['th', 'td'])
        headers = [h.text.strip().lower() for h in first_row]
        
        col_map = {}
        for idx, h in enumerate(headers):
            if 'networking product' in h or 'product name' in h: col_map['product'] = idx
            elif 'end of sale' in h: col_map['eos'] = idx
            elif 'end of standard support' in h or 'eoss' in h: col_map['eoss'] = idx
            
        if 'product' not in col_map:
            print(f"Table {i} does not look like a networking EOL table (Headers: {headers})")
            continue
            
        print(f"Processing table {i} with headers: {headers}")
        
        for row in rows[1:]:
            cols = [td.text.strip() for td in row.find_all('td')]
            if len(cols) <= max(col_map.values()): continue
            
            product_name = cols[col_map['product']]
            if not product_name: continue
            
            eos = cols[col_map['eos']] if 'eos' in col_map else ""
            eoss = cols[col_map['eoss']] if 'eoss' in col_map else ""
            
            # Map to standard schema
            all_records.append({
                'vendor': 'Dell',
                'product_id': product_name,
                'product_family': 'Dell Networking',
                'description': f"Dell Networking Product: {product_name}",
                'end_of_support': parse_dell_date(eoss or eos),
                'end_of_life': parse_dell_date(eoss or eos),
                'status': 'unknown',
                'source': 'Dell Networking Warranty & EOL Portal',
                'source_type': 'First Party'
            })

    if not all_records:
        print("No records found. The page might be using dynamic loading.")
        return

    df = pd.DataFrame(all_records)
    # Deduplicate
    df = df.drop_duplicates(subset=['product_id'])
    
    output_path = PROCESSED_DIR / "dell_networking_eosl.csv"
    df.to_csv(output_path, index=False)
    print(f"Successfully saved {len(df)} records to {output_path}")

if __name__ == "__main__":
    scrape_dell_networking_eol()
