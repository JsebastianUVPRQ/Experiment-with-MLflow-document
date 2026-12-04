"""Parámetros de ejecución del simulador.

Se mantiene separado de los presets de gas para que una recarga de Streamlit
pueda reconstruir los parámetros aunque exista un módulo de configuración
antiguo en la memoria del proceso.
"""

from __future__ import annotations

from dataclasses import dataclass

from .config import GAS_PRESETS, MERCURY, GasPreset


@dataclass(frozen=True)
class SimulationParameters:
    gas_name: str = MERCURY.name
    temperature_c: float = 180.0
    braking_voltage_v: float = 1.50
    integration_time_s: float = 1.0
    electron_count: int = 3000
    noise_scale: float = 1.0
    voltage_offset_v: float = 0.0
    voltage_resolution_v: float = 0.05
    current_resolution_a: float = 1.0e-12
    path_length_m: float = 0.010
    seed: int = 42

    def gas(self) -> GasPreset:
        try:
            return GAS_PRESETS[self.gas_name]
        except KeyError as exc:
            raise ValueError(f"Gas no configurado: {self.gas_name}") from exc

    def validate(self) -> None:
        if self.gas_name not in GAS_PRESETS:
            raise ValueError(f"Gas no configurado: {self.gas_name}")
        if not 50.0 <= self.temperature_c <= 250.0:
            raise ValueError("La temperatura debe estar entre 50 y 250 °C")
        if not 0.0 <= self.braking_voltage_v <= 12.0:
            raise ValueError("El potencial de frenado debe estar entre 0 y 12 V")
        if not 0.05 <= self.integration_time_s <= 10.0:
            raise ValueError("El tiempo de integración debe estar entre 0.05 y 10 s")
        if not 200 <= self.electron_count <= 15000:
            raise ValueError("El número de electrones debe estar entre 200 y 15000")
        if not 0.0 <= self.noise_scale <= 3.0:
            raise ValueError("La escala de ruido debe estar entre 0 y 3")

