"""
IFRS Sample Data Seeder
Populates realistic IFRS-compliant data for TechCorp Group.
Idempotent: checks for existing data before inserting.

Run standalone:
    python database/init_ifrs_db.py
"""
import sys
import os

# Allow running from project root
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from datetime import date, datetime
from app.data_access.database import SessionLocal, init_db
from app.ifrs.models import (
    Subsidiary, Account, FixedAsset, Lease,
    RevenueContract, PerformanceObligation,
    Receivable, IntercompanyTransaction,
    EquityInvestment, IFRSAdjustment,
)


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _already_seeded(db) -> bool:
    """Return True if IFRS data has already been loaded."""
    return db.query(Subsidiary).count() > 0


# ---------------------------------------------------------------------------
# 1. Subsidiaries
# ---------------------------------------------------------------------------

def _create_subsidiaries(db):
    print("  Creating subsidiaries...")
    subs = [
        Subsidiary(
            name="TechCorp USA",
            country="United States",
            currency="USD",
            ownership_percentage=100.0,
            consolidation_method="full",
            acquisition_date=date(2015, 1, 1),
            acquisition_cost=0.0,
            goodwill=0.0,
            nci_percentage=0.0,
            total_assets=45_000_000.0,
            total_liabilities=18_000_000.0,
            net_revenue=22_000_000.0,
            is_active=True,
        ),
        Subsidiary(
            name="TechCorp Germany GmbH",
            country="Germany",
            currency="EUR",
            ownership_percentage=95.0,
            consolidation_method="full",
            acquisition_date=date(2018, 3, 15),
            acquisition_cost=5_000_000.0,
            goodwill=800_000.0,
            nci_percentage=5.0,
            total_assets=12_500_000.0,
            total_liabilities=4_800_000.0,
            net_revenue=6_200_000.0,
            is_active=True,
        ),
        Subsidiary(
            name="TechCorp Singapore Pte Ltd",
            country="Singapore",
            currency="SGD",
            ownership_percentage=80.0,
            consolidation_method="full",
            acquisition_date=date(2019, 7, 1),
            acquisition_cost=8_000_000.0,
            goodwill=1_200_000.0,
            nci_percentage=20.0,
            total_assets=9_800_000.0,
            total_liabilities=3_200_000.0,
            net_revenue=4_500_000.0,
            is_active=True,
        ),
        Subsidiary(
            name="TechCorp Canada Inc",
            country="Canada",
            currency="CAD",
            ownership_percentage=100.0,
            consolidation_method="full",
            acquisition_date=date(2020, 1, 15),
            acquisition_cost=6_000_000.0,
            goodwill=0.0,
            nci_percentage=0.0,
            total_assets=7_200_000.0,
            total_liabilities=2_900_000.0,
            net_revenue=3_800_000.0,
            is_active=True,
        ),
        Subsidiary(
            name="Orient Associates Ltd",
            country="United States",
            currency="USD",
            ownership_percentage=40.0,
            consolidation_method="equity",
            acquisition_date=date(2021, 4, 1),
            acquisition_cost=8_000_000.0,
            goodwill=1_500_000.0,
            nci_percentage=0.0,
            total_assets=25_000_000.0,
            total_liabilities=10_000_000.0,
            net_revenue=11_000_000.0,
            is_active=True,
        ),
    ]
    for s in subs:
        db.add(s)
    db.flush()
    print(f"    Created {len(subs)} subsidiaries")
    return {s.name: s for s in subs}


# ---------------------------------------------------------------------------
# 2. Chart of Accounts
# ---------------------------------------------------------------------------

