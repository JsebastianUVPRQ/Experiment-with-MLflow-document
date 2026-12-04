"""Interfaz Streamlit del simulador de Franck-Hertz."""

from __future__ import annotations

import io

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.calibration import perform_zero_calibration
from src.config import GAS_PRESETS
from src.parameters import SimulationParameters
from src.simulator import SimulationResult, simulate_sweep


st.set_page_config(
    page_title="Simulador Franck-Hertz",
    page_icon="⚛️",
    layout="wide",
)


def build_parameters() -> SimulationParameters:
    with st.sidebar:
        st.header("Controles del montaje")
        gas_name = st.selectbox("Gas del tubo", list(GAS_PRESETS), index=0)
        temperature_c = st.slider("Temperatura del horno (°C)", 50.0, 250.0, 180.0, 1.0)
        braking_voltage_v = st.slider("Potencial de frenado (V)", 0.0, 12.0, 1.5, 0.1)
        integration_time_s = st.slider("Tiempo de integración (s)", 0.05, 5.0, 1.0, 0.05)
        electron_count = st.slider("Electrones simulados por punto", 500, 8000, 3000, 500)
        noise_scale = st.slider("Ruido del instrumento", 0.0, 3.0, 1.0, 0.1)
        voltage_max = st.slider("Voltaje acelerador máximo (V)", 20.0, 90.0, 80.0, 1.0)
        voltage_step = st.select_slider("Paso del barrido (V)", options=[0.1, 0.2, 0.5, 1.0], value=0.2)
        seed = st.number_input("Semilla reproducible", min_value=0, max_value=999999, value=42, step=1)
    return SimulationParameters(
        gas_name=gas_name,
        temperature_c=temperature_c,
        braking_voltage_v=braking_voltage_v,
        integration_time_s=integration_time_s,
        electron_count=electron_count,
        noise_scale=noise_scale,
        seed=int(seed),
    ), voltage_max, voltage_step


def tube_diagram(status: str) -> None:
    color = {"normal": "#38bdf8", "low_density": "#f59e0b", "high_density": "#f97316", "high_noise": "#a78bfa", "saturation": "#ef4444"}.get(status, "#38bdf8")
    st.markdown(
        f"""
        <div style='border:1px solid #334155;border-radius:12px;padding:16px;background:#0f172a;color:#e2e8f0'>
          <div style='font-size:0.85rem;color:#94a3b8;margin-bottom:10px'>TUBO DE FRANCK-HERTZ · estado: <b style='color:{color}'>{status}</b></div>
          <div style='display:flex;align-items:center;gap:12px;font-family:monospace'>
            <span style='padding:10px;border:2px solid #f97316;border-radius:6px'>CÁTODO<br>−</span>
            <span style='color:{color};font-size:1.6rem'>→ → · → →</span>
            <span style='padding:10px;border:2px solid #38bdf8;border-radius:6px'>REJILLA<br>+</span>
            <span style='color:#facc15;font-size:1.4rem'>✦  ✦  ✦</span>
            <span style='padding:10px;border:2px solid #a78bfa;border-radius:6px'>COLECTOR<br>−</span>
          </div>
          <div style='font-size:0.78rem;color:#94a3b8;margin-top:10px'>La señal visible es la corriente medida después del gas, el potencial de frenado y el instrumento.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def dataframe_for_result(result: SimulationResult) -> pd.DataFrame:
    frame = pd.DataFrame(result.to_records())
    frame["measured_current_nA"] = frame["measured_current_a"] * 1.0e9
    frame["current_std_nA"] = frame["current_std_a"] * 1.0e9
    return frame


def main() -> None:
    st.title("Simulador interactivo de Franck-Hertz")
    st.caption("Práctica virtual: mide la periodicidad de la corriente colectora y reconoce los límites del montaje.")
    params, voltage_max, voltage_step = build_parameters()
    points = np.arange(0.0, voltage_max + voltage_step * 0.5, voltage_step)

    if "calibration" not in st.session_state:
        st.session_state.calibration = None
    if "result" not in st.session_state:
        st.session_state.result = None

    control_a, control_b, control_c = st.columns([1, 1, 1])
    with control_a:
        if st.button("Calibrar cero", use_container_width=True):
            st.session_state.calibration = perform_zero_calibration(params, seed=params.seed + 1000)
    with control_b:
        run = st.button("Ejecutar barrido", type="primary", use_container_width=True)
    with control_c:
        if st.button("Restablecer medición", use_container_width=True):
            st.session_state.result = None

    if run or st.session_state.result is None:
        st.session_state.result = simulate_sweep(params, points, seed=params.seed)
    result: SimulationResult = st.session_state.result
    status = str(result.status[-1])
    tube_diagram(status)

    if st.session_state.calibration is not None:
        calibration = st.session_state.calibration
        st.info(f"Cero calibrado: {calibration.zero_current_a * 1e9:.3f} nA · {calibration.samples} muestras. El ajuste se conserva para esta sesión.")

    left, right = st.columns([2.2, 1])
    with left:
        figure = go.Figure()
        figure.add_trace(go.Scatter(x=result.voltage_v, y=result.measured_current_a * 1e9, mode="lines+markers", name="Corriente medida", line={"color": "#38bdf8"}, marker={"size": 4}))
        figure.update_layout(
            height=430,
            template="plotly_dark",
            margin={"l": 20, "r": 20, "t": 40, "b": 20},
            xaxis_title="Voltaje acelerador (V)",
            yaxis_title="Corriente colectora (nA)",
            title="Barrido experimental",
        )
        st.plotly_chart(figure, use_container_width=True)
    with right:
        st.subheader("Lectura con cursores")
        v1 = st.number_input("Cursor 1 (V)", min_value=0.0, max_value=float(voltage_max), value=4.0, step=float(voltage_step))
        v2 = st.number_input("Cursor 2 (V)", min_value=0.0, max_value=float(voltage_max), value=9.0, step=float(voltage_step))
        idx1 = int(np.abs(result.voltage_v - v1).argmin())
        idx2 = int(np.abs(result.voltage_v - v2).argmin())
        delta = abs(float(result.voltage_v[idx2] - result.voltage_v[idx1]))
        st.metric("Separación entre lecturas", f"{delta:.2f} V")
        st.caption("Usa la gráfica para elegir extremos consecutivos y repite la medición en varios intervalos.")
        st.metric("Corriente en cursor 1", f"{result.measured_current_a[idx1] * 1e9:.3f} nA")
        st.metric("Corriente en cursor 2", f"{result.measured_current_a[idx2] * 1e9:.3f} nA")

    st.subheader("Datos adquiridos")
    frame = dataframe_for_result(result)
    visible = frame[["accelerating_voltage_v", "measured_current_nA", "current_std_nA", "collision_probability", "status"]]
    st.dataframe(visible, use_container_width=True, height=260)
    csv_buffer = io.StringIO()
    frame.to_csv(csv_buffer, index=False)
    st.download_button("Descargar CSV de datos crudos", csv_buffer.getvalue(), "franck_hertz_barrido.csv", "text/csv")

    if status == "low_density":
        st.warning("La densidad del gas es baja: hay pocas colisiones y la estructura de picos puede desaparecer.")
    elif status == "high_density":
        st.warning("La densidad del gas es alta: las colisiones múltiples ensanchan la señal.")
    elif status == "high_noise":
        st.warning("La integración o el nivel de ruido dificultan la lectura. Aumenta el tiempo de integración.")
    elif status == "saturation":
        st.error("El voltaje entró en la zona de descarga: el instrumento está saturado y esas lecturas no son válidas para inferir la separación.")


if __name__ == "__main__":
    main()

