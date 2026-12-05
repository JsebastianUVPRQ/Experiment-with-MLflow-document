# Laboratorio virtual Franck-Hertz 3D

Primera versión interactiva del simulador de Franck-Hertz. Presenta el tubo y el haz electrónico en una escena 3D orbitable, además del barrido de corriente, controles experimentales y exportación de datos.

## Ejecutar localmente

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

La cámara 3D se puede orbitar arrastrando el ratón y acercar con la rueda. En el panel lateral se ajustan gas, temperatura, potencial de frenado, integración, ruido y la cantidad de muestras Monte Carlo. En **Adquisición de datos**, calibra primero el cero con cinco lecturas a 0 V. Luego inicia el barrido automático (un punto por segundo), páusalo cuando quieras o toma puntos manualmente. Repite lecturas en el mismo voltaje para medir su desviación estándar. Selecciona dos puntos medidos de la gráfica para colocar cursores; la separación solo se informa si ambos son mínimos locales. La corriente se presenta en pA con una resolución simulada de 0.1 pA. El ruido de disparo sigue la estadística de Poisson, el ruido del electrómetro se reduce como `1/sqrt(t)`, y la incertidumbre numérica Monte Carlo se muestra por separado. La amplitud de corriente, resolución y ruido del electrómetro son parámetros didácticos explícitos, no especificaciones de un equipo comercial.

Las ecuaciones, parámetros didácticos y límites del modelo están descritos en [`docs/soporte.md`](docs/soporte.md).