def _create_accounts(db, sub_map):
    print("  Creating chart of accounts...")
    usa = sub_map["TechCorp USA"]
    year = 2025

    accounts = [
        # ---- Assets ----
        Account(code="1001", name="Cash and Bank Balances", ifrs_category="Assets",
                ifrs_line_item="Current Assets — Cash", balance=4_850_000.0,
                comparative_balance=3_920_000.0, currency="USD", year=year, subsidiary_id=usa.id),
        Account(code="1100", name="Trade Receivables (Gross)", ifrs_category="Assets",
                ifrs_line_item="Current Assets — Trade Receivables", balance=8_250_000.0,
                comparative_balance=6_800_000.0, currency="USD", year=year, subsidiary_id=usa.id),
        Account(code="1105", name="ECL Provision (IFRS 9)", ifrs_category="Assets",
                ifrs_line_item="Current Assets — ECL Allowance", balance=-620_000.0,
                comparative_balance=-480_000.0, currency="USD", year=year, subsidiary_id=usa.id),
        Account(code="1200", name="Inventory / Work-in-Progress", ifrs_category="Assets",
                ifrs_line_item="Current Assets — Inventories", balance=3_100_000.0,
                comparative_balance=2_750_000.0, currency="USD", year=year, subsidiary_id=usa.id),
        Account(code="1300", name="Prepayments and Other Current Assets", ifrs_category="Assets",
                ifrs_line_item="Current Assets — Other", balance=450_000.0,
                comparative_balance=380_000.0, currency="USD", year=year, subsidiary_id=usa.id),
        Account(code="2001", name="Property, Plant & Equipment (Cost)", ifrs_category="Assets",
                ifrs_line_item="Non-Current Assets — PP&E Cost", balance=32_700_000.0,
                comparative_balance=30_500_000.0, currency="USD", year=year, subsidiary_id=usa.id),
        Account(code="2002", name="Accumulated Depreciation — PP&E", ifrs_category="Assets",
                ifrs_line_item="Non-Current Assets — Accumulated Depreciation", balance=-8_540_000.0,
                comparative_balance=-7_210_000.0, currency="USD", year=year, subsidiary_id=usa.id),
        Account(code="2100", name="Right-of-Use Assets (IFRS 16)", ifrs_category="Assets",
                ifrs_line_item="Non-Current Assets — ROU Assets", balance=2_280_000.0,
                comparative_balance=0.0, currency="USD", year=year, subsidiary_id=usa.id),
        Account(code="2200", name="Goodwill", ifrs_category="Assets",
                ifrs_line_item="Non-Current Assets — Goodwill", balance=2_000_000.0,
                comparative_balance=2_000_000.0, currency="USD", year=year, subsidiary_id=usa.id),
        Account(code="2300", name="Equity Method Investments (IAS 28)", ifrs_category="Assets",
                ifrs_line_item="Non-Current Assets — Investments in Associates",
                balance=8_500_000.0, comparative_balance=8_200_000.0,
                currency="USD", year=year, subsidiary_id=usa.id),
        Account(code="2400", name="Deferred Tax Asset", ifrs_category="Assets",
                ifrs_line_item="Non-Current Assets — Deferred Tax", balance=320_000.0,
                comparative_balance=280_000.0, currency="USD", year=year, subsidiary_id=usa.id),
        # ---- Liabilities ----
        Account(code="3001", name="Trade Payables", ifrs_category="Liabilities",
                ifrs_line_item="Current Liabilities — Trade and Other Payables", balance=3_600_000.0,
                comparative_balance=3_100_000.0, currency="USD", year=year, subsidiary_id=usa.id),
        Account(code="3100", name="Lease Liabilities (IFRS 16) — Current", ifrs_category="Liabilities",
                ifrs_line_item="Current Liabilities — Lease Liabilities", balance=456_000.0,
                comparative_balance=0.0, currency="USD", year=year, subsidiary_id=usa.id),
        Account(code="3200", name="Deferred Revenue (IFRS 15)", ifrs_category="Liabilities",
                ifrs_line_item="Current Liabilities — Deferred Revenue", balance=2_150_000.0,
                comparative_balance=1_800_000.0, currency="USD", year=year, subsidiary_id=usa.id),
        Account(code="3300", name="Income Tax Payable", ifrs_category="Liabilities",
                ifrs_line_item="Current Liabilities — Income Tax", balance=480_000.0,
                comparative_balance=390_000.0, currency="USD", year=year, subsidiary_id=usa.id),
        Account(code="4001", name="Lease Liabilities (IFRS 16) — Non-Current", ifrs_category="Liabilities",
                ifrs_line_item="Non-Current Liabilities — Lease Liabilities", balance=1_824_000.0,
                comparative_balance=0.0, currency="USD", year=year, subsidiary_id=usa.id),
        Account(code="4100", name="Deferred Tax Liability", ifrs_category="Liabilities",
                ifrs_line_item="Non-Current Liabilities — Deferred Tax", balance=650_000.0,
                comparative_balance=580_000.0, currency="USD", year=year, subsidiary_id=usa.id),
        # ---- Equity ----
        Account(code="5001", name="Share Capital", ifrs_category="Equity",
                ifrs_line_item="Equity — Share Capital", balance=10_000_000.0,
                comparative_balance=10_000_000.0, currency="USD", year=year, subsidiary_id=usa.id),
        Account(code="5100", name="Retained Earnings", ifrs_category="Equity",
                ifrs_line_item="Equity — Retained Earnings", balance=26_130_000.0,
                comparative_balance=22_870_000.0, currency="USD", year=year, subsidiary_id=usa.id),
        Account(code="5200", name="Other Comprehensive Income / Reserves", ifrs_category="Equity",
                ifrs_line_item="Equity — Other Reserves", balance=250_000.0,
                comparative_balance=200_000.0, currency="USD", year=year, subsidiary_id=usa.id),
        # ---- Revenue ----
        Account(code="6001", name="Software License Revenue", ifrs_category="Revenue",
                ifrs_line_item="Revenue — Software Licenses", balance=8_500_000.0,
                comparative_balance=7_200_000.0, currency="USD", year=year, subsidiary_id=usa.id),
        Account(code="6002", name="Professional Services Revenue", ifrs_category="Revenue",
                ifrs_line_item="Revenue — Services", balance=4_200_000.0,
                comparative_balance=3_600_000.0, currency="USD", year=year, subsidiary_id=usa.id),
        Account(code="6003", name="Maintenance and Support Revenue", ifrs_category="Revenue",
                ifrs_line_item="Revenue — Maintenance", balance=1_800_000.0,
                comparative_balance=1_500_000.0, currency="USD", year=year, subsidiary_id=usa.id),
        # ---- COGS ----
        Account(code="7001", name="Cost of Goods Sold", ifrs_category="COGS",
                ifrs_line_item="Cost of Sales", balance=5_800_000.0,
                comparative_balance=5_100_000.0, currency="USD", year=year, subsidiary_id=usa.id),
        Account(code="7002", name="Direct Labour Costs", ifrs_category="COGS",
                ifrs_line_item="Cost of Sales — Labour", balance=2_200_000.0,
                comparative_balance=1_950_000.0, currency="USD", year=year, subsidiary_id=usa.id),
        # ---- Expenses ----
        Account(code="8001", name="Salaries and Employee Benefits", ifrs_category="Expenses",
                ifrs_line_item="Operating Expenses — Personnel", balance=4_800_000.0,
                comparative_balance=4_300_000.0, currency="USD", year=year, subsidiary_id=usa.id),
        Account(code="8002", name="Depreciation and Amortisation", ifrs_category="Expenses",
                ifrs_line_item="Operating Expenses — Depreciation", balance=1_330_000.0,
                comparative_balance=1_180_000.0, currency="USD", year=year, subsidiary_id=usa.id),
        Account(code="8003", name="General and Administrative Expenses", ifrs_category="Expenses",
                ifrs_line_item="Operating Expenses — G&A", balance=1_450_000.0,
                comparative_balance=1_250_000.0, currency="USD", year=year, subsidiary_id=usa.id),
        Account(code="8004", name="Marketing and Sales Expenses", ifrs_category="Expenses",
                ifrs_line_item="Operating Expenses — Sales & Marketing", balance=980_000.0,
                comparative_balance=850_000.0, currency="USD", year=year, subsidiary_id=usa.id),
        Account(code="8100", name="Interest Expense", ifrs_category="Expenses",
                ifrs_line_item="Finance Costs — Interest", balance=220_000.0,
                comparative_balance=180_000.0, currency="USD", year=year, subsidiary_id=usa.id),
        Account(code="8101", name="Lease Interest Expense (IFRS 16)", ifrs_category="Expenses",
                ifrs_line_item="Finance Costs — Lease Interest", balance=134_000.0,
                comparative_balance=0.0, currency="USD", year=year, subsidiary_id=usa.id),
    ]

    for acc in accounts:
        db.add(acc)
    db.flush()
    print(f"    Created {len(accounts)} accounts")


