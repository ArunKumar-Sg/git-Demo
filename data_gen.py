

# Config-Driven Self-Healing Data Quality Pipeline 1. Objective Build a configurable data pipeline that: Validates incoming data using predefined rules Automatically fixes common data issues (self-healing) Logs validation results and fixes applied Enables easy extensibility via configuration (JSON/YA

# pasted

# i have to create a database for it which has many types of anomalies and a config file to resolve. It has to be hard not too eas

# 6:16 PM
# Great, let me build you a realistic, messy dataset with a comprehensive config file. This will be a believable e-commerce orders database with layered, tricky anomalies.

# this is comment is in new branch
# Ran 2 commands, created a file, read a file
# Ran 2 commands, created a file, read a file

# Generate messy CSV dataset and config file
# bash

# cat << 'PYEOF' > /home/claude/gen_data.py
import csv, random, uuid
from datetime import datetime, timedelta

random.seed(42)

def rand_date(start, end):
    return start + timedelta(days=random.randint(0, (end - start).days),
                             hours=random.randint(0, 23),
                             minutes=random.randint(0, 59))

START = datetime(2023, 1, 1)
END   = datetime(2024, 6, 30)

PRODUCTS = {
    "PRD-001": ("Wireless Headphones",   89.99),
    "PRD-002": ("USB-C Hub",             34.50),
    "PRD-003": ("Mechanical Keyboard",  129.00),
    "PRD-004": ("Laptop Stand",          49.99),
    "PRD-005": ("Webcam 1080p",          79.00),
    "PRD-006": ("Monitor Light Bar",     39.99),
    "PRD-007": ("Mouse Pad XL",          22.00),
    "PRD-008": ("Phone Mount",           18.50),
}

CUSTOMERS = {f"CUST-{str(i).zfill(4)}": f"customer{i}@example.com" for i in range(1, 201)}
CUST_IDS  = list(CUSTOMERS.keys())

COUNTRIES = ["IN","US","GB","SG","DE","AU","CA","AE","FR","NL"]
STATUSES  = ["completed","shipped","processing","cancelled","returned","refunded"]
PAYMENT   = ["credit_card","debit_card","paypal","upi","bank_transfer","crypto"]

rows = []
order_ids_seen = []

def clean_row(oid, cid, pid, pname, qty, unit_price, disc_pct, country, status, pay, odate, ship_days, lat, lon):
    disc_amt  = round(unit_price * qty * disc_pct / 100, 2)
    total     = round(unit_price * qty - disc_amt, 2)
    ship_date = (odate + timedelta(days=ship_days)).strftime("%Y-%m-%d")
    return {
        "order_id":          oid,
        "customer_id":       cid,
        "product_id":        pid,
        "product_name":      pname,
        "quantity":          qty,
        "unit_price":        unit_price,
        "discount_percent":  disc_pct,
        "total_amount":      total,
        "currency":          "USD",
        "country":           country,
        "order_status":      status,
        "payment_method":    pay,
        "order_date":        odate.strftime("%Y-%m-%d %H:%M:%S"),
        "shipping_date":     ship_date,
        "customer_email":    CUSTOMERS[cid],
        "latitude":          lat,
        "longitude":         lon,
        "is_returned":       1 if status == "returned" else 0,
        "return_reason":     random.choice(["defective","wrong_item","changed_mind",""]) if status=="returned" else "",
    }

# ── generate ~800 clean rows ──────────────────────────────────────────────────
for i in range(800):
    oid  = f"ORD-{str(10000+i).zfill(5)}"
    cid  = random.choice(CUST_IDS)
    pid, (pname, base_price) = random.choice(list(PRODUCTS.items()))
    qty  = random.randint(1, 5)
    unit_price  = round(base_price * random.uniform(0.95, 1.05), 2)
    disc_pct    = random.choice([0, 5, 10, 15, 20])
    odate       = rand_date(START, END)
    ship_days   = random.randint(1, 14)
    country     = random.choice(COUNTRIES)
    status      = random.choices(STATUSES, weights=[50,25,10,8,4,3])[0]
    pay         = random.choice(PAYMENT)
    lat         = round(random.uniform(-60, 70), 4)
    lon         = round(random.uniform(-180, 180), 4)
    order_ids_seen.append(oid)
    rows.append(clean_row(oid, cid, pid, pname, qty, unit_price, disc_pct, country, status, pay, odate, ship_days, lat, lon))

