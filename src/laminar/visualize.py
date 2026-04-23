"""ASCII art flow visualization."""
from __future__ import annotations

from typing import Dict, List, Tuple

from laminar.parser import Transaction
from laminar.flow import _compute_daily_net


WIDTH = 60
HEIGHT = 16


def ascii_streamlines(
    transactions: List[Transaction],
    reynolds: float,
    regime: str,
    vortices: List[Dict],
    viscosity: Dict[str, float],
) -> str:
    """Render an ASCII art diagram of cash flow."""
    lines: List[str] = []
    lines.append("=" * WIDTH)
    lines.append("  LAMINAR — Cash Flow Streamlines")
    lines.append("=" * WIDTH)

    # Header stats
    lines.append(f"  Reynolds Number: {reynolds:>8.1f}  [{regime.upper()}]")
    total_income = sum(t.amount for t in transactions if t.amount > 0)
    total_expense = sum(abs(t.amount) for t in transactions if t.amount < 0)
    lines.append(f"  Total Income:    {total_income:>10.2f}")
    lines.append(f"  Total Expenses:  {total_expense:>10.2f}")
    if total_income > 0:
        savings_rate = (total_income - total_expense) / total_income * 100
        lines.append(f"  Savings Rate:    {savings_rate:>9.1f}%")
    lines.append("")

    # Main flow diagram
    lines.extend(_main_flow_diagram(total_income, total_expense))
    lines.append("")

    # Vortices
    if vortices:
        lines.append("  VORTICES DETECTED")
        lines.append("  " + "-" * (WIDTH - 2))
        for v in vortices:
            cat = v["category"]
            cyc = v["cycles"]
            lines.append(f"    [~] {cat}: {cyc} cycle(s) — overspend → repay loop")
    else:
        lines.append("  No vortices detected — flow is smooth.")
    lines.append("")

    # Viscosity legend
    if viscosity:
        lines.append("  VISCOSITY (resistance to reduction)")
        lines.append("  " + "-" * (WIDTH - 2))
        sorted_visc = sorted(viscosity.items(), key=lambda x: x[1], reverse=True)
        for cat, score in sorted_visc[:5]:
            bar_len = min(int(score), WIDTH - 20)
            bar = "#" * bar_len
            lines.append(f"    {cat:<15} {score:>6.2f} {bar}")
    lines.append("")
    lines.append("=" * WIDTH)
    return "\n".join(lines)


def _main_flow_diagram(income: float, expense: float) -> List[str]:
    """Draw a simple ASCII pipe diagram."""
    lines: List[str] = []
    pipe_width = max(3, min(int(income / max(expense, 1) * 6), 20))
    if pipe_width < 3:
        pipe_width = 3

    # Income stream entering from top
    lines.append("         INCOME")
    lines.append("            |")
    lines.append("            v")
    lines.append("      +-----------+")
    for _ in range(2):
        lines.append("      |" + " " * (pipe_width) + "|")
    lines.append("      +-----------+")

    # Branching
    lines.append("       /   |   \\")
    lines.append("      /    |    \\")
    lines.append("  FIXED  VARIABLE SAVINGS")
    lines.append("   |       |       |")
    lines.append("   v       v       v")

    # Compute rough proportions for branch width
    total = max(expense, 1)
    fixed_w = max(3, int(pipe_width * 0.4))
    var_w = max(3, int(pipe_width * 0.35))
    save_w = max(3, pipe_width - fixed_w - var_w)

    branch_line = "   " + "-" * fixed_w + "   " + "-" * var_w + "   " + "-" * save_w
    lines.append(branch_line)
    lines.append("   Fixed    Var    Save")
    return lines