# ---------------------------------------------------------------------------
# 3. Fixed Assets (IAS 16)
# ---------------------------------------------------------------------------

def _create_fixed_assets(db, sub_map):
    print("  Creating fixed assets (IAS 16)...")
    usa = sub_map["TechCorp USA"]
    sgp = sub_map["TechCorp Singapore Pte Ltd"]

    assets = [
        FixedAsset(
            name="HQ Building",
            asset_category="Buildings",
            acquisition_date=date(2020, 1, 1),
            acquisition_cost=15_000_000.0,
            residual_value=1_500_000.0,
            useful_life_years=40,
            depreciation_method="straight_line",
            accumulated_depreciation=0.0,   # will be calculated
            carrying_amount=15_000_000.0,
            location="New York, USA",
            subsidiary_id=usa.id,
        ),
        FixedAsset(
            name="Manufacturing Equipment",
            asset_category="Plant & Machinery",
            acquisition_date=date(2021, 6, 1),
            acquisition_cost=8_000_000.0,
            residual_value=0.0,
            useful_life_years=10,
            depreciation_method="straight_line",
            accumulated_depreciation=0.0,
            carrying_amount=8_000_000.0,
            location="New York, USA",
            subsidiary_id=usa.id,
        ),
        FixedAsset(
            name="IT Infrastructure",
            asset_category="IT Equipment",
            acquisition_date=date(2022, 1, 1),
            acquisition_cost=5_000_000.0,
            residual_value=0.0,
            useful_life_years=5,
            depreciation_method="straight_line",
            accumulated_depreciation=0.0,
            carrying_amount=5_000_000.0,
            location="New York, USA",
            subsidiary_id=usa.id,
        ),
        FixedAsset(
            name="Company Vehicles",
            asset_category="Motor Vehicles",
            acquisition_date=date(2023, 1, 1),
            acquisition_cost=2_000_000.0,
            residual_value=200_000.0,
            useful_life_years=5,
            depreciation_method="straight_line",
            accumulated_depreciation=0.0,
            carrying_amount=2_000_000.0,
            location="Multiple Locations",
            subsidiary_id=usa.id,
        ),
        FixedAsset(
            name="Singapore Office Fit-Out",
            asset_category="Buildings",
            acquisition_date=date(2022, 3, 1),
            acquisition_cost=2_700_000.0,
            residual_value=500_000.0,
            useful_life_years=30,
            depreciation_method="straight_line",
            accumulated_depreciation=0.0,
            carrying_amount=2_700_000.0,
            location="Singapore",
            subsidiary_id=sgp.id,
        ),
    ]

    for asset in assets:
        db.add(asset)
    db.flush()
    print(f"    Created {len(assets)} fixed assets")


