# ServiceOps EOSL Platform

A unified platform for managing End-of-Software-Life (EOSL) and End-of-Life (EOL) data across multiple vendors (Cisco, HPE, Lenovo, Aruba, D-Link, Check Point, etc.). Features a robust automated scraping pipeline, manual data curation with override protection, and a modern Next.js management dashboard.

## 🚀 Key Features
- **Multi-Vendor Sync**: Automated scrapers for Cisco EOX, Juniper, Aruba, Check Point, Lenovo, Huawei, and more.
- **Manual Curation**: Human-curated records are protected from automated overwrites via a "Manual Override" (🔒) locking system.
- **Dynamic Search & Filtering**: Advanced filtering by Vendor, Source Type (First Party vs Third Party), Status, and Asset Type.
- **Real-time Stats**: Live dashboard counts for Active, Expiring, and Expired assets.
- **Fully Portabe**: Dynamic path resolution ensures the project runs in any directory (no hardcoded absolute paths).

## 🛠️ Tech Stack
- **Frontend**: Next.js 14, React 19, Tailwind CSS, Lucide Icons.
- **Backend**: Next.js API Routes (Node.js).
- **Database**: SQLite (via `better-sqlite3`).
- **Data Pipeline**: Python 3.10+, Playwright (Node/Python), Pandas.

## 📋 Prerequisites
- **Node.js**: v18.0.0 or higher.
- **Python**: v3.10.0 or higher.
- **Playwright**: Installed for JS/Python scrapers.

## ⚙️ Setup Guide

### 1. Clone & Install Dependencies
```bash
git clone <repo-url>
cd ServiceOps_EOSL
npm install
```

### 2. Configure Environment
Create a `.env` file in the root directory to store your credentials:
```env
# Cisco API Credentials (Needed for Cisco Sync)
CISCO_CLIENT_ID=your_client_id
CISCO_CLIENT_SECRET=your_client_secret
```

### 3. Initialize Data Pipeline (Python)
If you intend to run the scraping pipeline locally:
```bash
cd EOSL_data
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

### 4. Run the Application
```bash
# Start the development server
npm run dev

# For production
npm run build
npm start
```
The application will be accessible at `http://localhost:3000`.

## 📂 Project Structure
- `src/`: Application source code.
  - `app/api/`: Backend routes including sync logic and data management.
  - `components/`: React UI components.
- `EOSL_data/`: Data acquisition scripts and storage.
  - `scripts/`: Collection of vendor-specific scrapers and importer.
  - `processed/`: The master SQLite database (`eosl_master.sqlite`) is stored here.
  - `raw/`: Temporary raw download folder for JSON/HTML.
- `public/`: Static assets and icons.

## 🛡️ Safety & Deployment
- **No Absolute Paths**: All internal file access uses `process.cwd()` or `__file__` to resolve paths relative to the project root.
- **Data Protection**: Automated syncs perform a "Protected Merge" that never overwrites human-curated data marked with `is_manual_override = 1`.
