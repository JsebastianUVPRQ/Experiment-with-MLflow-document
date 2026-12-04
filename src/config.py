"""Parámetros y unidades del modelo didáctico."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Gas:
    name: str
    excitation_ev: float
    contact_v: float
    reference_c: float
    width_v: float


GASES = {
    "Mercurio": Gas("Mercurio", excitation_ev=4.9, contact_v=1.5, reference_c=165.0, width_v=0.8),
    "Neón": Gas("Neón", excitation_ev=18.4, contact_v=2.0, reference_c=80.0, width_v=1.8),
}


@dataclass(frozen=True)
class SimulationParams:
    gas: Gas
    retarding_v: float = 1.5
    temperature_c: float = 165.0
    integration_s: float = 1.0
    contact_offset_v: float = 0.0
    emission_current_na: float = 12.0
    voltage_resolution_v: float = 0.05
    current_resolution_na: float = 0.02
    saturation_voltage_v: float = 62.0
    electrons_per_point: int = 800

