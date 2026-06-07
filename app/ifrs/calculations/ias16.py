"""
IAS 16 — Property, Plant and Equipment
Depreciation calculation engine supporting straight-line and declining-balance methods.
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Dict, Any, List, Optional


def calculate_annual_depreciation(
    cost: float,
    residual_value: float,
    useful_life: int,
    method: str = "straight_line",
) -> float:
    """
    Calculate the annual depreciation charge.

    Args:
        cost:           Original acquisition cost.
        residual_value: Estimated residual (scrap) value at end of useful life.
        useful_life:    Total useful life in years.
        method:         'straight_line' or 'declining_balance'.

    Returns:
        Annual depreciation amount (rounded to 2 dp).

    Notes:
        - Straight-line  : (cost − residual) / useful_life
        - Declining-balance: uses a rate = 2 / useful_life applied to the
          net book value (double-declining balance approximation).
    """
    depreciable_amount = cost - residual_value

    if method == "straight_line":
        if useful_life <= 0:
            return 0.0
        return round(depreciable_amount / useful_life, 2)

    elif method == "declining_balance":
        # Double-declining rate applied to depreciable amount in Year 1
        rate = 2.0 / useful_life
        return round(depreciable_amount * rate, 2)

    else:
        raise ValueError(f"Unsupported depreciation method: {method}")


def calculate_carrying_amount(
    cost: float,
    residual_value: float,
    useful_life: int,
    years_held: float,
    method: str = "straight_line",
) -> Dict[str, float]:
    """
    Calculate the carrying (net book) value at a given point in time.

    Args:
        cost:           Original acquisition cost.
        residual_value: Estimated residual value.
        useful_life:    Total useful life in years.
        years_held:     How many years the asset has been held (can be fractional).
        method:         'straight_line' or 'declining_balance'.

    Returns:
        Dict with:
          - accumulated_depreciation : float
          - carrying_amount          : float
          - fully_depreciated        : bool
    """
    depreciable_amount = cost - residual_value
    years_held = min(years_held, useful_life)  # Can't depreciate beyond useful life

    if method == "straight_line":
        annual_dep = depreciable_amount / useful_life if useful_life > 0 else 0.0
        accumulated = round(annual_dep * years_held, 2)

    elif method == "declining_balance":
        rate = 2.0 / useful_life
        book_value = depreciable_amount
        accumulated = 0.0
        whole_years = int(years_held)
        fraction = years_held - whole_years

        for _ in range(whole_years):
            dep = book_value * rate
            accumulated += dep
            book_value -= dep

        # Fractional year
        if fraction > 0:
            dep = book_value * rate * fraction
            accumulated += dep

        accumulated = round(accumulated, 2)

    else:
        raise ValueError(f"Unsupported depreciation method: {method}")

    accumulated = min(accumulated, depreciable_amount)
    carrying = round(cost - accumulated, 2)
    carrying = max(carrying, residual_value)

    return {
        "accumulated_depreciation": accumulated,
        "carrying_amount": carrying,
        "fully_depreciated": carrying <= residual_value,
    }


def calculate_depreciation_schedule(
    asset: Any,
    as_of_date: Optional[date] = None,
) -> Dict[str, Any]:
    """
    Produce a depreciation summary for a single FixedAsset model instance.

    Args:
        asset:       FixedAsset ORM instance.
        as_of_date:  Reporting date; defaults to today.

    Returns:
        Dict with:
          - asset_name              : str
          - annual_depreciation     : float
          - accumulated_depreciation: float
          - carrying_amount         : float
          - remaining_life_years    : float
          - fully_depreciated       : bool
          - years_held              : float
          - method                  : str
    """
    if as_of_date is None:
        as_of_date = date.today()

    acq = asset.acquisition_date
    if isinstance(acq, datetime):
        acq = acq.date()

    delta_days = (as_of_date - acq).days
    years_held = max(0.0, delta_days / 365.25)

    annual_dep = calculate_annual_depreciation(
        cost=asset.acquisition_cost,
        residual_value=asset.residual_value,
        useful_life=asset.useful_life_years,
        method=asset.depreciation_method,
    )

    carrying_info = calculate_carrying_amount(
        cost=asset.acquisition_cost,
        residual_value=asset.residual_value,
        useful_life=asset.useful_life_years,
        years_held=years_held,
        method=asset.depreciation_method,
    )

    remaining_life = max(0.0, round(asset.useful_life_years - years_held, 2))

    return {
        "asset_name": asset.name,
        "asset_category": asset.asset_category,
        "acquisition_cost": asset.acquisition_cost,
        "residual_value": asset.residual_value,
        "useful_life_years": asset.useful_life_years,
        "method": asset.depreciation_method,
        "years_held": round(years_held, 2),
        "annual_depreciation": annual_dep,
        "accumulated_depreciation": carrying_info["accumulated_depreciation"],
        "carrying_amount": carrying_info["carrying_amount"],
        "remaining_life_years": remaining_life,
        "fully_depreciated": carrying_info["fully_depreciated"],
    }


def get_assets_summary(db, as_of_date: Optional[date] = None) -> Dict[str, Any]:
    """
    Return all fixed assets with current depreciation status.

    Args:
        db:          SQLAlchemy Session.
        as_of_date:  Valuation date; defaults to today.

    Returns:
        Dict with:
          - as_of_date             : str
          - total_original_cost    : float
          - total_accumulated_dep  : float
          - total_carrying_amount  : float
          - asset_count            : int
          - assets                 : list of per-asset schedule dicts
    """
    from app.ifrs.models import FixedAsset

    if as_of_date is None:
        as_of_date = date.today()

    assets: List[FixedAsset] = db.query(FixedAsset).all()

    results: List[Dict[str, Any]] = []
    total_cost = 0.0
    total_acc_dep = 0.0
    total_carrying = 0.0

    for asset in assets:
        schedule = calculate_depreciation_schedule(asset, as_of_date)
        results.append(schedule)
        total_cost += asset.acquisition_cost
        total_acc_dep += schedule["accumulated_depreciation"]
        total_carrying += schedule["carrying_amount"]

    return {
        "as_of_date": str(as_of_date),
        "total_original_cost": round(total_cost, 2),
        "total_accumulated_depreciation": round(total_acc_dep, 2),
        "total_carrying_amount": round(total_carrying, 2),
        "asset_count": len(assets),
        "assets": results,
    }
