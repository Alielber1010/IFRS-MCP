"""
MCP server exposing ERP + IFRS tools via Streamable HTTP transport.
Mounted at /mcp in main.py — use mcp_app.lifespan in FastAPI.
"""
from fastmcp import FastMCP
from app.data_access.database import SessionLocal
from app.data_access.erp_connector import get_erp_connector
from app.llm.llm_service import LLMService
from app.llm.prompt_builder import PromptBuilder
from app.llm.query_processor import QueryProcessor
from app.preprocessing.data_masker import DataMasker
from app.preprocessing.transformer import DataTransformer

mcp = FastMCP("ERP LLM")

_llm_service = LLMService()
_query_processor = QueryProcessor()


# ===========================================================================
# EXISTING ERP TOOLS (unchanged)
# ===========================================================================

@mcp.tool
def query_erp(query: str, format: str = "natural") -> str:
    """
    Query ERP data using natural language.

    Args:
        query: Natural language question about ERP data (orders, products, customers, etc.)
        format: Response format — 'natural', 'json', 'csv', or 'markdown'
    """
    db = SessionLocal()
    try:
        intent = _query_processor.process_query(query)

        if not intent.get("entity_type"):
            return _llm_service.generate_response(
                f"Answer this question about ERP data: {query}"
            )

        erp_connector = get_erp_connector(db_session=db)
        raw_data = erp_connector.get_data(
            entity=intent["entity_type"],
            filters=intent.get("filters") or None,
            limit=intent.get("limit"),
        )

        masked_data = DataMasker.mask_data(raw_data)

        if format == "json":
            formatted = DataTransformer.to_json(masked_data)
        elif format == "csv":
            formatted = DataTransformer.to_csv(masked_data)
        elif format == "markdown":
            formatted = DataTransformer.to_markdown_table(masked_data)
        else:
            formatted = DataTransformer.to_natural_language_summary(
                masked_data, intent["entity_type"]
            )

        prompt = PromptBuilder.build_query_prompt(query, formatted)
        return _llm_service.generate_response(prompt)
    finally:
        db.close()


@mcp.tool
def get_erp_data(entity_type: str, limit: int = 100) -> dict:
    """
    Fetch raw ERP records for a given entity type.

    Args:
        entity_type: One of 'orders', 'products', 'customers', 'inventory', etc.
        limit: Maximum number of records to return (default 100)
    """
    db = SessionLocal()
    try:
        erp_connector = get_erp_connector(db_session=db)
        raw_data = erp_connector.get_data(entity=entity_type, limit=limit)
        masked_data = DataMasker.mask_data(raw_data)
        return {"entity_type": entity_type, "count": len(masked_data), "data": masked_data}
    finally:
        db.close()


@mcp.tool
def get_inventory_status() -> dict:
    """Return a summary of current inventory status (low stock, out of stock, healthy)."""
    db = SessionLocal()
    try:
        erp_connector = get_erp_connector(db_session=db)
        products = erp_connector.get_data(entity="products")
        from app.preprocessing.aggregator import DataAggregator
        status = DataAggregator.aggregate_inventory_status(products)
        if "low_stock" in status:
            status["low_stock"] = DataMasker.mask_data(status["low_stock"])
        if "out_of_stock" in status:
            status["out_of_stock"] = DataMasker.mask_data(status["out_of_stock"])
        return status
    finally:
        db.close()


@mcp.tool
def get_delayed_orders() -> dict:
    """Return a summary of delayed orders."""
    db = SessionLocal()
    try:
        erp_connector = get_erp_connector(db_session=db)
        orders = erp_connector.get_data(entity="orders", filters={"is_delayed": 1})
        from app.preprocessing.aggregator import DataAggregator
        summary = DataAggregator.summarize_delayed_orders(orders)
        summary["delayed_orders"] = DataMasker.mask_data(orders)
        return summary
    finally:
        db.close()


