"""Simulación reproducible del barrido de Franck-Hertz."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np

from .parameters import SimulationParameters
from .noise import current_noise_std_a, quantize_current
from .physics import (
    collision_optical_depth,
    density_ratio,
    effective_energy_ev,
    operating_density_status,
)


@dataclass
class SimulationResult:
    voltage_v: np.ndarray
    ideal_current_a: np.ndarray
    measured_current_a: np.ndarray
    current_std_a: np.ndarray
    collision_probability: np.ndarray
    status: np.ndarray
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_records(self) -> list[dict[str, Any]]:
        return [
            {
                "accelerating_voltage_v": float(v),
                "ideal_current_a": float(i),
                "measured_current_a": float(m),
                "current_std_a": float(s),
                "collision_probability": float(p),
                "status": str(state),
            }
            for v, i, m, s, p, state in zip(
                self.voltage_v,
                self.ideal_current_a,
                self.measured_current_a,
                self.current_std_a,
                self.collision_probability,
                self.status,
            )
        ]


def _validate_voltage_points(voltage_points: np.ndarray) -> np.ndarray:
    points = np.asarray(voltage_points, dtype=float)
    if points.ndim != 1 or points.size < 2:
        raise ValueError("Se requieren al menos dos puntos de voltaje")
    if not np.all(np.isfinite(points)) or np.any(np.diff(points) <= 0):
        raise ValueError("Los voltajes deben ser finitos y estar ordenados")
    if points[0] < 0:
        raise ValueError("El voltaje acelerador no puede ser negativo")
    return points


def simulate_sweep(
    params: SimulationParameters,
    voltage_points: np.ndarray | None = None,
    seed: int | None = None,
) -> SimulationResult:
    """Ejecuta un barrido y devuelve datos crudos y metadatos.

    Cada electrón recibe una energía inicial dispersa. El número de colisiones
    sigue una distribución de Poisson cuya media depende de la densidad del
    gas y de la energía. Después de cada colisión se resta una energía de
    excitación. Solo los electrones que conservan suficiente energía superan
    el potencial de frenado y llegan al colector.
    """

    params.validate()
    gas = params.gas()
    if voltage_points is None:
        voltage_points = np.arange(0.0, 80.0 + 0.1, 0.1)
    points = _validate_voltage_points(voltage_points)
    random = np.random.default_rng(params.seed if seed is None else seed)
    n_points = points.size
    n_electrons = params.electron_count

    mean_energy = effective_energy_ev(points, params, gas)
    energy_spread = gas.energy_spread_ev * (1.0 + 0.7 * params.noise_scale)
    energy_samples = np.maximum(
        mean_energy[:, None]
        + random.normal(0.0, energy_spread, size=(n_points, n_electrons)),
        0.0,
    )
    optical_depth = collision_optical_depth(
        mean_energy,
        params.temperature_c,
        gas,
        params.path_length_m,
    )
    collisions = random.poisson(optical_depth[:, None], size=(n_points, n_electrons))
    max_collisions = np.floor(energy_samples / gas.excitation_energy_ev).astype(int)
    collisions = np.minimum(collisions, max_collisions)
    remaining_energy = energy_samples - collisions * gas.excitation_energy_ev
    transmitted = remaining_energy >= params.braking_voltage_v
    transmission_fraction = transmitted.mean(axis=1)

    ideal_current = gas.background_current_a + gas.current_scale_a * transmission_fraction
    standard_deviation = current_noise_std_a(ideal_current, params, gas)
    measured_current = ideal_current + random.normal(0.0, standard_deviation)
    measured_current = quantize_current(measured_current, params.current_resolution_a)

    saturation_mask = points >= gas.discharge_voltage_v
    if np.any(saturation_mask):
        overload = gas.current_scale_a * (
            0.75 + 0.035 * (points[saturation_mask] - gas.discharge_voltage_v)
        )
        measured_current[saturation_mask] = quantize_current(
            overload + random.normal(0.0, gas.current_scale_a * 0.08, saturation_mask.sum()),
            params.current_resolution_a,
        )

    base_status = operating_density_status(params.temperature_c, gas)
    status = np.full(n_points, base_status, dtype=object)
    if params.integration_time_s < 0.25 or params.noise_scale > 1.8:
        status[status == "normal"] = "high_noise"
    if saturation_mask.any():
        status[saturation_mask] = "saturation"

    return SimulationResult(
        voltage_v=points,
        ideal_current_a=ideal_current,
        measured_current_a=measured_current,
        current_std_a=standard_deviation,
        collision_probability=1.0 - np.exp(-optical_depth),
        status=status,
        metadata={
            "gas": gas.name,
            "temperature_c": params.temperature_c,
            "braking_voltage_v": params.braking_voltage_v,
            "integration_time_s": params.integration_time_s,
            "electron_count": params.electron_count,
            "seed": params.seed if seed is None else seed,
            "density_ratio": density_ratio(params.temperature_c, gas),
            "excitation_energy_ev_internal": gas.excitation_energy_ev,
        },
    )

