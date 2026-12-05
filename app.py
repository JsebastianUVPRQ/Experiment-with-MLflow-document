from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st


st.set_page_config(page_title="Franck-Hertz 3D", page_icon="⚛️", layout="wide")

ELEMENTARY_CHARGE_C = 1.602176634e-19
BOLTZMANN_J_K = 1.380649e-23
TUBE_LENGTH_M = 0.010
EMISSION_CURRENT_PA = 500.0
CURRENT_RESOLUTION_PA = 0.1
INSTRUMENT_NOISE_PA_ROOT_HZ = 0.8

GASES = {
    "Mercurio": {
        "energy": 4.90,
        "contact": 1.2,
        "nominal_c": 180.0,
        "atom_radius_m": 1.5e-10,
        "reference_pressure_pa": 1157.7,
    },
    "Neón": {
        "energy": 18.60,
        "contact": 2.0,
        "nominal_c": 80.0,
        "atom_radius_m": 1.54e-10,
        "reference_pressure_pa": 1000.0,
    },
}


def vapor_pressure_pa(temp_c: float, gas: str) -> float:
    """Mercury vapor pressure from the cited lab relation; Ne uses sealed-gas model."""
    temp_k = temp_c + 273.15
    if gas == "Mercurio":
        # log10(p[Torr]) = -3332.7/T + 10.5457 - 0.848 log10(T)
        pressure_torr = 10 ** (-3332.7 / temp_k + 10.5457 - 0.848 * np.log10(temp_k))
        return float(pressure_torr * 133.322368)
    # Neón se aproxima como gas sellado de volumen fijo: n permanece constante,
    # por lo que P escala con la temperatura absoluta.
    reference_k = GASES[gas]["nominal_c"] + 273.15
    return GASES[gas]["reference_pressure_pa"] * temp_k / reference_k


def mean_free_path_m(temp_c: float, gas: str) -> float:
    """Hard-sphere mean free path from gas density and atomic radius."""
    preset = GASES[gas]
    temp_k = temp_c + 273.15
    pressure = vapor_pressure_pa(temp_c, gas)
    number_density = pressure / (BOLTZMANN_J_K * temp_k)
    radius = preset["atom_radius_m"]
    return 1.0 / (np.sqrt(2.0) * np.pi * number_density * radius**2)


def vapor_ratio(temp_c: float, gas: str) -> float:
    """Relative number density, normalized to the nominal gas temperature."""
    nominal = GASES[gas]["nominal_c"]
    current_density = vapor_pressure_pa(temp_c, gas) / (BOLTZMANN_J_K * (temp_c + 273.15))
    reference_density = vapor_pressure_pa(nominal, gas) / (BOLTZMANN_J_K * (nominal + 273.15))
    return float(current_density / reference_density)