# ---------------------------------------------------------------------------
# 4. Leases (IFRS 16)
# ---------------------------------------------------------------------------

def _create_leases(db, sub_map):
    print("  Creating leases (IFRS 16)...")
    usa = sub_map["TechCorp USA"]
    sgp = sub_map["TechCorp Singapore Pte Ltd"]

    from app.ifrs.calculations.ifrs16 import calculate_lease_liability, calculate_rou_asset

    leases_raw = [
        dict(
            lease_name="Manhattan Office Lease",
            asset_type="Office Building",
            commencement_date=date(2024, 1, 1),
            lease_term_months=60,
            monthly_payment=40_000.0,
            annual_payment=480_000.0,
            incremental_borrowing_rate=0.06,
            currency="USD",
            subsidiary_id=usa.id,
        ),
        dict(
            lease_name="Singapore Warehouse Lease",
            asset_type="Warehouse",
            commencement_date=date(2024, 6, 1),
            lease_term_months=36,
            monthly_payment=15_000.0,
            annual_payment=180_000.0,
            incremental_borrowing_rate=0.05,
            currency="SGD",
            subsidiary_id=sgp.id,
        ),
        dict(
            lease_name="Corporate Fleet Lease",
            asset_type="Motor Vehicles",
            commencement_date=date(2025, 1, 1),
            lease_term_months=36,
            monthly_payment=5_000.0,
            annual_payment=60_000.0,
            incremental_borrowing_rate=0.055,
            currency="USD",
            subsidiary_id=usa.id,
        ),
    ]

    for raw in leases_raw:
        ibr = raw["incremental_borrowing_rate"]
        annual = raw["annual_payment"]
        term_years = raw["lease_term_months"] // 12

        liability = calculate_lease_liability(annual, term_years, ibr)
        rou = calculate_rou_asset(liability)

        lease = Lease(
            rou_asset=rou,
            lease_liability=liability,
            is_active=True,
            **raw,
        )
        db.add(lease)

    db.flush()
    print(f"    Created {len(leases_raw)} leases")


# ---------------------------------------------------------------------------
# 5. Revenue Contracts and Performance Obligations (IFRS 15)
# ---------------------------------------------------------------------------