anomaly_log = []

# ══════════════════════════════════════════════════════════════════════════════
# ANOMALY 1 – NULL / blank critical fields  (~4% of rows, ~32 rows)
# Affects: customer_id, product_id, order_status, payment_method
for _ in range(32):
    r = random.choice(rows).copy()
    field = random.choice(["customer_id","product_id","order_status","payment_method"])
    r[field] = "" if random.random() < 0.5 else None
    rows.append(r)
    anomaly_log.append(f"NULL/blank  → {field}")

# ══════════════════════════════════════════════════════════════════════════════
# ANOMALY 2 – Exact duplicates  (~20 rows, full row copy)
for _ in range(20):
    rows.append(random.choice(rows[:800]).copy())
    anomaly_log.append("EXACT DUPLICATE")

# ══════════════════════════════════════════════════════════════════════════════
# ANOMALY 3 – Same order_id different data (soft duplicate / update collision)
for _ in range(10):
    original = random.choice(rows[:800]).copy()
    original["order_status"] = random.choice(STATUSES)
    original["total_amount"] = round(original["total_amount"] * random.uniform(0.8, 1.2), 2)
    rows.append(original)
    anomaly_log.append(f"SOFT DUP (same oid, mutated fields) → {original['order_id']}")

# ══════════════════════════════════════════════════════════════════════════════
# ANOMALY 4 – Negative values (quantity, unit_price, total_amount)
for _ in range(25):
    r = random.choice(rows[:800]).copy()
    field = random.choice(["quantity","unit_price","total_amount"])
    r[field] = -abs(float(r[field])) if field != "quantity" else -random.randint(1,5)
    rows.append(r)
    anomaly_log.append(f"NEGATIVE   → {field}")

# ══════════════════════════════════════════════════════════════════════════════
# ANOMALY 5 – Impossible discount (> 100% or negative)
for _ in range(15):
    r = random.choice(rows[:800]).copy()
    r["discount_percent"] = random.choice([-5, -10, 101, 120, 150, 200])
    rows.append(r)
    anomaly_log.append("BAD DISCOUNT")

# ══════════════════════════════════════════════════════════════════════════════
# ANOMALY 6 – Shipping date BEFORE order date
for _ in range(20):
    r = random.choice(rows[:800]).copy()
    try:
        odate = datetime.strptime(r["order_date"], "%Y-%m-%d %H:%M:%S")
        r["shipping_date"] = (odate - timedelta(days=random.randint(1, 30))).strftime("%Y-%m-%d")
    except:
        pass
    rows.append(r)
    anomaly_log.append("SHIP_BEFORE_ORDER")

# ══════════════════════════════════════════════════════════════════════════════
# ANOMALY 7 – Quantity = 0 or absurdly large (> 500)
for _ in range(12):
    r = random.choice(rows[:800]).copy()
    r["quantity"] = random.choice([0, 0, 999, 1500, 9999])
    rows.append(r)
    anomaly_log.append("QUANTITY_OUTLIER")

# ══════════════════════════════════════════════════════════════════════════════
# ANOMALY 8 – Malformed / invalid email (missing @, wrong domain, spaces)
bad_emails = [
    "notanemail", "user@", "@domain.com", "user name@test.com",
    "user@@double.com", "user..dot@test.com", "missing_at_sign.com",
    "user@nodot", "Ø@invalid.com", "user@.com"
]
for _ in range(20):
    r = random.choice(rows[:800]).copy()
    r["customer_email"] = random.choice(bad_emails)
    rows.append(r)
    anomaly_log.append("BAD_EMAIL")

# ══════════════════════════════════════════════════════════════════════════════
# ANOMALY 9 – Invalid country code (not in ISO 3166-1 alpha-2)
bad_countries = ["XX","ZZ","NA","UK","EU","AP","??","  ","123","XA","YY"]
for _ in range(15):
    r = random.choice(rows[:800]).copy()
    r["country"] = random.choice(bad_countries)
    rows.append(r)
    anomaly_log.append("BAD_COUNTRY")

