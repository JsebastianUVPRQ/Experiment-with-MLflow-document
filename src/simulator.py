"""Adquisición reproducible del barrido de corriente colectora."""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np

from .config import SimulationParams
from .physics import ideal_current_na, vapor_density_factor


@dataclass
class SimulationResult:
    voltage_v: np.ndarray
    ideal_current_na: np.ndarray
    measured_current_na: np.ndarray
    status: list[str]
    seed: int
    metadata: dict


def simulate_sweep(params: SimulationParams, voltage_points, seed: int = 42) -> SimulationResult:
    """Simula datos observados; semilla fija permite repetir la misma adquisición."""
    rng = np.random.default_rng(seed)
    voltage = np.asarray(voltage_points, dtype=float)
    ideal = np.array([ideal_current_na(v, params) for v in voltage], dtype=float)

    # Conteo Poisson efectivo: más integración reduce incertidumbre como 1/sqrt(t).
    counts_scale = max(80.0, params.electrons_per_point * max(params.integration_s, 0.05))
    expected_counts = np.maximum(ideal / max(params.emission_current_na, 1e-9) * counts_scale, 0.0)
    counts = rng.poisson(expected_counts)
    measured = counts / counts_scale * params.emission_current_na

    thermal_sigma = (0.035 + 0.055 * vapor_density_factor(
        params.temperature_c, params.gas.reference_c
    )) / np.sqrt(max(params.integration_s, 0.05))
    measured += rng.normal(0.0, thermal_sigma, size=voltage.size)
    measured = np.maximum(0.0, measured)

    if params.current_resolution_na > 0:
        measured = np.round(measured / params.current_resolution_na) * params.current_resolution_na
    voltage = np.round(voltage / params.voltage_resolution_v) * params.voltage_resolution_v

    density = vapor_density_factor(params.temperature_c, params.gas.reference_c)
    status = []
    for v in voltage:
        if v >= params.saturation_voltage_v:
            status.append("saturation")
        elif density < 0.16:
            status.append("low_density")
        elif thermal_sigma > 0.22:
            status.append("high_noise")
        else:
            status.append("normal")

    metadata = asdict(params)
    metadata["gas"] = asdict(params.gas)
    metadata["density_factor"] = density
    return SimulationResult(voltage, ideal, measured, status, seed, metadata)

