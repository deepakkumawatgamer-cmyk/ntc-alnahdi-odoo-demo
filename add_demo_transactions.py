#!/usr/bin/env python3
"""
NTC — Add rich demo transactions across all modules
Ensures every module view has visible data for the client demo.
"""
import xmlrpc.client

URL = 'http://localhost:8071'
DB = 'ntc_demo'
m = xmlrpc.client.ServerProxy(f'{URL}/xmlrpc/2/object', allow_none=True)
c = xmlrpc.client.ServerProxy(f'{URL}/xmlrpc/2/common', allow_none=True)
uid = c.authenticate(DB, 'admin', 'admin', {})
print(f"Connected UID={uid}")

def ex(mod, met, *a, **k): return m.execute_kw(DB, uid, 'admin', mod, met, list(a), k)
def s(mod, d, **k): return ex(mod, 'search', d, **k)
def sr(mod, d, f, **k): return ex(mod, 'search_read', d, fields=f, **k)
def cr(mod, v):
    r = ex(mod, 'create', [v])
    return r[0] if isinstance(r, list) else r
def w(mod, ids, v):
    if not isinstance(ids, list): ids = [ids]
    return ex(mod, 'write', ids, v)
def pp(tmpl_id):
    r = s('product.product', [('product_tmpl_id', '=', tmpl_id)])
    return r[0] if r else None

# Lookup helpers
def get_partner(name):
    r = s('res.partner', [('name', 'ilike', name)], limit=1)
    return r[0] if r else None

def get_product(code):
    r = sr('product.template', [('default_code', '=', code)], ['id'])
    return r[0]['id'] if r else None

def get_employee(name_part):
    r = s('hr.employee', [('name', 'ilike', name_part)], limit=1)
    return r[0] if r else None

# ============================================================
# 1. FLEET: Add fuel logs and cost entries
# ============================================================
print("\n=== 1. FLEET: Fuel Logs & Costs ===")
try:
    vehicles = sr('fleet.vehicle', [], ['id', 'name', 'license_plate'])
    veh_map = {v['license_plate']: v['id'] for v in vehicles}

    fuel_data = [
        ('TRK-001', 'Jeddah-Riyadh trip fuel', 95, 1.00, 950, '2026-03-05'),
        ('TRK-001', 'Riyadh-Jeddah return fuel', 92, 1.00, 950, '2026-03-06'),
        ('TRK-002', 'Jeddah-Dammam fuel', 135, 1.00, 1350, '2026-03-08'),
        ('TRK-003', 'Riyadh-Dammam fuel', 42, 1.00, 420, '2026-03-10'),
        ('TRK-004', 'Jeddah-Makkah shuttle', 12, 1.00, 85, '2026-03-12'),
        ('TRK-005', 'Dammam-Jubail delivery', 15, 1.00, 95, '2026-03-14'),
        ('TRK-006', 'Jeddah-Madinah trip', 63, 1.00, 420, '2026-03-16'),
        ('TRK-001', 'Jeddah-Jizan trip', 102, 1.00, 680, '2026-03-18'),
        ('TRK-002', 'Jeddah-Riyadh trip', 95, 1.00, 950, '2026-03-20'),
        ('TRK-003', 'Riyadh-Buraidah trip', 52, 1.00, 350, '2026-03-22'),
    ]

    for plate, desc, liters, price, dist, date in fuel_data:
        vid = veh_map.get(plate)
        if vid:
            try:
                fid = cr('fleet.vehicle.log.fuel', {
                    'vehicle_id': vid,
                    'liter': liters,
                    'price_per_liter': price,
                    'odometer': dist,
                    'date': date,
                    'description': desc,
                })
                print(f"  Fuel: {plate} — {liters}L on {date}")
            except Exception as e:
                # Try alternative model
                print(f"  Fuel log skip ({plate}): {str(e)[:60]}")
except Exception as e:
    print(f"  Fleet fuel logs: {str(e)[:80]}")

