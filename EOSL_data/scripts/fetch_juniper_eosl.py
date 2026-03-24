import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
from pathlib import Path
import re
import datetime

# Config
BASE_URL = "https://support.juniper.net"
MAIN_EOL_URL = f"{BASE_URL}/support/eol/"
BASE_DIR = Path(__file__).resolve().parent.parent.parent
PROCESSED_DIR = BASE_DIR / "EOSL_data/processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36'
}

def get_soup(url):
    try:
        response = requests.get(url, headers=HEADERS, timeout=30)
        response.raise_for_status()
        return BeautifulSoup(response.text, 'html.parser')
    except Exception as e:
        print(f"Error fetching {url}: {e}", flush=True)
        return None

# Verified links from discovery (61 Hardware, 47 Software)
JUNIPER_LINKS = [
    {"url": "https://support.juniper.net/support/eol/product/acx_series/", "name": "ACX Series", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/ax_series/", "name": "AX Series", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/bx_series/", "name": "BX Series", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/bti_series/", "name": "BTI Series", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/c_series/", "name": "C Series", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/contrail/", "name": "Contrail Networking and Cloud", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/contrail_insights/", "name": "Contrail Insights", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/cso/", "name": "Contrail Service Orchestration (CSO)", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/corero_tdd/", "name": "Corero SmartWall", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/crpd/", "name": "cRPD (Containerized Route Protocol Daemon)", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/cse_series/", "name": "CSE Series", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/ctp_series/", "name": "CTP Series", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/ddos_secure_hw/", "name": "DDos Secure", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/dx_series/", "name": "DX Series", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/e_series/", "name": "E Series (E, ERX)", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/ex_series/", "name": "EX Series", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/j_series/", "name": "J Series", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/jatp/", "name": "JATP", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/jcs1200/", "name": "JCS1200", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/jrim_hw/", "name": "JRIM", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/juniper_ap_series/", "name": "Juniper Mist Access Points and Mist Edge", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/apstra/", "name": "Juniper Apstra", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/jcwp/", "name": "Juniper Cloud Workload Protection (JCWP)", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/junos_space_hw/", "name": "Junos Space Appliance", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/junos_space_csd/", "name": "Junos Space Connectivity Services Director", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/junos_space_platform/", "name": "Junos Space Platform", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/ln_series/", "name": "LN Series", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/m_series/", "name": "M Series (M, MX)", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/netrounds/", "name": "NetRounds", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/netscreen_idp_hw/", "name": "NetScreen IDP Platform", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/netscreen_hw/", "name": "NetScreen Security Products", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/nfx_series/", "name": "NFX Series", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/northstar/", "name": "NorthStar", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/nsm_hw/", "name": "NSM Hardware", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/ocx_series/", "name": "OCX Series", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/optics/", "name": "Optics", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/paragon_aa/", "name": "Paragon Active Assurance", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/paragon_automation/", "name": "Paragon Automation (Planner, Pathfinder, Insights)", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/paragon_solution/", "name": "Paragon Automation Solution", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/paragon_insights/", "name": "Paragon Insights (formerly Healthbot)", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/ptx_series/", "name": "PTX Series", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/route_reflectors/", "name": "Route Reflectors (JRR/vRR)", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/qfx_series/", "name": "QFX Series", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/sbr_hw/", "name": "SBR Appliance", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/sdwan/", "name": "SDWAN", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/sd_cloud/", "name": "Security Director Cloud", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/spotlight/", "name": "Spotlight Secure", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/src/", "name": "SRC", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/srx_series/", "name": "SRX Series", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/strm_jsa_series/", "name": "STRM /JSA Series", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/strm_series2/", "name": "STRM Series II", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/t_series/", "name": "T Series", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/tca_series/", "name": "TCA Series", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/tcx_series/", "name": "TCX Series", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/vf_series/", "name": "VF Series", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/vse_series/", "name": "VSE Series", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/vxa_series/", "name": "VXA Series", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/wandl/", "name": "WANDL IP/MPLSView", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/jwas_hw/", "name": "WebApp Secure Hardware (MWS)", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/wlan_series/", "name": "WLAN Series", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/product/wx_series/", "name": "WX Series", "type": "hardware"},
    {"url": "https://support.juniper.net/support/eol/software/bti/", "name": "BTI Software", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/bxos/", "name": "BXOS", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/ctpos/", "name": "Circuit-to-Packet (CTP) OS", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/contrail_insights/", "name": "Contrail Insights", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/contrail/", "name": "Contrail Networking", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/cso/", "name": "Contrail Service Orchestration", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/corero/", "name": "Corero SmartWall", "type": "software"},
    {"url": "https://support.juniper.net/software/eol/software/ddos_secure/", "name": "DDoS Secure", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/dxos/", "name": "DXOS", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/vgw/", "name": "Firely Host (vGW)", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/paragon_insights/", "name": "Healthbot (now Paragon Insights)", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/idp/", "name": "IDP", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/ive/", "name": "IVE OS (SSL VPN)", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/jatp/", "name": "Juniper Advanced Threat Prevention (JATP)", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/apstra/", "name": "Juniper Apstra", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/jcnr/", "name": "Juniper Cloud Native Router (JCNR)", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/juniper_paragon_automation/", "name": "Juniper Paragon Automation", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/jrim/", "name": "JRIM", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/jrd", "name": "Juniper Routing Director", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/junos/", "name": "Junos OS", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/junosevo/", "name": "Junos OS Evolved", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/jfe/", "name": "Junos Fusion Enterprise (JFE)", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/junoscope/", "name": "Junos Scope", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/junose/", "name": "JunosE", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/space/", "name": "Junos Space", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/space_apps/", "name": "Junos Space Management Applications", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/junosphere/", "name": "Junosphere", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/northstar/", "name": "NorthStar Controller", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/nmc-rx/", "name": "NMC-RX", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/nsm/", "name": "NSM", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/ns_remote/", "name": "NS-Remote", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/paragon_automation/", "name": "Paragon Automation (Pathfinder, Planner, Insights)", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/paragon_insights/", "name": "Paragon Insights (formerly Healthbot)", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/paragon_aa/", "name": "Routing Active Testing (formerly Paragon Active Assurance)", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/sbr_carrier/", "name": "SBR Carrier", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/screenos/", "name": "ScreenOS", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/servicenow/", "name": "Service Automation (AIS)", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/src-pe/", "name": "Session and Resource Control (SRC-PE)", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/ssr/", "name": "Session Smart Router (SSR)", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/strm_jsa/", "name": "STRM / JSA", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/screenos/", "name": "Universal Threat Management (UTM)", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/vf-os/", "name": "VF-OS", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/wandl/", "name": "WANDL", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/jwas/", "name": "WebApp Secure", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/wlan/", "name": "WLAN", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/wxcms/", "name": "WX CMS", "type": "software"},
    {"url": "https://support.juniper.net/support/eol/software/wxos/", "name": "WXOS & JWOS", "type": "software"}
]

