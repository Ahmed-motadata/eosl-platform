import requests
from bs4 import BeautifulSoup
import pandas as pd
import json
import io

URL = "https://www.extremenetworks.com/support/end-of-sale-and-end-of-support-products"
headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}

print(f"Fetching {URL}...")
r = requests.get(URL, headers=headers)
soup = BeautifulSoup(r.text, 'html.parser')

tables = soup.find_all('table')
print(f"Found {len(tables)} tables")

# Table 1: Announcements
if len(tables) > 1:
    table1 = tables[1]
    rows = table1.find_all('tr')
    print(f"Table 1 rows: {len(rows)}")
    
    data = []
    # Skip header
    for row in rows[1:]:
        cols = row.find_all('td')
        if len(cols) >= 4:
            posting_date = cols[0].get_text(strip=True)
            family = cols[1].get_text(strip=True)
            product = cols[2].get_text(strip=True)
            
            a_tag = cols[3].find('a')
            bulletin_url = ""
            bulletin_title = cols[3].get_text(strip=True)
            if a_tag and 'href' in a_tag.attrs:
                bulletin_url = a_tag['href']
                
            data.append({
                'posting_date': posting_date,
                'family': family,
                'product_name': product,
                'bulletin_title': bulletin_title,
                'bulletin_url': bulletin_url
            })
            
    df = pd.DataFrame(data)
    BASE_DIR = Path(__file__).resolve().parent.parent.parent
    df.to_csv(BASE_DIR / "EOSL_data/raw/extreme_bulletins.csv", index=False)
    print(f"Saved {len(df)} bulletins to extreme_bulletins.csv")

# Extract Legacy Tables 2,3,4,5
all_legacy_data = []
for i in range(2, 6):
    if i < len(tables):
        html_str = str(tables[i])
        try:
            df_legacy = pd.read_html(io.StringIO(html_str))[0]
            df_legacy['source_table'] = f"Table_{i}"
            all_legacy_data.append(df_legacy)
        except ValueError as e:
            print(f"Skipping table {i} because: {e}")

if all_legacy_data:
    legacy_df = pd.concat(all_legacy_data, ignore_index=True)
    legacy_df.to_csv(BASE_DIR / "EOSL_data/raw/extreme_legacy.csv", index=False)
    print(f"Saved {len(legacy_df)} legacy items to extreme_legacy.csv")