# ===========================================================================
# IFRS DATABASE QUERY TOOLS
# ===========================================================================

@mcp.tool
def get_database_schema() -> dict:
    """
    Return the schema of all IFRS database tables including column names and types.
    Useful for understanding what data is available before querying.
    """
    from app.ifrs.models import IFRSBase
    from sqlalchemy import inspect
    from app.data_access.database import engine

    inspector = inspect(engine)
    schema: dict = {}

    for table_name in inspector.get_table_names():
        if table_name.startswith("ifrs_"):
            columns = inspector.get_columns(table_name)
            schema[table_name] = [
                {
                    "name": col["name"],
                    "type": str(col["type"]),
                    "nullable": col.get("nullable", True),
                }
                for col in columns
            ]

    return {
        "ifrs_tables": list(schema.keys()),
        "table_count": len(schema),
        "schema": schema,
    }


@mcp.tool
def get_trial_balance(year: int = 2025) -> dict:
    """
    Return the trial balance for a given fiscal year — all accounts with debit/credit balances.

    Args:
        year: Fiscal year (default 2025)
    """
    from app.ifrs.models import Account

    db = SessionLocal()
    try:
        accounts = db.query(Account).filter(Account.year == year).all()
        rows = [
            {
                "code": acc.code,
                "name": acc.name,
                "ifrs_category": acc.ifrs_category,
                "ifrs_line_item": acc.ifrs_line_item,
                "balance": acc.balance,
                "comparative_balance": acc.comparative_balance,
                "currency": acc.currency,
            }
            for acc in accounts
        ]

        total_debits = round(sum(r["balance"] for r in rows if r["balance"] > 0), 2)
        total_credits = round(sum(abs(r["balance"]) for r in rows if r["balance"] < 0), 2)

        return {
            "year": year,
            "account_count": len(rows),
            "total_debits": total_debits,
            "total_credits": total_credits,
            "accounts": rows,
        }
    finally:
        db.close()


@mcp.tool
def get_ifrs_mapped_accounts(year: int = 2025) -> dict:
    """
    Return accounts grouped by IFRS category (Assets, Liabilities, Equity, Revenue, Expenses, COGS).

    Args:
        year: Fiscal year (default 2025)
    """
    from app.ifrs.models import Account

    db = SessionLocal()
    try:
        accounts = db.query(Account).filter(Account.year == year).all()

        grouped: dict = {}
        for acc in accounts:
            cat = acc.ifrs_category
            grouped.setdefault(cat, {"accounts": [], "total_balance": 0.0})
            grouped[cat]["accounts"].append(
                {
                    "code": acc.code,
                    "name": acc.name,
                    "ifrs_line_item": acc.ifrs_line_item,
                    "balance": acc.balance,
                    "comparative_balance": acc.comparative_balance,
                }
            )
            grouped[cat]["total_balance"] = round(
                grouped[cat]["total_balance"] + acc.balance, 2
            )

        return {
            "year": year,
            "categories": list(grouped.keys()),
            "by_category": grouped,
        }
    finally:
        db.close()


@mcp.tool
def get_fixed_assets_register() -> dict:
    """
    Return the complete fixed assets register with current carrying amounts per IAS 16.
    Includes depreciation schedule for each asset.
    """
    from app.ifrs.calculations.ias16 import get_assets_summary

    db = SessionLocal()
    try:
        return get_assets_summary(db)
    finally:
        db.close()


