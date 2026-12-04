"""Relaciones físicas del modelo didáctico de Franck-Hertz."""

from __future__ import annotations

import numpy as np

from .config import GasPreset
from .parameters import SimulationParameters

K_B = 1.380649e-23


def temperature_k(temperature_c: float) -> float:
    return float(temperature_c) + 273.15


def vapor_pressure_pa(temperature_k_value: float, gas: GasPreset) -> float:
    """Presión de vapor o presión efectiva del gas en el tubo.

    Para mercurio se usa una parametrización de tipo Clausius-Clapeyron
    calibrada para el rango didáctico del simulador. Para neón se conserva
    una presión efectiva aproximadamente constante y se escala suavemente
    con la temperatura.
    """

    if temperature_k_value <= 0:
        raise ValueError("La temperatura absoluta debe ser positiva")
    if gas.name == "Mercurio":
        # Parametrización compacta para obtener una dependencia monótona.
        log10_pressure = 10.437 - 3272.0 / temperature_k_value
        pressure = 10.0 ** log10_pressure
        reference = 10.0 ** (10.437 - 3272.0 / gas.reference_temperature_k)
        return gas.reference_vapor_pressure_pa * pressure / reference
    return gas.reference_vapor_pressure_pa * (
        temperature_k_value / gas.reference_temperature_k
    )


def atomic_density_m3(temperature_k_value: float, gas: GasPreset) -> float:
    return vapor_pressure_pa(temperature_k_value, gas) / (K_B * temperature_k_value)


def density_ratio(temperature_c: float, gas: GasPreset) -> float:
    current_density = atomic_density_m3(temperature_k(temperature_c), gas)
    reference_density = atomic_density_m3(gas.reference_temperature_k, gas)
    return current_density / reference_density


def collision_optical_depth(
    energy_ev: np.ndarray | float,
    temperature_c: float,
    gas: GasPreset,
    path_length_m: float,
) -> np.ndarray:
    """Media de colisiones inelásticas para una energía dada."""

    energy = np.asarray(energy_ev, dtype=float)
    ratio = max(density_ratio(temperature_c, gas), 0.0)
    above_threshold = np.maximum(energy / gas.excitation_energy_ev - 1.0, 0.0)
    # La sección eficaz crece al superar el umbral y luego disminuye de forma
    # suave; esto evita una probabilidad artificialmente constante.
    cross_section_factor = np.clip(
        0.25 + 0.85 * np.exp(-((energy - 1.7 * gas.excitation_energy_ev) / (1.2 * gas.excitation_energy_ev)) ** 2),
        0.0,
        1.1,
    )
    path_factor = max(path_length_m, 1.0e-6) / 0.010
    return gas.optical_depth_at_reference * ratio * path_factor * cross_section_factor * (above_threshold > 0)


def effective_energy_ev(
    accelerating_voltage_v: np.ndarray | float,
    params: SimulationParameters,
    gas: GasPreset | None = None,
) -> np.ndarray:
    gas = gas or params.gas()
    return np.maximum(
        np.asarray(accelerating_voltage_v, dtype=float)
        - gas.contact_potential_v
        - params.voltage_offset_v,
        0.0,
    )


def operating_density_status(temperature_c: float, gas: GasPreset) -> str:
    ratio = density_ratio(temperature_c, gas)
    if ratio < 0.18:
        return "low_density"
    if ratio > 2.20:
        return "high_density"
    return "normal"

