"""Cálculos auxiliares para validar una medición sin exponerla en la interfaz."""

from __future__ import annotations

import numpy as np


def estimate_spacing(voltage_v, current_na) -> float | None:
    """Estimación interna de separación entre mínimos para validación del modelo."""
    x = np.asarray(voltage_v, dtype=float)
    y = np.asarray(current_na, dtype=float)
    if x.size < 5 or y.size != x.size:
        return None
    minima = [i for i in range(1, len(y) - 1) if y[i] < y[i - 1] and y[i] <= y[i + 1]]
    spacings = [x[b] - x[a] for a, b in zip(minima, minima[1:]) if x[b] - x[a] > 1.0]
    return float(np.median(spacings)) if spacings else None