@mcp.tool
def get_lease_portfolio() -> dict:
    """
    Return all active leases with their IFRS 16 balance sheet impact
    (ROU assets and lease liabilities).
    """
    from app.ifrs.models import Lease
    from app.ifrs.calculations.ifrs16 import calculate_ifrs16_balance_sheet_impact

    db = SessionLocal()
    try:
        bs_impact = calculate_ifrs16_balance_sheet_impact(db)

        # Also include full lease detail from DB
        all_leases = db.query(Lease).all()
        full_details = [
            {
                "id": l.id,
                "lease_name": l.lease_name,
                "asset_type": l.asset_type,
                "commencement_date": str(l.commencement_date),
                "lease_term_months": l.lease_term_months,
                "monthly_payment": l.monthly_payment,
                "annual_payment": l.annual_payment,
                "ibr_pct": round(l.incremental_borrowing_rate * 100, 2),
                "rou_asset": l.rou_asset,
                "lease_liability": l.lease_liability,
                "currency": l.currency,
                "is_active": l.is_active,
            }
            for l in all_leases
        ]

        return {
            "summary": bs_impact,
            "all_leases": full_details,
            "total_lease_count": len(all_leases),
        }
    finally:
        db.close()


@mcp.tool
def get_revenue_contracts() -> dict:
    """
    Return all IFRS 15 revenue contracts with performance obligations and recognition status.
    """
    from app.ifrs.calculations.ifrs15 import get_contracts_summary

    db = SessionLocal()
    try:
        return get_contracts_summary(db)
    finally:
        db.close()


@mcp.tool
def get_receivables_aging() -> dict:
    """
    Return receivables aging analysis with ECL staging (IFRS 9).
    Breakdowns by stage: Stage 1 (0-30d), Stage 2 (31-90d), Stage 3 (90+d).
    """
    from app.ifrs.calculations.ifrs9 import analyze_receivables_portfolio
    from app.ifrs.models import Receivable

    db = SessionLocal()
    try:
        portfolio = analyze_receivables_portfolio(db)

        # Detailed aging buckets
        receivables = db.query(Receivable).all()
        aging_buckets = {
            "current_0_30": [],
            "overdue_31_60": [],
            "overdue_61_90": [],
            "overdue_91_120": [],
            "overdue_120_plus": [],
        }

        for rec in receivables:
            d = rec.days_overdue
            entry = {
                "customer_name": rec.customer_name,
                "invoice_number": rec.invoice_number,
                "outstanding_amount": rec.outstanding_amount,
                "days_overdue": d,
                "ecl_stage": rec.ecl_stage,
                "ecl_provision": rec.ecl_provision,
            }
            if d <= 30:
                aging_buckets["current_0_30"].append(entry)
            elif d <= 60:
                aging_buckets["overdue_31_60"].append(entry)
            elif d <= 90:
                aging_buckets["overdue_61_90"].append(entry)
            elif d <= 120:
                aging_buckets["overdue_91_120"].append(entry)
            else:
                aging_buckets["overdue_120_plus"].append(entry)

        # Summarise buckets
        aging_summary = {}
        for bucket, items in aging_buckets.items():
            aging_summary[bucket] = {
                "count": len(items),
                "total_outstanding": round(sum(i["outstanding_amount"] for i in items), 2),
                "total_ecl": round(sum(i["ecl_provision"] for i in items), 2),
            }

        return {
            "portfolio_summary": portfolio,
            "aging_buckets": aging_summary,
        }
    finally:
        db.close()


@mcp.tool
def get_subsidiaries() -> dict:
    """
    Return the group structure showing all subsidiaries with ownership percentages,
    consolidation methods, goodwill and NCI information (IFRS 10).
    """
    from app.ifrs.models import Subsidiary

    db = SessionLocal()
    try:
        subs = db.query(Subsidiary).all()
        rows = [
            {
                "id": s.id,
                "name": s.name,
                "country": s.country,
                "currency": s.currency,
                "ownership_percentage": s.ownership_percentage,
                "nci_percentage": s.nci_percentage,
                "consolidation_method": s.consolidation_method,
                "acquisition_date": str(s.acquisition_date) if s.acquisition_date else None,
                "acquisition_cost": s.acquisition_cost,
                "goodwill": s.goodwill,
                "total_assets": s.total_assets,
                "total_liabilities": s.total_liabilities,
                "net_assets": round(s.total_assets - s.total_liabilities, 2),
                "net_revenue": s.net_revenue,
                "is_active": s.is_active,
            }
            for s in subs
        ]

        total_goodwill = round(sum(s.goodwill for s in subs), 2)
        full_consolidation = [r for r in rows if r["consolidation_method"] == "full"]
        equity_method = [r for r in rows if r["consolidation_method"] == "equity"]

        return {
            "entity_count": len(rows),
            "total_goodwill": total_goodwill,
            "full_consolidation_entities": len(full_consolidation),
            "equity_method_entities": len(equity_method),
            "subsidiaries": rows,
        }
    finally:
        db.close()


