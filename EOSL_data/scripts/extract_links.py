import requests
from bs4 import BeautifulSoup
import json

with open("raw/extreme_raw_table_1.html", "r") as f:
    soup = BeautifulSoup(f.read(), "html.parser")

links = []
for row in soup.find_all('tr')[1:]:
    cols = row.find_all('td')
    if len(cols) > 3:
        a_tag = cols[3].find('a')
        if a_tag and 'href' in a_tag.attrs:
            links.append({
                'date': cols[0].get_text(strip=True),
                'family': cols[1].get_text(strip=True),
                'product': cols[2].get_text(strip=True),
                'bulletin_url': a_tag['href'],
                'bulletin_title': a_tag.get_text(strip=True)
            })

with open("raw/extreme_links.json", "w") as f:
    json.dump(links, f, indent=2)

print(f"Extracted {len(links)} links")
