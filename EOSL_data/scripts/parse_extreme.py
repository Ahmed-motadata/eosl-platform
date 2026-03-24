import requests
from bs4 import BeautifulSoup

url = "https://www.extremenetworks.com/support/end-of-sale-and-end-of-support-products"
headers = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'}
try:
    r = requests.get(url, headers=headers)
    soup = BeautifulSoup(r.text, 'html.parser')
    tables = soup.find_all('table')
    print(f"Found {len(tables)} tables on the page.")
    if tables:
        for i, table in enumerate(tables):
            rows = table.find_all('tr')
            print(f"Table {i} has {len(rows)} rows.")
            if len(rows) > 0:
                print([th.get_text(strip=True) for th in rows[0].find_all(['th', 'td'])])
except Exception as e:
    print(e)
