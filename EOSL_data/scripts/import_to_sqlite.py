import sqlite3
import pandas as pd
import glob
from pathlib import Path
import os
import sys

BASE_DIR = Path(__file__).resolve().parent.parent / "processed"
DB_PATH = BASE_DIR / "eosl_master.sqlite"

def main():
    # 1. Open Connection (DO NOT REMOVE DATABASE anymore)
    conn = sqlite3.connect(DB_PATH)
    
    # Ensure schema has extra columns
    for col, dtype in [("is_manual_override", "BOOLEAN DEFAULT 0"), 
                       ("version", "TEXT"), 
                       ("notes", "TEXT"), 
                       ("agents_affected", "INTEGER DEFAULT 0")]:
        try:
            conn.execute(f"ALTER TABLE eosl ADD COLUMN {col} {dtype}")
        except sqlite3.OperationalError:
            pass # already exists
        
    cisco_files = glob.glob(str(BASE_DIR / "cisco_eox_processed_*.csv"))
    csv_files = []
    if cisco_files:
        # Get the most recent one
        cisco_files.sort(key=os.path.getmtime, reverse=True)
        csv_files.append(cisco_files[0])
        
    csv_files.extend([
        str(BASE_DIR / "hp_eosl_processed.csv"),
        str(BASE_DIR / "lenovo_eosl_master.csv"),
        str(BASE_DIR / "extreme_legacy_processed.csv"),
        str(BASE_DIR / "extreme_eosl_heuristic_sample.csv"),
        str(BASE_DIR / "aruba_eosl.csv"),
        str(BASE_DIR / "huawei_eosl.csv"),
        str(BASE_DIR / "dell_eosl_processed.csv"),
        str(BASE_DIR / "endoflife_date_processed.csv"),
        str(BASE_DIR / "parkplace_all_processed.csv"),
        str(BASE_DIR / "checkpoint_eosl.csv"),
        str(BASE_DIR / "dlink_eosl.csv"),
        str(BASE_DIR / "hpe_networking_eosl.csv"),
        str(BASE_DIR / "juniper_eosl.csv")
    ])
    
    total_records = 0
    
    # 2. Pre-load manual overrides IDs to avoid overwriting them
    try:
        manual_overrides = pd.read_sql("SELECT product_id, source FROM eosl WHERE is_manual_override = 1", conn)
        manual_set = set(zip(manual_overrides['product_id'].str.upper().str.strip(), manual_overrides['source']))
    except:
        manual_set = set()
    
    for file in csv_files:
        if not os.path.exists(file):
            print(f"Skipping {file}, file not found.")
            continue
            
        print(f"Loading {file} into SQLite...")
        chunksize = 10000
        for chunk in pd.read_csv(file, chunksize=chunksize, dtype=str):
            chunk.columns = chunk.columns.str.lower().str.strip()
            
            # Cisco specific handling
            if 'cisco' in file.lower():
                chunk['vendor'] = 'Cisco'
                if 'last_date_of_support' in chunk:
                    chunk['end_of_life'] = chunk['last_date_of_support']
                if 'end_of_sw_maintenance' in chunk:
                    chunk['end_of_support'] = chunk['end_of_sw_maintenance']
                if 'end_of_sale_date' in chunk and 'end_of_support' not in chunk:
                    chunk['end_of_support'] = chunk['end_of_sale_date']

            def get_asset_type(file_name, row):
                fn = file_name.lower()
                desc = str(row.get('description', '')).lower()
                pid = str(row.get('product_id', '')).lower()
                vendor = str(row.get('vendor', '')).lower()
                
                # 1. Physical Accessories/Parts (Priority)
                # Avoid "Linux Cluster Cable" being called OS, or "Software CD" being called Software
                hardware_keywords = ['cable', 'adapter', 'module', 'kit', 'fan', 'psu', 'power supply', 'tray', 'bezel', 'mounting', 'spare cd', 'cd-rom', 'dvd', 'physical media', 'hard drive', 'ssd', 'memory', 'dimm', 'transceiver', 'sfp', 'chassis', 'rack', 'rail']
                if any(x in desc or x in pid for x in hardware_keywords):
                    return 'Hardware'
                
                # 2. Software License / Subscription
                if any(x in desc for x in ['license', 'subscription', 'smartnet', 'support contract', 'care pack']):
                    return 'Software'

                # 3. Check for OS (Specific OS names)
                os_keywords = ['windows', 'ubuntu', 'macos', 'linux', 'debian', 'centos', 'rhel', 'red hat', 'suse', 'solaris', 'aix', 'hp-ux']
                if any(x in desc or x in pid for x in os_keywords):
                    return 'OS'
                
                # 4. Network Devices
                network_keywords = ['switch', 'router', 'access point', 'ap-', 'ap ', 'gateway', 'firewall', 'nexus', 'catalyst', 'wlan', 'controller', 'security appliance', 'load balancer', 'wireless']
                if any(x in desc or x in pid for x in network_keywords):
                    return 'Network Device'
                
                # 5. Servers
                server_keywords = ['server', 'thinksystem', 'proliant', 'poweredge', 'bladecenter', 'ucs ', 'u-server', 'tower server', 'rack server']
                if any(x in desc or x in pid for x in server_keywords):
                    return 'Server'
                
                # 6. Software/Driver
                if 'driver' in desc or 'firmware' in desc:
                    return 'Driver'
                if any(x in desc or x in pid for x in ['software', 'application', 'suite', '.exe', 'utility']):
                    return 'Software'

                # Fallbacks based on vendor/source
                if any(v in vendor for v in ['cisco', 'aruba', 'juniper', 'extreme', 'huawei', 'd-link', 'tplink', 'netgear']):
                    return 'Network Device'
                if any(v in vendor for v in ['microsoft', 'apple', 'canonical', 'red hat']):
                    return 'OS'
                if any(v in vendor for v in ['hp', 'lenovo', 'dell', 'ibm', 'fujitsu']):
                    if 'server' in fn: return 'Server'
                    return 'Hardware'
                
                if 'endoflife' in fn:
                    return 'Software'
                
                return 'Hardware'

            cols_to_keep = ['vendor', 'product_id', 'version', 'asset_type', 'description', 'end_of_support', 'end_of_life', 'status', 'source', 'source_type', 'notes', 'agents_affected']
            
            # create missing columns if any
            for col in cols_to_keep:
                if col not in chunk:
                    if col == 'source':
                        filename = os.path.basename(file).lower()
                        if 'cisco_eox' in filename: src = 'Cisco EOX API'
                        elif 'lenovo' in filename: src = 'Lenovo Support API'
                        elif 'hp_' in filename: src = 'HP Support Portal'
                        elif 'aruba' in filename: src = 'Aruba Support Portal'
                        elif 'huawei' in filename: src = 'Huawei EOX Portal'
                        elif 'extreme' in filename: src = 'Extreme Networks Portal'
                        elif 'dlink' in filename: src = 'D-Link Support Portal'
                        elif 'endoflife' in filename: src = 'endoflife.date API'
                        elif 'parkplace' in filename or 'dell' in filename: src = 'Park Place Technologies'
                        elif 'checkpoint' in filename: src = 'Check Point Lifecycle Policy'
                        elif 'hpe_networking' in filename: src = 'HPE Networking Support Portal'
                        elif 'juniper' in filename: src = 'Juniper Support Portal'
                        else: src = os.path.basename(file)
                        chunk[col] = src
                    elif col == 'source_type':
                        # Source Type Logic
                        source_val = chunk['source'].iloc[0] if 'source' in chunk else ''
                        # Explicit mapping based on common sources
                        source_lower = str(source_val).lower()
                        if any(kw in source_lower for kw in ['park place', 'endoflife.date']):
                            chunk[col] = 'Third Party'
                        else:
                            chunk[col] = 'First Party'
                    elif col == 'asset_type':
                        chunk['asset_type'] = chunk.apply(lambda r: get_asset_type(file, r), axis=1)
                    else:
                        chunk[col] = ''
            
            # Final check/overwrite for source_type to ensure consistency
            chunk['source_type'] = chunk['source'].apply(lambda s: 'Third Party' if any(x in str(s).lower() for x in ['park place', 'endoflife.date']) else 'First Party')
            # Final check for asset_type if somehow missed
            if 'asset_type' not in chunk:
                chunk['asset_type'] = chunk.apply(lambda r: get_asset_type(file, r), axis=1)
                    
            chunk = chunk[cols_to_keep] # reorder
            
            chunk.to_sql('eosl', conn, if_exists='append', index=False)
            total_records += len(chunk)

    # create indexes for fast search
    print("Creating indexes...")
    conn.execute("CREATE INDEX idx_vendor ON eosl(vendor)")
    conn.execute("CREATE INDEX idx_product_id ON eosl(product_id)")
    conn.execute("CREATE INDEX idx_status ON eosl(status)")
    conn.execute("CREATE INDEX idx_asset_type ON eosl(asset_type)")
    conn.execute("CREATE INDEX idx_description ON eosl(description)")
    
    conn.close()
    print(f"Success! Inserted {total_records} into {DB_PATH}.")

if __name__ == '__main__':
    main()