# ══════════════════════════════════════════════════════════════════════════════
# ANOMALY 10 – Total amount mismatch (qty * unit_price - discount ≠ total)
for _ in range(25):
    r = random.choice(rows[:800]).copy()
    r["total_amount"] = round(float(r["total_amount"]) * random.uniform(1.5, 3.0), 2)
    rows.append(r)
    anomaly_log.append("TOTAL_MISMATCH")

# ══════════════════════════════════════════════════════════════════════════════
# ANOMALY 11 – Invalid order_status (typos, unknown values)
bad_statuses = ["complet","shiped","COMPLETED","Cancelled","prossing","done","UNKNOWN","pnd"]
for _ in range(18):
    r = random.choice(rows[:800]).copy()
    r["order_status"] = random.choice(bad_statuses)
    rows.append(r)
    anomaly_log.append("BAD_STATUS")

# ══════════════════════════════════════════════════════════════════════════════
# ANOMALY 12 – Latitude / longitude out of range (lat>90, lon>180)
for _ in range(10):
    r = random.choice(rows[:800]).copy()
    r["latitude"]  = round(random.choice([91.5, -95.0, 180.1, 200.0, -91.2]), 4)
    r["longitude"] = round(random.choice([181.5, -185.0, 360.0, -200.0]), 4)
    rows.append(r)
    anomaly_log.append("BAD_COORDS")

# ══════════════════════════════════════════════════════════════════════════════
# ANOMALY 13 – Currency field has wrong/mixed values (should always be USD)
bad_currencies = ["EUR","INR","GBP","usd","Us D","DOLLAR","$","USD ","NA",""]
for _ in range(12):
    r = random.choice(rows[:800]).copy()
    r["currency"] = random.choice(bad_currencies)
    rows.append(r)
    anomaly_log.append("BAD_CURRENCY")

# ══════════════════════════════════════════════════════════════════════════════
# ANOMALY 14 – is_returned=1 but return_reason is blank (logical inconsistency)
for _ in range(10):
    r = random.choice(rows[:800]).copy()
    r["is_returned"]  = 1
    r["return_reason"] = ""
    r["order_status"] = "returned"
    rows.append(r)
    anomaly_log.append("RETURN_NO_REASON")

# ══════════════════════════════════════════════════════════════════════════════
# ANOMALY 15 – Future order_date (beyond today)
future_dates = ["2025-03-15 10:00:00","2026-01-01 00:00:00","2025-11-30 18:22:00",
                "2027-07-04 12:00:00","2025-09-09 09:09:09"]
for _ in range(8):
    r = random.choice(rows[:800]).copy()
    r["order_date"] = random.choice(future_dates)
    rows.append(r)
    anomaly_log.append("FUTURE_DATE")

# ══════════════════════════════════════════════════════════════════════════════
# ANOMALY 16 – unit_price implausibly high for product (>10x base price)
for _ in range(8):
    r = random.choice(rows[:800]).copy()
    r["unit_price"] = round(float(r["unit_price"]) * random.uniform(12, 50), 2)
    rows.append(r)
    anomaly_log.append("PRICE_SPIKE")

# ══════════════════════════════════════════════════════════════════════════════
# ANOMALY 17 – product_id not in known product catalogue
bad_pids = ["PRD-999","PRD-000","UNKNOWN","prd-001","PRD_002","XYZ","","N/A"]
for _ in range(12):
    r = random.choice(rows[:800]).copy()
    r["product_id"] = random.choice(bad_pids)
    rows.append(r)
    anomaly_log.append("UNKNOWN_PRODUCT")

# ══════════════════════════════════════════════════════════════════════════════
random.shuffle(rows)

# write CSV
FIELDS = list(rows[0].keys())
with open("/mnt/user-data/outputs/orders_raw.csv","w",newline="") as f:
    w = csv.DictWriter(f, fieldnames=FIELDS)
    w.writeheader()
    for r in rows:
        w.writerow(r)

total = len(rows)
print(f"Total rows written : {total}")
print(f"Clean baseline     : 800")
print(f"Anomaly rows       : {total-800}")
print("\nAnomaly breakdown:")
from collections import Counter
for k,v in sorted(Counter(anomaly_log).items(), key=lambda x:-x[1]):
    print(f"  {v:3d}  {k}")
