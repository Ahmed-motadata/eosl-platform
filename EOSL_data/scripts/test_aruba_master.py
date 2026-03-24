import requests
import tabula
import pandas as pd
import io
import tempfile
import os

url = "https://asp-documents.arubanetworks.com/portals/0/el/Aruba-Hardware-End-of-Sale-List.pdf"
headers = {'User-Agent': 'Mozilla/5.0'}

print(f"Fetching {url}...")
r = requests.get(url, headers=headers)
r.raise_for_status()

# Save to temp file (tabula needs a file path)
with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp:
    tmp.write(r.content)
    tmp_path = tmp.name

print(f"Saved to {tmp_path}, extracting tables with tabula...")
try:
    dfs = tabula.read_pdf(
        tmp_path,
        pages='all',
        multiple_tables=True,
        lattice=False,
        guess=True,
        pandas_options={'header': 0}
    )
    print(f"Found {len(dfs)} tables total across all pages")
    for i, df in enumerate(dfs[:3]):
        print(f"\n--- Table {i+1} ---")
        print(f"Shape: {df.shape}")
        print(f"Columns: {df.columns.tolist()}")
        print(df.head(3).to_string())
finally:
    os.unlink(tmp_path)
