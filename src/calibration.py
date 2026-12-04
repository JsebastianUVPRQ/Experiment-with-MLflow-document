"""Rutinas de calibración del instrumento virtual."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .parameters import SimulationParameters


@dataclass(frozen=True)
class CalibrationResult:
    zero_current_a: float
    voltage_offset_v: float
    samples: int


def perform_zero_calibration(
    params: SimulationParameters,
    samples: int = 32,
    seed: int | None = None,
) -> CalibrationResult:
    """Mide el fondo con el acelerador en cero y estima el offset."""

    if samples < 4:
        raise ValueError("La calibración requiere al menos cuatro muestras")
    gas = params.gas()
    random = np.random.default_rng(params.seed if seed is None else seed)
    baseline = gas.background_current_a
    sigma = gas.current_scale_a * 0.003 / np.sqrt(max(params.integration_time_s, 0.05))
    readings = baseline + random.normal(0.0, sigma, size=samples)
    return CalibrationResult(
        zero_current_a=float(np.maximum(readings, 0.0).mean()),
        voltage_offset_v=float(random.normal(0.0, 0.04)),
        samples=samples,
    )