def simulate_trajectories(config: dict, voltage_v: float, seed: int) -> dict:
    """Monte Carlo electron paths with exponential free flights and discrete losses."""
    rng = np.random.default_rng(seed)
    gas = config["gas"]
    preset = GASES[gas]
    count = max(250, min(12000, int(config["electrons"] * config.get("integration_s", 1.0))))
    path_length = TUBE_LENGTH_M
    free_path = mean_free_path_m(config["temperature_c"], gas)
    energy_spread_ev = 0.18 * (1.0 + 0.8 * config["noise_scale"])
    initial_energy = np.maximum(rng.normal(0.0, energy_spread_ev, count), 0.0)
    effective_voltage = max(0.0, voltage_v - preset["contact"])
    position = np.zeros(count)
    excitations = np.zeros(count, dtype=int)

    # Neutral Hg/Ne collisions are sampled from an exponential free-flight law.
    # Only collisions above the first excitation threshold may transfer a
    # quantized packet; below threshold they are treated as elastic.
    expected_collisions = path_length / free_path
    max_events = min(6000, int(np.ceil(expected_collisions + 10 * np.sqrt(expected_collisions) + 50)))
    rep_positions = [0.0]
    rep_energies = [float(initial_energy[0])]
    rep_events = []
    for _ in range(max_events):
        position += rng.exponential(free_path, count)
        active = position < path_length
        if not np.any(active):
            break
        kinetic_energy = (
            initial_energy[active]
            + effective_voltage * position[active] / path_length
            - excitations[active] * preset["energy"]
        )
        above_threshold = kinetic_energy >= preset["energy"]
        active_indices = np.flatnonzero(active)
        # Effective excitation fraction approximates the energy-dependent
        # inelastic cross-section; its smooth maximum is near the first level.
        energy_ratio = kinetic_energy / preset["energy"]
        p_excitation = 0.34 * np.exp(-((energy_ratio - 1.22) / 0.72) ** 2)
        excite = above_threshold & (rng.random(active_indices.size) < p_excitation)
        if active[0]:
            energy_before_collision = float(kinetic_energy[0])
            rep_position = float(position[0] / path_length)
            rep_positions.append(rep_position)
            if excite[0]:
                rep_events.append(rep_position)
                rep_energies.append(max(0.0, energy_before_collision - preset["energy"]))
            else:
                rep_energies.append(max(0.0, energy_before_collision))
        if np.any(excite):
            excited_indices = active_indices[excite]
            excitations[excited_indices] += 1

    final_energy = initial_energy + effective_voltage - excitations * preset["energy"]
    transmitted = final_energy >= config["brake_v"]
    transmission_probability = float(np.mean(transmitted))

    if rep_positions[-1] < 1.0:
        rep_positions.append(1.0)
        rep_energies.append(float(max(0.0, final_energy[0])))

    return {
        "transmission_probability": transmission_probability,
        "n_trajectories": count,
        "mean_free_path_mm": free_path * 1000,
        "representative_x": rep_positions,
        "representative_energy_ev": rep_energies,
        "representative_events": rep_events,
        "representative_transmitted": bool(transmitted[0]),
    }


def read_point(config: dict, voltage_v: float, seed: int) -> dict:
    """Simulate one picoammeter reading from stochastic electron trajectories."""
    rng = np.random.default_rng(seed + 1901)
    gas = config["gas"]
    preset = GASES[gas]
    density = vapor_ratio(config["temperature_c"], gas)
    trajectories = simulate_trajectories(config, voltage_v, seed)

    background_current_pa = 0.8
    mean_current_pa = background_current_pa + EMISSION_CURRENT_PA * trajectories["transmission_probability"]
    monte_carlo_uncertainty_pa = EMISSION_CURRENT_PA * np.sqrt(
        trajectories["transmission_probability"]
        * (1.0 - trajectories["transmission_probability"])
        / trajectories["n_trajectories"]
    )
    integration_s = config["integration_s"]
    # Poisson charge-count fluctuations: sigma = e*sqrt(N)/t = sqrt(e*I/t).
    shot_noise_pa = np.sqrt(ELEMENTARY_CHARGE_C * mean_current_pa * 1e-12 / integration_s) * 1e12
    # Didactic electrometer noise input-referred to 1 Hz; averages as 1/sqrt(t).
    instrument_noise_pa = INSTRUMENT_NOISE_PA_ROOT_HZ * config["noise_scale"] / np.sqrt(integration_s)
    sigma_pa = float(np.hypot(shot_noise_pa, instrument_noise_pa))
    raw_current_pa = max(0.0, mean_current_pa + rng.normal(0.0, sigma_pa))
    raw_current_pa = round(raw_current_pa / CURRENT_RESOLUTION_PA) * CURRENT_RESOLUTION_PA

    state = "normal"
    if density < 0.12:
        state = "baja densidad"
    elif density > 3.0:
        state = "presión elevada"
    if integration_s < 0.25 or config["noise_scale"] > 2.0:
        state = "señal ruidosa"
    discharge_v = 68 if gas == "Mercurio" else 82
    if voltage_v >= discharge_v:
        state = "descarga / saturación"
        raw_current_pa = round(min(700.0, 520.0 + (voltage_v - discharge_v) * 6.0) / CURRENT_RESOLUTION_PA) * CURRENT_RESOLUTION_PA

    return {
        "Voltaje acelerador (V)": float(voltage_v),
        "Corriente bruta (pA)": raw_current_pa,
        "Corriente medida (pA)": raw_current_pa,
        "Incertidumbre instrumental estimada (pA)": sigma_pa,
        "Incertidumbre numérica Monte Carlo (pA)": float(monte_carlo_uncertainty_pa),
        "Trayectorias Monte Carlo": int(trajectories["n_trajectories"]),
        "Ruido de disparo (pA)": float(shot_noise_pa),
        "Ruido del electrómetro (pA)": float(instrument_noise_pa),
        "Estado": state,
        "Semilla de lectura": int(seed),
        "_trayectoria_x": trajectories["representative_x"],
        "_trayectoria_E": trajectories["representative_energy_ev"],
        "_eventos_x": trajectories["representative_events"],
        "_lambda_mm": trajectories["mean_free_path_mm"],
        "_electron_transmitted": trajectories["representative_transmitted"],
    }


