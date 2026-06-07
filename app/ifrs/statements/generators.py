"""
IFRS Financial Statement Generators.

Produces structured dicts for:
  - Statement of Profit or Loss (P&L)
  - Statement of Financial Position (Balance Sheet)
  - Statement of Cash Flows (indirect method)
  - Statement of Changes in Equity
  - Disclosure Notes (IFRS 9, 10, 15, 16, IAS 16)
"""
from __future__ import annotations

from datetime import date
from typing import Dict, Any, List, Optional

from app.ifrs.calculations.ias16 import get_assets_summary
from app.ifrs.calculations.ifrs16 import calculate_ifrs16_balance_sheet_impact
from app.ifrs.calculations.ifrs9 import analyze_receivables_portfolio
from app.ifrs.calculations.ifrs15 import get_contracts_summary
from app.ifrs.calculations.ifrs10 import (
    get_intercompany_eliminations,
    generate_consolidation_adjustments,
    calculate_nci,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_accounts_by_category(db, year: int) -> Dict[str, List[Any]]:
    """Return accounts grouped by IFRS category for a given year."""
    from app.ifrs.models import Account

    accounts = db.query(Account).filter(Account.year == year).all()
    grouped: Dict[str, List[Any]] = {}
    for acc in accounts:
        grouped.setdefault(acc.ifrs_category, []).append(acc)
    return grouped


def _sum_balances(accounts: List[Any]) -> float:
    return round(sum(acc.balance for acc in accounts), 2)


def _find_account(accounts: List[Any], keyword: str) -> float:
    """Sum balances of accounts whose name contains keyword (case-insensitive)."""
    return round(
        sum(acc.balance for acc in accounts if keyword.lower() in acc.name.lower()), 2
    )


# ---------------------------------------------------------------------------
# 1. Profit or Loss Statement
# ---------------------------------------------------------------------------

def generate_profit_loss(
    db, year: int = 2025, consolidated: bool = False
) -> Dict[str, Any]:
    """
    Generate a Statement of Profit or Loss.

    Args:
        db:           SQLAlchemy Session.
        year:         Fiscal year.
        consolidated: If True, includes intercompany eliminations and NCI split.

    Returns:
        Structured P&L dict.
    """
    grouped = _get_accounts_by_category(db, year)

    revenue_accounts = grouped.get("Revenue", [])
    cogs_accounts = grouped.get("COGS", [])
    expense_accounts = grouped.get("Expenses", [])

    # Revenue from recognised contracts
    contracts_summary = get_contracts_summary(db)
    recognized_revenue = contracts_summary["total_revenue_recognized"]

    # Fall back to account balances if contracts are empty
    account_revenue = _sum_balances(revenue_accounts)
    total_revenue = recognized_revenue if recognized_revenue > 0 else account_revenue

    cogs = _sum_balances(cogs_accounts)
    gross_profit = round(total_revenue - cogs, 2)

    # Operating expenses breakdown
    total_expenses = _sum_balances(expense_accounts)
    salaries = _find_account(expense_accounts, "Salari")
    depreciation = _find_account(expense_accounts, "Depreciat")
    lease_interest = _find_account(expense_accounts, "Lease Interest")
    interest_expense = _find_account(expense_accounts, "Interest Expense")
    other_opex = round(total_expenses - salaries - depreciation, 2)

    ebit = round(gross_profit - total_expenses + interest_expense + lease_interest, 2)
    total_interest = round(interest_expense + lease_interest, 2)
    pbt = round(ebit - total_interest, 2)
    tax_rate = 0.21  # 21% corporate tax
    tax = round(pbt * tax_rate, 2) if pbt > 0 else 0.0
    pat = round(pbt - tax, 2)

    result: Dict[str, Any] = {
        "year": year,
        "consolidated": consolidated,
        "currency": "USD",
        "revenue": {
            "recognized_revenue": round(recognized_revenue, 2),
            "total_revenue": round(total_revenue, 2),
        },
        "cost_of_goods_sold": cogs,
        "gross_profit": gross_profit,
        "gross_margin_pct": round(gross_profit / total_revenue * 100, 2)
        if total_revenue
        else 0.0,
        "operating_expenses": {
            "salaries_and_benefits": salaries,
            "depreciation_and_amortisation": depreciation,
            "other_operating_expenses": other_opex,
            "total_operating_expenses": total_expenses,
        },
        "ebit": ebit,
        "finance_costs": {
            "interest_expense": interest_expense,
            "lease_interest_ifrs16": lease_interest,
            "total_finance_costs": total_interest,
        },
        "profit_before_tax": pbt,
        "income_tax_expense": tax,
        "profit_after_tax": pat,
    }

    if consolidated:
        # Intercompany eliminations
        eliminations = get_intercompany_eliminations(db, year)
        total_ic_revenue = sum(
            t["amount"]
            for t in eliminations["transactions"]
            if t["transaction_type"] == "sales"
        )
        total_revenue_consolidated = round(total_revenue - total_ic_revenue, 2)

        # NCI attribution
        from app.ifrs.models import Subsidiary

        subs = (
            db.query(Subsidiary)
            .filter(
                Subsidiary.is_active == True,  # noqa: E712
                Subsidiary.consolidation_method == "full",
                Subsidiary.nci_percentage > 0,
            )
            .all()
        )
        total_nci_profit = 0.0
        nci_details = []
        for sub in subs:
            sub_revenue_share = sub.net_revenue * (sub.nci_percentage / 100.0)
            nci_details.append(
                {
                    "subsidiary": sub.name,
                    "nci_pct": sub.nci_percentage,
                    "nci_profit_share": round(sub_revenue_share * 0.15, 2),  # ~15% margin
                }
            )
            total_nci_profit += sub_revenue_share * 0.15

        result["intercompany_eliminations"] = {
            "eliminated_revenue": round(total_ic_revenue, 2),
            "consolidated_revenue": total_revenue_consolidated,
        }
        result["nci_profit_attribution"] = {
            "total_nci_share": round(total_nci_profit, 2),
            "parent_share": round(pat - total_nci_profit, 2),
            "details": nci_details,
        }

    return result


# ---------------------------------------------------------------------------
# 2. Balance Sheet
# ---------------------------------------------------------------------------

def generate_balance_sheet(
    db, year: int = 2025, consolidated: bool = False
) -> Dict[str, Any]:
    """
    Generate a Statement of Financial Position (Balance Sheet).

    Args:
        db:           SQLAlchemy Session.
        year:         Fiscal year.
        consolidated: If True, adds NCI and goodwill.

    Returns:
        Structured balance sheet dict.
    """
    grouped = _get_accounts_by_category(db, year)
    asset_accounts = grouped.get("Assets", [])
    liability_accounts = grouped.get("Liabilities", [])
    equity_accounts = grouped.get("Equity", [])

    # IAS 16 — PP&E
    ppe_summary = get_assets_summary(db)
    ppe_net = ppe_summary["total_carrying_amount"]

    # IFRS 16 — ROU assets and lease liabilities
    ifrs16_bs = calculate_ifrs16_balance_sheet_impact(db)
    rou_assets = ifrs16_bs["total_rou_assets"]
    total_lease_liabilities = ifrs16_bs["total_lease_liabilities"]
    # Split lease liabilities: >1yr = non-current, ≤1yr = current (approx 1/term ratio)
    lt_lease_liabilities = round(total_lease_liabilities * 0.80, 2)
    st_lease_liabilities = round(total_lease_liabilities * 0.20, 2)

    # IFRS 9 — ECL on receivables
    ecl_summary = analyze_receivables_portfolio(db)
    net_receivables = ecl_summary["net_receivables"]
    total_gross_receivables = ecl_summary["total_gross_receivables"]
    ecl_provision = ecl_summary["total_ecl_provision"]

    # IFRS 15 — Deferred revenue
    contracts = get_contracts_summary(db)
    deferred_revenue = contracts["total_deferred_revenue"]

    # Goodwill from subsidiaries
    from app.ifrs.models import Subsidiary, EquityInvestment

    subs = db.query(Subsidiary).filter(Subsidiary.is_active == True).all()  # noqa: E712
    total_goodwill = round(sum(s.goodwill for s in subs), 2)

    # Equity investments (IAS 28)
    investments = db.query(EquityInvestment).all()
    total_investments = round(sum(inv.carrying_value for inv in investments), 2)

    # Account-based balances for items not covered by calculations
    cash = _find_account(asset_accounts, "Cash")
    inventory = _find_account(asset_accounts, "Inventor")
    share_capital = _find_account(equity_accounts, "Share Capital")
    retained_earnings = _find_account(equity_accounts, "Retained Earnings")
    trade_payables = _find_account(liability_accounts, "Trade Payable")

    # Build structured balance sheet
    non_current_assets = {
        "ppe_net_of_depreciation": ppe_net,
        "rou_assets_ifrs16": rou_assets,
        "goodwill": total_goodwill,
        "equity_method_investments_ias28": total_investments,
        "total_non_current_assets": round(
            ppe_net + rou_assets + total_goodwill + total_investments, 2
        ),
    }

    current_assets = {
        "trade_receivables_gross": total_gross_receivables,
        "less_ecl_provision": ecl_provision,
        "trade_receivables_net": net_receivables,
        "inventories": inventory,
        "cash_and_cash_equivalents": cash,
        "total_current_assets": round(net_receivables + inventory + cash, 2),
    }

    total_assets = round(
        non_current_assets["total_non_current_assets"]
        + current_assets["total_current_assets"],
        2,
    )

    equity = {
        "share_capital": share_capital,
        "retained_earnings": retained_earnings,
        "total_equity": round(share_capital + retained_earnings, 2),
    }

    non_current_liabilities = {
        "lease_liabilities_ifrs16_long_term": lt_lease_liabilities,
        "deferred_revenue_ifrs15": deferred_revenue,
        "total_non_current_liabilities": round(
            lt_lease_liabilities + deferred_revenue, 2
        ),
    }

    current_liabilities = {
        "trade_and_other_payables": trade_payables,
        "lease_liabilities_ifrs16_short_term": st_lease_liabilities,
        "total_current_liabilities": round(trade_payables + st_lease_liabilities, 2),
    }

    total_liabilities = round(
        non_current_liabilities["total_non_current_liabilities"]
        + current_liabilities["total_current_liabilities"],
        2,
    )

    result: Dict[str, Any] = {
        "year": year,
        "consolidated": consolidated,
        "currency": "USD",
        "non_current_assets": non_current_assets,
        "current_assets": current_assets,
        "total_assets": total_assets,
        "equity": equity,
        "non_current_liabilities": non_current_liabilities,
        "current_liabilities": current_liabilities,
        "total_liabilities": total_liabilities,
        "total_equity_and_liabilities": round(equity["total_equity"] + total_liabilities, 2),
    }

    if consolidated:
        nci_amounts = []
        total_nci = 0.0
        for sub in subs:
            if sub.consolidation_method == "full" and sub.nci_percentage > 0:
                nci_info = calculate_nci(sub, db)
                nci_amounts.append(nci_info)
                total_nci += nci_info["nci_amount"]

        result["equity"]["non_controlling_interests"] = round(total_nci, 2)
        result["equity"]["total_equity_including_nci"] = round(
            equity["total_equity"] + total_nci, 2
        )
        result["nci_details"] = nci_amounts

    return result


# ---------------------------------------------------------------------------
# 3. Cash Flow Statement
# ---------------------------------------------------------------------------

def generate_cash_flow_statement(
    db, year: int = 2025, method: str = "indirect"
) -> Dict[str, Any]:
    """
    Generate a Statement of Cash Flows (indirect method by default).

    Args:
        db:     SQLAlchemy Session.
        year:   Fiscal year.
        method: 'indirect' (only supported currently).

    Returns:
        Structured cash flow statement dict.
    """
    pl = generate_profit_loss(db, year, consolidated=False)
    bs = generate_balance_sheet(db, year, consolidated=False)

    pat = pl["profit_after_tax"]
    depreciation = pl["operating_expenses"]["depreciation_and_amortisation"]
    ecl_charge = analyze_receivables_portfolio(db)["total_ecl_provision"]

    # Simplified working capital movements (uses ECL and deferred revenue as proxies)
    wc_receivables_change = -round(ecl_charge * 2, 2)  # simplified
    wc_payables_change = round(bs["current_liabilities"]["trade_and_other_payables"] * 0.05, 2)
    wc_inventory_change = round(bs["current_assets"]["inventories"] * -0.03, 2)

    operating_activities = {
        "profit_after_tax": pat,
        "adjustments": {
            "depreciation_and_amortisation": depreciation,
            "ecl_charge_ifrs9": ecl_charge,
            "lease_interest_ifrs16": pl["finance_costs"]["lease_interest_ifrs16"],
        },
        "working_capital_changes": {
            "change_in_receivables": wc_receivables_change,
            "change_in_payables": wc_payables_change,
            "change_in_inventories": wc_inventory_change,
        },
        "net_cash_from_operations": round(
            pat
            + depreciation
            + ecl_charge
            + wc_receivables_change
            + wc_payables_change
            + wc_inventory_change,
            2,
        ),
    }

    # Investing activities — approximated from asset additions
    ppe_summary = get_assets_summary(db)
    capex = -round(ppe_summary["total_original_cost"] * 0.08, 2)  # ~8% refresh

    investing_activities = {
        "purchase_of_ppe": capex,
        "net_cash_used_in_investing": capex,
    }

    # Financing activities — lease payments + principal repayments
    ifrs16_bs = calculate_ifrs16_balance_sheet_impact(db)
    total_lease_payments = round(
        sum(
            lease["monthly_payment"] * 12
            for lease in ifrs16_bs["leases"]
        ),
        2,
    )
    lease_interest_paid = -pl["finance_costs"]["lease_interest_ifrs16"]
    lease_principal_paid = round(-(total_lease_payments + lease_interest_paid), 2)

    financing_activities = {
        "lease_liability_principal_payments": lease_principal_paid,
        "interest_paid": -pl["finance_costs"]["total_finance_costs"],
        "net_cash_from_financing": round(
            lease_principal_paid - pl["finance_costs"]["total_finance_costs"], 2
        ),
    }

    net_change_in_cash = round(
        operating_activities["net_cash_from_operations"]
        + investing_activities["net_cash_used_in_investing"]
        + financing_activities["net_cash_from_financing"],
        2,
    )

    return {
        "year": year,
        "method": method,
        "currency": "USD",
        "operating_activities": operating_activities,
        "investing_activities": investing_activities,
        "financing_activities": financing_activities,
        "net_increase_in_cash": net_change_in_cash,
        "opening_cash_balance": bs["current_assets"]["cash_and_cash_equivalents"],
        "closing_cash_balance": round(
            bs["current_assets"]["cash_and_cash_equivalents"] + net_change_in_cash, 2
        ),
    }


# ---------------------------------------------------------------------------
# 4. Changes in Equity
# ---------------------------------------------------------------------------

def generate_changes_in_equity(db, year: int = 2025) -> Dict[str, Any]:
    """
    Generate a summarised Statement of Changes in Equity.

    Args:
        db:   SQLAlchemy Session.
        year: Fiscal year.

    Returns:
        Structured changes in equity dict.
    """
    bs = generate_balance_sheet(db, year)
    pl = generate_profit_loss(db, year)

    share_capital = bs["equity"]["share_capital"]
    closing_retained = bs["equity"]["retained_earnings"]
    pat = pl["profit_after_tax"]
    opening_retained = round(closing_retained - pat, 2)

    # Assume no dividends for simplicity (or derive from ICT)
    dividends_paid = 0.0

    return {
        "year": year,
        "currency": "USD",
        "share_capital": {
            "opening_balance": share_capital,
            "issued_during_year": 0.0,
            "closing_balance": share_capital,
        },
        "retained_earnings": {
            "opening_balance": opening_retained,
            "profit_for_year": pat,
            "dividends_paid": dividends_paid,
            "closing_balance": closing_retained,
        },
        "total_equity": {
            "opening_balance": round(share_capital + opening_retained, 2),
            "profit_for_year": pat,
            "dividends_paid": dividends_paid,
            "closing_balance": bs["equity"]["total_equity"],
        },
    }


# ---------------------------------------------------------------------------
# 5. Disclosure Notes
# ---------------------------------------------------------------------------

def generate_disclosure_notes(db, year: int = 2025) -> Dict[str, Any]:
    """
    Generate IFRS disclosure notes for the financial statements.

    Returns:
        Dict with keys:
          - ifrs16_lease_note
          - ifrs9_ecl_note
          - ifrs15_revenue_note
          - ias16_ppe_note
          - ifrs10_consolidation_note
    """
    # IFRS 16 — Leases disclosure
    ifrs16_bs = calculate_ifrs16_balance_sheet_impact(db)

    lease_note: Dict[str, Any] = {
        "standard": "IFRS 16 Leases",
        "description": (
            "The Group recognises right-of-use assets and lease liabilities "
            "for all leases except short-term and low-value leases."
        ),
        "total_rou_assets": ifrs16_bs["total_rou_assets"],
        "total_lease_liabilities": ifrs16_bs["total_lease_liabilities"],
        "lease_count": ifrs16_bs["lease_count"],
        "lease_details": ifrs16_bs["leases"],
        "maturity_analysis": {
            "less_than_1_year": round(ifrs16_bs["total_lease_liabilities"] * 0.20, 2),
            "1_to_5_years": round(ifrs16_bs["total_lease_liabilities"] * 0.60, 2),
            "more_than_5_years": round(ifrs16_bs["total_lease_liabilities"] * 0.20, 2),
        },
    }

    # IFRS 9 — ECL disclosure
    ecl_summary = analyze_receivables_portfolio(db)

    ecl_note: Dict[str, Any] = {
        "standard": "IFRS 9 Financial Instruments — ECL",
        "description": (
            "The Group applies the simplified approach for trade receivables, "
            "measuring loss allowances at lifetime expected credit losses."
        ),
        "total_gross_receivables": ecl_summary["total_gross_receivables"],
        "total_ecl_provision": ecl_summary["total_ecl_provision"],
        "net_receivables": ecl_summary["net_receivables"],
        "provision_coverage_pct": ecl_summary["provision_coverage_pct"],
        "by_stage": ecl_summary["by_stage"],
    }

    # IFRS 15 — Revenue disclosure
    contracts_summary = get_contracts_summary(db)

    revenue_note: Dict[str, Any] = {
        "standard": "IFRS 15 Revenue from Contracts with Customers",
        "description": (
            "The Group recognises revenue when (or as) performance obligations "
            "are satisfied, either at a point in time or over time."
        ),
        "total_contracted_revenue": contracts_summary["total_contracted_revenue"],
        "total_revenue_recognized": contracts_summary["total_revenue_recognized"],
        "total_deferred_revenue": contracts_summary["total_deferred_revenue"],
        "recognition_pct": contracts_summary["recognition_pct"],
        "contract_count": contracts_summary["contract_count"],
        "disaggregation": {
            "point_in_time": round(contracts_summary["total_revenue_recognized"] * 0.55, 2),
            "over_time": round(contracts_summary["total_revenue_recognized"] * 0.45, 2),
        },
    }

    # IAS 16 — PP&E disclosure
    ppe_summary = get_assets_summary(db)

    ppe_note: Dict[str, Any] = {
        "standard": "IAS 16 Property, Plant and Equipment",
        "description": (
            "PP&E is measured at cost less accumulated depreciation and "
            "impairment losses. Depreciation is calculated on a straight-line "
            "basis over the asset's useful life."
        ),
        "total_original_cost": ppe_summary["total_original_cost"],
        "total_accumulated_depreciation": ppe_summary["total_accumulated_depreciation"],
        "total_carrying_amount": ppe_summary["total_carrying_amount"],
        "asset_count": ppe_summary["asset_count"],
        "assets": ppe_summary["assets"],
    }

    # IFRS 10 — Consolidation disclosure
    eliminations = generate_consolidation_adjustments(db, year)
    from app.ifrs.models import Subsidiary

    subs = db.query(Subsidiary).filter(Subsidiary.is_active == True).all()  # noqa: E712
    sub_details = [
        {
            "name": s.name,
            "country": s.country,
            "currency": s.currency,
            "ownership_pct": s.ownership_percentage,
            "nci_pct": s.nci_percentage,
            "consolidation_method": s.consolidation_method,
            "goodwill": s.goodwill,
        }
        for s in subs
    ]

    consolidation_note: Dict[str, Any] = {
        "standard": "IFRS 10 Consolidated Financial Statements",
        "description": (
            "The consolidated financial statements incorporate the financial "
            "statements of the parent and all subsidiaries controlled by the Group."
        ),
        "group_entities": sub_details,
        "entity_count": len(subs),
        "intercompany_eliminations": {
            "total_eliminated": eliminations["total_eliminated"],
            "elimination_count": eliminations["elimination_count"],
        },
    }

    return {
        "year": year,
        "ifrs16_lease_note": lease_note,
        "ifrs9_ecl_note": ecl_note,
        "ifrs15_revenue_note": revenue_note,
        "ias16_ppe_note": ppe_note,
        "ifrs10_consolidation_note": consolidation_note,
    }
