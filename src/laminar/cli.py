"""Command-line interface for Laminar."""
from __future__ import annotations

import argparse
import sys

from laminar.parser import parse_csv
from laminar.flow import FlowAnalysis
from laminar.visualize import ascii_streamlines
from laminar.recommend import generate_recommendations


def main(args: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="laminar",
        description="Fluid dynamics for personal budgeting",
    )
    parser.add_argument("csv", help="Path to transaction CSV file")
    parser.add_argument(
        "--output",
        "-o",
        choices=["text", "json"],
        default="text",
        help="Output format",
    )
    parsed = parser.parse_args(args)

    try:
        transactions = parse_csv(parsed.csv)
    except FileNotFoundError:
        print(f"Error: file not found: {parsed.csv}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if not transactions:
        print("No transactions found in CSV.", file=sys.stderr)
        return 1

    analysis = FlowAnalysis(transactions)

    if parsed.output == "json":
        import json
        payload = {
            "reynolds": analysis.reynolds,
            "regime": analysis.flow_regime,
            "boundary_friction": analysis.boundary_friction,
            "vortices": analysis.vortices,
            "viscosity": analysis.viscosity,
            "recommendations": generate_recommendations(analysis),
        }
        print(json.dumps(payload, indent=2, default=str))
    else:
        art = ascii_streamlines(
            transactions,
            analysis.reynolds,
            analysis.flow_regime,
            analysis.vortices,
            analysis.viscosity,
        )
        print(art)
        print("\nRECOMMENDATIONS")
        print("-" * 60)
        for rec in generate_recommendations(analysis):
            print(f"  - {rec}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
