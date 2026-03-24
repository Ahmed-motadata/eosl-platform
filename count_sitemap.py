import requests
import xml.etree.ElementTree as ET

sitemap_index = 'https://www.parkplacetechnologies.com/sitemap_index.xml'
res = requests.get(sitemap_index, timeout=10)
root = ET.fromstring(res.text)

urls_to_check = []
for child in root:
    loc = child[0].text
    if 'eosl' in loc and 'category' not in loc:
        urls_to_check.append(loc)

total_eosl = set()
for sm in urls_to_check:
    try:
        r = requests.get(sm, timeout=10)
        curr_root = ET.fromstring(r.text)
        for child in curr_root:
            if len(child) > 0:
                loc = child[0].text
                if 'eosl/' in loc and loc.strip('/').split('/')[-2] != 'eosl':
                    total_eosl.add(loc)
    except Exception as e:
        print("Error on", sm, e)

print(f"Total unique product urls: {len(total_eosl)}")
