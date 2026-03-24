#!/usr/bin/env python3
"""
Alnahdi Transportation Company (NTC) - Complete Odoo 17 Demo Setup
==================================================================
Sets up the full NTC demo via XML-RPC on http://localhost:8071
Database: ntc_demo, Credentials: admin/admin

Covers: Company, Cost Centres, Customers, Vendors, Employees,
        Fleet, Spare Parts, Tyres, Warehouses, Stock, Routes,
        Purchase Orders, Sales Orders, Fleet Maintenance,
        Leave Types, HR Departments.
"""

import xmlrpc.client
from datetime import datetime, date

# ── Connection ──────────────────────────────────────────────────────────────
URL = "http://localhost:8071"
DB = "ntc_demo"
USER = "admin"
PASS = "admin"

common = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/common", allow_none=True)
models = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/object", allow_none=True)

uid = common.authenticate(DB, USER, PASS, {})
if not uid:
    raise RuntimeError("Authentication failed – check DB / credentials")
print(f"Authenticated as uid={uid}")


# ── Helpers ─────────────────────────────────────────────────────────────────
def x(model, method, *args, **kw):
    """Shortcut for execute_kw."""
    return models.execute_kw(DB, uid, PASS, model, method, *args, **kw)


def create(model, vals):
    """Create a record and always return a plain int id."""
    res = x(model, "create", [vals])
    if isinstance(res, list):
        return res[0]
    return res


def search(model, domain, **kw):
    return x(model, "search", [domain], kw)


def search_read(model, domain, fields, **kw):
    return x(model, "search_read", [domain], {"fields": fields, **kw})


def write(model, ids, vals):
    if not isinstance(ids, list):
        ids = [ids]
    return x(model, "write", [ids, vals])


def get_id(model, domain):
    """Return first matching id or False."""
    ids = search(model, domain, limit=1)
    return ids[0] if ids else False


def ensure_module(name):
    """Install a module if it is not installed yet."""
    mod = search_read("ir.module.module", [("name", "=", name)], ["state"], limit=1)
    if mod and mod[0]["state"] != "installed":
        try:
            x("ir.module.module", "button_immediate_install", [[mod[0]["id"]]])
            print(f"  Installed module: {name}")
        except Exception as e:
            print(f"  Could not install module {name}: {e}")
    elif mod:
        print(f"  Module already installed: {name}")
    else:
        print(f"  Module not found: {name}")


# ── Counters ────────────────────────────────────────────────────────────────
counts = {}


def inc(section, n=1):
    counts[section] = counts.get(section, 0) + n


# ============================================================================
# 0.  PRE-REQUISITES: Modules
# ============================================================================
print("\n=== 0. Checking / installing required modules ===")
for mod in ["sale_management", "purchase", "stock", "fleet", "hr",
            "hr_holidays", "account", "analytic"]:
    try:
        ensure_module(mod)
    except Exception as e:
        print(f"  Warning: {e}")

# ============================================================================
# 1.  LOOKUP COUNTRY & CURRENCY
# ============================================================================
print("\n=== 1. Country & Currency lookup ===")

sa_country_id = get_id("res.country", [("code", "=", "SA")])
print(f"  Saudi Arabia country id: {sa_country_id}")

# SAR currency – activate if needed
sar_id = get_id("res.currency", [("name", "=", "SAR")])
if not sar_id:
    sar_id = get_id("res.currency", [("name", "=", "SAR"), ("active", "=", False)])
    if sar_id:
        write("res.currency", sar_id, {"active": True})
        print("  Activated SAR currency")
if sar_id:
    print(f"  SAR currency id: {sar_id}")
else:
    print("  WARNING: SAR currency not found, will use default")

# ============================================================================
# 2.  COMPANY SETUP
# ============================================================================
print("\n=== 2. Company Setup ===")
try:
    company_id = get_id("res.company", [("id", ">", 0)])  # main company
    comp_vals = {
        "name": "Alnahdi Transportation Company (NTC)",
        "street": "Al-Khumra District",
        "city": "Jeddah",
        "zip": "21534",
        "country_id": sa_country_id,
        "vat": "300012345600003",
        "company_registry": "4030123456",
    }
    if sar_id:
        comp_vals["currency_id"] = sar_id
    write("res.company", company_id, comp_vals)
    print(f"  Updated company id={company_id}")

    # Update the admin partner too
    partner = search_read("res.company", [("id", "=", company_id)], ["partner_id"])
    if partner:
        partner_id = partner[0]["partner_id"]
        if isinstance(partner_id, (list, tuple)):
            partner_id = partner_id[0]
        write("res.partner", partner_id, comp_vals)
    inc("Company", 1)
except Exception as e:
    print(f"  ERROR: {e}")

# ============================================================================
# 3.  COST CENTRES (Analytic Accounts)
# ============================================================================
print("\n=== 3. Cost Centres (Analytic Accounts) ===")
cost_centres = {
    "NTC-OPS-FLT-JED": "Fleet Jeddah",
    "NTC-OPS-FLT-RIY": "Fleet Riyadh",
    "NTC-OPS-FLT-DAM": "Fleet Dammam",
    "NTC-MNT-WSH-JED": "Workshop Jeddah",
    "NTC-FIN": "Finance",
    "NTC-HR": "HR",
}
cc_ids = {}

