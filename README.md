# NTC Alnahdi Transportation — Odoo 17 ERP Demo

**Complete ERP Implementation for RFQ NTC-NG-00924**
Alnahdi Transportation Company, Jeddah, Kingdom of Saudi Arabia

---

## Quick Start

```bash
chmod +x install.sh
./install.sh
```

Open: **http://localhost:8071** | Login: `admin` / `admin`

## Company Profile

| Field | Value |
|-------|-------|
| Company | Alnahdi Transportation Company (NTC) |
| Location | Al-Khumra, Jeddah 21534, Saudi Arabia |
| Currency | SAR |
| VAT | 300012345600003 |
| CR | 4030123456 |
| Fleet | 50 trucks (8 in demo) |
| Employees | ~50 (10 in demo) |

## Modules Implemented

| Module | BRD Section | Records | Highlights |
|--------|------------|---------|------------|
| **Sales / TMS** | §3 | 5 SOs, 8 routes | Multi-route quotations, FTL pricing |
| **Purchase / Procurement** | §7 | 6 POs, 5 received | 3-way matching, vendor categories |
| **Inventory / SCM** | §6 | 3 warehouses, 18 products | Reorder rules, JED/RIY/DAM locations |
| **Fleet** | §8 | 8 trucks, 6 service logs, 8 contracts | Volvo/MAN/Scania, odometer tracking |
| **HR** | §4 | 10 employees, 6 departments | Saudi/expat, barcodes, grade structure |
| **Time Off** | §4.2 | 4 leave types, 10 allocations | Annual(22d), Sick(30d), Hajj(15d) |
| **Expenses** | §5.1 | 7 claims | Travel, meals, mileage |
| **Finance** | §5 | 3 AR invoices, 5 AP bills | SAR, cost centres, VAT |
| **Accounting** | §5 | 6 cost centres | Fleet-JED/RIY/DAM, Workshop, Fin, HR |
| **Tyres** | §9 | 4 products (serial-tracked) | Bridgestone, Michelin, Continental |

## Demo Data

### Customers (8)
Saudi Cement Co, Al-Marai Dairy, SABIC Chemicals, Jarir Bookstore, Aramco Supply, Almarai Foods, Red Sea Terminal, Tasnee Industries

### Vendors (8)
Jeddah Fuel Co, Al-Rajhi Auto Parts, Gulf Tyre Dist, Bridgestone KSA, Al-Sharq Retread, KSA Motors, Petromin Lube, Volvo Arabia

### Fleet (8 Trucks)
| ID | Make | Model | Year | KM | Location |
|----|------|-------|------|-----|----------|
| TRK-001 | Volvo | FH 460 | 2022 | 142K | Jeddah |
| TRK-002 | Volvo | FH 460 | 2022 | 138K | Jeddah |
| TRK-003 | Volvo | FM 380 | 2021 | 187K | Riyadh |
| TRK-004 | MAN | TGS 33.440 | 2023 | 89K | Jeddah |
| TRK-005 | Scania | R450 | 2020 | 216K | Dammam |
| TRK-006 | Volvo | FH 500 | 2024 | 45K | Jeddah |
| TRK-007 | MAN | TGX 18.440 | 2021 | 199K | Riyadh |
| TRK-008 | Volvo | FH 460 | 2023 | 72K | Jeddah |

### Routes (8)
Jeddah-Riyadh (950km), Jeddah-Dammam (1350km), Riyadh-Dammam (420km), Jeddah-Madinah (420km), Jeddah-Makkah (85km), Riyadh-Buraidah (350km), Dammam-Jubail (95km), Jeddah-Jizan (680km)

### Employees (10)
Saudi nationals + expat staff across Transportation, Maintenance, Finance, HR, Operations, Procurement departments

## File Structure

```
├── README.md
├── install.sh                           # One-click setup
├── odoo.conf                            # Config (port 8071)
├── setup_ntc.py                         # Master data setup
├── add_demo_transactions.py             # Transactions & enrichment
└── docs/
    ├── NTC_BRD_Complete_v3.docx         # Full BRD (230+ requirements)
    └── ERP_Demo_Scenarios_All_Modules.xlsx  # 44 demo scenarios
```

## Service Management

```bash
sudo systemctl start odoo-ntc
sudo systemctl stop odoo-ntc
sudo systemctl restart odoo-ntc
sudo systemctl status odoo-ntc
```

## Notes

- Port 8071 (isolated from other Odoo instances on 8069/8070)
- Database: `ntc_demo`, DB user: `ntc_odoo`
- Enterprise-only modules (Payroll engine, ZATCA e-invoicing, Quality) noted in BRD §12.3
- BRD covers 230+ requirements across 7 functional modules + 44 demo scenarios

---

*Prepared by TCB Infotech for Gemini Consulting & Services — NTC RFQ NTC-NG-00924*