def parameter_signature(config: dict) -> tuple:
    """Settings that must remain fixed within one acquired data set."""
    return tuple(config[key] for key in (
        "gas", "temperature_c", "brake_v", "max_v", "step_v",
        "integration_s", "electrons", "noise_scale", "seed",
    ))


def acquire_reading(config: dict, repeat_last: bool = False) -> None:
    state = st.session_state
    index = len(state.readings)
    voltage = float(state.readings[-1]["Voltaje acelerador (V)"] if repeat_last else state.next_voltage)
    raw = read_point(config, voltage, config["seed"] + 10000 + index)
    offset = state.calibration["offset_pa"]
    raw["Corriente medida (pA)"] = round((raw["Corriente bruta (pA)"] - offset) / CURRENT_RESOLUTION_PA) * CURRENT_RESOLUTION_PA
    raw["Repetición"] = 1 + sum(
        row["Voltaje acelerador (V)"] == voltage for row in state.readings
    )
    state.readings.append(raw)
    if not repeat_last:
        state.next_voltage = round(voltage + config["step_v"], 8)
        if state.next_voltage > config["max_v"] + 1e-9:
            state.running = False
            state.sweep_complete = True


@st.fragment(run_every="1s")
def acquisition_panel(config: dict, signature: tuple) -> None:
    state = st.session_state
    if "readings" not in state:
        state.readings = []
        state.calibration = None
        state.acq_signature = None
        state.acq_config = None
        state.running = False
        state.next_voltage = 0.0
        state.sweep_complete = False
        state.cursor_voltages = []
        state.pending_reset = False

    matches = state.acq_signature in (None, signature)
    has_readings = bool(state.readings)
    st.subheader("Adquisición de datos")
    st.caption("Cada punto aparece cuando se mide. Ajusta los controles antes de calibrar y mantén la configuración fija durante el barrido.")

    if state.acq_signature is not None and not matches:
        st.warning("Cambiaste parámetros del montaje. Las lecturas existentes conservan su configuración original; crea una nueva sesión para medir con estos ajustes.")
        state.running = False

    controls = st.columns(4)
    with controls[0]:
        calibrate = st.button("Calibrar cero", disabled=has_readings or not matches, width="stretch")
    with controls[1]:
        start = st.button("Iniciar barrido", disabled=state.running or state.calibration is None or not matches or state.sweep_complete, type="primary", width="stretch")
    with controls[2]:
        pause = st.button("Pausar", disabled=not state.running, width="stretch")
    with controls[3]:
        read_one = st.button("Adquirir un punto", disabled=state.running or state.calibration is None or not matches or state.sweep_complete, width="stretch")
    repeat_col, _ = st.columns([1, 3])
    with repeat_col:
        repeat_last = st.button("Repetir último voltaje", disabled=state.running or state.calibration is None or not matches or not has_readings, width="stretch")

    if calibrate:
        zero_samples = [read_point(config, 0.0, config["seed"] + 5000 + i)["Corriente bruta (pA)"] for i in range(5)]
        state.acq_signature = signature
        state.acq_config = dict(config)
        state.calibration = {
            "offset_pa": float(np.mean(zero_samples)),
            "spread": float(np.std(zero_samples, ddof=1)),
            "samples": len(zero_samples),
        }
        state.next_voltage = 0.0
        state.sweep_complete = False
        state.cursor_voltages = []
        st.success(f"Cero calibrado con {len(zero_samples)} lecturas. Offset registrado: {state.calibration['offset_pa']:.2f} pA.")

    if start:
        state.running = True
        state.sweep_complete = False
    if pause:
        state.running = False
    if (state.running or read_one) and state.calibration is not None and matches:
        if state.acq_signature is None:
            state.acq_signature = signature
            state.acq_config = dict(config)
        acquire_reading(config)
    elif repeat_last and state.calibration is not None and matches:
        acquire_reading(config, repeat_last=True)

    if state.calibration is None:
        st.info("Primero calibra el cero. Se promediarán cinco lecturas con Va = 0 V.")
    elif matches:
        state_text = "Barrido en curso" if state.running else "Barrido completo" if state.sweep_complete else "Pausado / adquisición manual"
        st.caption(f"{state_text} · siguiente punto: Va = {min(state.next_voltage, config['max_v']):.2f} V · offset de cero: {state.calibration['offset_pa']:.2f} pA.")

    readings = pd.DataFrame(state.readings)
    if readings.empty:
        figure = go.Figure()
        figure.update_layout(
            height=390, margin={"l": 25, "r": 20, "t": 25, "b": 25},
            paper_bgcolor="#07111f", plot_bgcolor="#07111f", font={"color": "#dbeafe"},
            xaxis_title="Voltaje acelerador Va (V)", yaxis_title="Corriente colectora corregida (pA)",
            xaxis={"range": [0, config["max_v"]], "gridcolor": "#1e293b"},
            yaxis={"gridcolor": "#1e293b"}, title="Aún no hay puntos adquiridos",
        )
    else:
        grouped = readings.groupby("Voltaje acelerador (V)", as_index=False).agg(
            mean_pa=("Corriente medida (pA)", "mean"),
            repeat_std_pa=("Corriente medida (pA)", "std"),
            count=("Corriente medida (pA)", "count"),
            status=("Estado", "last"),
            instrument_sigma=("Incertidumbre instrumental estimada (pA)", "mean"),
            monte_carlo_sigma=("Incertidumbre numérica Monte Carlo (pA)", "mean"),
        )
        grouped["single_reading_error_pa"] = np.hypot(grouped["instrument_sigma"], grouped["monte_carlo_sigma"])
        grouped["plot_error_pa"] = grouped["repeat_std_pa"].fillna(grouped["single_reading_error_pa"])
        figure = go.Figure()
        figure.add_trace(go.Scatter(
            x=grouped["Voltaje acelerador (V)"],
            y=grouped["mean_pa"],
            mode="lines+markers", name="Lecturas adquiridas",
            line={"color": "#38bdf8", "width": 2}, marker={"size": 7},
            error_y={"type": "data", "array": grouped["plot_error_pa"], "visible": True, "color": "#64748b"},
            customdata=np.column_stack([grouped["count"], grouped["status"]]),
            hovertemplate="Va = %{x:.2f} V<br>I promedio = %{y:.2f} pA<br>Repeticiones = %{customdata[0]}<br>%{customdata[1]}<extra></extra>",
        ))
        for voltage in state.cursor_voltages:
            figure.add_vline(x=voltage, line_dash="dash", line_color="#fbbf24", line_width=2)
        figure.update_layout(
            height=390, margin={"l": 25, "r": 20, "t": 25, "b": 25},
            paper_bgcolor="#07111f", plot_bgcolor="#07111f", font={"color": "#dbeafe"},
            xaxis_title="Voltaje acelerador Va (V)", yaxis_title="Corriente colectora corregida (pA)",
            xaxis={"range": [0, config["max_v"]], "gridcolor": "#1e293b"},
            yaxis={"gridcolor": "#1e293b"}, clickmode="event+select",
            title="Curva formada por puntos medidos",
        )

    st.caption("Selecciona puntos de la curva para colocar cursores en dos lecturas medidas.")
    chart_event = st.plotly_chart(
        figure, key="acquired_curve", width="stretch",
        on_select="rerun", selection_mode="points",
        config={"displaylogo": False, "scrollZoom": True},
    )
    if not readings.empty:
        selected_points = chart_event.selection.points
        for point in selected_points:
            voltage = point.get("x")
            if voltage is None:
                continue
            voltage = float(voltage)
            if all(abs(voltage - existing) > 1e-8 for existing in state.cursor_voltages):
                if len(state.cursor_voltages) < 2:
                    state.cursor_voltages.append(voltage)

    clear_col, _ = st.columns([1, 3])
    with clear_col:
        if st.button("Borrar cursores", disabled=not state.cursor_voltages, width="stretch"):
            state.cursor_voltages = []

    if not readings.empty:
        if len(state.cursor_voltages) == 2:
            is_minimum = []
            grouped = readings.groupby("Voltaje acelerador (V)", as_index=False).agg(
                mean_pa=("Corriente medida (pA)", "mean"),
                count=("Corriente medida (pA)", "count"),
                spread_pa=("Corriente medida (pA)", "std"),
            )
            voltages = grouped["Voltaje acelerador (V)"].to_numpy()
            currents = grouped["mean_pa"].to_numpy()
            for voltage in state.cursor_voltages:
                index = int(np.argmin(np.abs(voltages - voltage)))
                is_minimum.append(index > 0 and index < len(currents) - 1 and currents[index] <= currents[index - 1] and currents[index] <= currents[index + 1])
            if all(is_minimum):
                delta = abs(state.cursor_voltages[1] - state.cursor_voltages[0])
                st.metric("Separación entre los dos mínimos seleccionados", f"{delta:.2f} V")
                selected_indices = [int(np.argmin(np.abs(voltages - voltage))) for voltage in state.cursor_voltages]
                selected_spreads = [float(grouped.iloc[index]["spread_pa"]) for index in selected_indices]
                selected_counts = [int(grouped.iloc[index]["count"]) for index in selected_indices]
                if all(count >= 2 for count in selected_counts):
                    st.caption(f"Dispersión observada en mínimos: σ₁ = {selected_spreads[0]:.2f} pA y σ₂ = {selected_spreads[1]:.2f} pA · incertidumbre instrumental combinada de la diferencia de voltaje: ±{config['step_v'] / np.sqrt(6):.2f} V (resolución del barrido, distribución rectangular).")
                else:
                    st.info("Repite la lectura en cada mínimo para estimar su dispersión experimental.")
            else:
                st.warning("Las dos lecturas deben corresponder a mínimos locales medidos. Añade más puntos alrededor de cada valle o selecciona otros puntos.")
            st.caption("Cursor 1: {:.2f} V · Cursor 2: {:.2f} V".format(*state.cursor_voltages))

        display_columns = ["Voltaje acelerador (V)", "Corriente bruta (pA)", "Corriente medida (pA)", "Incertidumbre instrumental estimada (pA)", "Incertidumbre numérica Monte Carlo (pA)", "Trayectorias Monte Carlo", "Ruido de disparo (pA)", "Ruido del electrómetro (pA)", "Repetición", "Estado"]
        st.dataframe(readings[display_columns], width="stretch", height=230, hide_index=True)
        export = readings[display_columns + ["Semilla de lectura"]].copy()
        export.insert(0, "Gas", state.acq_config["gas"])
        export["Temperatura del horno (°C)"] = state.acq_config["temperature_c"]
        export["Potencial de frenado (V)"] = state.acq_config["brake_v"]
        export["Tiempo de integración (s)"] = state.acq_config["integration_s"]
        export["Offset de calibración (pA)"] = state.calibration["offset_pa"]
        export["Desv. estándar de calibración (pA)"] = state.calibration["spread"]
        csv = export.to_csv(index=False).encode("utf-8")
        st.download_button("Descargar lecturas adquiridas (CSV)", csv, "franck_hertz_lecturas.csv", "text/csv")


