"""Interfaz web del simulador Franck-Hertz."""

from __future__ import annotations

from datetime import datetime
import io

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.config import GASES, SimulationParams
from src.physics import vapor_density_factor
from src.simulator import simulate_sweep


st.set_page_config(page_title="Franck-Hertz | Laboratorio virtual", page_icon="⚛️", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Manrope:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] { font-family: 'Manrope', sans-serif; }
.stApp { background: #f3f6f5; }
[data-testid="stSidebar"] { background: #102725; }
[data-testid="stSidebar"] * { color: #edf7f1 !important; }
h1, h2, h3 { letter-spacing: -0.035em; }
.eyebrow { color: #218a73; font-size: .76rem; font-weight: 800; letter-spacing: .14em; text-transform: uppercase; }
.instrument { background: #102725; border: 1px solid #25433e; border-radius: 16px; padding: 18px 22px; color: #edfff5; }
.instrument-label { color: #9ab8ae; font-size: .73rem; letter-spacing: .12em; text-transform: uppercase; }
.instrument-value { font-family: 'DM Mono', monospace; font-size: 2rem; font-weight: 500; margin-top: 5px; }
.instrument-unit { color: #8db7a9; font-size: .9rem; }
.status { border-radius: 999px; padding: 6px 12px; font-weight: 700; font-size: .82rem; display: inline-block; }
.status-ok { background: #d9f2e4; color: #146847; }
.status-warn { background: #fff0d5; color: #815b10; }
.status-bad { background: #ffe0dc; color: #9a3022; }
.small-note { color: #60716d; font-size: .88rem; }
</style>
""", unsafe_allow_html=True)

if "runs" not in st.session_state:
    st.session_state.runs = []
if "seed" not in st.session_state:
    st.session_state.seed = 164
if "calibrated" not in st.session_state:
    st.session_state.calibrated = False
if "calibration_offset" not in st.session_state:
    st.session_state.calibration_offset = 0.0

with st.sidebar:
    st.markdown("<div class='eyebrow'>Laboratorio virtual · Física moderna</div>", unsafe_allow_html=True)
    st.title("Franck–Hertz")
    st.caption("Explora la interacción inelástica de electrones con átomos y analiza la señal medida.")
    st.divider()
    gas_name = st.selectbox("Gas del tubo", list(GASES.keys()))
    gas = GASES[gas_name]
    st.markdown("**Controles del montaje**")
    retarding_v = st.slider("Potencial de frenado (V)", 0.0, 10.0, 1.5, 0.1)
    temperature_c = st.slider("Temperatura del horno (°C)", 40.0, 220.0, float(gas.reference_c), 1.0)
    integration_s = st.select_slider("Integración por punto (s)", [0.1, 0.25, 0.5, 1.0, 2.0, 5.0], value=1.0)
    voltage_start, voltage_end = st.slider("Intervalo de aceleración (V)", 0.0, 80.0, (0.0, 70.0), 1.0)
    voltage_step = st.select_slider("Paso de barrido (V)", [0.1, 0.2, 0.25, 0.5, 1.0], value=0.25)
    seed = st.number_input("Semilla de adquisición", min_value=0, max_value=999999, value=int(st.session_state.seed), step=1)
    st.caption("La semilla permite repetir el mismo ruido para comparar ajustes.")

params = SimulationParams(
    gas=gas,
    retarding_v=retarding_v,
    temperature_c=temperature_c,
    integration_s=integration_s,
    contact_offset_v=st.session_state.calibration_offset,
)
voltage_points = np.arange(voltage_start, voltage_end + voltage_step / 2, voltage_step)
result = simulate_sweep(params, voltage_points, seed=int(seed))
density = vapor_density_factor(temperature_c, gas.reference_c)

st.markdown("<div class='eyebrow'>Cuantización de la energía · Tubo de vapor atómico</div>", unsafe_allow_html=True)
st.title("¿Qué revela la corriente colectora?")
st.markdown("Ajusta el montaje, adquiere un barrido y mide la separación entre estructuras repetidas. La energía atómica no se muestra: debes inferirla de tus lecturas.")

left, right = st.columns([1.15, 1])
with left:
    st.subheader("Montaje experimental")
    st.markdown(f"""
    <svg viewBox="0 0 850 280" role="img" aria-label="Esquema del tubo Franck-Hertz" style="width:100%;background:#e8efec;border-radius:18px;padding:14px">
      <defs><linearGradient id="tube" x1="0" x2="1"><stop stop-color="#d8e7e1"/><stop offset="1" stop-color="#f9fcfa"/></linearGradient></defs>
      <rect x="42" y="50" width="765" height="170" rx="82" fill="url(#tube)" stroke="#94aaa2" stroke-width="3"/>
      <text x="60" y="37" font-size="16" fill="#39554c">Tubo con vapor de {gas_name.lower()}</text>
      <rect x="111" y="85" width="20" height="100" rx="5" fill="#29483f"/><text x="78" y="205" font-size="14" fill="#29483f">Cátodo</text>
      <path d="M145 135 H310" stroke="#19866f" stroke-width="4" stroke-dasharray="9 10" opacity=".8"/>
      <g fill="#f0a54a" opacity=".85">
       <circle cx="174" cy="117" r="5"/><circle cx="209" cy="150" r="4"/><circle cx="246" cy="119" r="5"/><circle cx="282" cy="154" r="4"/><circle cx="344" cy="112" r="5"/><circle cx="391" cy="158" r="4"/><circle cx="452" cy="119" r="5"/><circle cx="500" cy="152" r="4"/><circle cx="559" cy="120" r="5"/><circle cx="610" cy="153" r="4"/>
      </g>
      <rect x="322" y="81" width="14" height="108" rx="3" fill="#598077"/><text x="296" y="207" font-size="13" fill="#39554c">Rejilla</text>
      <rect x="650" y="81" width="14" height="108" rx="3" fill="#598077"/><text x="618" y="207" font-size="13" fill="#39554c">Frenado</text>
      <rect x="735" y="85" width="20" height="100" rx="5" fill="#29483f"/><text x="718" y="205" font-size="14" fill="#29483f">Colector</text>
      <text x="354" y="105" font-size="13" fill="#60716d">Colisiones con átomos del vapor</text>
      <text x="354" y="174" font-size="13" fill="#218a73">T = {temperature_c:.0f} °C · Va = {voltage_end:.1f} V</text>
    </svg>
    """, unsafe_allow_html=True)
    st.caption("Esquema funcional: la probabilidad de colisión depende de la densidad efectiva del vapor.")

with right:
    st.subheader("Lectura del picoamperímetro")
    idx = st.slider("Posición del voltaje medido (V)", float(voltage_start), float(voltage_end), float(min(20.0, voltage_end)), float(voltage_step))
    read_index = int(np.argmin(np.abs(result.voltage_v - idx)))
    current = float(result.measured_current_na[read_index])
    st.markdown(f"<div class='instrument'><div class='instrument-label'>Corriente colectora</div><div class='instrument-value'>{current:0.3f} <span class='instrument-unit'>nA</span></div><div class='instrument-label'>Voltaje aplicado: {result.voltage_v[read_index]:0.2f} V</div></div>", unsafe_allow_html=True)
    status = result.status[read_index]
    status_text = {"normal": "Régimen operativo", "low_density": "Densidad de vapor baja", "high_noise": "Señal con ruido elevado", "saturation": "Saturación / posible descarga"}[status]
    badge_class = "status-ok" if status == "normal" else ("status-bad" if status == "saturation" else "status-warn")
    st.markdown(f"<br><span class='status {badge_class}'>{status_text}</span>", unsafe_allow_html=True)
    if not st.session_state.calibrated:
        st.info("Instrumento sin calibrar. Realiza la calibración de cero antes de adquirir datos.")
    st.markdown(f"<div class='small-note'>Integración: {integration_s:g} s · Resolución de corriente: 0.02 nA</div>", unsafe_allow_html=True)

st.divider()
plot_col, measure_col = st.columns([1.5, 1])
with plot_col:
    st.subheader("Curva experimental")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=result.voltage_v, y=result.measured_current_na, mode="lines+markers", name="Lectura medida", line=dict(color="#147b69", width=2), marker=dict(size=5), hovertemplate="Va=%{x:.2f} V<br>Ic=%{y:.3f} nA<extra></extra>"))
    fig.update_layout(height=430, margin=dict(l=15, r=15, t=25, b=15), paper_bgcolor="#f3f6f5", plot_bgcolor="#fbfdfc", xaxis_title="Voltaje acelerador Va (V)", yaxis_title="Corriente colectora Ic (nA)", font=dict(family="Manrope", color="#29483f"), xaxis=dict(gridcolor="#e2eae6"), yaxis=dict(gridcolor="#e2eae6"), legend=dict(orientation="h", y=1.08))
    st.plotly_chart(fig, use_container_width=True, config={"displaylogo": False, "scrollZoom": True})

with measure_col:
    st.subheader("Mide una separación")
    st.caption("Ubica dos mínimos consecutivos en la curva y registra sus voltajes con los cursores.")
    c1, c2 = st.columns(2)
    with c1:
        v1 = st.number_input("Primer mínimo Va₁ (V)", min_value=float(voltage_start), max_value=float(voltage_end), value=float(min(10.0, voltage_end)), step=0.1)
    with c2:
        v2 = st.number_input("Siguiente mínimo Va₂ (V)", min_value=float(voltage_start), max_value=float(voltage_end), value=float(min(15.0, voltage_end)), step=0.1)
    delta_v = abs(v2 - v1)
    st.metric("Separación medida ΔV", f"{delta_v:.2f} V")
    st.markdown("Usa la separación de varios pares y promedia tus lecturas. El valor energético se obtiene de la relación entre carga, voltaje y energía.")
    st.markdown("**Calibración**")
    if st.button("Calibrar cero del picoamperímetro", use_container_width=True):
        st.session_state.calibrated = True
        st.session_state.calibration_offset = 0.0
        st.success("Cero calibrado con la lectura de fondo del modelo.")
    if st.button("Adquirir y guardar este barrido", type="primary", use_container_width=True):
        st.session_state.runs.append({"timestamp": datetime.now().astimezone().isoformat(timespec="seconds"), "gas": gas_name, "temperature_c": temperature_c, "retarding_v": retarding_v, "integration_s": integration_s, "seed": int(seed), "voltage_v": result.voltage_v.copy(), "current_na": result.measured_current_na.copy()})
        st.session_state.seed = int(seed) + 1
        st.success("Barrido añadido a la bitácora.")

st.divider()
st.subheader("Bitácora de adquisición")
if st.session_state.runs:
    summary = pd.DataFrame([{k: run[k] for k in ("timestamp", "gas", "temperature_c", "retarding_v", "integration_s", "seed")} for run in st.session_state.runs])
    st.dataframe(summary, use_container_width=True, hide_index=True)
    rows = []
    for run_id, run in enumerate(st.session_state.runs, start=1):
        for v, i in zip(run["voltage_v"], run["current_na"]):
            rows.append({"run": run_id, "timestamp": run["timestamp"], "gas": run["gas"], "temperature_c": run["temperature_c"], "retarding_v": run["retarding_v"], "integration_s": run["integration_s"], "seed": run["seed"], "voltage_v": v, "collector_current_na": i})
    csv_data = pd.DataFrame(rows).to_csv(index=False).encode("utf-8")
    st.download_button("Descargar datos crudos (CSV)", csv_data, "franck_hertz_datos.csv", "text/csv")
else:
    st.info("Aún no hay barridos guardados. Adquiere uno para iniciar la bitácora.")

with st.expander("Modelo y supuestos"):
    st.markdown("""
    El simulador representa la transmisión del haz con una respuesta periódica suavizada, cuya escala corresponde a la energía de excitación configurada para el gas. La densidad del vapor se aproxima mediante una ley exponencial relativa a una temperatura de referencia. Las lecturas agregan fluctuaciones de conteo tipo Poisson, ruido térmico, resolución finita y un régimen de saturación por encima del umbral operacional.

    Es un modelo didáctico efectivo: no resuelve trayectorias microscópicas individuales ni una sección eficaz experimental completa. En el régimen de baja densidad las colisiones se vuelven infrecuentes; por encima del umbral de descarga la corriente deja de ser válida para inferir separaciones.
    """)
