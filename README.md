# Simulador interactivo de Franck-Hertz

Primera implementación del plan de desarrollo del proyecto final de Física Moderna. El motor simula electrones que atraviesan un gas, sufren colisiones inelásticas y llegan a un colector después de un potencial de frenado. La interfaz expone los observables y deja la inferencia de la energía de excitación para la medición del estudiante.

## Ejecución local

Desde la raíz del proyecto:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

La aplicación permite seleccionar mercurio o neón, modificar temperatura, potencial de frenado, integración y ruido, ejecutar el barrido, calibrar el cero, leer la separación entre dos cursores y descargar el CSV.

## Organización

- `app.py`: interfaz Streamlit y flujo de práctica.
- `src/config.py`: constantes y presets de gas.
- `src/physics.py`: presión efectiva, densidad, energía y colisiones.
- `src/noise.py`: ruido y resolución instrumental.
- `src/simulator.py`: barrido Monte Carlo reproducible.
- `src/calibration.py`: rutina de cero del instrumento.
- `planificacion.md`: plan completo, criterios y fases restantes.

## Alcance de esta primera entrega

Esta versión implementa el núcleo del motor, los controles principales, la curva de corriente medida, estados de baja densidad/ruido/saturación, calibración básica, cursores y exportación. Quedan como siguientes incrementos la documentación final de soporte, validación sistemática de parámetros, mejores elementos gráficos del montaje y registro opcional de ejecuciones con MLflow.