def reset_acquisition() -> None:
    for key in ("readings", "calibration", "acq_signature", "acq_config", "running", "next_voltage", "sweep_complete", "cursor_voltages", "pending_reset"):
        st.session_state.pop(key, None)


def add_cylinder_x(fig: go.Figure, x0: float, x1: float, radius: float,
                   color: str, opacity: float, name: str, showlegend: bool = False) -> None:
    theta = np.linspace(0, 2 * np.pi, 48)
    xs = np.linspace(x0, x1, 12)
    xx, tt = np.meshgrid(xs, theta)
    yy, zz = radius * np.cos(tt), radius * np.sin(tt)
    fig.add_trace(go.Surface(x=xx, y=yy, z=zz, surfacecolor=np.zeros_like(xx),
        colorscale=[[0, color], [1, color]], showscale=False, opacity=opacity,
        name=name, showlegend=showlegend, hoverinfo="skip", lighting={"ambient": 0.75, "diffuse": 0.35}))


def add_grid(fig: go.Figure, x: float, color: str, label: str) -> None:
    # Open wire grid plane perpendicular to the electron beam (x axis).
    ys = np.linspace(-0.78, 0.78, 9)
    zs = np.linspace(-0.78, 0.78, 9)
    for y in ys:
        fig.add_trace(go.Scatter3d(x=[x, x], y=[y, y], z=[-0.78, 0.78],
            mode="lines", line={"color": color, "width": 2}, showlegend=False, hoverinfo="skip"))
    for z in zs:
        fig.add_trace(go.Scatter3d(x=[x, x], y=[-0.78, 0.78], z=[z, z],
            mode="lines", line={"color": color, "width": 2}, showlegend=False, hoverinfo="skip"))
    fig.add_trace(go.Scatter3d(x=[x], y=[0], z=[1.02], mode="text", text=[label],
        textfont={"color": color, "size": 12}, showlegend=False, hoverinfo="skip"))