def _create_revenue_contracts(db, sub_map):
    print("  Creating revenue contracts (IFRS 15)...")
    usa = sub_map["TechCorp USA"]

    from app.ifrs.calculations.ifrs15 import allocate_transaction_price

    contracts_data = [
        {
            "contract_number": "RC-2025-001",
            "customer_name": "Microsoft",
            "total_transaction_price": 2_500_000.0,
            "contract_date": date(2025, 1, 15),
            "currency": "USD",
            "subsidiary_id": usa.id,
            "obligations": [
                {"description": "Software License — Enterprise Suite",
                 "standalone_selling_price": 1_500_000.0, "recognition_method": "point_in_time",
                 "start_date": date(2025, 1, 15), "end_date": date(2025, 1, 31),
                 "percentage_complete": 100.0},
                {"description": "Implementation Services",
                 "standalone_selling_price": 800_000.0, "recognition_method": "over_time",
                 "start_date": date(2025, 2, 1), "end_date": date(2025, 9, 30),
                 "percentage_complete": 60.0},
                {"description": "End-User Training",
                 "standalone_selling_price": 200_000.0, "recognition_method": "point_in_time",
                 "start_date": date(2025, 9, 15), "end_date": date(2025, 9, 30),
                 "percentage_complete": 100.0},
            ],
        },
        {
            "contract_number": "RC-2025-002",
            "customer_name": "Amazon AWS",
            "total_transaction_price": 3_000_000.0,
            "contract_date": date(2025, 2, 1),
            "currency": "USD",
            "subsidiary_id": usa.id,
            "obligations": [
                {"description": "Cloud Integration Platform",
                 "standalone_selling_price": 2_000_000.0, "recognition_method": "over_time",
                 "start_date": date(2025, 2, 1), "end_date": date(2026, 1, 31),
                 "percentage_complete": 33.0},
                {"description": "24/7 Support Services",
                 "standalone_selling_price": 1_000_000.0, "recognition_method": "over_time",
                 "start_date": date(2025, 2, 1), "end_date": date(2026, 1, 31),
                 "percentage_complete": 33.0},
            ],
        },
        {
            "contract_number": "RC-2025-003",
            "customer_name": "Goldman Sachs",
            "total_transaction_price": 4_500_000.0,
            "contract_date": date(2025, 3, 10),
            "currency": "USD",
            "subsidiary_id": usa.id,
            "obligations": [
                {"description": "AI Compliance Platform — License",
                 "standalone_selling_price": 3_000_000.0, "recognition_method": "point_in_time",
                 "start_date": date(2025, 3, 10), "end_date": date(2025, 6, 30),
                 "percentage_complete": 100.0},
                {"description": "Customisation and Configuration",
                 "standalone_selling_price": 1_000_000.0, "recognition_method": "over_time",
                 "start_date": date(2025, 4, 1), "end_date": date(2025, 9, 30),
                 "percentage_complete": 75.0},
                {"description": "Annual Maintenance",
                 "standalone_selling_price": 500_000.0, "recognition_method": "over_time",
                 "start_date": date(2025, 7, 1), "end_date": date(2026, 6, 30),
                 "percentage_complete": 42.0},
            ],
        },
        {
            "contract_number": "RC-2025-004",
            "customer_name": "Toyota",
            "total_transaction_price": 2_000_000.0,
            "contract_date": date(2025, 1, 5),
            "currency": "USD",
            "subsidiary_id": usa.id,
            "obligations": [
                {"description": "IoT Connected Factory System",
                 "standalone_selling_price": 1_500_000.0, "recognition_method": "point_in_time",
                 "start_date": date(2025, 1, 5), "end_date": date(2025, 4, 30),
                 "percentage_complete": 100.0},
                {"description": "Systems Integration",
                 "standalone_selling_price": 500_000.0, "recognition_method": "over_time",
                 "start_date": date(2025, 2, 1), "end_date": date(2025, 5, 31),
                 "percentage_complete": 100.0},
            ],
        },
        {
            "contract_number": "RC-2025-005",
            "customer_name": "JPMorgan",
            "total_transaction_price": 4_000_000.0,
            "contract_date": date(2025, 4, 1),
            "currency": "USD",
            "subsidiary_id": usa.id,
            "obligations": [
                {"description": "Regulatory Compliance Platform",
                 "standalone_selling_price": 2_500_000.0, "recognition_method": "point_in_time",
                 "start_date": date(2025, 4, 1), "end_date": date(2025, 10, 31),
                 "percentage_complete": 100.0},
                {"description": "Data Analytics Module",
                 "standalone_selling_price": 1_500_000.0, "recognition_method": "over_time",
                 "start_date": date(2025, 5, 1), "end_date": date(2026, 4, 30),
                 "percentage_complete": 22.0},
            ],
        },
    ]

    for cdata in contracts_data:
        obligations_raw = cdata.pop("obligations")

        contract = RevenueContract(**cdata, is_active=True)
        db.add(contract)
        db.flush()

        # Allocate transaction price
        obs_for_alloc = [
            {"description": o["description"], "standalone_selling_price": o["standalone_selling_price"]}
            for o in obligations_raw
        ]
        allocated = allocate_transaction_price(cdata["total_transaction_price"], obs_for_alloc)

        for i, ob_raw in enumerate(obligations_raw):
            alloc_rev = allocated[i]["allocated_revenue"]
            pct = ob_raw["percentage_complete"]

            if ob_raw["recognition_method"] == "point_in_time":
                rev_recognized = alloc_rev if pct >= 100.0 else 0.0
            else:
                rev_recognized = round(alloc_rev * pct / 100.0, 2)

            ob = PerformanceObligation(
                contract_id=contract.id,
                description=ob_raw["description"],
                standalone_selling_price=ob_raw["standalone_selling_price"],
                allocated_revenue=alloc_rev,
                recognition_method=ob_raw["recognition_method"],
                start_date=ob_raw.get("start_date"),
                end_date=ob_raw.get("end_date"),
                percentage_complete=pct,
                revenue_recognized=rev_recognized,
            )
            db.add(ob)

    db.flush()
    print(f"    Created {len(contracts_data)} revenue contracts")


# ---------------------------------------------------------------------------
# 6. Receivables (IFRS 9) — 50 items
# ---------------------------------------------------------------------------