@mcp.tool
def get_intercompany_transactions(year: int = 2025) -> dict:
    """
    Return all intercompany transactions for a given year for consolidation elimination (IFRS 10).

    Args:
        year: Fiscal year (default 2025)
    """
    from app.ifrs.calculations.ifrs10 import get_intercompany_eliminations

    db = SessionLocal()
    try:
        return get_intercompany_eliminations(db, year)
    finally:
        db.close()


@mcp.tool
def get_equity_investments() -> dict:
    """
    Return all equity-method investments in associates and joint ventures (IAS 28).
    Includes share of profit/loss and carrying values.
    """
    from app.ifrs.models import EquityInvestment

    db = SessionLocal()
    try:
        investments = db.query(EquityInvestment).all()
        rows = [
            {
                "id": inv.id,
                "investee_name": inv.investee_name,
                "ownership_percentage": inv.ownership_percentage,
                "acquisition_cost": inv.acquisition_cost,
                "carrying_value": inv.carrying_value,
                "share_of_profit": inv.share_of_profit,
                "dividends_received": inv.dividends_received,
                "unrealised_gain": round(inv.carrying_value - inv.acquisition_cost, 2),
                "currency": inv.currency,
            }
            for inv in investments
        ]

        return {
            "investment_count": len(rows),
            "total_carrying_value": round(sum(r["carrying_value"] for r in rows), 2),
            "total_share_of_profit": round(sum(r["share_of_profit"] for r in rows), 2),
            "total_dividends_received": round(sum(r["dividends_received"] for r in rows), 2),
            "investments": rows,
        }
    finally:
        db.close()


# ===========================================================================
# IFRS CALCULATION TOOLS
# ===========================================================================

@mcp.tool
def calculate_ifrs16_lease_liability(
    lease_name: str = None,
    annual_payment: float = None,
    lease_term_years: int = None,
    ibr: float = None,
) -> dict:
    """
    Calculate IFRS 16 lease liability and ROU asset.

    If lease_name is provided, looks up the lease from the database.
    Otherwise uses the provided annual_payment, lease_term_years and ibr parameters.

    Args:
        lease_name:       Name of a lease in the database (optional).
        annual_payment:   Annual cash payment (required if lease_name not given).
        lease_term_years: Lease term in years (required if lease_name not given).
        ibr:              Incremental borrowing rate as a decimal, e.g. 0.06 (required if lease_name not given).
    """
    from app.ifrs.calculations.ifrs16 import (
        calculate_lease_liability,
        calculate_rou_asset,
        generate_lease_schedule,
    )
    from app.ifrs.models import Lease

    db = SessionLocal()
    try:
        if lease_name:
            lease = (
                db.query(Lease)
                .filter(Lease.lease_name.ilike(f"%{lease_name}%"))
                .first()
            )
            if not lease:
                return {"error": f"Lease '{lease_name}' not found in database."}

            annual_payment = lease.annual_payment
            lease_term_years = lease.lease_term_months // 12
            ibr = lease.incremental_borrowing_rate
            source = "database"
        else:
            if annual_payment is None or lease_term_years is None or ibr is None:
                return {
                    "error": (
                        "Provide either lease_name (to look up DB) "
                        "or all of annual_payment, lease_term_years, ibr."
                    )
                }
            source = "parameters"

        liability = calculate_lease_liability(annual_payment, lease_term_years, ibr)
        rou = calculate_rou_asset(liability)

        monthly_rate = ibr / 12
        monthly_payment = annual_payment / 12
        months = lease_term_years * 12

        schedule = generate_lease_schedule(liability, monthly_payment, monthly_rate, months)

        # Summarise schedule by year
        annual_summary = []
        for year_num in range(1, lease_term_years + 1):
            year_months = schedule[(year_num - 1) * 12: year_num * 12]
            annual_summary.append(
                {
                    "year": year_num,
                    "total_payment": round(sum(m["payment"] for m in year_months), 2),
                    "total_interest": round(sum(m["interest_charge"] for m in year_months), 2),
                    "principal_repaid": round(
                        sum(m["payment"] - m["interest_charge"] for m in year_months), 2
                    ),
                    "closing_liability": year_months[-1]["closing_liability"],
                    "total_rou_depreciation": round(
                        sum(m["rou_depreciation"] for m in year_months), 2
                    ),
                }
            )

        return {
            "source": source,
            "lease_name": lease_name,
            "annual_payment": annual_payment,
            "lease_term_years": lease_term_years,
            "ibr_pct": round(ibr * 100, 2),
            "initial_lease_liability": liability,
            "initial_rou_asset": rou,
            "annual_schedule_summary": annual_summary,
            "monthly_schedule": schedule[:12],  # First year monthly detail
        }
    finally:
        db.close()