try:
    # In Odoo 17 analytic accounts need a plan
    plan_id = get_id("account.analytic.plan", [])
    if not plan_id:
        plan_id = create("account.analytic.plan", {"name": "NTC Cost Centres"})
        print(f"  Created analytic plan id={plan_id}")

    for code, name in cost_centres.items():
        existing = get_id("account.analytic.account", [("name", "=", f"{code} – {name}")])
        if existing:
            cc_ids[code] = existing
            print(f"  Already exists: {code}")
        else:
            aid = create("account.analytic.account", {
                "name": f"{code} – {name}",
                "plan_id": plan_id,
                "company_id": company_id,
            })
            cc_ids[code] = aid
            print(f"  Created: {code} id={aid}")
            inc("Cost Centres")
except Exception as e:
    print(f"  ERROR: {e}")

# ============================================================================
# 4.  CUSTOMERS
# ============================================================================
print("\n=== 4. Customers ===")
customers_data = [
    {"ref": "CUST-001", "name": "Saudi Cement Co",        "industry": "Building Materials", "credit_limit": 500000,  "payment_term": 45, "city": "Riyadh"},
    {"ref": "CUST-002", "name": "Al-Marai Dairy",         "industry": "F&B",                "credit_limit": 750000,  "payment_term": 30, "city": "Riyadh"},
    {"ref": "CUST-003", "name": "SABIC Chemicals",        "industry": "Petrochemicals",     "credit_limit": 1200000, "payment_term": 60, "city": "Jubail"},
    {"ref": "CUST-004", "name": "Jarir Bookstore",        "industry": "Retail",             "credit_limit": 300000,  "payment_term": 30, "city": "Jeddah"},
    {"ref": "CUST-005", "name": "Aramco Supply",          "industry": "Oil & Gas",          "credit_limit": 2000000, "payment_term": 45, "city": "Dhahran"},
    {"ref": "CUST-006", "name": "Almarai Foods",          "industry": "Cold Chain",         "credit_limit": 900000,  "payment_term": 30, "city": "Jeddah"},
    {"ref": "CUST-007", "name": "Red Sea Terminal",       "industry": "Port",               "credit_limit": 400000,  "payment_term": 30, "city": "Jeddah"},
    {"ref": "CUST-008", "name": "Tasnee Industries",      "industry": "Manufacturing",      "credit_limit": 600000,  "payment_term": 45, "city": "Riyadh"},
]

# Build / cache payment terms
payment_term_cache = {}


def get_or_create_payment_term(days):
    if days in payment_term_cache:
        return payment_term_cache[days]
    name = f"Net {days}"
    pt_id = get_id("account.payment.term", [("name", "=", name)])
    if not pt_id:
        try:
            pt_id = create("account.payment.term", {
                "name": name,
                "line_ids": [(0, 0, {
                    "value": "balance",
                    "nb_days": days,
                })],
            })
            print(f"  Created payment term: {name} id={pt_id}")
        except Exception as e:
            print(f"  Could not create payment term {name}: {e}")
            pt_id = False
    payment_term_cache[days] = pt_id
    return pt_id


customer_ids = {}
for c in customers_data:
    try:
        existing = get_id("res.partner", [("ref", "=", c["ref"])])
        if existing:
            customer_ids[c["ref"]] = existing
            print(f"  Already exists: {c['ref']} {c['name']}")
            continue
        vals = {
            "name": c["name"],
            "ref": c["ref"],
            "is_company": True,
            "customer_rank": 1,
            "city": c["city"],
            "country_id": sa_country_id,
            "credit_limit": c["credit_limit"],
            "company_id": company_id,
        }
        pt = get_or_create_payment_term(c["payment_term"])
        if pt:
            vals["property_payment_term_id"] = pt
        cid = create("res.partner", vals)
        customer_ids[c["ref"]] = cid
        print(f"  Created: {c['ref']} {c['name']} id={cid}")
        inc("Customers")
    except Exception as e:
        print(f"  ERROR creating {c['ref']}: {e}")

# ============================================================================
# 5.  VENDORS
# ============================================================================
print("\n=== 5. Vendors ===")
vendors_data = [
    {"ref": "VEN-001", "name": "Jeddah Fuel Co",       "industry": "Fuel",           "payment_term": 15},
    {"ref": "VEN-002", "name": "Al-Rajhi Auto Parts",   "industry": "Parts",          "payment_term": 30},
    {"ref": "VEN-003", "name": "Gulf Tyre Dist",        "industry": "Tyres",          "payment_term": 30},
    {"ref": "VEN-004", "name": "Bridgestone KSA",       "industry": "Consignment",    "payment_term": 0},
    {"ref": "VEN-005", "name": "Al-Sharq Retread",      "industry": "Retreading",     "payment_term": 15},
    {"ref": "VEN-006", "name": "KSA Motors",            "industry": "External Maint", "payment_term": 30},
    {"ref": "VEN-007", "name": "Petromin Lube",         "industry": "Lubricants",     "payment_term": 30},
    {"ref": "VEN-008", "name": "Volvo Arabia",          "industry": "OEM Parts",      "payment_term": 45},
]

vendor_ids = {}
for v in vendors_data:
    try:
        existing = get_id("res.partner", [("ref", "=", v["ref"])])
        if existing:
            vendor_ids[v["ref"]] = existing
            print(f"  Already exists: {v['ref']} {v['name']}")
            continue
        vals = {
            "name": v["name"],
            "ref": v["ref"],
            "is_company": True,
            "supplier_rank": 1,
            "country_id": sa_country_id,
            "company_id": company_id,
        }
        if v["payment_term"] > 0:
            pt = get_or_create_payment_term(v["payment_term"])
            if pt:
                vals["property_supplier_payment_term_id"] = pt
        vid = create("res.partner", vals)
        vendor_ids[v["ref"]] = vid
        print(f"  Created: {v['ref']} {v['name']} id={vid}")
        inc("Vendors")
    except Exception as e:
        print(f"  ERROR creating {v['ref']}: {e}")

