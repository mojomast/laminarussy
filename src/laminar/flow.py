"""Core flow analysis instruments."""
from __future__ import annotations

import math
import statistics
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Dict, List, Tuple

from laminar.parser import Transaction


@dataclass
class FlowAnalysis:
    transactions: List[Transaction]
    reynolds: float = field(init=False, default=0.0)
    flow_regime: str = field(init=False, default="")
    vortices: List[Dict] = field(init=False, default_factory=list)
    boundary_friction: float = field(init=False, default=0.0)
    bernoulli: Dict = field(init=False, default_factory=dict)
    viscosity: Dict[str, float] = field(init=False, default_factory=dict)
    daily_net: Dict[date, float] = field(init=False, default_factory=dict)
    income_by_period: Dict[str, float] = field(init=False, default_factory=dict)
    expense_by_period: Dict[str, float] = field(init=False, default_factory=dict)

    def __post_init__(self):
        self.daily_net = _compute_daily_net(self.transactions)
        self.reynolds = reynolds_number(self.daily_net)
        self.flow_regime = "turbulent" if self.reynolds > 2000 else "laminar"
        self.vortices = detect_vortices(self.transactions)
        self.boundary_friction = boundary_layer_friction(self.transactions)
        self.bernoulli = bernoulli_analysis(self.transactions)
        self.viscosity = viscosity_scores(self.transactions)
        self.income_by_period = _sum_by_period(
            [t for t in self.transactions if t.amount > 0]
        )
        self.expense_by_period = _sum_by_period(
            [t for t in self.transactions if t.amount < 0]
        )


def _compute_daily_net(transactions: List[Transaction]) -> Dict[date, float]:
    daily: Dict[date, float] = defaultdict(float)
    for t in transactions:
        daily[t.date] += t.amount
    return dict(daily)


def _sum_by_period(transactions: List[Transaction]) -> Dict[str, float]:
    period: Dict[str, float] = defaultdict(float)
    for t in transactions:
        key = t.date.strftime("%Y-%m")
        period[key] += t.amount
    return dict(period)


def reynolds_number(daily_net: Dict[date, float]) -> float:
    """Financial Reynolds number: scaled coefficient of variation of daily net flow.

    Uses a financial scaling factor so that typical household budgets
    map into the familiar >2000 turbulent / <2000 laminar regime.
    """
    values = list(daily_net.values())
    if len(values) < 2:
        return 0.0
    mean_val = statistics.mean(values)
    if mean_val == 0:
        mean_val = 1e-9
    std_val = statistics.stdev(values)
    cv = std_val / abs(mean_val)
    # Scale CV up to fluid-dynamics-like magnitude
    scaled = cv * 1000.0
    return scaled


def detect_vortices(
    transactions: List[Transaction],
    window_days: int = 30,
    overspend_threshold: float = 0.6,
) -> List[Dict]:
    """Detect circular spending patterns.

    A vortex is defined as a category where:
    1. In a rolling window, expense ratio is high (> threshold of total outflow).
    2. Followed by a repayment-like positive transaction in the same category.
    3. This pattern repeats at least twice.
    """
    if not transactions:
        return []
    transactions = sorted(transactions, key=lambda t: t.date)
    by_category: Dict[str, List[Transaction]] = defaultdict(list)
    for t in transactions:
        by_category[t.category].append(t)

    vortices = []
    for category, cat_txns in by_category.items():
        cycles = 0
        overspend_dates: List[date] = []
        repay_dates: List[date] = []
        for i, t in enumerate(cat_txns):
            if t.amount < 0:
                # Check if this expense is large relative to total outflow in window
                window_start = t.date - timedelta(days=window_days)
                window_outflow = sum(
                    tx.amount for tx in cat_txns
                    if window_start <= tx.date <= t.date and tx.amount < 0
                )
                if window_outflow < 0 and abs(t.amount) / abs(window_outflow) > overspend_threshold:
                    overspend_dates.append(t.date)
            elif t.amount > 0 and overspend_dates:
                # Check if repayment occurs after most recent overspend
                if t.date > overspend_dates[-1]:
                    repay_dates.append(t.date)
                    cycles += 1
        if cycles >= 2:
            vortices.append(
                {
                    "category": category,
                    "cycles": cycles,
                    "overspends": overspend_dates,
                    "repayments": repay_dates,
                }
            )
    return vortices


def boundary_layer_friction(
    transactions: List[Transaction],
    small_purchase_threshold: float = -20.0,
) -> float:
    """Boundary layer friction: accumulated drag from small daily purchases.

    Computed as the absolute sum of transactions above the threshold
    (i.e. small purchases) divided by total days in the dataset.
    """
    if not transactions:
        return 0.0
    small = [t for t in transactions if t.amount < 0 and t.amount > small_purchase_threshold]
    total_drag = sum(abs(t.amount) for t in small)
    dates = [t.date for t in transactions]
    days = max(1, (max(dates) - min(dates)).days + 1)
    return total_drag / days


def bernoulli_analysis(transactions: List[Transaction]) -> Dict:
    """Bernoulli principle for cash flow.

    Identifies high-velocity (high income) periods and the low-pressure
    (increased spending) that tends to follow.
    """
    if not transactions:
        return {}
    daily_net = _compute_daily_net(transactions)
    sorted_days = sorted(daily_net.keys())
    if not sorted_days:
        return {}

    # Income velocity = positive daily net
    velocities = {d: max(0.0, daily_net[d]) for d in sorted_days}
    mean_velocity = statistics.mean(velocities.values()) if velocities else 0.0

    high_velocity_periods = []
    low_pressure_periods = []
    for d in sorted_days:
        if velocities[d] > mean_velocity * 1.25:
            high_velocity_periods.append(d)
        elif daily_net[d] < 0:
            low_pressure_periods.append(d)

    return {
        "mean_velocity": mean_velocity,
        "high_velocity_days": high_velocity_periods,
        "low_pressure_days": low_pressure_periods,
        "correlation_hint": len(high_velocity_periods) > 0 and len(low_pressure_periods) > 0,
    }


def viscosity_scores(transactions: List[Transaction]) -> Dict[str, float]:
    """Viscosity score per expense category.

    Resistance to reduction = frequency * amount consistency.
    Consistency is measured as 1 / (1 + stdev/mean_of_abs) to give high values
    for steady spenders.
    """
    if not transactions:
        return {}
    by_category: Dict[str, List[float]] = defaultdict(list)
    for t in transactions:
        if t.amount < 0:
            by_category[t.category].append(abs(t.amount))

    scores: Dict[str, float] = {}
    for category, amounts in by_category.items():
        if len(amounts) < 2:
            scores[category] = float(len(amounts))
            continue
        freq = len(amounts)
        mean_amt = statistics.mean(amounts)
        if mean_amt == 0:
            consistency = 0.0
        else:
            try:
                std_amt = statistics.stdev(amounts)
                consistency = 1.0 / (1.0 + std_amt / mean_amt)
            except statistics.StatisticsError:
                consistency = 1.0
        scores[category] = freq * consistency
    return scores