def _create_receivables(db, sub_map):
    print("  Creating receivables (IFRS 9)...")
    usa = sub_map["TechCorp USA"]

    from app.ifrs.calculations.ifrs9 import determine_ecl_stage, ECL_RATES

    # Customer pool
    customers = [
        "Microsoft", "Amazon", "Goldman Sachs", "Toyota", "JPMorgan",
        "IBM", "Apple", "Google", "Meta", "Netflix",
        "Salesforce", "Oracle", "SAP", "Cisco", "Intel",
        "Samsung", "Siemens", "HSBC", "Deutsche Bank", "Volkswagen",
    ]

    # Define 50 receivables: 10 Stage 1, 35 Stage 2, 5 Stage 3
    receivables_data = []

    # Stage 1 — 0-30 days overdue (current, performing)
    stage1_specs = [
        ("Microsoft",    "INV-2025-0001", date(2025, 4, 1),  date(2025, 5, 1),  350_000.0,  350_000.0,  0),
        ("Amazon",       "INV-2025-0002", date(2025, 4, 5),  date(2025, 5, 5),  520_000.0,  520_000.0,  0),
        ("Goldman Sachs","INV-2025-0003", date(2025, 4, 10), date(2025, 5, 10), 780_000.0,  780_000.0,  0),
        ("Toyota",       "INV-2025-0004", date(2025, 4, 15), date(2025, 5, 15), 190_000.0,  190_000.0,  5),
        ("JPMorgan",     "INV-2025-0005", date(2025, 4, 20), date(2025, 5, 20), 420_000.0,  420_000.0, 10),
        ("IBM",          "INV-2025-0006", date(2025, 4, 22), date(2025, 5, 22), 275_000.0,  275_000.0, 15),
        ("Apple",        "INV-2025-0007", date(2025, 4, 25), date(2025, 5, 25), 615_000.0,  615_000.0, 20),
        ("Google",       "INV-2025-0008", date(2025, 4, 28), date(2025, 5, 28), 340_000.0,  340_000.0, 25),
        ("Meta",         "INV-2025-0009", date(2025, 5, 1),  date(2025, 6, 1),  480_000.0,  480_000.0, 28),
        ("Netflix",      "INV-2025-0010", date(2025, 5, 3),  date(2025, 6, 3),  210_000.0,  210_000.0, 30),
    ]

    # Stage 2 — 31-90 days overdue
    stage2_specs = [
        ("Salesforce",    "INV-2025-0011", date(2025, 2,  1), date(2025, 3,  1), 380_000.0, 380_000.0, 35),
        ("Oracle",        "INV-2025-0012", date(2025, 2,  5), date(2025, 3,  5), 445_000.0, 445_000.0, 38),
        ("SAP",           "INV-2025-0013", date(2025, 2,  8), date(2025, 3,  8), 295_000.0, 295_000.0, 40),
        ("Cisco",         "INV-2025-0014", date(2025, 2, 10), date(2025, 3, 10), 175_000.0, 175_000.0, 42),
        ("Intel",         "INV-2025-0015", date(2025, 2, 12), date(2025, 3, 12), 520_000.0, 520_000.0, 45),
        ("Samsung",       "INV-2025-0016", date(2025, 2, 15), date(2025, 3, 15), 630_000.0, 630_000.0, 48),
        ("Siemens",       "INV-2025-0017", date(2025, 2, 18), date(2025, 3, 18), 410_000.0, 410_000.0, 50),
        ("HSBC",          "INV-2025-0018", date(2025, 2, 20), date(2025, 3, 20), 265_000.0, 265_000.0, 52),
        ("Deutsche Bank", "INV-2025-0019", date(2025, 2, 22), date(2025, 3, 22), 390_000.0, 390_000.0, 55),
        ("Volkswagen",    "INV-2025-0020", date(2025, 2, 25), date(2025, 3, 25), 310_000.0, 310_000.0, 58),
        ("Microsoft",     "INV-2025-0021", date(2025, 2, 28), date(2025, 3, 28), 480_000.0, 480_000.0, 60),
        ("Amazon",        "INV-2025-0022", date(2025, 1, 20), date(2025, 2, 20), 155_000.0, 155_000.0, 62),
        ("Goldman Sachs", "INV-2025-0023", date(2025, 1, 18), date(2025, 2, 18), 295_000.0, 295_000.0, 65),
        ("Toyota",        "INV-2025-0024", date(2025, 1, 15), date(2025, 2, 15), 345_000.0, 345_000.0, 68),
        ("JPMorgan",      "INV-2025-0025", date(2025, 1, 12), date(2025, 2, 12), 580_000.0, 580_000.0, 70),
        ("IBM",           "INV-2025-0026", date(2025, 1, 10), date(2025, 2, 10), 220_000.0, 220_000.0, 72),
        ("Apple",         "INV-2025-0027", date(2025, 1,  8), date(2025, 2,  8), 415_000.0, 415_000.0, 75),
        ("Google",        "INV-2025-0028", date(2025, 1,  5), date(2025, 2,  5), 635_000.0, 635_000.0, 78),
        ("Meta",          "INV-2025-0029", date(2025, 1,  3), date(2025, 2,  3), 190_000.0, 190_000.0, 80),
        ("Netflix",       "INV-2025-0030", date(2025, 1,  1), date(2025, 2,  1), 275_000.0, 275_000.0, 82),
        ("Salesforce",    "INV-2025-0031", date(2024, 12, 28), date(2025, 1, 28), 350_000.0, 350_000.0, 84),
        ("Oracle",        "INV-2025-0032", date(2024, 12, 25), date(2025, 1, 25), 465_000.0, 465_000.0, 86),
        ("SAP",           "INV-2025-0033", date(2024, 12, 22), date(2025, 1, 22), 285_000.0, 285_000.0, 88),
        ("Cisco",         "INV-2025-0034", date(2024, 12, 20), date(2025, 1, 20), 320_000.0, 320_000.0, 89),
        ("Intel",         "INV-2025-0035", date(2024, 12, 18), date(2025, 1, 18), 245_000.0, 245_000.0, 90),
        ("Samsung",       "INV-2025-0036", date(2024, 12, 15), date(2025, 1, 15), 510_000.0, 510_000.0, 60),
        ("Siemens",       "INV-2025-0037", date(2024, 12, 12), date(2025, 1, 12), 380_000.0, 380_000.0, 63),
        ("HSBC",          "INV-2025-0038", date(2024, 12, 10), date(2025, 1, 10), 295_000.0, 295_000.0, 66),
        ("Deutsche Bank", "INV-2025-0039", date(2024, 12,  8), date(2025, 1,  8), 420_000.0, 420_000.0, 69),
        ("Volkswagen",    "INV-2025-0040", date(2024, 12,  5), date(2025, 1,  5), 335_000.0, 335_000.0, 72),
        ("Microsoft",     "INV-2025-0041", date(2024, 12,  3), date(2025, 1,  3), 580_000.0, 580_000.0, 75),
        ("Amazon",        "INV-2025-0042", date(2024, 12,  1), date(2024, 12, 31), 210_000.0, 210_000.0, 78),
        ("Goldman Sachs", "INV-2025-0043", date(2024, 11, 28), date(2024, 12, 28), 450_000.0, 450_000.0, 81),
        ("Toyota",        "INV-2025-0044", date(2024, 11, 25), date(2024, 12, 25), 175_000.0, 175_000.0, 84),
        ("JPMorgan",      "INV-2025-0045", date(2024, 11, 22), date(2024, 12, 22), 340_000.0, 340_000.0, 87),
    ]

    # Stage 3 — 90+ days overdue (credit-impaired)
    stage3_specs = [
        ("Salesforce", "INV-2024-0046", date(2024, 8,  1), date(2024, 9,  1), 650_000.0, 520_000.0, 120),
        ("Oracle",     "INV-2024-0047", date(2024, 7, 15), date(2024, 8, 15), 480_000.0, 350_000.0, 145),
        ("SAP",        "INV-2024-0048", date(2024, 6,  1), date(2024, 7,  1), 390_000.0, 290_000.0, 170),
        ("Cisco",      "INV-2024-0049", date(2024, 5, 10), date(2024, 6, 10), 575_000.0, 420_000.0, 195),
        ("Intel",      "INV-2024-0050", date(2024, 4,  1), date(2024, 5,  1), 820_000.0, 650_000.0, 230),
    ]

    all_specs = stage1_specs + stage2_specs + stage3_specs

    for cname, inv_num, inv_date, due_date, orig, outstanding, days_over in all_specs:
        stage = determine_ecl_stage(days_over)
        rate = ECL_RATES[stage]
        provision = round(outstanding * rate, 2)

        rec = Receivable(
            customer_name=cname,
            invoice_number=inv_num,
            invoice_date=inv_date,
            due_date=due_date,
            original_amount=orig,
            outstanding_amount=outstanding,
            days_overdue=days_over,
            ecl_stage=stage,
            ecl_provision=provision,
            ecl_rate=rate,
            currency="USD",
            subsidiary_id=usa.id,
        )
        db.add(rec)

    db.flush()
    print(f"    Created {len(all_specs)} receivables")


