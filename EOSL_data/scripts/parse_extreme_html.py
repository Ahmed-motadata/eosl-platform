import pandas as pd
import pathlib

BASE_DIR = pathlib.Path(__file__).resolve().parent.parent.parent
RAW_DIR = BASE_DIR / 'EOSL_data/raw'
PROCESSED_DIR = BASE_DIR / 'EOSL_data/processed'

for i in range(6):
    html_file = RAW_DIR / f'extreme_raw_table_{i}.html'
    try:
        df = pd.read_html(str(html_file))[0]
        csv_file = RAW_DIR / f'extreme_raw_table_{i}.csv'
        df.to_csv(csv_file, index=False)
        print(f"Table {i} head:")
        print(df.head(2))
        print("=="*20)
    except Exception as e:
        print(f"Failed to process {html_file}: {e}")
