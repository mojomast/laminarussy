"""Tests for laminar.visualize."""
from datetime import date

from laminar.parser import Transaction
from laminar.visualize import ascii_streamlines


def _txns(data):
    out = []
    for d, a, c in data:
        out.append(Transaction(d, a, c, ""))
    return out


def test_ascii_streamlines_contains_header():
    txns = _txns([(date(2024, 1, 1), 100, "income")])
    art = ascii_streamlines(txns, 500.0, "laminar", [], {})
    assert "LAMINAR" in art


def test_ascii_streamlines_contains_regime():
    txns = _txns([(date(2024, 1, 1), 100, "income")])
    art = ascii_streamlines(txns, 500.0, "laminar", [], {})
    assert "LAMINAR" in art


def test_ascii_streamlines_shows_vortices():
    txns = _txns(
        [
            (date(2024, 1, 1), -100, "food"),
            (date(2024, 1, 2), 80, "food"),
            (date(2024, 1, 10), -120, "food"),
            (date(2024, 1, 11), 90, "food"),
        ]
    )
    vortices = [
        {
            "category": "food",
            "cycles": 2,
            "overspends": [date(2024, 1, 1), date(2024, 1, 10)],
            "repayments": [date(2024, 1, 2), date(2024, 1, 11)],
        }
    ]
    art = ascii_streamlines(txns, 2500.0, "turbulent", vortices, {})
    assert "VORTICES DETECTED" in art
    assert "food" in art


def test_ascii_streamlines_shows_viscosity():
    txns = _txns(
        [
            (date(2024, 1, 1), -10, "food"),
            (date(2024, 1, 2), -10, "food"),
        ]
    )
    art = ascii_streamlines(txns, 100.0, "laminar", [], {"food": 5.0})
    assert "VISCOSITY" in art
    assert "food" in art


def test_ascii_streamlines_no_vortices_message():
    txns = _txns([(date(2024, 1, 1), 100, "income")])
    art = ascii_streamlines(txns, 100.0, "laminar", [], {})
    assert "No vortices detected" in art