# ---------------------------------------------------------------------------
# 7. Intercompany Transactions (IFRS 10)
# ---------------------------------------------------------------------------

def _create_intercompany_transactions(db):
    print("  Creating intercompany transactions (IFRS 10)...")

    icts = [
        IntercompanyTransaction(
            from_entity="TechCorp USA",
            to_entity="TechCorp Germany GmbH",
            transaction_type="management_fees",
            amount=500_000.0,
            currency="USD",
            transaction_date=date(2025, 12, 31),
            year=2025,
            profit_in_inventory=0.0,
            is_eliminated=False,
        ),
        IntercompanyTransaction(
            from_entity="TechCorp USA",
            to_entity="TechCorp Singapore Pte Ltd",
            transaction_type="sales",
            amount=1_200_000.0,
            currency="USD",
            transaction_date=date(2025, 12, 31),
            year=2025,
            profit_in_inventory=200_000.0,
            is_eliminated=False,
        ),
        IntercompanyTransaction(
            from_entity="TechCorp USA",
            to_entity="TechCorp Canada Inc",
            transaction_type="sales",
            amount=800_000.0,
            currency="USD",
            transaction_date=date(2025, 12, 31),
            year=2025,
            profit_in_inventory=0.0,
            is_eliminated=False,
        ),
        IntercompanyTransaction(
            from_entity="TechCorp Germany GmbH",
            to_entity="TechCorp USA",
            transaction_type="sales",
            amount=600_000.0,
            currency="EUR",
            transaction_date=date(2025, 12, 31),
            year=2025,
            profit_in_inventory=0.0,
            is_eliminated=False,
        ),
        IntercompanyTransaction(
            from_entity="TechCorp Singapore Pte Ltd",
            to_entity="TechCorp USA",
            transaction_type="sales",
            amount=1_000_000.0,
            currency="SGD",
            transaction_date=date(2025, 12, 31),
            year=2025,
            profit_in_inventory=0.0,
            is_eliminated=False,
        ),
    ]

    for ict in icts:
        db.add(ict)
    db.flush()
    print(f"    Created {len(icts)} intercompany transactions")