def parse_date(date_str):
    if not date_str or date_str.lower() in ['n/a', 'tbd', 'none', '-', 'refer to', 'refer']:
        return ""
    # MM/DD/YYYY -> YYYY-MM-DD
    try:
        match = re.search(r'(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})', date_str)
        if match:
            m, d, y = match.groups()
            if len(y) == 2: y = "20" + y
            return f"{y}-{int(m):02d}-{int(d):02d}"
    except:
        pass
    return date_str.strip()

def scrape_juniper_eol():
    print(f"Starting Juniper EOL scrape for {len(JUNIPER_LINKS)} series.", flush=True)
    all_records = []

    for i, item in enumerate(JUNIPER_LINKS):
        url = item['url']
        series_name = item['name']
        series_type = item['type']
        
        print(f"[{i+1}/{len(JUNIPER_LINKS)}] Scraping {series_name} ({series_type})", flush=True)
        response = requests.get(url, headers=HEADERS, timeout=30)
        if response.status_code != 200:
            print(f"  Failed to fetch {url}: {response.status_code}", flush=True)
            continue
            
        page_text = response.text
        # Extract tables from JS htmlContent properties (can be "htmlContent":' or htmlContent:' )
        # Using a non-greedy catch-all inside the quotes
        payload_list = re.findall(r'htmlContent["\']?\s*:\s*\'(.*?)\'(?:\s*[,}])', page_text, re.DOTALL)
        
        table_html_list = []
        for payload in payload_list:
            if '<table' in payload:
                table_html_list.append(payload)
        
        # Fallback to direct HTML search
        if not table_html_list:
            soup = BeautifulSoup(page_text, 'html.parser')
            table_html_list = [str(t) for t in soup.find_all('table')]

        if not table_html_list:
            print(f"  No tables found on {url}", flush=True)
            continue

        for table_html in table_html_list:
            sublog_soup = BeautifulSoup(table_html, 'html.parser')
            rows = sublog_soup.find_all('tr')
            if not rows: continue
            
            headers = [th.text.strip().lower() for th in rows[0].find_all(['th', 'td'])]
            
            col_map = {}
            for idx, h in enumerate(headers):
                if any(x in h for x in ['sku description', 'product', 'release version', 'p/n']): col_map['product'] = idx
                elif 'eol announced' in h: col_map['announced'] = idx
                elif 'end of support' in h: col_map['eos'] = idx
                elif 'last order' in h: col_map['last_order'] = idx

            if 'product' not in col_map: continue

            for row in rows[1:]:
                cols = [td.get_text(separator=" ").strip() for td in row.find_all('td')]
                if len(cols) <= max(col_map.values()): continue

                raw_products = cols[col_map['product']]
                # Improved splitting for SKUs. Juniper often has list in one cell.
                # Use common delimiters: comma, semicolon, newline, slash
                product_list = [p.strip() for p in re.split(r'[;,/\n]', raw_products) if p.strip()]
                
                eos = cols[col_map['eos']] if 'eos' in col_map else ""
                
                for p in product_list:
                    # Filter out noise like "Note:" or "Summary"
                    if len(p) < 2 or "note:" in p.lower(): continue
                    
                    all_records.append({
                        'vendor': 'Juniper',
                        'product_id': p,
                        'product_family': series_name,
                        'description': f"{p} ({series_name} - {series_type.capitalize()})",
                        'end_of_support': parse_date(eos),
                        'end_of_life': parse_date(eos),
                        'status': 'unknown',
                        'source': 'Juniper Support Portal',
                        'source_type': 'First Party'
                    })
        
        time.sleep(0.5)

    df = pd.DataFrame(all_records)
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = PROCESSED_DIR / f"juniper_eosl_processed_{timestamp}.csv"
    # Deduplicate within Juniper
    df = df.drop_duplicates(subset=['product_id', 'description'])
    df.to_csv(output_path, index=False)
    print(f"Successfully saved {len(df)} records to {output_path}", flush=True)

if __name__ == "__main__":
    scrape_juniper_eol()
