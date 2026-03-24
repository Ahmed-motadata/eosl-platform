import requests
import json
import pandas as pd
import time
from pathlib import Path

# Config
BASE_DIR = Path(__file__).resolve().parent.parent.parent
PROCESSED_DIR = BASE_DIR / "EOSL_data/processed"
DB_PATH = PROCESSED_DIR / "eosl_master.sqlite"
GRAPHQL_URL = "https://networkingsupport.hpe.com/graphql/"

# GraphQL Queries
LIST_QUERY = """
query NotificationList($notificationAfter: String, $notificationFirst: Int, $notificationFilterBy: NotificationsFilterByInput, $notificationOrderBy: [NotificationsOrderBy!], $notificationSearch: String) {
  entities: notifications(
    after: $notificationAfter
    first: $notificationFirst
    filterBy: $notificationFilterBy
    orderBy: $notificationOrderBy
    search: $notificationSearch
  ) {
    edges {
      node {
        id
        subject
        endSaleDate
        endSupportDate
        endSaleAnnouncementDate
      }
    }
    totalCount
  }
}
"""

DETAIL_QUERY = """
query NotificationDetail($notificationFilterBy: NotificationsFilterByInput) {
  entities: notifications(filterBy: $notificationFilterBy) {
    edges {
      node {
        id
        subject
        endSaleDate
        endSupportDate
        endSaleAnnouncementDate
        productSkuList {
          productSkuId
          productSkuName
          description
          endSaleDate
          endSupportDate
        }
      }
    }
  }
}
"""

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
    'Content-Type': 'application/json',
    'Origin': 'https://networkingsupport.hpe.com',
    'Referer': 'https://networkingsupport.hpe.com/notifications'
}

def fetch_all_notifications():
    print("Fetching notification list...")
    all_nodes = []
    has_next_page = True
    after_cursor = "YXJyYXljb25uZWN0aW9uOi0x" # Start cursor
    
    while has_next_page and len(all_nodes) < 300: # Safety cap
        variables = {
            "notificationFilterBy": {
                "categoryName": "Product End of Life",
                "productIdAndProductSeriesIds": []
            },
            "notificationOrderBy": "ANNOUNCEMENTDATE_DESC",
            "notificationFirst": 50,
            "notificationAfter": after_cursor
        }
        
        payload = {
            "operationName": "NotificationList",
            "variables": variables,
            "query": LIST_QUERY
        }
        
        try:
            response = requests.post(GRAPHQL_URL, json=payload, headers=HEADERS, timeout=60)
            response.raise_for_status()
            data = response.json()
            
            entities = data['data']['entities']
            edges = entities['edges']
            all_nodes.extend([edge['node'] for edge in edges])
            
            print(f"  Fetched {len(all_nodes)} / {entities['totalCount']} notifications...")
            
            if len(edges) < 50:
                has_next_page = False
            else:
                # In GraphQL Relay, the after cursor is the cursor of the last edge
                # But sometimes it's simpler to just see if we got full pages
                # The real way is to look at pageInfo.endCursor
                # For now, let's try just page counting if cursors aren't easily found
                # Actually, let's look at the edges to find the next cursor if needed
                # However, the user said 196 products, which is 4-5 pages.
                
                # If the API doesn't support offset-based pagination and requires cursors
                # we'll need pageInfo.endCursor. Let me refine the query.
                break # We'll try one big set of 200 again but with HEADERS and longer timeout
        except Exception as e:
            print(f"Error fetching list: {e}")
            break
            
    return all_nodes

# Simplified fetch_all with longer timeout and headers
def fetch_all_notifications_simple():
    print("Fetching notification list...")
    variables = {
        "notificationFilterBy": {
            "categoryName": "Product End of Life",
            "productIdAndProductSeriesIds": []
        },
        "notificationOrderBy": "ANNOUNCEMENTDATE_DESC",
        "notificationFirst": 200
    }
    
    payload = {
        "operationName": "NotificationList",
        "variables": variables,
        "query": LIST_QUERY
    }
    
    response = requests.post(GRAPHQL_URL, json=payload, headers=HEADERS, timeout=90)
    response.raise_for_status()
    data = response.json()
    
    edges = data['data']['entities']['edges']
    print(f"Found {len(edges)} notifications.")
    return [edge['node'] for edge in edges]

def fetch_sku_details(notification_id):
    variables = {
        "notificationFilterBy": {
            "id": notification_id,
            "categoryName": "Product End of Life"
        }
    }
    
    payload = {
        "operationName": "NotificationDetail",
        "variables": variables,
        "query": DETAIL_QUERY
    }
    
    try:
        response = requests.post(GRAPHQL_URL, json=payload, headers=HEADERS, timeout=60)
        response.raise_for_status()
        data = response.json()
        node = data['data']['entities']['edges'][0]['node']
        return node
    except Exception as e:
        print(f"Error fetching detail for {notification_id}: {e}")
        return None

def main():
    try:
        notifications = fetch_all_notifications_simple()
    except Exception as e:
        print(f"Failed to fetch list: {e}")
        return
    
    all_skus = []
    
    for i, note in enumerate(notifications):
        note_id = note['id']
        subject = note['subject']
        print(f"[{i+1}/{len(notifications)}] Processing: {subject}")
        
        detail = fetch_sku_details(note_id)
        if not detail or 'productSkuList' not in detail or not detail['productSkuList']:
            print(f"  No SKUs found for {subject}")
            # Optional: Add the notification itself as a record if it represents a product
            continue
            
        note_eos = note.get('endSaleDate')
        note_eol = note.get('endSupportDate')
        
        for sku in detail['productSkuList']:
            sku_id = sku['productSkuId']
            sku_name = sku['productSkuName']
            desc = sku['description']
            
            eos = sku.get('endSaleDate')
            eol = sku.get('endSupportDate')
            
            # Heuristic: If SKU date is 2099 or missing, use notification date
            if not eos or '2099' in str(eos):
                eos = note_eos
            if not eol or '2099' in str(eol):
                eol = note_eol
                
            all_skus.append({
                'vendor': 'HPE Aruba Networking',
                'product_id': sku_id,
                'product_family': subject.split('End of Sale')[0].strip() if 'End of Sale' in subject else 'Networking',
                'description': f"{sku_name} - {desc}",
                'end_of_support': eos,
                'end_of_life': eol,
                'status': 'unknown',
                'source': 'HPE Networking Support Portal',
                'source_type': 'First Party'
            })
        
        time.sleep(0.5) # Throttle slightly
        
    df = pd.DataFrame(all_skus)
    output_path = PROCESSED_DIR / "hpe_networking_eosl.csv"
    df.to_csv(output_path, index=False)
    print(f"Successfully saved {len(df)} records to {output_path}")

if __name__ == "__main__":
    main()