# ============================================================
# 2. EXPENSES: Create NTC employee expenses
# ============================================================
print("\n=== 2. EXPENSES: Employee expense claims ===")
try:
    # Get expense product (if any) or create
    exp_products = sr('product.product', [('can_be_expensed', '=', True)], ['id', 'name'])
    if not exp_products:
        # Create expense categories
        exp_cat_ids = {}
        for name, cost in [('Travel Allowance', 150), ('Accommodation', 300), ('Meals', 80), ('Fuel Reimbursement', 100), ('Communication', 50)]:
            pid = cr('product.product', {
                'name': name,
                'type': 'service',
                'can_be_expensed': True,
                'list_price': cost,
                'standard_price': cost,
            })
            exp_cat_ids[name] = pid
            print(f"  Created expense product: {name}")
    else:
        exp_cat_ids = {p['name']: p['id'] for p in exp_products}
        print(f"  Existing expense products: {list(exp_cat_ids.keys())}")

    # Create expenses for employees
    emps = sr('hr.employee', [('name', '!=', 'Administrator')], ['id', 'name'])
    emp_map = {e['name']: e['id'] for e in emps}

    expense_data = [
        ('Ahmed Al-Ghamdi', 'Travel Allowance', 'Jeddah-Riyadh trip allowance', 150, '2026-03-05'),
        ('Ahmed Al-Ghamdi', 'Accommodation', 'Riyadh overnight stay', 300, '2026-03-05'),
        ('Khalid Al-Harbi', 'Travel Allowance', 'Jeddah-Dammam trip', 150, '2026-03-10'),
        ('Ali Hassan', 'Meals', 'Meal during Jeddah-Makkah shuttle', 80, '2026-03-12'),
        ('Omar Al-Zahrani', 'Communication', 'Mobile data for dispatch ops', 50, '2026-03-15'),
        ('Faisal Al-Otaibi', 'Travel Allowance', 'Finance audit visit Riyadh', 150, '2026-03-18'),
        ('Mohammed Raza', 'Fuel Reimbursement', 'Workshop emergency supplies run', 100, '2026-03-20'),
    ]

    for emp_name, cat_name, desc, amount, date in expense_data:
        eid = emp_map.get(emp_name)
        pid = exp_cat_ids.get(cat_name)
        if eid and pid:
            try:
                exp_id = cr('hr.expense', {
                    'name': desc,
                    'employee_id': eid,
                    'product_id': pid,
                    'total_amount_currency': amount,
                    'date': date,
                })
                print(f"  Expense: {emp_name} — {desc} SAR {amount}")
            except Exception as e:
                # Try with unit_amount instead
                try:
                    exp_id = cr('hr.expense', {
                        'name': desc,
                        'employee_id': eid,
                        'product_id': pid,
                        'unit_amount': amount,
                        'quantity': 1,
                        'date': date,
                    })
                    print(f"  Expense: {emp_name} — {desc} SAR {amount}")
                except Exception as e2:
                    print(f"  Expense skip: {str(e2)[:60]}")
except Exception as e:
    print(f"  Expenses error: {str(e)[:80]}")

# ============================================================
# 3. INVENTORY: Add more warehouse operations
# ============================================================
print("\n=== 3. INVENTORY: Stock movements ===")
try:
    # Verify stock exists
    wh_main = s('stock.warehouse', [('code', '=', 'JED')])[0] if s('stock.warehouse', [('code', '=', 'JED')]) else None
    if wh_main:
        wh_data = sr('stock.warehouse', [('id', '=', wh_main)], ['lot_stock_id'])[0]
        main_loc = wh_data['lot_stock_id'][0]

        # Check current stock
        quants = sr('stock.quant', [('location_id', '=', main_loc), ('quantity', '>', 0)], ['product_id', 'quantity'])
        print(f"  Current stock entries: {len(quants)}")
        for q in quants:
            print(f"    {q['product_id'][1]}: {q['quantity']}")
except Exception as e:
    print(f"  Inventory: {str(e)[:80]}")

# ============================================================
# 4. LEAVE ALLOCATIONS for employees
# ============================================================
print("\n=== 4. HR: Leave Allocations ===")
try:
    leave_types = sr('hr.leave.type', [], ['id', 'name'])
    lt_map = {lt['name']: lt['id'] for lt in leave_types}
    annual_lt = lt_map.get('Annual Leave')

    if annual_lt:
        emps = sr('hr.employee', [('name', '!=', 'Administrator')], ['id', 'name'])
        for emp in emps:
            try:
                alloc = cr('hr.leave.allocation', {
                    'employee_id': emp['id'],
                    'holiday_status_id': annual_lt,
                    'number_of_days': 22,
                    'notes': 'Annual leave allocation for 2026',
                    'date_from': '2026-01-01',
                    'date_to': '2026-12-31',
                })
                # Try to approve
                try:
                    ex('hr.leave.allocation', 'action_validate', [alloc])
                    print(f"  Allocated & approved 22 days for {emp['name']}")
                except:
                    print(f"  Allocated 22 days for {emp['name']} (pending approval)")
            except Exception as e:
                print(f"  Allocation skip {emp['name']}: {str(e)[:50]}")
    else:
        print("  Annual Leave type not found")
except Exception as e:
    print(f"  Leave allocations: {str(e)[:80]}")

