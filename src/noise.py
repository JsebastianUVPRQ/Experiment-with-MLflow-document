"""Ruido y resolución de los instrumentos virtuales."""

from __future__ import annotations

import numpy as np

from .config import GasPreset
from .parameters import SimulationParameters

ELEMENTARY_CHARGE_C = 1.602176634e-19


def current_noise_std_a(
    current_a: np.ndarray,
    params: SimulationParameters,
    gas: GasPreset,
) -> np.ndarray:
    """Combina ruido de conteo y un piso térmico del instrumento."""

    integration = max(params.integration_time_s, 0.05)
    shot_noise = np.sqrt(np.maximum(current_a, 0.0) * ELEMENTARY_CHARGE_C / integration)
    thermal_floor = gas.current_scale_a * 0.003 / np.sqrt(integration)
    return params.noise_scale * np.sqrt(shot_noise**2 + thermal_floor**2)


def quantize_current(current_a: np.ndarray, resolution_a: float) -> np.ndarray:
    resolution = max(float(resolution_a), 1.0e-18)
    return np.round(np.maximum(current_a, 0.0) / resolution) * resolution

