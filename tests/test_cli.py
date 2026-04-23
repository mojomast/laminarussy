"""Tests for laminar.cli."""
import csv
import os
import tempfile

import pytest

from laminar.cli import main


def _make_csv(rows):
    f = tempfile.NamedTemporaryFile(mode="w", newline="", delete=False, suffix=".csv")
    writer = csv.DictWriter(f, fieldnames=["date", "amount", "category", "description"])
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    f.close()
    return f.name


def test_cli_text_output(capsys):
    path = _make_csv(
        [
            {"date": "2024-01-01", "amount": "1000", "category": "income", "description": "pay"},
            {"date": "2024-01-02", "amount": "-50", "category": "food", "description": "lunch"},
        ]
    )
    code = main([path])
    captured = capsys.readouterr()
    assert code == 0
    assert "LAMINAR" in captured.out or "TURBULENT" in captured.out
    assert "RECOMMENDATIONS" in captured.out
    os.unlink(path)


def test_cli_json_output(capsys):
    path = _make_csv(
        [
            {"date": "2024-01-01", "amount": "100", "category": "income", "description": ""},
        ]
    )
    code = main([path, "--output", "json"])
    captured = capsys.readouterr()
    assert code == 0
    assert '"regime"' in captured.out
    os.unlink(path)


def test_cli_missing_file(capsys):
    code = main(["/nonexistent/file.csv"])
    captured = capsys.readouterr()
    assert code == 1
    assert "file not found" in captured.err


def test_cli_empty_csv():
    path = _make_csv([])
    # empty csv still has header, parse_csv will raise because no rows?
    # Actually parse_csv raises ValueError for no header, but empty with header is ok
    # parse_csv returns empty list, then CLI returns 1 for no transactions
    code = main([path])
    assert code == 1
    os.unlink(path)


def test_cli_bad_csv(capsys):
    f = tempfile.NamedTemporaryFile(mode="w", newline="", delete=False, suffix=".csv")
    f.write("not,a,valid,header\n1,2,3,4\n")
    f.close()
    code = main([f.name])
    captured = capsys.readouterr()
    assert code == 1
    os.unlink(f.name)


def test_cli_main_module():
    import runpy

    # Just ensure it doesn't crash on import
    import laminar.__main__

    assert True
