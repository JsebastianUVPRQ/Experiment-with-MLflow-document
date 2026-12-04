"""Relaciones físicas aproximadas usadas por el simulador."""

from __future__ import annotations

import math

from .config import SimulationParams


def vapor_density_factor(temperature_c: float, reference_c: float) -> float:
    """Factor relativo de densidad de vapor, normalizado a la temperatura de referencia.

    La ley exponencial es una parametrización didáctica, no una ecuación de estado
    metrológica. Se limita para evitar desbordamientos fuera del rango del control.
    """
    temp_k = max(temperature_c + 273.15, 1.0)
    ref_k = reference_c + 273.15
    effective_latent_ev = 0.45
    boltzmann_ev_k = 8.617333262e-5
    exponent = -effective_latent_ev / boltzmann_ev_k * (1.0 / temp_k - 1.0 / ref_k)
    return min(20.0, max(0.002, math.exp(exponent) * ref_k / temp_k))


def collision_probability(temperature_c: float, reference_c: float) -> float:
    """Probabilidad efectiva de colisión en el trayecto activo."""
    density = vapor_density_factor(temperature_c, reference_c)
    return 1.0 - math.exp(-0.95 * density)


def collector_probability(voltage_v: float, params: SimulationParams) -> float:
    """Transmisión media suavizada por el potencial de frenado y pérdidas inelásticas."""
    energy_ev = max(0.0, voltage_v - params.contact_offset_v - params.gas.contact_v)
    if energy_ev <= params.retarding_v:
        return 0.0

    period = params.gas.excitation_ev
    phase = (energy_ev - params.retarding_v) % period
    width = params.gas.width_v
    # Después de una excitación, muchos electrones no conservan energía suficiente
    # para vencer el potencial de frenado; el siguiente ciclo recupera transmisión.
    dip = math.exp(-0.5 * ((phase - 0.65 * period) / width) ** 2)
    base = 0.78 + 0.22 * min(1.0, (energy_ev - params.retarding_v) / (2.0 * period))
    return min(1.0, max(0.0, base * (1.0 - 0.82 * dip)))


def ideal_current_na(voltage_v: float, params: SimulationParams) -> float:
    probability = collector_probability(voltage_v, params)
    density = vapor_density_factor(params.temperature_c, params.gas.reference_c)
    collision_factor = 1.0 - math.exp(-0.95 * density)
    # A baja densidad, domina la corriente de fondo y las caídas desaparecen.
    modulation = 0.08 + 0.92 * collision_factor
    current = params.emission_current_na * probability * modulation + 0.04

    if voltage_v >= params.saturation_voltage_v:
        excess = voltage_v - params.saturation_voltage_v
        current = params.emission_current_na * 1.7 + 0.55 * excess
    return current

