"""Tests for laminar.flow."""
from datetime import date, timedelta

import pytest

from laminar.parser import Transaction
from laminar.flow import (
    FlowAnalysis,
    reynolds_number,
    detect_vortices,
    boundary_layer_friction,
    bernoulli_analysis,
    viscosity_scores,
    _compute_daily_net,
    _sum_by_period,
)


def _txns(data):
    """Helper to build transaction list from tuples (date, amount, category)."""
    out = []
    for d, a, c in data:
        out.append(Transaction(d, a, c, ""))
    return out


class TestComputeDailyNet:
    def test_empty(self):
        assert _compute_daily_net([]) == {}

    def test_single_day(self):
        txns = _txns([(date(2024, 1, 1), 10, "a"), (date(2024, 1, 1), -3, "b")])
        assert _compute_daily_net(txns) == {date(2024, 1, 1): 7}

    def test_multiple_days(self):
        txns = _txns(
            [
                (date(2024, 1, 1), 10, "a"),
                (date(2024, 1, 2), -5, "b"),
                (date(2024, 1, 2), -2, "c"),
            ]
        )
        net = _compute_daily_net(txns)
        assert net[date(2024, 1, 1)] == 10
        assert net[date(2024, 1, 2)] == -7


class TestReynoldsNumber:
    def test_empty(self):
        assert reynolds_number({}) == 0.0

    def test_single_value(self):
        assert reynolds_number({date(2024, 1, 1): 10}) == 0.0

    def test_constant_flow(self):
        daily = {date(2024, 1, i): 100 for i in range(1, 6)}
        assert reynolds_number(daily) == 0.0

    def test_turbulent(self):
        # Highly variable => high CV => >2000
        daily = {
            date(2024, 1, 1): 1000,
            date(2024, 1, 2): -500,
            date(2024, 1, 3): 2000,
            date(2024, 1, 4): -1500,
        }
        re = reynolds_number(daily)
        assert re > 2000

    def test_laminar(self):
        # Very steady => low CV => <2000
        daily = {
            date(2024, 1, 1): 101,
            date(2024, 1, 2): 100,
            date(2024, 1, 3): 99,
            date(2024, 1, 4): 100,
        }
        re = reynolds_number(daily)
        assert re < 2000


class TestDetectVortices:
    def test_no_transactions(self):
        assert detect_vortices([]) == []

    def test_no_vortex(self):
        txns = _txns(
            [
                (date(2024, 1, 1), -50, "food"),
                (date(2024, 1, 5), -30, "food"),
            ]
        )
        assert detect_vortices(txns) == []

    def test_vortex_detected(self):
        # overspend in food, then repay, repeated twice
        txns = _txns(
            [
                (date(2024, 1, 1), -100, "food"),
                (date(2024, 1, 2), 80, "food"),
                (date(2024, 1, 10), -120, "food"),
                (date(2024, 1, 11), 90, "food"),
            ]
        )
        vortices = detect_vortices(txns, window_days=30, overspend_threshold=0.5)
        assert len(vortices) == 1
        assert vortices[0]["category"] == "food"
        assert vortices[0]["cycles"] >= 2

    def test_vortex_multiple_categories(self):
        txns = _txns(
            [
                (date(2024, 1, 1), -100, "food"),
                (date(2024, 1, 2), 80, "food"),
                (date(2024, 1, 10), -120, "food"),
                (date(2024, 1, 11), 90, "food"),
                (date(2024, 1, 3), -200, "loan"),
                (date(2024, 1, 4), 200, "loan"),
                (date(2024, 1, 12), -200, "loan"),
                (date(2024, 1, 13), 200, "loan"),
            ]
        )
        vortices = detect_vortices(txns)
        cats = {v["category"] for v in vortices}
        assert "food" in cats
        assert "loan" in cats


class TestBoundaryLayerFriction:
    def test_empty(self):
        assert boundary_layer_friction([]) == 0.0

    def test_no_small_purchases(self):
        txns = _txns([(date(2024, 1, 1), -100, "rent")])
        assert boundary_layer_friction(txns) == 0.0

    def test_small_purchases(self):
        txns = _txns(
            [
                (date(2024, 1, 1), -10, "coffee"),
                (date(2024, 1, 2), -5, "snack"),
            ]
        )
        friction = boundary_layer_friction(txns)
        assert friction == pytest.approx(15 / 2, rel=1e-3)

    def test_mixed_sizes(self):
        txns = _txns(
            [
                (date(2024, 1, 1), -10, "coffee"),
                (date(2024, 1, 1), -200, "rent"),
            ]
        )
        friction = boundary_layer_friction(txns)
        assert friction == pytest.approx(10 / 1, rel=1e-3)