def apparatus_3d(gas: str, va: float, vr: float, temp: float, phase: float,
                 seed: int, sweep_status: str, trajectory: dict | None = None) -> go.Figure:
    """Interactive 3D cutaway tube. Drag to orbit; scroll to zoom."""
    fig = go.Figure()
    # Vacuum tube shell, with a cutaway-like low opacity for visibility.
    add_cylinder_x(fig, -4.0, 4.0, 1.0, "#63c7e8", 0.10, "Tubo de vidrio")
    # End caps and electrode assembly.
    for x in (-3.75, 3.75):
        theta = np.linspace(0, 2*np.pi, 120)
        fig.add_trace(go.Scatter3d(x=np.full_like(theta, x), y=np.cos(theta), z=np.sin(theta),
            mode="lines", line={"color": "#7dd3fc", "width": 5}, showlegend=False, hoverinfo="skip"))
    # Cathode plate.
    yy, zz = np.meshgrid(np.linspace(-0.55, 0.55, 2), np.linspace(-0.72, 0.72, 2))
    fig.add_trace(go.Surface(x=np.full_like(yy, -3.0), y=yy, z=zz,
        colorscale=[[0, "#fb923c"], [1, "#fb923c"]], showscale=False,
        opacity=0.92, name="Cátodo", hovertemplate="Cátodo emisor<extra></extra>"))
    add_grid(fig, -0.2, "#a78bfa", "Rejilla aceleradora")
    # Collector is a thin plate. Its color reflects the retarding potential.
    col = "#ef4444" if vr > 6 else "#67e8f9"
    fig.add_trace(go.Surface(x=np.full_like(yy, 2.35), y=yy, z=zz,
        colorscale=[[0, col], [1, col]], showscale=False, opacity=0.82,
        name="Colector", hovertemplate="Colector · potencial de frenado<extra></extra>"))

    # Gas atoms in a deterministic cloud inside the tube.
    rng = np.random.default_rng(1600 + seed)
    atoms = rng.uniform([-2.7, -0.82, -0.82], [2.1, 0.82, 0.82], size=(88, 3))
    density = vapor_ratio(temp, gas)
    atom_count = int(np.clip(22 + 34 * np.log1p(density), 16, 78))
    atoms = atoms[:atom_count]
    fig.add_trace(go.Scatter3d(x=atoms[:, 0], y=atoms[:, 1], z=atoms[:, 2], mode="markers",
        marker={"size": 3.5, "color": "#94a3b8", "opacity": 0.55}, name=f"Átomos de {gas.lower()}",
        hovertemplate=f"Átomo de {gas.lower()}<extra></extra>"))

    # The displayed path and excitation points are sampled by the same
    # stochastic transport function used for the picoammeter reading.
    if trajectory is None:
        preview_config = {"gas": gas, "temperature_c": temp, "brake_v": vr,
                          "noise_scale": 1.0, "electrons": 500}
        trajectory = simulate_trajectories(preview_config, va, seed + 33000)
    path_color = "#fbbf24" if trajectory["representative_transmitted"] else "#fb7185"
    x_path = np.asarray(trajectory["representative_x"])
    energy_path = np.asarray(trajectory["representative_energy_ev"])
    y_path = 0.035 * np.sin(x_path * 15.0)
    z_path = 0.035 * np.cos(x_path * 12.0)
    x_scene = -2.92 + x_path * 5.12
    reach = min(max(float(phase), 0.0), 1.0)
    visible = x_path <= reach
    fig.add_trace(go.Scatter3d(x=x_scene[visible], y=y_path[visible], z=z_path[visible],
        mode="lines+markers", line={"color": path_color, "width": 5},
        marker={"size": 2.5, "color": path_color}, name="Electrón simulado",
        customdata=energy_path[visible], hovertemplate="posición en escala visual = %{x:.2f}<br>E cinética = %{customdata:.2f} eV<extra></extra>"))
    event_x = np.asarray(trajectory["representative_events"], dtype=float)
    event_x = event_x[event_x <= reach]
    if event_x.size:
        event_scene_x = -2.92 + event_x * 5.12
        fig.add_trace(go.Scatter3d(x=event_scene_x, y=0.035*np.sin(event_scene_x*15),
            z=0.035*np.cos(event_scene_x*12), mode="markers",
            marker={"size": 8, "color": "#f472b6", "symbol": "diamond",
                    "line": {"color": "#fff1f2", "width": 1}},
            name="Colisión inelástica simulada",
            hovertemplate="Colisión inelástica<br>Se transfiere energía discreta al átomo<extra></extra>"))
    # Labels at the ends of the assembly.
    fig.add_trace(go.Scatter3d(x=[-3.0, 2.35], y=[0, 0], z=[-0.96, -0.96], mode="text",
        text=["CÁTODO", "COLECTOR"], textfont={"color": "#dbeafe", "size": 11},
        showlegend=False, hoverinfo="skip"))
    fig.update_layout(
        height=520, margin={"l": 0, "r": 0, "t": 46, "b": 0},
        title={"text": "Montaje 3D · tubo de Franck–Hertz", "x": 0.04, "font": {"size": 17}},
        paper_bgcolor="#07111f", plot_bgcolor="#07111f", font={"color": "#dbeafe"},
        legend={"orientation": "h", "y": -0.03, "font": {"size": 10}},
        scene={"bgcolor": "#07111f", "xaxis": {"title": "Eje del haz (escala visual)", "range": [-4.2, 4.2], "showbackground": False, "gridcolor": "#1e293b"},
        "yaxis": {"title": "Sección transversal (escala visual)", "range": [-1.25, 1.25], "showbackground": False, "gridcolor": "#1e293b"},
               "zaxis": {"title": "Sección transversal (escala visual)", "range": [-1.25, 1.25], "showbackground": False, "gridcolor": "#1e293b"},
               "aspectmode": "manual", "aspectratio": {"x": 2.6, "y": 1, "z": 1},
               "camera": {"eye": {"x": 1.55, "y": 1.65, "z": 1.15}}},
        uirevision="franck-hertz-camera")
    return fig


