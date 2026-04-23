"""Tests for laminar.parser."""
import csv
import os
import tempfile
from datetime import date

import pytest

from laminar.parser import Transaction, parse_csv


def _write_csv(rows, fieldnames=None):
    fieldnames = fieldnames or ["date", "amount", "category", "description"]
    f = tempfile.NamedTemporaryFile(mode="w", newline="", delete=False, suffix=".csv")
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    f.close()
    return f.name


class TestTransaction:
    def test_transaction_from_strings(self):
        t = Transaction("2024-01-15", "12.50", "food", "lunch")
        assert t.date == date(2024, 1, 15)
        assert t.amount == 12.5
        assert t.category == "food"
        assert t.description == "lunch"

    def test_transaction_from_values(self):
        t = Transaction(date(2024, 2, 1), 100.0, "income", "paycheck")
        assert t.date == date(2024, 2, 1)
        assert t.amount == 100.0

    def test_transaction_currency_strip(self):
        t = Transaction("2024-03-01", "$1,234.56", "rent", "apartment")
        assert t.amount == 1234.56

    def test_transaction_bad_date_raises(self):
        with pytest.raises(ValueError):
            Transaction("not-a-date", "10", "food", "x")

    def test_transaction_date_formats(self):
        t1 = Transaction("01/15/2024", "10", "a", "b")
        assert t1.date == date(2024, 1, 15)
        t2 = Transaction("2024/03/05", "10", "a", "b")
        assert t2.date == date(2024, 3, 5)


class TestParseCsv:
    def test_parse_basic(self):
        path = _write_csv(
            [
                {"date": "2024-01-01", "amount": "100", "category": "income", "description": "pay"},
                {"date": "2024-01-02", "amount": "-20", "category": "food", "description": "lunch"},
            ]
        )
        txns = parse_csv(path)
        assert len(txns) == 2
        assert txns[0].amount == 100
        assert txns[1].amount == -20
        os.unlink(path)

    def test_parse_sorts_by_date(self):
        path = _write_csv(
            [
                {"date": "2024-01-03", "amount": "1", "category": "a", "description": ""},
                {"date": "2024-01-01", "amount": "2", "category": "a", "description": ""},
            ]
        )
        txns = parse_csv(path)
        assert txns[0].date == date(2024, 1, 1)
        os.unlink(path)

    def test_parse_missing_required_column_raises(self):
        path = _write_csv([{"a": "1"}], fieldnames=["a"])
        with pytest.raises(ValueError):
            parse_csv(path)
        os.unlink(path)

    def test_parse_empty_csv_raises(self):
        path = _write_csv([], fieldnames=["date", "amount", "category"])
        with pytest.raises(ValueError):
            parse_csv(path)

    def test_parse_no_description_ok(self):
        path = _write_csv(
            [
                {"date": "2024-01-01", "amount": "10", "category": "food"},
            ],
            fieldnames=["date", "amount", "category"],
        )
        txns = parse_csv(path)
        assert txns[0].description == ""
        os.unlink(path)

    def test_parse_strips_whitespace(self):
        path = _write_csv(
            [
                {"date": " 2024-01-01 ", "amount": " 5.50 ", "category": " food ", "description": " lunch "},
            ]
        )
        txns = parse_csv(path)
        assert txns[0].category == "food"
        assert txns[0].description == "lunch"
        os.unlink(path)