# ============================================================================
# 6.  HR DEPARTMENTS
# ============================================================================
print("\n=== 6. HR Departments ===")
departments = ["Transportation", "Maintenance", "Finance", "HR", "Operations", "Procurement"]
dept_ids = {}
for dept_name in departments:
    try:
        existing = get_id("hr.department", [("name", "=", dept_name)])
        if existing:
            dept_ids[dept_name] = existing
            print(f"  Already exists: {dept_name}")
        else:
            did = create("hr.department", {"name": dept_name, "company_id": company_id})
            dept_ids[dept_name] = did
            print(f"  Created: {dept_name} id={did}")
            inc("Departments")
    except Exception as e:
        print(f"  ERROR creating dept {dept_name}: {e}")

# ============================================================================
# 7.  EMPLOYEES
# ============================================================================
print("\n=== 7. Employees ===")
employees_data = [
    {"ref": "EMP-001", "name": "Ahmed Al-Ghamdi",    "country": "SA", "dept": "Transportation", "job": "Sr Driver",       "grade": "G5", "basic": 7000,  "year": 2019},
    {"ref": "EMP-002", "name": "Khalid Al-Harbi",    "country": "SA", "dept": "Transportation", "job": "Driver",          "grade": "G4", "basic": 5500,  "year": 2021},
    {"ref": "EMP-003", "name": "Mohammed Raza",       "country": "PK", "dept": "Maintenance",    "job": "Lead Mechanic",   "grade": "G5", "basic": 6000,  "year": 2020},
    {"ref": "EMP-004", "name": "Faisal Al-Otaibi",   "country": "SA", "dept": "Finance",         "job": "Sr Accountant",   "grade": "G6", "basic": 9000,  "year": 2018},
    {"ref": "EMP-005", "name": "Ali Hassan",          "country": "EG", "dept": "Transportation", "job": "Driver",          "grade": "G3", "basic": 4500,  "year": 2022},
    {"ref": "EMP-006", "name": "Omar Al-Zahrani",    "country": "SA", "dept": "Operations",      "job": "Dispatcher",      "grade": "G5", "basic": 7500,  "year": 2020},
    {"ref": "EMP-007", "name": "Tariq Al-Shehri",    "country": "SA", "dept": "HR",              "job": "HR Officer",      "grade": "G5", "basic": 7000,  "year": 2021},
    {"ref": "EMP-008", "name": "Yusuf Rahman",        "country": "IN", "dept": "Maintenance",    "job": "Tyre Tech",       "grade": "G3", "basic": 4000,  "year": 2023},
    {"ref": "EMP-009", "name": "Saeed Al-Qahtani",   "country": "SA", "dept": "Procurement",     "job": "Officer",         "grade": "G5", "basic": 7000,  "year": 2019},
    {"ref": "EMP-010", "name": "Nawaf Al-Dosari",    "country": "SA", "dept": "Operations",      "job": "Ops Manager",     "grade": "G8", "basic": 14000, "year": 2017},
]

# Cache country ids
country_cache = {}


def get_country(code):
    if code in country_cache:
        return country_cache[code]
    cid = get_id("res.country", [("code", "=", code)])
    country_cache[code] = cid
    return cid


# Cache job titles
job_cache = {}


def get_or_create_job(title):
    if title in job_cache:
        return job_cache[title]
    jid = get_id("hr.job", [("name", "=", title)])
    if not jid:
        jid = create("hr.job", {"name": title, "company_id": company_id})
    job_cache[title] = jid
    return jid


employee_ids = {}
employee_partner_ids = {}  # for fleet driver linking

for emp in employees_data:
    try:
        # Check by name (hr.employee may not have 'ref' field exposed easily)
        existing = search_read("hr.employee", [("name", "=", emp["name"])], ["id", "work_contact_id"], limit=1)
        if existing:
            employee_ids[emp["ref"]] = existing[0]["id"]
            # Try to get partner
            if existing[0].get("work_contact_id"):
                pid = existing[0]["work_contact_id"]
                if isinstance(pid, (list, tuple)):
                    pid = pid[0]
                employee_partner_ids[emp["ref"]] = pid
            print(f"  Already exists: {emp['ref']} {emp['name']}")
            continue

        country_id = get_country(emp["country"])
        dept_id = dept_ids.get(emp["dept"], False)
        job_id = get_or_create_job(emp["job"])

        vals = {
            "name": emp["name"],
            "company_id": company_id,
            "department_id": dept_id,
            "job_id": job_id,
            "job_title": f"{emp['grade']} – {emp['job']}",
        }
        if country_id:
            vals["country_id"] = country_id

        eid = create("hr.employee", vals)
        employee_ids[emp["ref"]] = eid
        print(f"  Created: {emp['ref']} {emp['name']} id={eid}")
        inc("Employees")

        # Retrieve the related partner for fleet driver linking
        try:
            emp_rec = search_read("hr.employee", [("id", "=", eid)], ["work_contact_id"], limit=1)
            if emp_rec and emp_rec[0].get("work_contact_id"):
                pid = emp_rec[0]["work_contact_id"]
                if isinstance(pid, (list, tuple)):
                    pid = pid[0]
                employee_partner_ids[emp["ref"]] = pid
        except Exception:
            pass

    except Exception as e:
        print(f"  ERROR creating {emp['ref']}: {e}")

