import pandas as pd
import requests
from bs4 import BeautifulSoup
import json
import re
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
PROCESSED_DIR = BASE_DIR / "EOSL_data/processed"
RAW_DIR = BASE_DIR / "EOSL_data/raw"

# This script handles individual Huawei bulletin pages
# The user provided: https://support.huawei.com/enterprise/en/bulletins-product/ENEWS2000001385
# Data was extracted by browser agent:
# Products: CX600, NE40E, PTN6900, ME60, NE20E-X6 (V600R009C00&C10 Version)
# EOM (End of Marketing): June 30, 2017
# EOFS (End of Full Support): December 31, 2018
# EOS (End of Service and Support): December 31, 2018
# Replacement: V800R009C10

records = [
    {
        'vendor': 'Huawei',
        'product_id': 'CX600-V600R009C00',
        'product_family': 'CX600',
        'description': 'Huawei CX600 V600R009C00&C10 Version',
        'end_of_support': 'June 30, 2017',
        'end_of_life': 'December 31, 2018',
        'status': 'expired'
    },
    {
        'vendor': 'Huawei',
        'product_id': 'NE40E-V600R009C00',
        'product_family': 'NE40E',
        'description': 'Huawei NE40E V600R009C00&C10 Version',
        'end_of_support': 'June 30, 2017',
        'end_of_life': 'December 31, 2018',
        'status': 'expired'
    },
    {
        'vendor': 'Huawei',
        'product_id': 'PTN6900-V600R009C00',
        'product_family': 'PTN6900',
        'description': 'Huawei PTN6900 V600R009C00&C10 Version',
        'end_of_support': 'June 30, 2017',
        'end_of_life': 'December 31, 2018',
        'status': 'expired'
    },
    {
        'vendor': 'Huawei',
        'product_id': 'ME60-V600R009C00',
        'product_family': 'ME60',
        'description': 'Huawei ME60 V600R009C00&C10 Version',
        'end_of_support': 'June 30, 2017',
        'end_of_life': 'December 31, 2018',
        'status': 'expired'
    },
    {
        'vendor': 'Huawei',
        'product_id': 'NE20E-X6-V600R009C00',
        'product_family': 'NE20E-X6',
        'description': 'Huawei NE20E-X6 V600R009C00&C10 Version',
        'end_of_support': 'June 30, 2017',
        'end_of_life': 'December 31, 2018',
        'status': 'expired'
    },
]

df = pd.DataFrame(records)
out_csv = PROCESSED_DIR / 'huawei_eosl.csv'
df.to_csv(out_csv, index=False)
print(f"Saved {len(df)} Huawei records to {out_csv}")
print(df.to_string(index=False))
