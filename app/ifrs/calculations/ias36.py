"""
IAS 36 — Impairment of Assets
Impairment testing and value-in-use DCF calculation engine.
"""
from __future__ import annotations

from typing import Dict, Any, List, Optional


def calculate_value_in_use(
    future_cash_flows: List[float],
    discount_rate: float,
) -> float:
    """
    Calculate value-in-use using a discounted cash-flow model.

    Formula: VIU = Σ  CF_t / (1 + r)^t   for t = 1 … n

    Args:
        future_cash_flows: List of expected future cash flows, one per period.
                           Period 1 starts at index 0.
        discount_rate:     Pre-tax discount rate as a decimal (e.g. 0.12 for 12%).

    Returns:
        Value in use (rounded to 2 dp).
    """
    if discount_rate < 0:
        raise ValueError("Discount rate must be non-negative.")

    viu = sum(
        cf / ((1 + discount_rate) ** (t + 1))
        for t, cf in enumerate(future_cash_flows)
    )
    return round(viu, 2)


def perform_impairment_test(
    carrying_amount: float,
    fair_value_less_costs: float,
    value_in_use: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Perform an IAS 36 impairment test for an asset or cash-generating unit.

    Recoverable amount = MAX(fair value less costs to sell, value in use).
    Impairment loss    = MAX(0, carrying amount − recoverable amount).

    Args:
        carrying_amount:        Current net book value of the asset / CGU.
        fair_value_less_costs:  Fair value less costs of disposal (FVLCD).
        value_in_use:           DCF value in use; if None, uses FVLCD only.

    Returns:
        Dict with:
          - carrying_amount          : float
          - fair_value_less_costs    : float
          - value_in_use             : float or None
          - recoverable_amount       : float
          - impairment_loss          : float
          - is_impaired              : bool
          - headroom                 : float  (positive = no impairment cushion)
          - basis_for_recoverable    : str    ('fvlcd' or 'viu' or 'fvlcd_only')
    """
    if value_in_use is not None:
        recoverable_amount = max(fair_value_less_costs, value_in_use)
        basis = "fvlcd" if fair_value_less_costs >= value_in_use else "viu"
    else:
        recoverable_amount = fair_value_less_costs
        basis = "fvlcd_only"

    impairment_loss = max(0.0, carrying_amount - recoverable_amount)
    is_impaired = impairment_loss > 0
    headroom = round(recoverable_amount - carrying_amount, 2)

    return {
        "carrying_amount": round(carrying_amount, 2),
        "fair_value_less_costs": round(fair_value_less_costs, 2),
        "value_in_use": round(value_in_use, 2) if value_in_use is not None else None,
        "recoverable_amount": round(recoverable_amount, 2),
        "impairment_loss": round(impairment_loss, 2),
        "is_impaired": is_impaired,
        "headroom": headroom,
        "basis_for_recoverable": basis,
    }