# ============================================================================
# 8.  FLEET – Brands, Models, Vehicles
# ============================================================================
print("\n=== 8. Fleet Setup ===")

# 8a. Brands
brands_needed = ["Volvo", "MAN", "Scania"]
brand_ids = {}
for bname in brands_needed:
    try:
        existing = get_id("fleet.vehicle.model.brand", [("name", "=", bname)])
        if existing:
            brand_ids[bname] = existing
            print(f"  Brand exists: {bname}")
        else:
            bid = create("fleet.vehicle.model.brand", {"name": bname})
            brand_ids[bname] = bid
            print(f"  Brand created: {bname} id={bid}")
            inc("Fleet Brands")
    except Exception as e:
        print(f"  ERROR brand {bname}: {e}")

# 8b. Models
fleet_models_data = [
    ("Volvo FH 460",    "Volvo"),
    ("Volvo FM 380",    "Volvo"),
    ("MAN TGS 33.440",  "MAN"),
    ("Scania R450",     "Scania"),
    ("Volvo FH 500",    "Volvo"),
    ("MAN TGX 18.440",  "MAN"),
]
fleet_model_ids = {}
for mname, bname in fleet_models_data:
    try:
        bid = brand_ids.get(bname, False)
        existing = get_id("fleet.vehicle.model", [("name", "=", mname)])
        if existing:
            fleet_model_ids[mname] = existing
            print(f"  Model exists: {mname}")
        else:
            mid = create("fleet.vehicle.model", {"name": mname, "brand_id": bid})
            fleet_model_ids[mname] = mid
            print(f"  Model created: {mname} id={mid}")
            inc("Fleet Models")
    except Exception as e:
        print(f"  ERROR model {mname}: {e}")

# 8c. Vehicles
trucks_data = [
    {"ref": "TRK-001", "model": "Volvo FH 460",   "axle": "6x4", "year": 2022, "odo": 142000, "city": "Jeddah",  "state": "active",  "driver": "EMP-001"},
    {"ref": "TRK-002", "model": "Volvo FH 460",   "axle": "6x4", "year": 2022, "odo": 138000, "city": "Jeddah",  "state": "active",  "driver": "EMP-002"},
    {"ref": "TRK-003", "model": "Volvo FM 380",   "axle": "4x2", "year": 2021, "odo": 187000, "city": "Riyadh",  "state": "active",  "driver": "EMP-005"},
    {"ref": "TRK-004", "model": "MAN TGS 33.440", "axle": "6x4", "year": 2023, "odo": 89000,  "city": "Jeddah",  "state": "active",  "driver": None},
    {"ref": "TRK-005", "model": "Scania R450",    "axle": "6x2", "year": 2020, "odo": 216000, "city": "Dammam",  "state": "active",  "driver": None},
    {"ref": "TRK-006", "model": "Volvo FH 500",   "axle": "6x4", "year": 2024, "odo": 45000,  "city": "Jeddah",  "state": "active",  "driver": None},
    {"ref": "TRK-007", "model": "MAN TGX 18.440", "axle": "4x2", "year": 2021, "odo": 199000, "city": "Riyadh",  "state": "active",  "driver": None},
    {"ref": "TRK-008", "model": "Volvo FH 460",   "axle": "6x4", "year": 2023, "odo": 72000,  "city": "Jeddah",  "state": "active",  "driver": None},
]

vehicle_ids = {}
for trk in trucks_data:
    try:
        existing = get_id("fleet.vehicle", [("license_plate", "=", trk["ref"])])
        if existing:
            vehicle_ids[trk["ref"]] = existing
            print(f"  Vehicle exists: {trk['ref']}")
            continue

        model_id = fleet_model_ids.get(trk["model"], False)
        vals = {
            "model_id": model_id,
            "license_plate": trk["ref"],
            "model_year": str(trk["year"]),
            "company_id": company_id,
        }

        # Assign driver if available
        if trk["driver"] and trk["driver"] in employee_ids:
            vals["driver_employee_id"] = employee_ids[trk["driver"]]
            # Also try driver_id (partner)
            if trk["driver"] in employee_partner_ids:
                vals["driver_id"] = employee_partner_ids[trk["driver"]]

        try:
            vals["state_id"] = False  # will set via tag/description
        except Exception:
            pass

        vid = create("fleet.vehicle", vals)
        vehicle_ids[trk["ref"]] = vid
        print(f"  Created vehicle: {trk['ref']} ({trk['model']}) id={vid}")
        inc("Fleet Vehicles")

        # Set odometer via fleet.vehicle.odometer
        try:
            create("fleet.vehicle.odometer", {
                "vehicle_id": vid,
                "value": trk["odo"],
                "date": date.today().isoformat(),
            })
        except Exception as e:
            print(f"    Could not set odometer for {trk['ref']}: {e}")

    except Exception as e:
        print(f"  ERROR creating vehicle {trk['ref']}: {e}")

# ============================================================================
# 9.  PRODUCTS – Spare Parts
# ============================================================================
print("\n=== 9. Spare Parts ===")

# Get or create product category for spare parts
spare_cat_id = get_id("product.category", [("name", "=", "Spare Parts")])
if not spare_cat_id:
    try:
        spare_cat_id = create("product.category", {"name": "Spare Parts"})
    except Exception:
        spare_cat_id = False