# PYEOF
# python3 /home/claude/gen_data.py
# Output

# Total rows written : 1072
# Clean baseline     : 800
# Anomaly rows       : 272

# Anomaly breakdown:
#    25  TOTAL_MISMATCH
#    20  EXACT DUPLICATE
#    20  SHIP_BEFORE_ORDER
#    20  BAD_EMAIL
#    18  BAD_STATUS
#    15  BAD DISCOUNT
#    15  BAD_COUNTRY
#    12  QUANTITY_OUTLIER
#    12  BAD_CURRENCY
#    12  UNKNOWN_PRODUCT
#    11  NULL/blank  → customer_id
#    11  NULL/blank  → payment_method
#    11  NEGATIVE   → quantity
#    10  NEGATIVE   → unit_price
#    10  BAD_COORDS
#    10  RETURN_NO_REASON
#     8  FUTURE_DATE
#     8  PRICE_SPIKE
#     5  NULL/blank  → product_id
#     5  NULL/blank  → order_status
#     4  NEGATIVE   → total_amount
#     1  SOFT DUP (same oid, mutated fields) → ORD-10439
#     1  SOFT DUP (same oid, mutated fields) → ORD-10399
#     1  SOFT DUP (same oid, mutated fields) → ORD-10325
#     1  SOFT DUP (same oid, mutated fields) → ORD-10236
#     1  SOFT DUP (same oid, mutated fields) → ORD-10129
#     1  SOFT DUP (same oid, mutated fields) → ORD-10590
#     1  SOFT DUP (same oid, mutated fields) → ORD-10642
#     1  SOFT DUP (same oid, mutated fields) → ORD-10162
#     1  SOFT DUP (same oid, mutated fields) → ORD-10095
#     1  SOFT DUP (same oid, mutated fields) → ORD-10643

# Create comprehensive config YAML for the validation/healing pipeline
# pipeline_config.yaml

# Verify output files

# Script

# Presented 2 files
# Done
# Here's what you've got — it's deliberately hard.

# orders_raw.csv — 1,072 rows, 19 columns

# 800 clean rows + 272 rows with 17 distinct anomaly types, many of which are non-obvious:

# Anomaly	Count	Why it's tricky
# Total amount mismatch	25	Amount doesn't match qty × price × discount — requires cross-column math to catch
# Exact duplicates	20	Full row copies scattered throughout
# Shipping before order date	20	Temporal logic bug — easy to miss
# Bad email format	20	10 different malformation patterns
# Bad order_status	18	Typos, case issues, completely unknown values
# Negative quantity/price	25	Negative numbers that pass type checks
# Discount > 100% or negative	15	Passes not-null but breaks math
# Soft duplicates (same ID, mutated data)	10	Same order_id, different total_amount or status — the sneaky kind
# Unknown product IDs	12	Looks like valid data but not in catalogue
# Future order dates	8	Timestamp bugs from 2025–2027
# Price spikes (10-50× catalogue price)	8	Needs cross-reference to product catalogue to detect
# Bad lat/lon coordinates	10	Out-of-range but numerically valid
# Returned order + no return reason	10	Logical cross-field inconsistency
# pipeline_config.yaml — 42 checks across 4 levels:

# Column-level (CHK-001 to CHK-035): not-null, regex, range, enum, cross-field
# Row-level (CHK-036 to CHK-038): cross-column consistency (return flags vs status, high-value crypto payments)
# Dataset-level (CHK-039 to CHK-042): aggregate checks on duplicate rates, null rates, status distribution
# Quality scoring with weighted pass rates by severity (HIGH=3×, MEDIUM=1.5×, LOW=0.5×)
# Each check specifies a fix strategy — from recalculate and clamp for numeric fields, to standardise_enum with an alias map for typos, to quarantine for unfixable records.

# Orders raw
# Table · CSV 
# Pipeline config
# YAML 


# You are out of free messages until 10:30 PM
# Upgrade




# Claude is AI and can make mistakes. Please double-check responses.
# Orders raw · CSV
# Copy