@mcp.tool
def calculate_ifrs9_expected_credit_loss() -> dict:
    """
    Perform a full IFRS 9 Expected Credit Loss analysis on all receivables in the database.
    Returns ECL provision by stage, total provision, and portfolio summary.
    """
    from app.ifrs.calculations.ifrs9 import analyze_receivables_portfolio

    db = SessionLocal()
    try:
        return analyze_receivables_portfolio(db)
    finally:
        db.close()


@mcp.tool
def calculate_ias16_asset_depreciation(asset_name: str = None) -> dict:
    """
    Calculate depreciation schedule for a specific asset or all assets (IAS 16).

    Args:
        asset_name: Partial name of the asset (optional). If None, returns all assets.
    """
    from app.ifrs.calculations.ias16 import get_assets_summary, calculate_depreciation_schedule
    from app.ifrs.models import FixedAsset

    db = SessionLocal()
    try:
        if asset_name:
            asset = (
                db.query(FixedAsset)
                .filter(FixedAsset.name.ilike(f"%{asset_name}%"))
                .first()
            )
            if not asset:
                return {"error": f"Asset '{asset_name}' not found in database."}

            schedule = calculate_depreciation_schedule(asset)
            return {
                "asset_found": True,
                "asset_name": asset_name,
                "depreciation_schedule": schedule,
            }
        else:
            return get_assets_summary(db)
    finally:
        db.close()


@mcp.tool
def calculate_ifrs15_revenue_recognition(contract_number: str = None) -> dict:
    """
    Return revenue recognition status for a specific contract or all contracts (IFRS 15).

    Args:
        contract_number: Contract number string (e.g. 'RC-2025-001'). If None, returns all.
    """
    from app.ifrs.calculations.ifrs15 import get_contracts_summary, calculate_revenue_recognized
    from app.ifrs.models import RevenueContract, PerformanceObligation

    db = SessionLocal()
    try:
        if contract_number:
            contract = (
                db.query(RevenueContract)
                .filter(RevenueContract.contract_number.ilike(f"%{contract_number}%"))
                .first()
            )
            if not contract:
                return {"error": f"Contract '{contract_number}' not found."}

            obligations = (
                db.query(PerformanceObligation)
                .filter(PerformanceObligation.contract_id == contract.id)
                .all()
            )

            ob_details = [calculate_revenue_recognized(ob) for ob in obligations]
            total_recognized = round(sum(o["revenue_recognized"] for o in ob_details), 2)

            return {
                "contract_number": contract.contract_number,
                "customer_name": contract.customer_name,
                "total_transaction_price": contract.total_transaction_price,
                "total_revenue_recognized": total_recognized,
                "total_deferred": round(contract.total_transaction_price - total_recognized, 2),
                "performance_obligations": ob_details,
            }
        else:
            return get_contracts_summary(db)
    finally:
        db.close()


