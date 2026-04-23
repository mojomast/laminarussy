"""Flow smoothing recommendations."""
from __future__ import annotations

from typing import Dict, List

from laminar.parser import Transaction
from laminar.flow import (
    FlowAnalysis,
    detect_vortices,
    boundary_layer_friction,
    bernoulli_analysis,
    viscosity_scores,
)


def generate_recommendations(analysis: FlowAnalysis) -> List[str]:
    """Generate human-readable recommendations based on flow analysis."""
    recs: List[str] = []

    # Reynolds / regime
    if analysis.flow_regime == "turbulent":
        recs.append(
            "Your cash flow is TURBULENT. Consider automating bill payments "
            "and setting a weekly spending allowance to reduce variability."
        )
    else:
        recs.append(
            "Your cash flow is LAMINAR. Keep your steady habits, but watch for "
            "small leaks in daily spending."
        )

    # Vortices
    for vortex in analysis.vortices:
        cat = vortex["category"]
        recs.append(
            f"Vortex detected in '{cat}'. Break the cycle by removing the trigger "
            f"(e.g. unlink stored payment cards or set a hard weekly cap)."
        )

    # Boundary friction
    if analysis.boundary_friction > 5.0:
        recs.append(
            f"Boundary-layer friction is high ({analysis.boundary_friction:.2f}/day). "
            "Small daily purchases are dragging you down. Try consolidating trips or using cash envelopes."
        )
    elif analysis.boundary_friction > 0:
        recs.append(
            "Boundary-layer friction is low. Your small daily purchases are under control."
        )

    # Bernoulli
    if analysis.bernoulli.get("correlation_hint"):
        recs.append(
            "High-velocity income periods are followed by low-pressure spending. "
            "Buffer extra income into a separate account before discretionary spending."
        )

    # Viscosity
    if analysis.viscosity:
        top_cat = max(analysis.viscosity, key=analysis.viscosity.get)
        recs.append(
            f"'{top_cat}' has the highest viscosity. Reduce drag here by "
            f"renegotiating subscriptions or switching to a lower-cost alternative."
        )

    if not recs:
        recs.append("No specific recommendations. Keep monitoring your flow.")

    return recs
