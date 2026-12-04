# Simulador interactivo de Franck-Hertz

Aplicación didáctica en Streamlit para explorar la corriente colectora de un tubo Franck-Hertz, medir la separación entre estructuras de la curva y estudiar cómo cambian las lecturas con la densidad del vapor, el frenado, la integración y el ruido.

## Requisitos

- Python 3.11 o posterior.
- pip.

## Ejecución local en Windows PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

Streamlit abrirá la aplicación en el navegador. Para repetir una adquisición, conserva la misma semilla. Los barridos guardados se exportan desde la bitácora como CSV.

## Módulos

- `src/config.py`: gases y parámetros instrumentales.
- `src/physics.py`: densidad relativa del vapor y transmisión efectiva.
- `src/simulator.py`: barrido reproducible y errores de medida.
- `app.py`: montaje visual, controles, medición y exportación.

Las ecuaciones y las aproximaciones están descritas en `planificacion.md` y en el panel «Modelo y supuestos» de la aplicación.