# ============================================================
# 5. FLEET: Contracts for vehicles
# ============================================================
print("\n=== 5. FLEET: Vehicle Contracts ===")
try:
    vehicles = sr('fleet.vehicle', [], ['id', 'license_plate'])
    for v in vehicles[:5]:
        try:
            cid = cr('fleet.vehicle.log.contract', {
                'vehicle_id': v['id'],
                'name': f"Insurance - {v['license_plate']}",
                'start_date': '2026-01-01',
                'expiration_date': '2026-12-31',
                'cost_generated': 2500,
                'cost_frequency': 'monthly',
            })
            print(f"  Contract: Insurance for {v['license_plate']}")
        except Exception as e:
            print(f"  Contract skip {v['license_plate']}: {str(e)[:50]}")
except Exception as e:
    print(f"  Fleet contracts: {str(e)[:80]}")

# ============================================================
# 6. ADDITIONAL SALES: Create invoices from confirmed SOs
# ============================================================
print("\n=== 6. SALES: Create invoices from confirmed orders ===")
try:
    confirmed_sos = s('sale.order', [('state', '=', 'sale')])
    print(f"  Confirmed SOs: {len(confirmed_sos)}")

    for so_id in confirmed_sos[:2]:  # Invoice first 2
        so_data = sr('sale.order', [('id', '=', so_id)], ['name'])[0]
        try:
            ctx = {'active_ids': [so_id], 'active_model': 'sale.order', 'active_id': so_id}
            wiz = m.execute_kw(DB, uid, 'admin', 'sale.advance.payment.inv', 'create',
                [[{'advance_payment_method': 'delivered'}]], {'context': ctx})
            if isinstance(wiz, list): wiz = wiz[0]
            m.execute_kw(DB, uid, 'admin', 'sale.advance.payment.inv', 'create_invoices',
                [[wiz]], {'context': ctx})

            inv_ids = s('account.move', [('invoice_origin', '=', so_data['name']), ('move_type', '=', 'out_invoice')])
            if inv_ids:
                ex('account.move', 'action_post', inv_ids)
                print(f"  Invoice created & posted for {so_data['name']}")
        except Exception as e:
            print(f"  Invoice skip {so_data['name']}: {str(e)[:60]}")
except Exception as e:
    print(f"  Invoicing: {str(e)[:80]}")

# ============================================================
# 7. PURCHASE: Receive some POs
# ============================================================
print("\n=== 7. PURCHASE: Receive goods for POs ===")
try:
    pos = sr('purchase.order', [('state', '=', 'purchase')], ['id', 'name'])
    for po in pos[:3]:  # Receive first 3
        picks = s('stock.picking', [('origin', '=', po['name'])])
        for pick in picks:
            moves = s('stock.move', [('picking_id', '=', pick)])
            for mv in moves:
                md = sr('stock.move', [('id', '=', mv)], ['product_uom_qty'])[0]
                w('stock.move', mv, {'quantity': md['product_uom_qty']})
            try:
                ex('stock.picking', 'button_validate', [pick])
                print(f"  Received goods for {po['name']}")
            except Exception as e:
                print(f"  Receipt skip {po['name']}: {str(e)[:50]}")
except Exception as e:
    print(f"  PO receipt: {str(e)[:80]}")

# ============================================================
# 8. VENDOR BILLS: Create from received POs
# ============================================================
print("\n=== 8. VENDOR BILLS ===")
try:
    received_pos = sr('purchase.order', [('state', '=', 'purchase')], ['id', 'name'])
    for po in received_pos[:3]:
        try:
            ex('purchase.order', 'action_create_invoice', [po['id']])
            bills = s('account.move', [('invoice_origin', '=', po['name']), ('move_type', '=', 'in_invoice')])
            if bills:
                for bill in bills:
                    w('account.move', bill, {'invoice_date': '2026-03-24'})
                    ex('account.move', 'action_post', [bill])
                print(f"  Vendor bill posted for {po['name']}")
        except Exception as e:
            print(f"  Bill skip {po['name']}: {str(e)[:50]}")
except Exception as e:
    print(f"  Vendor bills: {str(e)[:80]}")

# ============================================================
# SUMMARY
# ============================================================
print("\n" + "="*55)
print("DEMO DATA ENRICHMENT COMPLETE")
print("="*55)
n = lambda mod, dom=[]: len(s(mod, dom))
print(f"""
Fleet Vehicles (Registered):  {n('fleet.vehicle', [('state_id','!=',False)])}
Fleet Fuel Logs:              {n('fleet.vehicle.log.fuel', [])}
Fleet Service Logs:           {n('fleet.vehicle.log.services', [])}
Fleet Contracts:              {n('fleet.vehicle.log.contract', [])}
Expense Products:             {n('product.product', [('can_be_expensed','=',True)])}
Employee Expenses:            {n('hr.expense', [])}
Leave Allocations:            {n('hr.leave.allocation', [])}
Customer Invoices:            {n('account.move', [('move_type','=','out_invoice')])}
Vendor Bills:                 {n('account.move', [('move_type','=','in_invoice')])}
Stock Pickings:               {n('stock.picking', [('state','=','done')])}
""")