def main() -> None:
    if "readings" not in st.session_state:
        st.session_state.readings = []
        st.session_state.calibration = None
        st.session_state.acq_signature = None
        st.session_state.acq_config = None
        st.session_state.running = False
        st.session_state.next_voltage = 0.0
        st.session_state.sweep_complete = False
        st.session_state.cursor_voltages = []
        st.session_state.pending_reset = False

    st.markdown("<div style='color:#9fb3c8;letter-spacing:.16em;font-size:.75rem'>LABORATORIO VIRTUAL · FÍSICA MODERNA</div>", unsafe_allow_html=True)
    st.title("Franck–Hertz · cámara experimental 3D")
    st.caption("Explora el tubo, barre el voltaje y mide la periodicidad de la corriente colectora.")
    with st.sidebar:
        st.header("Controles del montaje")
        gas = st.selectbox("Gas del tubo", list(GASES), index=0)
        default_temp = GASES[gas]["nominal_c"]
        temp = st.slider("Temperatura del horno (°C)", 30.0, 240.0, float(default_temp), 1.0)
        brake = st.slider("Potencial de frenado (V)", 0.0, 10.0, 1.5, 0.1)
        max_v = st.slider("Límite del voltaje acelerador (V)", 20.0, 90.0, 65.0, 1.0)
        step = st.select_slider("Paso de adquisición (V)", [0.1, 0.2, 0.5, 1.0], value=0.2)
        integration = st.slider("Integración por lectura (s)", 0.05, 5.0, 1.0, 0.05)
        electrons = st.slider("Muestras Monte Carlo por segundo", 250, 5000, 1500, 250)
        noise = st.slider("Ruido instrumental", 0.0, 3.0, 1.0, 0.1)
        seed = int(st.number_input("Semilla reproducible", 0, 999999, 42))
        va_view = st.slider("Voltaje instantáneo del montaje 3D (V)", 0.0, float(max_v), min(25.0, float(max_v)), 0.1)
        phase = st.slider("Avance de los electrones", 0.0, 1.0, 0.72, 0.01)

    config = {
        "gas": gas,
        "temperature_c": float(temp),
        "brake_v": float(brake),
        "max_v": float(max_v),
        "step_v": float(step),
        "integration_s": float(integration),
        "electrons": int(electrons),
        "noise_scale": float(noise),
        "seed": int(seed),
    }
    signature = parameter_signature(config)
    density = vapor_ratio(temp, gas)
    current_status = "normal"
    if density < 0.12:
        current_status = "baja densidad"
    elif density > 3.0:
        current_status = "presión elevada"
    if integration < 0.25 or noise > 2.0:
        current_status = "señal ruidosa"
    if va_view >= (68 if gas == "Mercurio" else 82):
        current_status = "descarga / saturación"

    acquired_current = None
    if st.session_state.acq_signature == signature and st.session_state.readings:
        points = st.session_state.readings
        nearest_voltage = min(points, key=lambda row: abs(row["Voltaje acelerador (V)"] - va_view))["Voltaje acelerador (V)"]
        if abs(nearest_voltage - va_view) <= max(float(step) / 2, 1e-8):
            acquired_current = float(np.mean([
                row["Corriente medida (pA)"] for row in points
                if row["Voltaje acelerador (V)"] == nearest_voltage
            ]))

    top1, top2, top3, top4 = st.columns(4)
    top1.metric("Va instantáneo", f"{va_view:.1f} V")
    top2.metric("Lectura adquirida cercana", f"{acquired_current:.1f} pA" if acquired_current is not None else "sin lectura")
    top3.metric("Densidad relativa del vapor", f"{density:.2f}")
    top4.metric("Estado de operación", current_status)

    trajectory = None
    if st.session_state.acq_signature == signature:
        candidates = [row for row in st.session_state.readings if abs(row["Voltaje acelerador (V)"] - va_view) <= max(float(step) / 2, 1e-8)]
        if candidates:
            candidate = candidates[-1]
            trajectory = {
                "representative_x": candidate["_trayectoria_x"],
                "representative_energy_ev": candidate["_trayectoria_E"],
                "representative_events": candidate["_eventos_x"],
                "mean_free_path_mm": candidate["_lambda_mm"],
                "representative_transmitted": candidate["_electron_transmitted"],
            }
    fig3d = apparatus_3d(gas, va_view, brake, temp, phase, seed, current_status, trajectory)
    st.plotly_chart(fig3d, width="stretch", config={"displaylogo": False, "scrollZoom": True})
    free_path_mm = mean_free_path_m(temp, gas) * 1000
    st.caption(f"Arrastra para orbitar · rueda para acercar · las marcas rosadas son excitaciones aleatorias. Camino libre medio estimado: λ = {free_path_mm:.3g} mm. La escena usa escala visual y no está dibujada a escala geométrica.")

    reset_col, _ = st.columns([1, 3])
    with reset_col:
        if st.button("Nueva sesión de medición", width="stretch"):
            st.session_state.pending_reset = True
    if st.session_state.pending_reset:
        st.warning("La nueva sesión borrará las lecturas y la calibración de esta sesión. Descarga el CSV antes si necesitas conservarlas.")
        confirm_col, cancel_col, _ = st.columns([1, 1, 2])
        with confirm_col:
            if st.button("Confirmar y borrar", type="primary", width="stretch"):
                reset_acquisition()
                st.rerun()
        with cancel_col:
            if st.button("Cancelar", width="stretch"):
                st.session_state.pending_reset = False

    acquisition_panel(config, signature)
    st.info("Calibra el cero, adquiere la curva punto a punto y selecciona dos mínimos locales directamente en la gráfica. Repite lecturas en cada mínimo para estimar la dispersión. La corriente se expresa en pA; el ruido del electrómetro es un parámetro didáctico de referencia, no una especificación de un equipo comercial.")


if __name__ == "__main__":
    main()
