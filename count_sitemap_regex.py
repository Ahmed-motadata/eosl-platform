import requests
import re

HEADERS = {"User-Agent": "Mozilla/5.0"}
sitemap_index = 'https://www.parkplacetechnologies.com/sitemap_index.xml'
res = requests.get(sitemap_index, headers=HEADERS, timeout=10)
sitemaps = re.findall(r'<loc>(http[^<>]+eosl[^<>]+)</loc>', res.text)
sitemaps = [sm for sm in sitemaps if 'category' not in sm]

total_urls = set()
for sm in sitemaps:
    r = requests.get(sm, headers=HEADERS, timeout=10)
    urls = re.findall(r'<loc>(http[^<>]+)</loc>', r.text)
    for u in urls:
        if 'eosl/' in u and u.strip('/').split('/')[-2] != 'eosl':
            total_urls.add(u)

print(f"Total unique product urls: {len(total_urls)}")