spare_parts = [
    {"ref": "SPR-OIL-001", "name": "Engine Oil 15W40 20L", "min_qty": 5,  "reorder": 8,  "cost": 280.0},
    {"ref": "SPR-FLT-001", "name": "Oil Filter Volvo",     "min_qty": 10, "reorder": 15, "cost": 85.0},
    {"ref": "SPR-FLT-002", "name": "Air Filter Volvo",     "min_qty": 5,  "reorder": 10, "cost": 145.0},
    {"ref": "SPR-BRK-001", "name": "Brake Pad Set",        "min_qty": 10, "reorder": 15, "cost": 320.0},
    {"ref": "SPR-BAT-001", "name": "Battery 12V",          "min_qty": 4,  "reorder": 6,  "cost": 650.0},
    {"ref": "CON-DSL-001", "name": "Diesel (per litre)",   "min_qty": 5000, "reorder": 8000, "cost": 1.00},
]

product_ids = {}  # ref -> product.product id
product_tmpl_ids = {}  # ref -> product.template id

for sp in spare_parts:
    try:
        existing = search_read("product.product", [("default_code", "=", sp["ref"])], ["id", "product_tmpl_id"], limit=1)
        if existing:
            product_ids[sp["ref"]] = existing[0]["id"]
            tmpl = existing[0]["product_tmpl_id"]
            product_tmpl_ids[sp["ref"]] = tmpl[0] if isinstance(tmpl, (list, tuple)) else tmpl
            print(f"  Already exists: {sp['ref']}")
            continue

        vals = {
            "name": sp["name"],
            "default_code": sp["ref"],
            "detailed_type": "product",
            "standard_price": sp["cost"],
            "list_price": sp["cost"] * 1.3,  # 30% markup
            "company_id": company_id,
        }
        if spare_cat_id:
            vals["categ_id"] = spare_cat_id

        pid = create("product.product", vals)
        product_ids[sp["ref"]] = pid
        print(f"  Created: {sp['ref']} {sp['name']} id={pid}")
        inc("Spare Parts")

        # Get template id for reorder rules
        try:
            prec = search_read("product.product", [("id", "=", pid)], ["product_tmpl_id"], limit=1)
            if prec:
                tmpl = prec[0]["product_tmpl_id"]
                product_tmpl_ids[sp["ref"]] = tmpl[0] if isinstance(tmpl, (list, tuple)) else tmpl
        except Exception:
            pass

    except Exception as e:
        print(f"  ERROR creating {sp['ref']}: {e}")

# ============================================================================
# 10.  PRODUCTS – Tyres
# ============================================================================
print("\n=== 10. Tyres ===")

tyre_cat_id = get_id("product.category", [("name", "=", "Tyres")])
if not tyre_cat_id:
    try:
        tyre_cat_id = create("product.category", {"name": "Tyres"})
    except Exception:
        tyre_cat_id = False

tyres_data = [
    {"ref": "TYR-BRDG-R297", "name": "Bridgestone R297 315/80R22.5", "cost": 2400.0},
    {"ref": "TYR-MICH-XDE2", "name": "Michelin XDE2+ 315/80R22.5",  "cost": 2650.0},
    {"ref": "TYR-CONT-HDR2", "name": "Continental HDR2 315/80R22.5", "cost": 2200.0},
    {"ref": "TYR-BRDG-M729", "name": "Bridgestone M729 315/80R22.5", "cost": 2200.0},
]

for t in tyres_data:
    try:
        existing = search_read("product.product", [("default_code", "=", t["ref"])], ["id", "product_tmpl_id"], limit=1)
        if existing:
            product_ids[t["ref"]] = existing[0]["id"]
            tmpl = existing[0]["product_tmpl_id"]
            product_tmpl_ids[t["ref"]] = tmpl[0] if isinstance(tmpl, (list, tuple)) else tmpl
            print(f"  Already exists: {t['ref']}")
            continue

        vals = {
            "name": t["name"],
            "default_code": t["ref"],
            "detailed_type": "product",
            "tracking": "serial",
            "standard_price": t["cost"],
            "list_price": t["cost"] * 1.25,
            "company_id": company_id,
        }
        if tyre_cat_id:
            vals["categ_id"] = tyre_cat_id

        pid = create("product.product", vals)
        product_ids[t["ref"]] = pid
        print(f"  Created: {t['ref']} {t['name']} id={pid}")
        inc("Tyres")

        try:
            prec = search_read("product.product", [("id", "=", pid)], ["product_tmpl_id"], limit=1)
            if prec:
                tmpl = prec[0]["product_tmpl_id"]
                product_tmpl_ids[t["ref"]] = tmpl[0] if isinstance(tmpl, (list, tuple)) else tmpl
        except Exception:
            pass

    except Exception as e:
        print(f"  ERROR creating {t['ref']}: {e}")

# ============================================================================
# 11.  PRODUCTS – Routes (service products)
# ============================================================================
print("\n=== 11. Transport Routes (Service Products) ===")

route_cat_id = get_id("product.category", [("name", "=", "Transport Routes")])
if not route_cat_id:
    try:
        route_cat_id = create("product.category", {"name": "Transport Routes"})
    except Exception:
        route_cat_id = False

routes_data = [
    {"ref": "RT-001", "name": "Jeddah-Riyadh (950km FTL)",       "price": 4200.0},
    {"ref": "RT-002", "name": "Jeddah-Dammam (1350km FTL)",      "price": 5800.0},
    {"ref": "RT-003", "name": "Riyadh-Dammam (420km FTL)",       "price": 1900.0},
    {"ref": "RT-004", "name": "Jeddah-Madinah (420km FTL)",      "price": 1850.0},
    {"ref": "RT-005", "name": "Jeddah-Makkah (85km FTL)",        "price": 650.0},
    {"ref": "RT-006", "name": "Riyadh-Buraidah (350km FTL)",     "price": 1600.0},
    {"ref": "RT-007", "name": "Dammam-Jubail (95km FTL)",        "price": 700.0},
    {"ref": "RT-008", "name": "Jeddah-Jizan (680km FTL)",        "price": 3100.0},
]

