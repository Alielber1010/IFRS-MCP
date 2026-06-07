"""
IFRS 16 — Leases
Calculation engine for lease liabilities, right-of-use assets, and amortisation schedules.
"""
from __future__ import annotations

from typing import List, Dict, Any, Optional


def calculate_lease_liability(
    annual_payment: float,
    lease_term_years: int,
    ibr: float,
) -> float:
    """
    Present value of future lease payments.

    Formula: Σ  payment / (1 + r)^t   for t = 1 … n

    Args:
        annual_payment:   Annual lease payment (cash basis).
        lease_term_years: Total lease term in years.
        ibr:              Incremental borrowing rate as a decimal (e.g. 0.06 for 6%).

    Returns:
        Present value of the lease liability (rounded to 2 dp).
    """
    if ibr <= 0:
        return round(annual_payment * lease_term_years, 2)

    pv = sum(
        annual_payment / ((1 + ibr) ** t)
        for t in range(1, lease_term_years + 1)
    )
    return round(pv, 2)


def calculate_rou_asset(
    lease_liability: float,
    initial_direct_costs: float = 0.0,
) -> float:
    """
    Right-of-use asset = lease liability + initial direct costs.

    Args:
        lease_liability:       Present value of lease liability at commencement.
        initial_direct_costs:  Any incremental costs incurred to obtain the lease.

    Returns:
        Initial carrying amount of the ROU asset (rounded to 2 dp).
    """
    return round(lease_liability + initial_direct_costs, 2)


def generate_lease_schedule(
    lease_liability: float,
    monthly_payment: float,
    monthly_rate: float,
    months: int,
) -> List[Dict[str, Any]]:
    """
    Generate a month-by-month lease amortisation schedule.

    Args:
        lease_liability: Opening lease liability balance.
        monthly_payment: Fixed monthly cash payment.
        monthly_rate:    Monthly interest rate as a decimal (IBR / 12).
        months:          Total number of months in the lease term.

    Returns:
        List of dicts, one per month, each containing:
          - month               : int
          - opening_liability   : float
          - interest_charge     : float
          - payment             : float
          - closing_liability   : float
          - rou_depreciation    : float (straight-line over lease term)
    """
    initial_rou = calculate_rou_asset(lease_liability)
    monthly_rou_depreciation = round(initial_rou / months, 2)

    schedule: List[Dict[str, Any]] = []
    opening = lease_liability

    for month in range(1, months + 1):
        interest = round(opening * monthly_rate, 2)
        closing = round(opening + interest - monthly_payment, 2)
        # Prevent floating-point drift into negative on last payment
        if month == months:
            closing = 0.0

        schedule.append(
            {
                "month": month,
                "opening_liability": round(opening, 2),
                "interest_charge": interest,
                "payment": monthly_payment,
                "closing_liability": closing,
                "rou_depreciation": monthly_rou_depreciation,
            }
        )
        opening = closing

    return schedule


def calculate_ifrs16_balance_sheet_impact(db) -> Dict[str, Any]:
    """
    Query all active leases from the database and return consolidated
    balance-sheet impact (total ROU assets and total lease liabilities).

    Args:
        db: SQLAlchemy Session.

    Returns:
        Dict with:
          - total_rou_assets          : float
          - total_lease_liabilities   : float
          - lease_count               : int
          - leases                    : list of per-lease detail dicts
    """
    from app.ifrs.models import Lease

    active_leases = db.query(Lease).filter(Lease.is_active == True).all()  # noqa: E712

    lease_details = []
    total_rou = 0.0
    total_liability = 0.0

    for lease in active_leases:
        # Recalculate current values using stored fields
        lease_term_years = lease.lease_term_months / 12
        ibr = lease.incremental_borrowing_rate
        annual_payment = lease.annual_payment

        pv_liability = calculate_lease_liability(annual_payment, int(round(lease_term_years)), ibr)
        rou = calculate_rou_asset(pv_liability)

        total_rou += lease.rou_asset if lease.rou_asset else rou
        total_liability += lease.lease_liability if lease.lease_liability else pv_liability

        lease_details.append(
            {
                "lease_name": lease.lease_name,
                "asset_type": lease.asset_type,
                "currency": lease.currency,
                "lease_term_months": lease.lease_term_months,
                "monthly_payment": lease.monthly_payment,
                "ibr_pct": round(ibr * 100, 2),
                "rou_asset": round(lease.rou_asset or rou, 2),
                "lease_liability": round(lease.lease_liability or pv_liability, 2),
                "commencement_date": str(lease.commencement_date),
            }
        )

    return {
        "total_rou_assets": round(total_rou, 2),
        "total_lease_liabilities": round(total_liability, 2),
        "lease_count": len(active_leases),
        "leases": lease_details,
    }
