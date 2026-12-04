"""Rutinas de calibración instrumental simplificadas."""


def zero_offset(readings_na: list[float]) -> float:
    """Estima el cero del picoamperímetro mediante la media de lecturas de fondo."""
    if not readings_na:
        raise ValueError("Se requiere al menos una lectura de fondo.")
    return sum(readings_na) / len(readings_na)

