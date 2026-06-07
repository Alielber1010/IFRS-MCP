"""
IFRS 15 — Revenue from Contracts with Customers
Revenue recognition calculation engine.
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Dict, Any, List, Optional


def allocate_transaction_price(
    total_price: float,
    performance_obligations: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Allocate the transaction price across performance obligations
    based on relative standalone selling prices (SSP).

    Args:
        total_price:              Total contract transaction price.
        performance_obligations:  List of dicts, each with at least:
                                    - description             : str
                                    - standalone_selling_price: float

    Returns:
        A copy of the input list enriched with:
          - allocated_revenue : float
          - allocation_pct    : float
    """
    total_ssp = sum(po["standalone_selling_price"] for po in performance_obligations)
    if total_ssp == 0:
        return performance_obligations

    result: List[Dict[str, Any]] = []
    allocated_so_far = 0.0

    for i, po in enumerate(performance_obligations):
        if i == len(performance_obligations) - 1:
            # Last obligation gets the remainder to avoid rounding gaps
            allocated = round(total_price - allocated_so_far, 2)
        else:
            ratio = po["standalone_selling_price"] / total_ssp
            allocated = round(total_price * ratio, 2)
            allocated_so_far += allocated

        result.append(
            {
                **po,
                "allocated_revenue": allocated,
                "allocation_pct": round(
                    po["standalone_selling_price"] / total_ssp * 100, 2
                ),
            }
        )

    return result


def calculate_revenue_recognized(
    obligation: Any,
    as_of_date: Optional[date] = None,
) -> Dict[str, Any]:
    """
    Determine how much revenue should be recognised for a single
    performance obligation as of a given date.

    Point-in-time:  Full allocated revenue recognised when/if delivered
                    (using percentage_complete == 100 or end_date reached).
    Over-time:      Proportional based on percentage_complete.

    Args:
        obligation:  PerformanceObligation ORM instance.
        as_of_date:  Valuation date; defaults to today.

    Returns:
        Dict with:
          - description         : str
          - recognition_method  : str
          - allocated_revenue   : float
          - revenue_recognized  : float
          - percentage_complete : float
          - deferred_revenue    : float
    """
    if as_of_date is None:
        as_of_date = date.today()

    method = obligation.recognition_method
    allocated = obligation.allocated_revenue or 0.0

    if method == "point_in_time":
        pct_complete = obligation.percentage_complete or 0.0
        # Recognise only if fully complete (100%) or end_date has passed
        end = obligation.end_date
        if isinstance(end, datetime):
            end = end.date()

        if pct_complete >= 100.0 or (end is not None and as_of_date >= end):
            recognized = allocated
            pct_complete = 100.0
        else:
            recognized = 0.0
    else:  # over_time
        pct_complete = obligation.percentage_complete or 0.0

        # If we have a date range, derive completion from elapsed time
        start = obligation.start_date
        end = obligation.end_date
        if isinstance(start, datetime):
            start = start.date()
        if isinstance(end, datetime):
            end = end.date()

        if start and end and start < end:
            total_days = (end - start).days
            elapsed_days = min((as_of_date - start).days, total_days)
            elapsed_days = max(elapsed_days, 0)
            pct_complete = round(elapsed_days / total_days * 100, 2)
        else:
            pct_complete = obligation.percentage_complete or 0.0

        pct_complete = min(pct_complete, 100.0)
        recognized = round(allocated * pct_complete / 100.0, 2)

    deferred = round(allocated - recognized, 2)

    return {
        "description": obligation.description,
        "recognition_method": method,
        "allocated_revenue": allocated,
        "percentage_complete": pct_complete,
        "revenue_recognized": recognized,
        "deferred_revenue": deferred,
    }


def get_contracts_summary(db, as_of_date: Optional[date] = None) -> Dict[str, Any]:
    """
    Return all revenue contracts with per-obligation recognition status.

    Args:
        db:          SQLAlchemy Session.
        as_of_date:  Valuation date; defaults to today.

    Returns:
        Dict with:
          - as_of_date                   : str
          - total_contracted_revenue     : float
          - total_revenue_recognized     : float
          - total_deferred_revenue       : float
          - recognition_pct              : float
          - contract_count               : int
          - contracts                    : list of contract detail dicts
    """
    from app.ifrs.models import RevenueContract, PerformanceObligation

    if as_of_date is None:
        as_of_date = date.today()

    contracts = (
        db.query(RevenueContract)
        .filter(RevenueContract.is_active == True)  # noqa: E712
        .all()
    )

    total_contracted = 0.0
    total_recognized = 0.0
    contract_summaries: List[Dict[str, Any]] = []

    for contract in contracts:
        obligations = (
            db.query(PerformanceObligation)
            .filter(PerformanceObligation.contract_id == contract.id)
            .all()
        )

        ob_details: List[Dict[str, Any]] = []
        contract_recognized = 0.0

        for ob in obligations:
            detail = calculate_revenue_recognized(ob, as_of_date)
            ob_details.append(detail)
            contract_recognized += detail["revenue_recognized"]

        total_contracted += contract.total_transaction_price
        total_recognized += contract_recognized

        contract_summaries.append(
            {
                "contract_number": contract.contract_number,
                "customer_name": contract.customer_name,
                "currency": contract.currency,
                "total_transaction_price": contract.total_transaction_price,
                "total_recognized": round(contract_recognized, 2),
                "total_deferred": round(
                    contract.total_transaction_price - contract_recognized, 2
                ),
                "recognition_pct": round(
                    contract_recognized / contract.total_transaction_price * 100, 2
                )
                if contract.total_transaction_price
                else 0.0,
                "performance_obligations": ob_details,
            }
        )

    total_deferred = round(total_contracted - total_recognized, 2)

    return {
        "as_of_date": str(as_of_date),
        "total_contracted_revenue": round(total_contracted, 2),
        "total_revenue_recognized": round(total_recognized, 2),
        "total_deferred_revenue": total_deferred,
        "recognition_pct": round(
            total_recognized / total_contracted * 100, 2
        )
        if total_contracted
        else 0.0,
        "contract_count": len(contracts),
        "contracts": contract_summaries,
    }