@mcp.tool
def perform_ias36_impairment_test(
    asset_name: str,
    carrying_amount: float,
    fair_value_less_costs: float,
    value_in_use: float = None,
) -> dict:
    """
    Perform an IAS 36 impairment test for a given asset or cash-generating unit.

    Args:
        asset_name:            Name of the asset or CGU being tested.
        carrying_amount:       Current net book value.
        fair_value_less_costs: Fair value less costs of disposal.
        value_in_use:          Optional DCF value in use.
    """
    from app.ifrs.calculations.ias36 import perform_impairment_test

    result = perform_impairment_test(carrying_amount, fair_value_less_costs, value_in_use)
    result["asset_name"] = asset_name
    return result


@mcp.tool
def get_consolidation_adjustments(year: int = 2025) -> dict:
    """
    Generate all consolidation elimination journal entries for intercompany transactions (IFRS 10).

    Args:
        year: Fiscal year (default 2025)
    """
    from app.ifrs.calculations.ifrs10 import generate_consolidation_adjustments

    db = SessionLocal()
    try:
        return generate_consolidation_adjustments(db, year)
    finally:
        db.close()


@mcp.tool
def get_non_controlling_interests() -> dict:
    """
    Calculate Non-Controlling Interests (NCI) for all subsidiaries that are not 100% owned (IFRS 10).
    """
    from app.ifrs.calculations.ifrs10 import calculate_nci
    from app.ifrs.models import Subsidiary

    db = SessionLocal()
    try:
        subs_with_nci = (
            db.query(Subsidiary)
            .filter(
                Subsidiary.is_active == True,  # noqa: E712
                Subsidiary.nci_percentage > 0,
                Subsidiary.consolidation_method == "full",
            )
            .all()
        )

        nci_details = [calculate_nci(sub, db) for sub in subs_with_nci]
        total_nci = round(sum(d["nci_amount"] for d in nci_details), 2)

        return {
            "total_nci": total_nci,
            "subsidiary_count": len(subs_with_nci),
            "nci_by_subsidiary": nci_details,
        }
    finally:
        db.close()


@mcp.tool
def get_ifrs_adjustments(year: int = 2025) -> dict:
    """
    Return all IFRS adjusting journal entries for a given fiscal year.

    Args:
        year: Fiscal year (default 2025)
    """
    from app.ifrs.models import IFRSAdjustment

    db = SessionLocal()
    try:
        adjustments = db.query(IFRSAdjustment).filter(IFRSAdjustment.year == year).all()
        rows = [
            {
                "id": adj.id,
                "adjustment_type": adj.adjustment_type,
                "description": adj.description,
                "debit_account": adj.debit_account,
                "credit_account": adj.credit_account,
                "amount": adj.amount,
                "ifrs_standard": adj.ifrs_standard,
                "year": adj.year,
            }
            for adj in adjustments
        ]

        return {
            "year": year,
            "adjustment_count": len(rows),
            "total_adjustments": round(sum(r["amount"] for r in rows), 2),
            "adjustments": rows,
        }
    finally:
        db.close()


# ===========================================================================
# IFRS STATEMENT GENERATION TOOLS
# ===========================================================================

@mcp.tool
def generate_ifrs_profit_loss_statement(year: int = 2025, consolidated: bool = False) -> dict:
    """
    Generate a complete IFRS Statement of Profit or Loss for the specified year.

    Args:
        year:         Fiscal year (default 2025).
        consolidated: If True, applies intercompany eliminations and NCI attribution.
    """
    from app.ifrs.statements.generators import generate_profit_loss

    db = SessionLocal()
    try:
        return generate_profit_loss(db, year, consolidated)
    finally:
        db.close()