# ---------------------------------------------------------------------------
# 8. Equity Investments (IAS 28)
# ---------------------------------------------------------------------------

def _create_equity_investments(db):
    print("  Creating equity investments (IAS 28)...")

    investments = [
        EquityInvestment(
            investee_name="Orient Associates Ltd",
            ownership_percentage=40.0,
            acquisition_cost=8_000_000.0,
            carrying_value=8_500_000.0,
            share_of_profit=460_000.0,
            dividends_received=120_000.0,
            currency="USD",
        ),
    ]

    for inv in investments:
        db.add(inv)
    db.flush()
    print(f"    Created {len(investments)} equity investments")


# ---------------------------------------------------------------------------
# 9. IFRS Adjustments
# ---------------------------------------------------------------------------

def _create_ifrs_adjustments(db, sub_map):
    print("  Creating IFRS adjustments...")
    usa = sub_map["TechCorp USA"]

    adjustments = [
        IFRSAdjustment(
            adjustment_type="IFRS 16 Lease Capitalisation",
            description=(
                "Recognition of right-of-use assets and lease liabilities on "
                "commencement of Manhattan Office, Singapore Warehouse and "
                "Corporate Fleet leases."
            ),
            debit_account="Right-of-Use Asset (IFRS 16)",
            credit_account="Lease Liability (IFRS 16)",
            amount=2_280_000.0,
            year=2025,
            ifrs_standard="IFRS 16",
            subsidiary_id=usa.id,
        ),
        IFRSAdjustment(
            adjustment_type="IFRS 9 ECL Provision Increase",
            description=(
                "Increase in expected credit loss allowance reflecting "
                "deterioration in Stage 2 receivables aging profile."
            ),
            debit_account="ECL Impairment Charge (P&L)",
            credit_account="Loss Allowance — Trade Receivables",
            amount=140_000.0,
            year=2025,
            ifrs_standard="IFRS 9",
            subsidiary_id=usa.id,
        ),
        IFRSAdjustment(
            adjustment_type="IAS 16 Depreciation Adjustment",
            description=(
                "Additional depreciation charge on IT Infrastructure assets "
                "due to revised useful life assessment (5 years, reduced from 7)."
            ),
            debit_account="Depreciation Expense",
            credit_account="Accumulated Depreciation — IT Infrastructure",
            amount=285_714.0,
            year=2025,
            ifrs_standard="IAS 16",
            subsidiary_id=usa.id,
        ),
        IFRSAdjustment(
            adjustment_type="IFRS 15 Deferred Revenue Recognition",
            description=(
                "Deferral of revenue for performance obligations not yet satisfied "
                "as at 31 December 2025 (over-time obligations in progress)."
            ),
            debit_account="Revenue",
            credit_account="Deferred Revenue (Contract Liability)",
            amount=2_150_000.0,
            year=2025,
            ifrs_standard="IFRS 15",
            subsidiary_id=usa.id,
        ),
    ]

    for adj in adjustments:
        db.add(adj)
    db.flush()
    print(f"    Created {len(adjustments)} IFRS adjustments")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def seed_ifrs_data():
    """Main seeding function. Idempotent."""
    print("Initialising IFRS database tables...")
    init_db()
    print("[OK] IFRS tables created (or already exist)")

    db = SessionLocal()
    try:
        if _already_seeded(db):
            print("[OK] IFRS data already seeded — skipping.")
            return

        print("Seeding IFRS sample data...")
        sub_map = _create_subsidiaries(db)
        _create_accounts(db, sub_map)
        _create_fixed_assets(db, sub_map)
        _create_leases(db, sub_map)
        _create_revenue_contracts(db, sub_map)
        _create_receivables(db, sub_map)
        _create_intercompany_transactions(db)
        _create_equity_investments(db)
        _create_ifrs_adjustments(db, sub_map)

        db.commit()
        print("\n[OK] IFRS sample data seeded successfully!")

    except Exception as exc:
        db.rollback()
        print(f"\n[ERROR] Seeding failed: {exc}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_ifrs_data()
