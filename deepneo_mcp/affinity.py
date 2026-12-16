"""Binding-affinity score <-> IC50 conversion.

The DeepNeo-CL BA head emits a score in [0, 1] defined as

    ba_score = 1 - log10(IC50_nM) / log10(50000),   IC50 in [1, 50000] nM

so a higher score means tighter predicted binding. These helpers mirror the
exact convention used by the DeepNeo-CL inference service, so the IC50 values
this MCP server reports match the model's own scale. The live API returns only
``ba_score``; we derive nM and the standard affinity class here.
"""
from __future__ import annotations

import math

_LOG_50K = math.log10(50000.0)

# Binder cut-off: IC50 <= 500 nM  <=>  ba_score >= ~0.4256.
BA_BINDER_THRESHOLD = 1.0 - math.log10(500.0) / _LOG_50K


def ba_to_ic50_nm(ba_score: float) -> float:
    """Convert a BA score in [0, 1] to an IC50 in nM, clamped to [1, 50000]."""
    ic50 = 10.0 ** ((1.0 - float(ba_score)) * _LOG_50K)
    return float(min(50000.0, max(1.0, ic50)))


def affinity_class(ic50_nm: float) -> str:
    """Standard immunology affinity bands used throughout the literature."""
    if ic50_nm <= 50:
        return "strong binder"
    if ic50_nm <= 500:
        return "weak/intermediate binder"
    return "non-binder"
