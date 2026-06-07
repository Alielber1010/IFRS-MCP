"""
IFRS 10 — Consolidated Financial Statements
Consolidation calculation engine: NCI, goodwill, intercompany eliminations.
"""
from __future__ import annotations

from typing import Dict, Any, List


def calculate_nci(subsidiary: Any, db) -> Dict[str, Any]:
    """
    Calculate Non-Controlling Interests (NCI) for a subsidiary.

    NCI = subsidiary net assets × nci_percentage

    Net assets = total_assets − total_liabilities

    Args:
        subsidiary: Subsidiary ORM instance.
        db:         SQLAlchemy Session (not used directly but kept for extensibility).

    Returns:
        Dict with:
          - subsidiary_name : str
          - net_assets      : float
          - nci_percentage  : float
          - nci_amount      : float
          - parent_equity   : float
    """
    net_assets = round(subsidiary.total_assets - subsidiary.total_liabilities, 2)
    nci_pct = subsidiary.nci_percentage or 0.0
    nci_amount = round(net_assets * nci_pct / 100.0, 2)
    parent_equity = round(net_assets - nci_amount, 2)

    return {
        "subsidiary_name": subsidiary.name,
        "total_assets": subsidiary.total_assets,
        "total_liabilities": subsidiary.total_liabilities,
        "net_assets": net_assets,
        "nci_percentage": nci_pct,
        "nci_amount": nci_amount,
        "parent_equity_share": parent_equity,
    }


def calculate_goodwill(
    acquisition_cost: float,
    fair_value_net_assets: float,
    ownership_pct: float,
) -> Dict[str, Any]:
    """
    Calculate goodwill arising on acquisition.

    Goodwill = acquisition cost − (fair value of net assets × ownership %)

    Args:
        acquisition_cost:       Total consideration paid by the group.
        fair_value_net_assets:  Fair value of the acquiree's net identifiable assets.
        ownership_pct:          Parent's ownership percentage (0–100).

    Returns:
        Dict with:
          - acquisition_cost          : float
          - fair_value_net_assets     : float
          - ownership_pct             : float
          - group_share_net_assets    : float
          - goodwill                  : float
          - is_bargain_purchase       : bool
    """
    group_share = round(fair_value_net_assets * ownership_pct / 100.0, 2)
    goodwill = round(acquisition_cost - group_share, 2)

    return {
        "acquisition_cost": round(acquisition_cost, 2),
        "fair_value_net_assets": round(fair_value_net_assets, 2),
        "ownership_pct": ownership_pct,
        "group_share_net_assets": group_share,
        "goodwill": goodwill,
        "is_bargain_purchase": goodwill < 0,
    }


def get_intercompany_eliminations(db, year: int) -> Dict[str, Any]:
    """
    Retrieve all intercompany transactions for a given year and identify
    which ones need elimination.

    Args:
        db:   SQLAlchemy Session.
        year: Fiscal year.

    Returns:
        Dict with:
          - year               : int
          - transaction_count  : int
          - total_amount       : float
          - transactions       : list of ICT detail dicts
    """
    from app.ifrs.models import IntercompanyTransaction

    icts = (
        db.query(IntercompanyTransaction)
        .filter(IntercompanyTransaction.year == year)
        .all()
    )

    details: List[Dict[str, Any]] = []
    total_amount = 0.0

    for ict in icts:
        details.append(
            {
                "id": ict.id,
                "from_entity": ict.from_entity,
                "to_entity": ict.to_entity,
                "transaction_type": ict.transaction_type,
                "amount": ict.amount,
                "currency": ict.currency,
                "transaction_date": str(ict.transaction_date),
                "profit_in_inventory": ict.profit_in_inventory,
                "is_eliminated": ict.is_eliminated,
            }
        )
        total_amount += ict.amount

    return {
        "year": year,
        "transaction_count": len(icts),
        "total_amount": round(total_amount, 2),
        "transactions": details,
    }


def generate_consolidation_adjustments(db, year: int) -> Dict[str, Any]:
    """
    Generate elimination journal entries for all intercompany transactions.

    Adjustment types:
      - Revenue / cost elimination   (sales between group entities)
      - Management fee elimination
      - Dividend elimination
      - Unrealised profit in inventory (IFRS 10 §B86)

    Args:
        db:   SQLAlchemy Session.
        year: Fiscal year.

    Returns:
        Dict with:
          - year                : int
          - elimination_entries : list of journal entry dicts
          - total_eliminated    : float
    """
    from app.ifrs.models import IntercompanyTransaction

    icts = (
        db.query(IntercompanyTransaction)
        .filter(IntercompanyTransaction.year == year)
        .all()
    )

    elimination_entries: List[Dict[str, Any]] = []
    total_eliminated = 0.0

    for ict in icts:
        entry: Dict[str, Any] = {
            "from_entity": ict.from_entity,
            "to_entity": ict.to_entity,
            "transaction_type": ict.transaction_type,
            "amount": ict.amount,
            "currency": ict.currency,
        }

        if ict.transaction_type == "sales":
            entry["debit_account"] = "Revenue (Intercompany)"
            entry["credit_account"] = "Cost of Sales (Intercompany)"
            entry["description"] = (
                f"Eliminate intercompany sales from {ict.from_entity} to {ict.to_entity}"
            )
        elif ict.transaction_type == "management_fees":
            entry["debit_account"] = "Management Fee Income (Intercompany)"
            entry["credit_account"] = "Management Fee Expense (Intercompany)"
            entry["description"] = (
                f"Eliminate management fee from {ict.from_entity} to {ict.to_entity}"
            )
        elif ict.transaction_type == "dividends":
            entry["debit_account"] = "Dividend Income (Intercompany)"
            entry["credit_account"] = "Dividends Payable (Intercompany)"
            entry["description"] = (
                f"Eliminate intercompany dividend from {ict.from_entity} to {ict.to_entity}"
            )
        elif ict.transaction_type == "loans":
            entry["debit_account"] = "Intercompany Loan Payable"
            entry["credit_account"] = "Intercompany Loan Receivable"
            entry["description"] = (
                f"Eliminate intercompany loan between {ict.from_entity} and {ict.to_entity}"
            )
        else:
            entry["debit_account"] = "Intercompany Income"
            entry["credit_account"] = "Intercompany Expense"
            entry["description"] = (
                f"Eliminate intercompany transaction: {ict.transaction_type}"
            )

        elimination_entries.append(entry)
        total_eliminated += ict.amount

        # Additional entry for unrealised profit in inventory
        if ict.profit_in_inventory and ict.profit_in_inventory > 0:
            elimination_entries.append(
                {
                    "from_entity": ict.from_entity,
                    "to_entity": ict.to_entity,
                    "transaction_type": "unrealised_profit_in_inventory",
                    "amount": ict.profit_in_inventory,
                    "currency": ict.currency,
                    "debit_account": "Retained Earnings / Cost of Sales",
                    "credit_account": "Inventory",
                    "description": (
                        f"Eliminate unrealised profit in inventory: "
                        f"{ict.from_entity} → {ict.to_entity}"
                    ),
                }
            )

    return {
        "year": year,
        "elimination_count": len(elimination_entries),
        "total_eliminated": round(total_eliminated, 2),
        "elimination_entries": elimination_entries,
    }