route_ids = {}
for rt in routes_data:
    try:
        existing = search_read("product.product", [("default_code", "=", rt["ref"])], ["id", "product_tmpl_id"], limit=1)
        if existing:
            route_ids[rt["ref"]] = existing[0]["id"]
            tmpl = existing[0]["product_tmpl_id"]
            product_tmpl_ids[rt["ref"]] = tmpl[0] if isinstance(tmpl, (list, tuple)) else tmpl
            print(f"  Already exists: {rt['ref']}")
            continue

        vals = {
            "name": rt["name"],
            "default_code": rt["ref"],
            "detailed_type": "service",
            "list_price": rt["price"],
            "standard_price": rt["price"] * 0.7,
            "company_id": company_id,
        }
        if route_cat_id:
            vals["categ_id"] = route_cat_id

        pid = create("product.product", vals)
        route_ids[rt["ref"]] = pid
        print(f"  Created: {rt['ref']} {rt['name']} id={pid}")
        inc("Routes")

        try:
            prec = search_read("product.product", [("id", "=", pid)], ["product_tmpl_id"], limit=1)
            if prec:
                tmpl = prec[0]["product_tmpl_id"]
                product_tmpl_ids[rt["ref"]] = tmpl[0] if isinstance(tmpl, (list, tuple)) else tmpl
        except Exception:
            pass

    except Exception as e:
        print(f"  ERROR creating route {rt['ref']}: {e}")

# ============================================================================
# 12.  WAREHOUSES & LOCATIONS
# ============================================================================
print("\n=== 12. Warehouses & Locations ===")

# Get the main warehouse
main_wh = search_read("stock.warehouse", [("company_id", "=", company_id)], ["id", "lot_stock_id", "name"], limit=1)
main_wh_id = main_wh[0]["id"] if main_wh else False
main_stock_loc_id = False
if main_wh:
    loc = main_wh[0]["lot_stock_id"]
    main_stock_loc_id = loc[0] if isinstance(loc, (list, tuple)) else loc
    # Rename main warehouse
    try:
        write("stock.warehouse", main_wh_id, {"name": "WH-JED-MAIN", "code": "JED"})
        print(f"  Renamed main warehouse to WH-JED-MAIN")
    except Exception as e:
        print(f"  Could not rename main WH: {e}")

# Create sub-locations under main stock location
sub_locations = {
    "WH-JED-CONSIGN": "Jeddah Consignment Area",
    "WH-JED-QUARANTINE": "Jeddah Quarantine",
}
location_ids = {}
if main_stock_loc_id:
    location_ids["WH-JED-MAIN"] = main_stock_loc_id
    for code, lname in sub_locations.items():
        try:
            existing = get_id("stock.location", [("name", "=", lname), ("location_id", "=", main_stock_loc_id)])
            if existing:
                location_ids[code] = existing
                print(f"  Location exists: {code}")
            else:
                lid = create("stock.location", {
                    "name": lname,
                    "usage": "internal",
                    "location_id": main_stock_loc_id,
                    "company_id": company_id,
                })
                location_ids[code] = lid
                print(f"  Created location: {code} id={lid}")
                inc("Locations")
        except Exception as e:
            print(f"  ERROR location {code}: {e}")

# Satellite warehouses
satellite_wh = [
    {"name": "WH-RIY", "code": "RIY", "desc": "Riyadh Satellite Store"},
    {"name": "WH-DAM", "code": "DAM", "desc": "Dammam Satellite Store"},
]
for swh in satellite_wh:
    try:
        existing = search_read("stock.warehouse", [("code", "=", swh["code"])], ["id", "lot_stock_id"], limit=1)
        if existing:
            location_ids[swh["name"]] = existing[0]["lot_stock_id"][0] if isinstance(existing[0]["lot_stock_id"], (list, tuple)) else existing[0]["lot_stock_id"]
            print(f"  Warehouse exists: {swh['name']}")
        else:
            wid = create("stock.warehouse", {
                "name": swh["desc"],
                "code": swh["code"],
                "company_id": company_id,
            })
            wh_rec = search_read("stock.warehouse", [("id", "=", wid)], ["lot_stock_id"], limit=1)
            if wh_rec:
                loc = wh_rec[0]["lot_stock_id"]
                location_ids[swh["name"]] = loc[0] if isinstance(loc, (list, tuple)) else loc
            print(f"  Created warehouse: {swh['name']} id={wid}")
            inc("Warehouses")
    except Exception as e:
        print(f"  ERROR warehouse {swh['name']}: {e}")

# ============================================================================
# 13.  INITIAL STOCK (Inventory Adjustment at WH-JED-MAIN)
# ============================================================================
print("\n=== 13. Initial Stock ===")

initial_stock = {
    "SPR-OIL-001": 12,
    "SPR-FLT-001": 18,
    "SPR-FLT-002": 8,
    "SPR-BRK-001": 14,
    "SPR-BAT-001": 6,
    "CON-DSL-001": 8000,
}