class TestBernoulliAnalysis:
    def test_empty(self):
        assert bernoulli_analysis([]) == {}

    def test_no_variance(self):
        txns = _txns([(date(2024, 1, 1), 100, "income")])
        result = bernoulli_analysis(txns)
        assert result.get("mean_velocity") == 100.0

    def test_high_velocity_detected(self):
        txns = _txns(
            [
                (date(2024, 1, 1), 100, "income"),
                (date(2024, 1, 2), 150, "income"),
                (date(2024, 1, 3), 90, "income"),
            ]
        )
        result = bernoulli_analysis(txns)
        assert result["mean_velocity"] == pytest.approx(113.33, rel=0.01)
        assert date(2024, 1, 2) in result["high_velocity_days"]

    def test_low_pressure_detected(self):
        txns = _txns(
            [
                (date(2024, 1, 1), 100, "income"),
                (date(2024, 1, 2), -50, "expense"),
            ]
        )
        result = bernoulli_analysis(txns)
        assert date(2024, 1, 2) in result["low_pressure_days"]


class TestViscosityScores:
    def test_empty(self):
        assert viscosity_scores([]) == {}

    def test_single_expense(self):
        txns = _txns([(date(2024, 1, 1), -10, "food")])
        scores = viscosity_scores(txns)
        assert scores["food"] == 1.0

    def test_consistent_category(self):
        txns = _txns(
            [
                (date(2024, 1, 1), -10, "food"),
                (date(2024, 1, 2), -10, "food"),
                (date(2024, 1, 3), -10, "food"),
            ]
        )
        scores = viscosity_scores(txns)
        assert scores["food"] == pytest.approx(3.0 * (1.0 / (1.0 + 0)), rel=1e-3)

    def test_variable_category(self):
        txns = _txns(
            [
                (date(2024, 1, 1), -10, "food"),
                (date(2024, 1, 2), -100, "food"),
            ]
        )
        scores = viscosity_scores(txns)
        assert scores["food"] > 0

    def test_multiple_categories(self):
        txns = _txns(
            [
                (date(2024, 1, 1), -10, "food"),
                (date(2024, 1, 2), -20, "transport"),
            ]
        )
        scores = viscosity_scores(txns)
        assert set(scores.keys()) == {"food", "transport"}


class TestFlowAnalysis:
    def test_flow_analysis_attributes(self):
        txns = _txns(
            [
                (date(2024, 1, 1), 1000, "income"),
                (date(2024, 1, 2), -100, "food"),
                (date(2024, 1, 3), -50, "food"),
            ]
        )
        fa = FlowAnalysis(txns)
        assert fa.reynolds >= 0
        assert fa.flow_regime in ("laminar", "turbulent")
        assert isinstance(fa.vortices, list)
        assert fa.boundary_friction >= 0
        assert isinstance(fa.bernoulli, dict)
        assert isinstance(fa.viscosity, dict)
        assert len(fa.daily_net) == 3

    def test_flow_analysis_regime_laminar(self):
        txns = _txns([(date(2024, 1, i), 100, "income") for i in range(1, 11)])
        fa = FlowAnalysis(txns)
        assert fa.flow_regime == "laminar"

    def test_flow_analysis_regime_turbulent(self):
        txns = _txns(
            [
                (date(2024, 1, 1), 1000, "income"),
                (date(2024, 1, 2), -500, "food"),
                (date(2024, 1, 3), 2000, "income"),
                (date(2024, 1, 4), -1500, "food"),
            ]
        )
        fa = FlowAnalysis(txns)
        assert fa.flow_regime == "turbulent"

    def test_sum_by_period(self):
        txns = _txns(
            [
                (date(2024, 1, 1), 100, "income"),
                (date(2024, 1, 15), 200, "income"),
                (date(2024, 2, 1), 50, "income"),
            ]
        )
        result = _sum_by_period(txns)
        assert result["2024-01"] == 300
        assert result["2024-02"] == 50
