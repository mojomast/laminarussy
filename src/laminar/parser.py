"""CSV transaction parser."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date, datetime
from typing import List


@dataclass
class Transaction:
    date: date
    amount: float
    category: str
    description: str

    def __post_init__(self):
        if isinstance(self.date, str):
            self.date = self.date.strip()
            for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%Y/%m/%d"):
                try:
                    self.date = datetime.strptime(self.date, fmt).date()
                    break
                except ValueError:
                    continue
            else:
                raise ValueError(f"Cannot parse date: {self.date}")
        if isinstance(self.amount, str):
            self.amount = float(self.amount.strip().replace(",", "").replace("$", ""))
        self.category = self.category.strip()
        self.description = self.description.strip()


def parse_csv(path: str) -> List[Transaction]:
    """Parse a CSV file into a list of Transactions.

    Expected columns: date, amount, category, description
    """
    transactions: List[Transaction] = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            raise ValueError("CSV has no header row")
        fieldnames = [fn.strip().lower() for fn in reader.fieldnames]
        if not all(col in fieldnames for col in ("date", "amount", "category")):
            raise ValueError(
                f"CSV must contain 'date', 'amount', and 'category' columns. Found: {fieldnames}"
            )
        for row in reader:
            cleaned = {k.strip().lower(): v for k, v in row.items()}
            transactions.append(
                Transaction(
                    date=cleaned["date"],
                    amount=cleaned["amount"],
                    category=cleaned["category"],
                    description=cleaned.get("description", ""),
                )
            )
    if not transactions:
        raise ValueError("CSV contains no transaction rows")
    transactions.sort(key=lambda t: t.date)
    return transactions
