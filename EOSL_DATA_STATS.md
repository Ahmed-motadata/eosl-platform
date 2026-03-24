# 📊 EOSL Data Summary & Statistics Report
**Last Updated**: March 17, 2026

This document provides a technical overview of the EOSL (End of Service/Life) data currently managed within the ServiceOps platform. It is intended for project handover to the incoming development team.

## 📈 High-Level Statistics

| Metric | Value |
| :--- | :--- |
| **Total EOSL Records** | 316,959 |
| **Unique Vendors** | 50 |
| **Data Sources** | 17 |
| **Support Statuses** | Active, Expiring, Expired |

---

## 🏷️ Asset Type Distribution
The following counts provide a breakdown of how our assets are currently classified by the ingestion engine.

| Asset Type | Record Count | Description |
| :--- | :---: | :--- |
| **Network Device** | 226,100 | Routers, Switches, Firewalls, WAPs (Majority Cisco/Aruba/Juniper) |
| **Hardware** | 49,070 | Physical components (Cables, Fans, PSUs, Hard Drives) |
| **Software** | 31,582 | Application suites, UI licenses, and management tools |
| **Server** | 6,945 | Rack/Blade servers (HPE ProLiant, Lenovo ThinkSystem) |
| **OS** | 2,426 | Operating Systems (Windows, Linux, macOS, etc.) |
| **Driver** | 836 | Firmware and system drivers |

---

## 🏢 Complete Vendor List (50 Vendors)
Our data covers 50 major technology vendors across networking, compute, storage, and software.

| # | Vendor Name | | # | Vendor Name | | # | Vendor Name |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | Aerohive Networks | | 18 | H3C | | 35 | Nvidia |
| 2 | Arista Networks | | 19 | HP | | 36 | Oracle |
| 3 | Aruba | | 20 | HPE | | 37 | Overland Tandberg |
| 4 | Brocade Eosl | | 21 | HPE Aruba Networking | | 38 | Palo Alto Networks |
| 5 | Bull | | 22 | Hitachi | | 39 | Qnap |
| 6 | Centos | | 23 | Huawei | | 40 | Quantum |
| 7 | Check Point | | 24 | IBM | | 41 | Red Hat |
| 8 | Cisco | | 25 | IBM Os | | 42 | Riverbed |
| 9 | D-Link | | 26 | Inspur Power Systems | | 43 | Ruckus Networks |
| 10 | Debian | | 27 | Juniper | | 44 | Software |
| 11 | Dell | | 28 | Lenovo | | 45 | Sun Oracle |
| 12 | Dell EMC | | 29 | Linux Mint | | 46 | Suse |
| 13 | EMC | | 30 | Microsoft | | 47 | Ubuntu |
| 14 | Extreme Networks | | 31 | Nec | | 48 | Veeam |
| 15 | F5 Networks | | 32 | Netapp | | 49 | Veritas |
| 16 | Fortinet | | 33 | Nexsan | | 50 | Vmware |
| 17 | Fujitsu | | 34 | Nutanix | | | |

---

## 🌐 Data Sources & Trust Levels
We classify data into **First Party** and **Third Party** sources.

### Source Type Statistics
- **First Party Data**: 305,384 records (96.3%)
- **Third Party Data**: 11,575 records (3.7%)

### Active Source List (Partial)

| Source Name | Type | Coverage |
| :--- | :--- | :--- |
| **Cisco EOX API** | First Party | Direct vendor API integration |
| **HP Support Portal** | First Party | Scraped hardware definitions |
| **Lenovo Support API** | First Party | Direct vendor API integration |
| **Aruba Support Portal** | First Party | Vendor official support pages |
| **endoflife.date API** | Third Party | Aggregated OS and Software data |
| **Park Place Technologies** | Third Party | Multi-vendor aggregated data |
| **Juniper Support Portal** | First Party | Official lifecycle policy data |
| **Huawei EOX Portal** | First Party | Vendor official bulletins |

---
