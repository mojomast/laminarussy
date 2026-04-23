"""Laminar — Fluid dynamics for personal budgeting."""

from laminar.parser import Transaction, parse_csv
from laminar.flow import (
    FlowAnalysis,
    reynolds_number,
    detect_vortices,
    boundary_layer_friction,
    bernoulli_analysis,
    viscosity_scores,
)
from laminar.visualize import ascii_streamlines
from laminar.recommend import generate_recommendations

__all__ = [
    "Transaction",
    "parse_csv",
    "FlowAnalysis",
    "reynolds_number",
    "detect_vortices",
    "boundary_layer_friction",
    "bernoulli_analysis",
    "viscosity_scores",
    "ascii_streamlines",
    "generate_recommendations",
]