if main_stock_loc_id:
    for ref, qty in initial_stock.items():
        try:
            pid = product_ids.get(ref)
            if not pid:
                print(f"  SKIP {ref}: product not found")
                continue

            # Use stock.quant to set inventory
            try:
                # Odoo 17 approach: use stock.quant action_apply_inventory or direct write
                existing_quant = get_id("stock.quant", [
                    ("product_id", "=", pid),
                    ("location_id", "=", main_stock_loc_id),
                ])
                if existing_quant:
                    write("stock.quant", existing_quant, {"inventory_quantity": qty})
                    # Apply inventory
                    try:
                        x("stock.quant", "action_apply_inventory", [[existing_quant]])
                    except Exception:
                        pass
                    print(f"  Updated stock: {ref} -> {qty}")
                else:
                    qid = create("stock.quant", {
                        "product_id": pid,
                        "location_id": main_stock_loc_id,
                        "inventory_quantity": qty,
                    })
                    try:
                        x("stock.quant", "action_apply_inventory", [[qid]])
                    except Exception:
                        pass
                    print(f"  Created stock: {ref} -> {qty}")
                inc("Stock Entries")
            except Exception as e:
                print(f"  Could not set stock for {ref}: {e}")
        except Exception as e:
            print(f"  ERROR stock {ref}: {e}")
else:
    print("  SKIP: No main stock location found")

# ============================================================================
# 14.  REORDER RULES
# ============================================================================
print("\n=== 14. Reorder Rules ===")
if main_stock_loc_id:
    for sp in spare_parts:
        try:
            pid = product_ids.get(sp["ref"])
            if not pid:
                continue
            # Check existing rule
            existing = get_id("stock.warehouse.orderpoint", [("product_id", "=", pid)])
            if existing:
                print(f"  Reorder rule exists for {sp['ref']}")
                continue

            create("stock.warehouse.orderpoint", {
                "product_id": pid,
                "warehouse_id": main_wh_id,
                "location_id": main_stock_loc_id,
                "product_min_qty": sp["min_qty"],
                "product_max_qty": sp["reorder"],
            })
            print(f"  Created reorder rule: {sp['ref']} min={sp['min_qty']} max={sp['reorder']}")
            inc("Reorder Rules")
        except Exception as e:
            print(f"  ERROR reorder {sp['ref']}: {e}")

# ============================================================================
# 15.  PURCHASE ORDERS
# ============================================================================
print("\n=== 15. Purchase Orders ===")

po_data = [
    {
        "vendor_ref": "VEN-001",
        "lines": [("CON-DSL-001", 5000, 1.00)],
    },
    {
        "vendor_ref": "VEN-002",
        "lines": [("SPR-FLT-001", 15, 85.0), ("SPR-BRK-001", 10, 320.0)],
    },
    {
        "vendor_ref": "VEN-003",
        "lines": [("TYR-BRDG-R297", 6, 2400.0)],
    },
    {
        "vendor_ref": "VEN-007",
        "lines": [("SPR-OIL-001", 10, 280.0)],
    },
    {
        "vendor_ref": "VEN-008",
        "lines": [("SPR-FLT-002", 10, 145.0)],
    },
    {
        "vendor_ref": "VEN-006",
        "lines": [("SPR-BAT-001", 5, 650.0)],
    },
]

po_ids = []
for po in po_data:
    try:
        partner_id = vendor_ids.get(po["vendor_ref"])
        if not partner_id:
            print(f"  SKIP PO for {po['vendor_ref']}: vendor not found")
            continue

        order_lines = []
        for ref, qty, price in po["lines"]:
            pid = product_ids.get(ref)
            if not pid:
                print(f"    SKIP line {ref}: product not found")
                continue
            order_lines.append((0, 0, {
                "product_id": pid,
                "product_qty": qty,
                "price_unit": price,
            }))

        if not order_lines:
            continue

        po_id = create("purchase.order", {
            "partner_id": partner_id,
            "company_id": company_id,
            "order_line": order_lines,
        })
        po_ids.append(po_id)
        print(f"  Created PO id={po_id} for {po['vendor_ref']}")
        inc("Purchase Orders")

        # Confirm the PO
        try:
            x("purchase.order", "button_confirm", [[po_id]])
            print(f"    Confirmed PO id={po_id}")
        except Exception as e:
            print(f"    Could not confirm PO {po_id}: {e}")

    except Exception as e:
        print(f"  ERROR PO for {po['vendor_ref']}: {e}")

# ============================================================================
# 16.  SALES ORDERS
# ============================================================================
print("\n=== 16. Sales Orders ===")

so_data = [
    {
        "customer_ref": "CUST-001",
        "lines": [("RT-001", 3, 4200.0)],
        "confirm": True,
        "desc": "Saudi Cement: 3x Jeddah-Riyadh",
    },
    {
        "customer_ref": "CUST-002",
        "lines": [("RT-001", 2, 4200.0), ("RT-005", 2, 650.0)],
        "confirm": True,
        "desc": "Al-Marai: 2x Jeddah-Riyadh + 2x Jeddah-Makkah",
    },
    {
        "customer_ref": "CUST-003",
        "lines": [("RT-002", 2, 5800.0), ("RT-007", 1, 700.0)],
        "confirm": True,
        "desc": "SABIC: 2x Jeddah-Dammam + 1x Dammam-Jubail",
    },
    {
        "customer_ref": "CUST-004",
        "lines": [("RT-005", 3, 650.0)],
        "confirm": False,
        "desc": "Jarir: 3x Jeddah-Makkah (quotation only)",
    },
    {
        "customer_ref": "CUST-005",
        "lines": [("RT-003", 2, 1900.0), ("RT-002", 1, 5800.0)],
        "confirm": False,
        "desc": "Aramco: 2x Riyadh-Dammam + 1x Jeddah-Dammam (quotation only)",
    },
]

