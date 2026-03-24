import requests
import tabula
import pandas as pd
import io
import tempfile
import os
import re
from datetime import datetime

DEFAULT_URL = "https://asp-documents.arubanetworks.com/portals/0/el/Aruba-Hardware-End-of-Sale-List.pdf"
url = os.getenv("ARUBA_URL", DEFAULT_URL)
headers = {'User-Agent': 'Mozilla/5.0'}
BASE_DIR = Path(__file__).resolve().parent.parent.parent
OUT_DIR = str(BASE_DIR / "EOSL_data/processed") + "/"
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
OUT_CSV = os.path.join(OUT_DIR, f'aruba_eosl_processed_{timestamp}.csv')

print(f"Fetching {url}...")
r = requests.get(url, headers=headers)
r.raise_for_status()

with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp:
    tmp.write(r.content)
    tmp_path = tmp.name

print(f"Extracting tables with tabula...")
records = []
today = datetime.today()

try:
    dfs = tabula.read_pdf(
        tmp_path,
        pages='all',
        multiple_tables=True,
        lattice=False,
        guess=True,
        silent=True
    )
    print(f"Found {len(dfs)} tables")

    for df in dfs:
        df.columns = [str(c) for c in df.columns]

        # Find the SKU, EoS Date, and description columns
        # The table header row is typically row 0 (SKU, Product Family, Product Description, EoS Date, Replacement)
        # Skip header rows that re-appear
        for idx, row in df.iterrows():
            vals = [str(v).strip() if pd.notna(v) else '' for v in row.values]

            # Skip header rows
            if vals[0].upper() in ('SKU', 'UNNAMED: 0', '') or 'SKU Produc' in vals[0]:
                continue
            # Skip disclaimer rows
            if 'DISCLAIMER' in vals[0] or 'Announcement' in vals[0] or 'Replacement' in vals[0]:
                continue

            # Try to pick up the SKU (column 0), description (col 2 or merged), EoS date (col 3), Announcement date (col 4)
            sku = vals[0] if vals[0] else ''
            
            # Skip rows with no SKU that look like they're continuation of descriptions
            if not sku or len(sku) < 4 or sku.lower() in ('nan', 'n/a', 'none'):
                continue

            # Find dates: EoS announcement date and actual EoS date
            eos_date = ''
            eol_date = ''
            for v in vals[3:7]:  # date columns tend to be around index 3-6
                v = v.strip()
                if re.match(r'\d{1,2}/\d{1,2}/\d{4}', v):
                    if not eos_date:
                        eos_date = v
                    elif not eol_date:
                        eol_date = v

            # Description from col 1 or 2
            desc = vals[1] if vals[1] and vals[1].lower() not in ('nan', '') else vals[2]

            # Determine status
            status = 'expired'
            try:
                eos_dt = datetime.strptime(eol_date, '%m/%d/%Y') if eol_date else None
                if eos_dt:
                    diff = (eos_dt - today).days
                    if diff > 0:
                        status = 'expiring' if diff <= 180 else 'active'
            except ValueError:
                pass

            records.append({
                'vendor': 'Aruba',
                'product_id': sku,
                'product_family': desc[:60] if desc else '',
                'description': desc,
                'end_of_support': eos_date,
                'end_of_life': eol_date,
                'status': status,
                'source': 'Aruba Support Portal',
                'source_type': 'First Party'
            })

finally:
    os.unlink(tmp_path)

if records:
    df_out = pd.DataFrame(records).drop_duplicates(subset='product_id')
    df_out.to_csv(OUT_CSV, index=False)
    print(f"\nSaved {len(df_out)} unique Aruba EOS records -> {OUT_CSV}")
    print(df_out.head(8).to_string(index=False))
else:
    print("No records extracted!")
