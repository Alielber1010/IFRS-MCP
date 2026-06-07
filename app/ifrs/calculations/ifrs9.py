"""
IFRS 9 — Financial Instruments
Expected Credit Loss (ECL) calculation engine.

Staging grid:
  Stage 1 :   0 – 30 days overdue  → 12-month ECL  ~1.5%
  Stage 2 :  31 – 90 days overdue  → Lifetime ECL  ~10%
  Stage 3 :  90+  days overdue     → Credit-impaired (lifetime ECL) ~45%
"""
from __future__ import annotations

from typing import Dict, Any, List


# ---------------------------------------------------------------------------
# Stage / rate constants
# ---------------------------------------------------------------------------
ECL_RATES: Dict[int, float] = {
    1: 0.015,   # 12-month ECL
    2: 0.10,    # Lifetime ECL
    3: 0.45,    # Credit-impaired
}

STAGE_LABELS: Dict[int, str] = {
    1: "Stage 1 – 12-month ECL (0-30 days)",
    2: "Stage 2 – Lifetime ECL (31-90 days)",
    3: "Stage 3 – Credit-impaired (90+ days)",
}


def determine_ecl_stage(days_overdue: int) -> int:
    """
    Classify a receivable into an ECL stage based on days past due.

    Args:
        days_overdue: Number of calendar days the invoice is overdue
                      (0 = current / not yet due).

    Returns:
        1, 2, or 3 (int).
    """
    if days_overdue <= 30:
        return 1
    elif days_overdue <= 90:
        return 2
    else:
        return 3


def calculate_ecl_provision(outstanding_amount: float, ecl_stage: int) -> Dict[str, Any]:
    """
    Calculate the ECL provision for a single receivable.

    Args:
        outstanding_amount: Gross carrying amount of the receivable.
        ecl_stage:          ECL stage (1, 2, or 3).

    Returns:
        Dict with:
          - ecl_stage       : int
          - stage_label     : str
          - ecl_rate        : float
          - ecl_provision   : float
          - net_carrying    : float
    """
    if ecl_stage not in ECL_RATES:
        raise ValueError(f"Invalid ECL stage: {ecl_stage}. Must be 1, 2, or 3.")

    rate = ECL_RATES[ecl_stage]
    provision = round(outstanding_amount * rate, 2)
    net_carrying = round(outstanding_amount - provision, 2)

    return {
        "ecl_stage": ecl_stage,
        "stage_label": STAGE_LABELS[ecl_stage],
        "ecl_rate": rate,
        "ecl_provision": provision,
        "net_carrying": net_carrying,
    }


def analyze_receivables_portfolio(db) -> Dict[str, Any]:
    """
    Load all receivables from the database and produce a portfolio-level
    ECL summary broken down by stage.

    Args:
        db: SQLAlchemy Session.

    Returns:
        Dict with:
          - total_receivables       : float  (gross)
          - total_ecl_provision     : float
          - net_receivables         : float
          - provision_coverage_pct  : float
          - by_stage                : list of per-stage summary dicts
          - receivable_count        : int
          - stage_distribution      : dict of stage → count
    """
    from app.ifrs.models import Receivable

    receivables: List[Receivable] = db.query(Receivable).all()

    stage_buckets: Dict[int, Dict[str, Any]] = {
        1: {"stage": 1, "label": STAGE_LABELS[1], "count": 0, "gross_amount": 0.0, "ecl_provision": 0.0},
        2: {"stage": 2, "label": STAGE_LABELS[2], "count": 0, "gross_amount": 0.0, "ecl_provision": 0.0},
        3: {"stage": 3, "label": STAGE_LABELS[3], "count": 0, "gross_amount": 0.0, "ecl_provision": 0.0},
    }

    for rec in receivables:
        # Re-derive stage from days_overdue to ensure consistency
        stage = determine_ecl_stage(rec.days_overdue)
        rate = ECL_RATES[stage]
        provision = round(rec.outstanding_amount * rate, 2)

        bucket = stage_buckets[stage]
        bucket["count"] += 1
        bucket["gross_amount"] = round(bucket["gross_amount"] + rec.outstanding_amount, 2)
        bucket["ecl_provision"] = round(bucket["ecl_provision"] + provision, 2)

    total_gross = sum(b["gross_amount"] for b in stage_buckets.values())
    total_provision = sum(b["ecl_provision"] for b in stage_buckets.values())
    net_receivables = round(total_gross - total_provision, 2)
    coverage_pct = round((total_provision / total_gross * 100) if total_gross else 0.0, 2)

    # Add net amounts per stage
    by_stage: List[Dict[str, Any]] = []
    for stage_id in [1, 2, 3]:
        b = stage_buckets[stage_id]
        b["net_amount"] = round(b["gross_amount"] - b["ecl_provision"], 2)
        b["ecl_rate_pct"] = round(ECL_RATES[stage_id] * 100, 2)
        by_stage.append(b)

    return {
        "total_gross_receivables": round(total_gross, 2),
        "total_ecl_provision": round(total_provision, 2),
        "net_receivables": net_receivables,
        "provision_coverage_pct": coverage_pct,
        "receivable_count": len(receivables),
        "stage_distribution": {
            f"stage_{s}": stage_buckets[s]["count"] for s in [1, 2, 3]
        },
        "by_stage": by_stage,
    }