so_ids = []
for so in so_data:
    try:
        partner_id = customer_ids.get(so["customer_ref"])
        if not partner_id:
            print(f"  SKIP SO for {so['customer_ref']}: customer not found")
            continue

        order_lines = []
        for ref, qty, price in so["lines"]:
            pid = route_ids.get(ref)
            if not pid:
                print(f"    SKIP line {ref}: route product not found")
                continue
            order_lines.append((0, 0, {
                "product_id": pid,
                "product_uom_qty": qty,
                "price_unit": price,
            }))

        if not order_lines:
            continue

        so_id = create("sale.order", {
            "partner_id": partner_id,
            "company_id": company_id,
            "order_line": order_lines,
        })
        so_ids.append(so_id)
        status = "quotation"
        inc("Sales Orders")

        if so["confirm"]:
            try:
                x("sale.order", "action_confirm", [[so_id]])
                status = "confirmed"
            except Exception as e:
                print(f"    Could not confirm SO {so_id}: {e}")

        print(f"  Created SO id={so_id} ({status}) – {so['desc']}")

    except Exception as e:
        print(f"  ERROR SO for {so['customer_ref']}: {e}")

# ============================================================================
# 17.  FLEET MAINTENANCE (Service Logs)
# ============================================================================
print("\n=== 17. Fleet Maintenance Records ===")

try:
    # Check if fleet.vehicle.log.services model exists
    test = search("fleet.vehicle.log.services", [], limit=0)

    service_type_id = get_id("fleet.service.type", [])
    if not service_type_id:
        try:
            service_type_id = create("fleet.service.type", {"name": "General Maintenance"})
        except Exception:
            service_type_id = False

    maintenance_data = [
        {"truck": "TRK-001", "desc": "Oil & Filter Change – 140K service", "date": "2025-12-15", "cost": 1200},
        {"truck": "TRK-002", "desc": "Brake Inspection & Pad Replacement", "date": "2026-01-10", "cost": 2500},
        {"truck": "TRK-003", "desc": "Full Service – 180K km", "date": "2025-11-20", "cost": 3800},
        {"truck": "TRK-005", "desc": "Tyre Rotation + Alignment", "date": "2026-02-05", "cost": 1800},
        {"truck": "TRK-007", "desc": "PM Due – Scheduled Service", "date": "2026-03-20", "cost": 4500},
        {"truck": "TRK-008", "desc": "Engine Diagnostic – In Workshop", "date": "2026-03-18", "cost": 800},
    ]

    for m in maintenance_data:
        try:
            vid = vehicle_ids.get(m["truck"])
            if not vid:
                print(f"  SKIP maintenance for {m['truck']}: vehicle not found")
                continue
            vals = {
                "vehicle_id": vid,
                "description": m["desc"],
                "date": m["date"],
                "amount": m["cost"],
            }
            if service_type_id:
                vals["service_type_id"] = service_type_id
            sid = create("fleet.vehicle.log.services", vals)
            print(f"  Created service log for {m['truck']}: {m['desc']} id={sid}")
            inc("Fleet Maintenance")
        except Exception as e:
            print(f"  ERROR maintenance {m['truck']}: {e}")

except Exception as e:
    print(f"  NOTE: fleet.vehicle.log.services not available or error: {e}")
    print("  Skipping fleet maintenance records.")

# ============================================================================
# 18.  LEAVE TYPES
# ============================================================================
print("\n=== 18. Leave Types ===")

leave_types = [
    {"name": "Annual Leave",    "days": 22, "color": 1},
    {"name": "Sick Leave",      "days": 30, "color": 2},
    {"name": "Emergency Leave", "days": 5,  "color": 3},
    {"name": "Hajj Leave",      "days": 15, "color": 4},
]

for lt in leave_types:
    try:
        existing = get_id("hr.leave.type", [("name", "=", lt["name"])])
        if existing:
            print(f"  Already exists: {lt['name']}")
            continue
        vals = {
            "name": lt["name"],
            "company_id": company_id,
            "color": lt["color"],
        }
        # Try to set allocation-related fields
        try:
            vals["requires_allocation"] = "yes"
        except Exception:
            pass

        lid = create("hr.leave.type", vals)
        print(f"  Created: {lt['name']} ({lt['days']} days) id={lid}")
        inc("Leave Types")
    except Exception as e:
        print(f"  ERROR leave type {lt['name']}: {e}")

# ============================================================================
# SUMMARY
# ============================================================================
print("\n" + "=" * 70)
print("  NTC DEMO SETUP – COMPLETE SUMMARY")
print("=" * 70)

summary_order = [
    "Company", "Cost Centres", "Departments", "Customers", "Vendors",
    "Employees", "Fleet Brands", "Fleet Models", "Fleet Vehicles",
    "Spare Parts", "Tyres", "Routes", "Locations", "Warehouses",
    "Stock Entries", "Reorder Rules", "Purchase Orders", "Sales Orders",
    "Fleet Maintenance", "Leave Types",
]

total = 0
for section in summary_order:
    n = counts.get(section, 0)
    total += n
    if n > 0:
        print(f"  {section:.<40s} {n:>4}")

print(f"  {'':.<40s} ----")
print(f"  {'TOTAL RECORDS CREATED':.<40s} {total:>4}")
print("=" * 70)
print("  Setup completed successfully!")
print(f"  URL: {URL}  DB: {DB}")
print("=" * 70)