@mcp.tool
def generate_ifrs_balance_sheet(year: int = 2025, consolidated: bool = False) -> dict:
    """
    Generate a complete IFRS Statement of Financial Position (Balance Sheet).

    Args:
        year:         Fiscal year (default 2025).
        consolidated: If True, includes NCI and goodwill from all subsidiaries.
    """
    from app.ifrs.statements.generators import generate_balance_sheet

    db = SessionLocal()
    try:
        return generate_balance_sheet(db, year, consolidated)
    finally:
        db.close()


@mcp.tool
def generate_ifrs_cash_flow_statement(year: int = 2025, method: str = "indirect") -> dict:
    """
    Generate an IFRS Statement of Cash Flows.

    Args:
        year:   Fiscal year (default 2025).
        method: 'indirect' (default) — starts from profit and adjusts for non-cash items.
    """
    from app.ifrs.statements.generators import generate_cash_flow_statement

    db = SessionLocal()
    try:
        return generate_cash_flow_statement(db, year, method)
    finally:
        db.close()


@mcp.tool
def generate_ifrs_changes_in_equity(year: int = 2025) -> dict:
    """
    Generate an IFRS Statement of Changes in Equity for the specified year.

    Args:
        year: Fiscal year (default 2025).
    """
    from app.ifrs.statements.generators import generate_changes_in_equity

    db = SessionLocal()
    try:
        return generate_changes_in_equity(db, year)
    finally:
        db.close()


@mcp.tool
def generate_ifrs_disclosure_notes(year: int = 2025) -> dict:
    """
    Generate all IFRS disclosure notes for the financial statements, covering:
    IFRS 16 leases, IFRS 9 ECL, IFRS 15 revenue, IAS 16 PP&E, IFRS 10 consolidation.

    Args:
        year: Fiscal year (default 2025).
    """
    from app.ifrs.statements.generators import generate_disclosure_notes

    db = SessionLocal()
    try:
        return generate_disclosure_notes(db, year)
    finally:
        db.close()


@mcp.tool
def generate_ifrs10_consolidated_profit_loss(year: int = 2025) -> dict:
    """
    Generate a consolidated Statement of Profit or Loss under IFRS 10,
    including full intercompany eliminations and NCI attribution across all group entities.

    Args:
        year: Fiscal year (default 2025).
    """
    from app.ifrs.statements.generators import generate_profit_loss
    from app.ifrs.calculations.ifrs10 import generate_consolidation_adjustments
    from app.ifrs.models import Subsidiary

    db = SessionLocal()
    try:
        # Get consolidated P&L
        consolidated_pl = generate_profit_loss(db, year, consolidated=True)

        # Retrieve subsidiary revenue contributions
        subs = (
            db.query(Subsidiary)
            .filter(
                Subsidiary.is_active == True,  # noqa: E712
                Subsidiary.consolidation_method == "full",
            )
            .all()
        )

        subsidiary_contributions = [
            {
                "subsidiary": s.name,
                "country": s.country,
                "currency": s.currency,
                "net_revenue": s.net_revenue,
                "ownership_pct": s.ownership_percentage,
            }
            for s in subs
        ]

        eliminations = generate_consolidation_adjustments(db, year)

        return {
            "year": year,
            "type": "IFRS 10 Consolidated P&L",
            "consolidated_profit_loss": consolidated_pl,
            "subsidiary_revenue_contributions": subsidiary_contributions,
            "intercompany_eliminations": eliminations,
            "total_group_revenue_before_eliminations": round(
                sum(s["net_revenue"] for s in subsidiary_contributions), 2
            ),
            "total_eliminated": eliminations["total_eliminated"],
        }
    finally:
        db.close()


# ASGI app — path="/" because FastAPI's mount() strips the /mcp prefix
mcp_app = mcp.http_app(path="/")
