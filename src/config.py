"""Configuración centralizada del modelo Franck-Hertz."""

from dataclasses import dataclass


@dataclass(frozen=True)
class GasPreset:
    """Parámetros didácticos del gas y del tubo virtual."""

    name: str
    excitation_energy_ev: float
    contact_potential_v: float
    reference_temperature_k: float
    reference_vapor_pressure_pa: float
    optical_depth_at_reference: float
    current_scale_a: float
    background_current_a: float
    discharge_voltage_v: float
    energy_spread_ev: float


MERCURY = GasPreset(
    name="Mercurio",
    excitation_energy_ev=4.90,
    contact_potential_v=1.20,
    reference_temperature_k=453.15,
    reference_vapor_pressure_pa=18.0,
    optical_depth_at_reference=1.25,
    current_scale_a=1.0e-9,
    background_current_a=4.0e-12,
    discharge_voltage_v=68.0,
    energy_spread_ev=0.18,
)

NEON = GasPreset(
    name="Neón",
    excitation_energy_ev=18.60,
    contact_potential_v=2.00,
    reference_temperature_k=300.0,
    reference_vapor_pressure_pa=101325.0,
    optical_depth_at_reference=1.05,
    current_scale_a=1.0e-9,
    background_current_a=5.0e-12,
    discharge_voltage_v=80.0,
    energy_spread_ev=0.25,
)

GAS_PRESETS = {MERCURY.name: MERCURY, NEON.name: NEON}


@dataclass(frozen=True)
class SimulationParameters:
    """Entradas que el usuario puede modificar durante la práctica."""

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

