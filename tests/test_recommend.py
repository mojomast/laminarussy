"""Tests for laminar.recommend."""
from datetime import date

from laminar.parser import Transaction
from laminar.flow import FlowAnalysis
from laminar.recommend import generate_recommendations


def _txns(data):
    out = []
    for d, a, c in data:
        out.append(Transaction(d, a, c, ""))
    return out


def test_recommend_laminar():
    txns = _txns([(date(2024, 1, i), 100, "income") for i in range(1, 11)])
    fa = FlowAnalysis(txns)
    recs = generate_recommendations(fa)
    assert any("LAMINAR" in r for r in recs)


def test_recommend_turbulent():
    txns = _txns(
        [
            (date(2024, 1, 1), 1000, "income"),
            (date(2024, 1, 2), -500, "food"),
            (date(2024, 1, 3), 2000, "income"),
            (date(2024, 1, 4), -1500, "food"),
        ]
    )
    fa = FlowAnalysis(txns)
    recs = generate_recommendations(fa)
    assert any("TURBULENT" in r for r in recs)


def test_recommend_vortex():
    txns = _txns(
        [
            (date(2024, 1, 1), -100, "food"),
            (date(2024, 1, 2), 80, "food"),
            (date(2024, 1, 10), -120, "food"),
            (date(2024, 1, 11), 90, "food"),
        ]
    )
    fa = FlowAnalysis(txns)
    recs = generate_recommendations(fa)
    assert any("Vortex detected" in r for r in recs)


def test_recommend_boundary_friction():
    txns = _txns(
        [
            (date(2024, 1, 1), -10, "coffee"),
            (date(2024, 1, 2), -10, "coffee"),
            (date(2024, 1, 3), -10, "coffee"),
            (date(2024, 1, 4), -10, "coffee"),
            (date(2024, 1, 5), -10, "coffee"),
            (date(2024, 1, 6), -10, "coffee"),
            (date(2024, 1, 7), -10, "coffee"),
        ]
    )
    fa = FlowAnalysis(txns)
    recs = generate_recommendations(fa)
    assert any("friction" in r.lower() for r in recs)


def test_recommend_bernoulli():
    txns = _txns(
        [
            (date(2024, 1, 1), 1000, "income"),
            (date(2024, 1, 2), -200, "food"),
            (date(2024, 1, 3), 1500, "income"),
            (date(2024, 1, 4), -400, "food"),
        ]
    )
    fa = FlowAnalysis(txns)
    recs = generate_recommendations(fa)
    assert any("velocity" in r.lower() for r in recs)


def test_recommend_viscosity():
    txns = _txns(
        [
            (date(2024, 1, 1), -10, "food"),
            (date(2024, 1, 2), -10, "food"),
            (date(2024, 1, 3), -10, "food"),
        ]
    )
    fa = FlowAnalysis(txns)
    recs = generate_recommendations(fa)
    assert any("viscosity" in r.lower() for r in recs)
