"""SenseFit: sensor selection for washing-machine suspension health (Beko).

Define limits -> sweep the Egypt/China market database -> compare survivors
-> commercial study (CAPEX / OPEX / break-even) -> recommendation.
"""
from __future__ import annotations

import html
import math
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import sensor_plots
import sensor_model

# ---------------------------------------------------------------- palette
SLATE = "#404E4D"   # dark slate green  - headings, dark panels
MAUVE = "#63595C"   # taupe             - fail / muted text
DUSK = "#646881"    # dusk blue-grey    - secondary accents
TEAL = "#62BEC1"    # teal              - primary
SKY = "#5AD2F4"     # sky               - highlights
INK = "#2B3534"
DATA = Path(__file__).parent / "data"

st.set_page_config(page_title="SenseFit | Suspension sensor selector", page_icon="📡", layout="wide")

st.markdown(
    f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stMarkdown, .stText, button, input {{ font-family: 'Inter', sans-serif; }}
.block-container {{ padding-top: 3.2rem; max-width: 1240px; }}
h1, h2, h3 {{ color: {SLATE}; letter-spacing: -0.02em; }}
.sf-nav {{ display:flex; align-items:center; gap:12px; padding: 6px 0 14px 0; border-bottom:1px solid #DDE3E3; margin-bottom: 8px; }}
.sf-logo {{ width:30px; height:30px; border-radius:8px; background: linear-gradient(135deg,{TEAL},{SKY}); }}
.sf-brand {{ font-weight:700; font-size:1.2rem; color:{SLATE}; }}
.sf-sub {{ color:{DUSK}; font-size:.85rem; margin-left:auto; }}
.sf-eyebrow {{ color:#2E8A8D; font-weight:600; font-size:.9rem; margin-bottom:.2rem; }}
.sf-hero {{ font-size:2.9rem; line-height:1.08; font-weight:800; color:{SLATE}; margin:.2rem 0 1rem 0; letter-spacing:-0.03em; }}
.sf-lead {{ color:{MAUVE}; font-size:1.05rem; line-height:1.6; }}
.sf-card {{ background:#fff; border:1px solid #E1E6E6; border-radius:16px; padding:18px 20px; height:100%; }}
.sf-kpi {{ background:#F3F5F5; border-radius:12px; padding:14px 16px; margin-bottom:12px; }}
.sf-kpi.hl {{ background: #E3F4F4; }}
.sf-kpi .l {{ color:{DUSK}; font-size:.8rem; }}
.sf-kpi .v {{ color:{INK}; font-size:1.7rem; font-weight:700; }}
.sf-kpi.hl .v {{ color:#2E8A8D; }}
.sf-step .n {{ color:#2E8A8D; font-weight:700; font-size:.85rem; }}
.sf-step .t {{ color:{SLATE}; font-weight:700; font-size:1.05rem; margin:.2rem 0; }}
.sf-step .d {{ color:{MAUVE}; font-size:.9rem; }}
.sf-rank {{ background:#fff; border:1px solid #E1E6E6; border-radius:14px; padding:14px 18px; margin-bottom:10px; }}
.sf-rank.top {{ border:2px solid {TEAL}; box-shadow: 0 2px 10px rgba(98,190,193,.18); }}
.sf-rank .r {{ color:{DUSK}; font-size:.75rem; font-weight:600; text-transform:uppercase; letter-spacing:.04em; }}
.sf-rank .m {{ color:{INK}; font-size:1.15rem; font-weight:700; margin:2px 0; }}
.sf-rank .s {{ color:{MAUVE}; font-size:.84rem; }}
.sf-rank .sc {{ display:flex; flex-wrap:wrap; align-items:center; gap:8px; margin-top:10px; }}
.sf-sec {{ color:{SLATE}; font-weight:700; font-size:1.12rem; margin-bottom:10px; }}
details.sf-rej {{ background:#fff; }}
details.sf-rej summary {{ cursor:pointer; font-weight:600; color:{DUSK}; }}
details.sf-rej ul {{ margin:8px 0 0 0; padding-left:18px; }}
details.sf-rej li {{ margin-bottom:4px; }}
h2 {{ margin-top: .6rem; }}
.badge {{ display:inline-block; padding:4px 10px; border-radius:8px; font-size:.8rem; font-weight:600; white-space:nowrap; }}
.b-pass {{ background:#E3F4F4; color:#22686A; }}
.b-warn {{ background:#E8E9F0; color:{DUSK}; }}
.b-fail {{ background:#EFEAEB; color:{MAUVE}; }}
.sf-rej {{ border:1px dashed #C9D1D1; border-radius:14px; padding:12px 16px; color:{MAUVE}; font-size:.88rem; }}
.sf-dark {{ background:{SLATE}; color:#fff; border-radius:18px; padding:28px 32px; }}
.sf-dark .e {{ color:{SKY}; font-size:.85rem; font-weight:600; }}
.sf-dark .h {{ font-size:1.7rem; font-weight:700; margin:.3rem 0 .6rem 0; }}
.sf-dark .p {{ color:#D7DEDD; line-height:1.6; }}
.sf-dark li {{ color:#D7DEDD; }}
table.sf-t {{ width:100%; border-collapse:collapse; background:#fff; border-radius:14px; overflow:hidden; font-size:.9rem; }}
table.sf-t th {{ text-align:left; color:{DUSK}; font-weight:600; padding:10px 12px; border-bottom:1px solid #E1E6E6; background:#FAFBFB; }}
table.sf-t td {{ padding:9px 12px; border-bottom:1px solid #EEF1F1; color:{INK}; }}
table.sf-t tr.tot td {{ font-weight:700; background:#F3F5F5; }}
.c-pass {{ color:#22686A; font-weight:600; }} .c-fail {{ color:{MAUVE}; font-weight:700; }} .c-ns {{ color:{DUSK}; font-style:italic; }}
.stButton>button, .stDownloadButton>button {{ border-radius:10px; font-weight:600; }}
.stButton>button[kind="primary"], .stDownloadButton>button[kind="primary"] {{ background:{TEAL}; color:{INK}; border:none; }}
.stTabs [data-baseweb="tab-list"] {{ gap: 8px; }}
.stTabs [data-baseweb="tab"] {{ font-weight:600; }}
.sf-note {{ color:{DUSK}; font-size:.8rem; }}
</style>
""",
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------- data
@st.cache_data
def load_data():
    specs = pd.read_csv(DATA / "sensor_specs.csv")
    raw = pd.read_csv(DATA / "sensor_market_candidates.csv", encoding="utf-8-sig")
    sweep = pd.read_csv(DATA / "sweep_ranges.csv", encoding="utf-8-sig")
    specs["price_mid"] = (specs["price_low"] + specs["price_high"]) / 2
    return specs, raw, sweep


SPECS, RAW, SWEEP = load_data()

# ---- per-sensor plot data (added): plot colours follow the site palette
sensor_plots.C.update(data=DUSK, fit=TEAL, band="rgba(98,190,193,0.22)", ok=SLATE, grey=MAUVE)


@st.cache_data
def load_plot_params():
    return sensor_plots.load_params(DATA / "sensor_plot_parameters.csv")


PLOT_PARAMS = load_plot_params()
DYN = sensor_model.load_dynamics(DATA / "sensor_dynamics.csv")  # dynamic-model defaults (added)
PLOT_LABELS = {
    "A_kpis": "KPIs", "B_calibration": "Calibration", "C_residuals": "Residuals", "D_sd": "SD per level",
    "E_stats": "Statistics", "F_temp": "Temperature drift", "X_freq": "Frequency response",
    "X_rate": "Noise vs rate", "X_hyst": "Hysteresis", "X_rpm": "Max rpm", "all": "Plots",
}

ROLES = {
    "Vibration": "Amplitude, frequency and decay of the tub (accelerometers)",
    "Displacement": "Tub excursion and phase (ToF, capacitive, inductive, LVDT)",
    "Speed": "Drum speed reference for r = ω/ωn (Hall, encoders)",
}

# Machine classes (BEKO Egypt laundry ranges). Spin speeds are typical class values.
MACHINES = {
    "Front-load 7 kg, 1000 rpm": 1000,
    "Front-load 8 kg, 1200 rpm": 1200,
    "Front-load 9 kg, 1400 rpm": 1400,
    "Front-load 10 kg, 1400 rpm": 1400,
    "Washer-dryer 9/6 kg, 1400 rpm": 1400,
    "Top-load 7 kg, 800 rpm": 800,
}

# factor: (label, region, column, direction, unit, roles)
# direction ">=": sensor value must be >= target; "<=": must be <= target
FACTORS = {
    "range_g": ("Range (accel)", "Performance", "range_val", ">=", "g", ["Vibration"]),
    "lod": ("Resolution (LOD, 3σ)", "Performance", "lod_mg", "<=", "mg", ["Vibration"]),
    "noise": ("Noise density", "Performance", "noise_ug", "<=", "µg/√Hz", ["Vibration"]),
    "bw_acc": ("Bandwidth (accel)", "Performance", "bandwidth_hz", ">=", "Hz", ["Vibration"]),
    "range_mm": ("Range (displacement)", "Performance", "range_val", ">=", "mm", ["Displacement"]),
    "res_mm": ("Resolution (displacement)", "Performance", "resolution_mm", "<=", "mm", ["Displacement"]),
    "acc_pct": ("Accuracy (displacement)", "Performance", "accuracy_pct", "<=", "% FS", ["Displacement"]),
    "bw_disp": ("Sample rate (displacement)", "Performance", "bandwidth_hz", ">=", "Hz", ["Displacement"]),
    "analog": ("Measures amplitude (not binary)", "Gate", "analog_amplitude", ">=", "", ["Displacement"]),
    "pulse": ("Pulse rate capability", "Performance", "bandwidth_hz", ">=", "Hz", ["Speed"]),
    "tmin": ("Min temperature", "Environment & reliability", "temp_min", "<=", "°C", None),
    "tmax": ("Max temperature", "Environment & reliability", "temp_max", ">=", "°C", None),
    "ip": ("Ingress protection", "Packaging", "ip", ">=", "IP", None),
    "drift": ("Drift over temperature", "Stability", "drift_mgC", "<=", "mg/°C", ["Vibration"]),
    "caltime": ("Calibration test time", "Calibration", "test_time_s", "<=", "s", None),
    "cost": ("Unit cost", "Integration & cost", "price_mid", "<=", "USD", None),
    "lead": ("Lead time", "Integration & cost", "lead_time_wks", "<=", "wks", None),
}
REGIONS = ["Performance", "Environment & reliability", "Integration & cost", "Stability", "Calibration", "Packaging"]


def fmt(v, unit=""):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "n/s"
    if isinstance(v, (int, float)):
        if unit == "IP":
            return f"IP{int(v)}"
        if unit == "USD":
            return f"${v:,.2f}"
        if abs(v) >= 1000:
            s = f"{v:,.0f}"
        elif float(v).is_integer():
            s = f"{int(v)}"
        else:
            s = f"{v:g}"
        return f"{s} {unit}".strip()
    return str(v)


def money(v):
    if abs(v) >= 1e6:
        return f"${v/1e6:,.2f} M"
    if abs(v) >= 1e4:
        return f"${v/1e3:,.1f} k"
    return f"${v:,.2f}"


# ---------------------------------------------------------------- header
st.markdown(
    f"""<div class="sf-nav"><div class="sf-logo"></div><div class="sf-brand">SenseFit</div>
<div class="sf-sub">Suspension-health sensor selector · Egypt &amp; China market data</div></div>""",
    unsafe_allow_html=True,
)

tab_sel, tab_rep, tab_db, tab_method = st.tabs(["1 · Selector", "2 · Report", "Sensor database", "Method & assumptions"])

# ================================================================ SELECTOR (inputs)
with tab_sel:
    hero_l, hero_r = st.columns([1.15, 1], gap="large")
    hero_slot = hero_r.empty()
    with hero_l:
        st.markdown('<div class="sf-eyebrow">Washing-machine suspension health</div>', unsafe_allow_html=True)
        st.markdown('<div class="sf-hero">Pick the right sensor, with the numbers to back it</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="sf-lead">Degraded damping and load imbalance look alike in the vibration signal, so one '
            "accelerometer can't always tell them apart. Set the limits your design needs; SenseFit sweeps the Egyptian "
            "and Chinese market, ranks every sensor that passes, and shows what each one costs to buy, integrate and run.</div>",
            unsafe_allow_html=True,
        )

    st.write("")
    steps = [
        ("1", "Define", "Pick the machine and the sensor roles: vibration, displacement, speed."),
        ("2", "Sweep", "Set range, resolution, bandwidth, temperature, IP and cost limits."),
        ("3", "Compare", "Survivors ranked side by side on your own factors."),
        ("4", "Commercial study", "CAPEX, OPEX per unit, total cost at volume, break-even."),
        ("5", "Recommend", "Best sensor, runner-up and the risks."),
    ]
    for col, (n, t, d) in zip(st.columns(5), steps):
        col.markdown(f'<div class="sf-card sf-step"><div class="n">{n}</div><div class="t">{t}</div><div class="d">{d}</div></div>', unsafe_allow_html=True)

    st.write("")
    st.markdown("## Configurator")
    st.caption("Work top to bottom: define the application, sweep your limits, read the shortlist, then inspect any sensor in depth. "
               "Slider bounds come from the sweep-range table.")

    # ---- 1 · application (full width)
    with st.container(border=True):
        st.markdown('<div class="sf-sec">1 · Define the application</div>', unsafe_allow_html=True)
        a1, a2, a3 = st.columns([1, 1.5, 1.2], gap="large")
        machine = a1.selectbox("BEKO machine class", list(MACHINES), index=1)
        spin = MACHINES[machine]
        roles = a2.multiselect("Sensor roles", list(ROLES), default=["Vibration", "Displacement", "Speed"])
        if not roles:
            a2.warning("Select at least one sensor role.")
            roles = ["Vibration"]
        primary = a3.radio("Primary role for the report", roles, horizontal=True)
        b1, b2, b3 = st.columns([1, 1.5, 1.2], gap="large")
        channels = b1.multiselect("Market channels", ["Egypt", "China", "Import"], default=["Egypt", "China", "Import"])
        ns_policy = b2.radio(
            "Fields reported as n/s (not specified)",
            ["Keep, flag as unverified", "Reject the sensor"],
            horizontal=True,
            help="Many market listings don't publish every spec. Keep them as unverified candidates, or reject them.",
        )
        b3.write("")
        excl_lab = b3.toggle("Exclude lab-rig-only parts", value=True, help="Piezo IEPE, LVDT, potentiometer and encoder")

    st.write("")
    # ---- 2 · limits (full width, tabbed)
    with st.container(border=True):
        st.markdown('<div class="sf-sec">2 · Sweep your limits</div>', unsafe_allow_html=True)
        T = {}
        lim_tabs = st.tabs([f"{r}" for r in roles] + ["Environment & cost", "Factors & weights"])
        lt = dict(zip(roles + ["env", "fac"], lim_tabs))
        if "Vibration" in roles:
            with lt["Vibration"]:
                v1, v2, v3 = st.columns(3, gap="large")
                amp = v1.slider("Tub amplitude for peak-g estimate (mm)", 1.0, 20.0, 10.0, 0.5)
                f_spin = spin / 60
                a_pk = (amp / 1000) * (2 * math.pi * f_spin) ** 2 / 9.81
                v1.markdown(f'<div class="sf-note">Derived peak at {spin} rpm ({f_spin:.1f} Hz): x·ω² = <b>{a_pk:.1f} g</b>. Pick a range with headroom.</div>', unsafe_allow_html=True)
                T["range_g"] = v2.select_slider("Range ≥ (±g)", [2, 4, 8, 16], value=16)
                T["lod"] = v2.slider("Resolution, LOD = 3σ ≤ (mg)", 1.6, 9.0, 9.0, 0.1)
                T["noise"] = v3.select_slider("Noise density ≤ (µg/√Hz)", [75, 150, 290, 400], value=400)
                T["bw_acc"] = v3.slider("Bandwidth ≥ (Hz)", 50, 500, 100, 50, help=f"5th harmonic of {f_spin:.0f} Hz spin = {5*f_spin:.0f} Hz")
                T["drift"] = v1.slider("Offset drift over temperature ≤ (mg/°C)", 0.1, 1.0, 0.5, 0.1)
        if "Displacement" in roles:
            with lt["Displacement"]:
                d1, d2, d3 = st.columns(3, gap="large")
                T["range_mm"] = d1.select_slider("Range ≥ (mm)", [1.5, 5, 10, 20, 30], value=20)
                T["res_mm"] = d1.select_slider("Resolution ≤ (mm)", [0.1, 0.25, 0.5, 1, 2], value=1)
                T["acc_pct"] = d2.select_slider("Accuracy ≤ (% FS)", [0.1, 0.25, 0.5, 1, 3, 5], value=5)
                T["bw_disp"] = d2.select_slider("Sample rate ≥ (Hz)", [5, 10, 30, 50, 100], value=30)
                d3.write("")
                T["analog"] = 1 if d3.checkbox("Must measure amplitude (reject binary switches)", value=True) else 0
        if "Speed" in roles:
            with lt["Speed"]:
                s1, s2, _s3 = st.columns(3, gap="large")
                ppr = s1.select_slider("Pulses per revolution", [1, 2, 4, 8, 16, 32, 60], value=4)
                T["pulse"] = ppr * spin / 60
                s2.markdown(f'<div class="sf-kpi" style="margin-top:6px"><div class="l">Required pulse rate at {spin} rpm × {ppr} P/R</div>'
                            f'<div class="v">{T["pulse"]:.0f} Hz</div></div>', unsafe_allow_html=True)
        with lt["env"]:
            e1, e2, e3 = st.columns(3, gap="large")
            T["tmin"], T["tmax"] = e1.slider("Operating temperature at sensor (°C)", -20, 85, (0, 85), 5)
            T["ip"] = e1.select_slider("Ingress protection ≥", [20, 44, 54, 65, 67], value=20, format_func=lambda v: f"IP{v}")
            T["cost"] = e2.select_slider("Unit cost ceiling, sensor only (USD)", [1, 2, 5, 10, 15, 25, 50, 150, 450, 550], value=10)
            T["lead"] = e2.slider("Lead time ≤ (weeks)", 1, 12, 8)
            T["caltime"] = e2.slider("End-of-line calibration time ≤ (s)", 0, 120, 120, 10)
            interfaces = e3.multiselect(
                "Accepted interfaces", ["I2C", "SPI", "UART", "Analog", "IEPE", "Digital pulse", "Switch"],
                default=["I2C", "SPI", "UART", "Analog", "IEPE", "Digital pulse", "Switch"],
            )
            rails = e3.multiselect("Available supply rails (V)", [3.3, 5.0, 12.0, 24.0], default=[3.3, 5.0, 12.0, 24.0])
        with lt["fac"]:
            applicable = [k for k, f in FACTORS.items() if k in T and (f[5] is None or any(r in roles for r in f[5]))]
            labels = {k: FACTORS[k][0] for k in applicable}
            active = st.multiselect(
                "Factors to apply (your selection criteria)", applicable, default=[k for k in applicable if k not in ("caltime", "noise")],
                format_func=lambda k: labels[k],
            )
            st.markdown('<div class="sf-note" style="margin:6px 0">Ranking weight per Venn region (0 = ignore, 5 = most important)</div>', unsafe_allow_html=True)
            w_cols = st.columns(3, gap="large")
            W = {r: w_cols[i % 3].slider(r, 0, 5, 4 if r in ("Performance", "Integration & cost") else 3) for i, r in enumerate(REGIONS)}

# ---------------------------------------------------------------- engine
def check_sensor(row):
    """Return (status, fails, unknown, per-factor results)."""
    res, fails, unknown = {}, [], []
    # Gates (always on)
    if excl_lab and row.lab_only == 1:
        fails.append("lab-rig only")
    if not any(c in channels for c in str(row.channels).split(";")):
        fails.append("market channel")
    if not any(i in interfaces for i in str(row.interface).split(";")):
        fails.append("interface")
    if pd.isna(row.v_min) or pd.isna(row.v_max):
        unknown.append("supply voltage")
    elif not any(row.v_min - 0.05 <= v <= row.v_max + 0.05 for v in rails):
        fails.append("supply voltage")
    for k in active:
        label, region, col, direction, unit, rls = FACTORS[k]
        if rls is not None and row.role not in rls:
            continue
        v, t = row[col], T[k]
        if pd.isna(v):
            res[k] = ("n/s", None)
            unknown.append(label.lower())
            continue
        ok = v >= t if direction == ">=" else v <= t
        # margin score 0.5..1 for passes (log margin, a decade = full marks)
        if ok:
            if k == "analog":
                m = 1.0
            else:
                ratio = (v / t if direction == ">=" else t / v) if (t not in (0,) and v not in (0,)) else 10
                if k in ("tmin", "tmax", "ip"):
                    m = 0.75 + 0.25 * min(1, abs(v - t) / 20)
                else:
                    m = 0.5 + 0.5 * min(1, max(0, math.log10(max(ratio, 1e-9))))
            res[k] = ("pass", m)
        else:
            res[k] = ("fail", 0.0)
            fails.append(label.lower())
    if fails:
        status = "fail"
    elif unknown and ns_policy == "Reject the sensor":
        status = "fail"
        fails = ["n/s: " + ", ".join(unknown[:2])]
    elif unknown:
        status = "unverified"
    else:
        status = "pass"
    return status, fails, unknown, res


def weighted_score(res):
    num = den = 0.0
    for k, (s, m) in res.items():
        w = W.get(FACTORS[k][1], 3) if FACTORS[k][1] != "Gate" else 3
        num += w * (0.35 if s == "n/s" else m)
        den += w
    return round(10 * num / den, 1) if den else 0.0


rows = []
for _, r in SPECS.iterrows():
    if r.role not in roles:
        continue
    status, fails, unknown, res = check_sensor(r)
    score = weighted_score(res) if status != "fail" else 0.0
    rows.append(dict(id=r.id, model=r.model, type=r.type_short, role=r.role, status=status, fails=fails,
                     unknown=unknown, res=res, score=score, row=r))
order = {"pass": 0, "unverified": 1, "fail": 2}
rows.sort(key=lambda d: (order[d["status"]], -d["score"], d["row"].price_mid))
by_role = {r: [d for d in rows if d["role"] == r] for r in roles}
survivors = [d for d in rows if d["status"] != "fail"]


def badge(d):
    if d["status"] == "pass":
        return '<span class="badge b-pass">Passes all limits</span>'
    if d["status"] == "unverified":
        return f'<span class="badge b-warn">Passes · {len(d["unknown"])} unverified</span>'
    return f'<span class="badge b-fail">Fails on {html.escape(", ".join(d["fails"][:2]))}</span>'


# ---------------------------------------------------------------- commercial model
QTY_BREAKS = [(100, 1.0), (1000, 0.85), (10000, 0.70), (float("inf"), 0.60)]


def qty_factor(units):
    for lim, f in QTY_BREAKS:
        if units < lim:
            return f
    return 0.6


def commercial(r, units, C, scenario="Base case"):
    price = {"Best case": r.price_low, "Base case": r.price_mid, "Worst case": r.price_high}[scenario]
    duty = C["duty"] / 100 if any(c in ("China", "Import") for c in str(r.channels).split(";")) and "Egypt" not in str(r.channels) else C["duty"] / 200
    if scenario == "Worst case":
        duty += 0.05
    sensor = price * qty_factor(units) * (1 + duty)
    addon = r.addon_usd
    labour = (C["assembly_s"] + r.test_time_s) / 3600 * C["rate"]
    warranty = C["warranty"] / 100 * (sensor + addon)
    service = C["fail_rate"] / 100 * C["service_cost"]
    opex = {"Sensor unit cost (qty break + duty)": sensor, "Conditioning / enclosure / magnet": addon,
            "Assembly & calibration labour": labour, "Warranty allowance": warranty, "Service & replacement": service}
    cal_fixture = {0: C["fixture"] * 0.4, 1: C["fixture"] * 0.7, 2: C["fixture"]}.get(int(r.cal_points), C["fixture"] * 1.8)
    capex = {"Integration & PCB redesign": C["pcb"], "Mounting & housing tooling": C["tooling"],
             "Calibration & test fixture": cal_fixture, "Software & algorithm work": C["software"],
             "EMC & CE certification": C["emc"]}
    capex_t, opex_u = sum(capex.values()), sum(opex.values())
    benefit = C["susp_rate"] / 100 * C["detect"] / 100 * C["visit"] + C["premium"]
    margin = benefit - opex_u
    be = capex_t / margin if margin > 0 else None
    return dict(capex=capex, opex=opex, capex_t=capex_t, opex_u=opex_u, total=capex_t + opex_u * units,
                benefit=benefit, breakeven=be)


# ================================================================ SELECTOR (outputs)
with tab_sel:
    top_primary = next((d for d in by_role.get(primary, []) if d["status"] != "fail"), None)

    # ---- 3 · shortlist: one column per role
    st.write("")
    st.markdown("## Shortlist")
    st.caption(f"{len(survivors)} of {sum(len(v) for v in by_role.values())} sensors in your selected roles pass. Ranked by weighted score, then price.")
    for role_col, role in zip(st.columns(len(roles), gap="medium"), roles):
        with role_col:
            lst = by_role[role]
            passed = [d for d in lst if d["status"] != "fail"]
            st.markdown(f'<div class="sf-sec">{html.escape(role)} <span class="sf-note">· {len(passed)} of {len(lst)} pass</span></div>'
                        f'<div class="sf-note" style="margin-bottom:8px">{html.escape(ROLES[role])}</div>', unsafe_allow_html=True)
            for i, d in enumerate(passed[:3]):
                cls = "sf-rank top" if i == 0 else "sf-rank"
                st.markdown(
                    f'<div class="{cls}"><div class="r">Rank {i+1}</div><div class="m">{html.escape(d["model"])}</div>'
                    f'<div class="s">{html.escape(d["type"])}</div>'
                    f'<div class="sc">{badge(d)}<span class="s">score {d["score"]}/10 · ${d["row"].price_low:g}–{d["row"].price_high:g}</span></div></div>',
                    unsafe_allow_html=True,
                )
            if not passed:
                st.markdown('<div class="sf-rank"><div class="m">No sensor passes</div><div class="s">Relax the limits for this role.</div></div>',
                            unsafe_allow_html=True)
            rej = [d for d in lst if d["status"] == "fail"]
            if rej:
                items = "".join(f'<li><b>{html.escape(d["model"])}</b>: {html.escape(", ".join(d["fails"][:2]))}</li>' for d in rej)
                st.markdown(f'<details class="sf-rej"><summary>{len(rej)} rejected</summary><ul>{items}</ul></details>', unsafe_allow_html=True)

    # ---- 4 · sensor deep-dive (full width)
    st.write("")
    st.markdown("## Sensor deep-dive")
    st.caption("Pick any sensor to see its characteristic plots (simulated from datasheet values) and its dynamic model.")
    plot_pool = [d for d in rows if d["id"] in PLOT_PARAMS.index]
    if not plot_pool:
        st.caption("Select a sensor role to see plots.")
    else:
        plot_mark = {"pass": "✅", "unverified": "🟦", "fail": "✖"}
        pk1, pk2 = st.columns([1, 1.6], gap="large")
        plot_pick = pk1.selectbox(
            "Sensor",
            [d["id"] for d in plot_pool],
            format_func=lambda i: next(f'{plot_mark[d["status"]]} {d["role"]} · {d["model"]}' for d in plot_pool if d["id"] == i),
            index=next((k for k, d in enumerate(plot_pool) if top_primary and d["id"] == top_primary["id"]), 0),
            key="plot_sensor",
        )
        prow = PLOT_PARAMS.loc[plot_pick]
        p_bw = T.get("bw_acc") if str(prow["family"]).startswith("accel") else None
        p_note = f"<br>Noise figures use your bandwidth target of {p_bw} Hz." if p_bw else ""
        pk2.markdown(
            f'<div class="sf-card" style="padding:12px 16px"><div class="sf-note">Data status: <b>{html.escape(str(prow["status"]))}</b> · '
            f'Source: {html.escape(str(prow["source_doc"]))}{p_note}</div><div class="s" style="margin-top:6px;font-size:.85rem;color:{MAUVE}">'
            f'{html.escape(str(prow["notes"]))}</div></div>',
            unsafe_allow_html=True,
        )

        p_figs = sensor_plots.all_plots(prow, bw=p_bw)
        if "X_rpm" in p_figs:
            p_figs["X_rpm"] = sensor_plots.plot_encoder_rpm(prow, spin_rpm=spin)
        st.markdown('<div class="sf-sec" style="margin-top:18px">Characteristic plots</div>', unsafe_allow_html=True)
        p_names = list(p_figs)
        for start in range(0, len(p_names), 2):
            pair = p_names[start:start + 2]
            for p_col, p_name in zip(st.columns(2 if len(p_names) > 1 else 1, gap="medium"), pair):
                with p_col.container(border=True):
                    p_fig = p_figs[p_name]
                    p_fig.update_layout(font=dict(family="Inter", color=INK), paper_bgcolor="#FFFFFF")
                    if p_name == "A_kpis":
                        p_fig.update_layout(height=250)
                    st.plotly_chart(p_fig, width="stretch", key=f"plot_{plot_pick}_{p_name}")

        # ------------------------------------------------ dynamic model: mass-spring-damper
        st.markdown('<div class="sf-sec" style="margin-top:18px">Dynamic model · mass–spring–damper</div>', unsafe_allow_html=True)
        if plot_pick in DYN.index:
            dr = DYN.loc[plot_pick]
            d_type, d_name = str(dr["model_type"]), str(dr["model"])
            d_num = sensor_model.num
            if d_type == "inertial":
                st.caption("The sensor is modelled as a seismic mass on a spring with a damper. Defaults come from the datasheet "
                           "where it gives a value; otherwise they are derived or class-typical assumptions, labelled below. Edit any input.")
                in_col, out_col = st.columns([1, 1.25], gap="large")
                with in_col.container(border=True):
                    st.markdown("**Model inputs**")
                    dc1, dc2 = st.columns(2)
                    d_fn = dc1.number_input("Resonant frequency fₙ (Hz)", 0.0, 500000.0, float(d_num(dr["fn_hz"]) or 0.0), 100.0,
                                            key=f"dyn_fn_{plot_pick}")
                    d_z0 = d_num(dr["zeta"]) or 0.05
                    d_dmode = dc2.radio("Damping given as", ["ζ", "Q"], horizontal=True, key=f"dyn_dm_{plot_pick}")
                    if d_dmode == "ζ":
                        d_zeta = dc2.number_input("Damping ratio ζ", 0.001, 5.0, float(d_z0), 0.01, format="%.3f", key=f"dyn_z_{plot_pick}")
                    else:
                        d_q = dc2.number_input("Quality factor Q", 0.1, 500.0, float(round(1 / (2 * d_z0), 2)), 1.0, key=f"dyn_q_{plot_pick}")
                        d_zeta = 1 / (2 * d_q)
                    st.markdown(f'<div class="sf-note"><b>fₙ:</b> {html.escape(str(dr["fn_src"]))}<br><b>ζ:</b> {html.escape(str(dr["zeta_src"]))}'
                                f'{"" if d_dmode == "ζ" else f" (ζ = 1/(2Q) = {d_zeta:.4f})"}</div>', unsafe_allow_html=True)
                    d_mopts = ["Die geometry × density", "Enter mass"] if dr["mass_mode"] == "geometry" else ["Enter mass", "Die geometry × density"]
                    d_mmode = st.radio("Proof (seismic) mass from", d_mopts, horizontal=True, key=f"dyn_mm_{plot_pick}")
                    if d_mmode.startswith("Die"):
                        g1, g2 = st.columns(2)
                        d_L = g1.number_input("Length (µm)", 1.0, 20000.0, float(d_num(dr["geom_L_um"]) or 500.0), 10.0, key=f"dyn_L_{plot_pick}")
                        d_W = g2.number_input("Width (µm)", 1.0, 20000.0, float(d_num(dr["geom_W_um"]) or 500.0), 10.0, key=f"dyn_W_{plot_pick}")
                        d_t = g1.number_input("Thickness (µm)", 0.1, 5000.0, float(d_num(dr["geom_t_um"]) or 20.0), 1.0, key=f"dyn_t_{plot_pick}")
                        d_rho = g2.number_input("Density (kg/m³)", 100.0, 20000.0, float(d_num(dr["density_kgm3"]) or 2330.0), 10.0, key=f"dyn_rho_{plot_pick}")
                        d_m = sensor_model.mass_from_geometry(d_L, d_W, d_t, d_rho)
                        st.markdown(f'<div class="sf-note">m = L·W·t·ρ = <b>{d_m*1e9:,.3g} µg</b> · {html.escape(str(dr["mass_src"]))} '
                                    f'(silicon / polysilicon ρ = 2330 kg/m³)</div>', unsafe_allow_html=True)
                    else:
                        d_mg = st.number_input("Mass (g)", 0.0, 1000.0, float((d_num(dr["mass_kg"]) or 0.0) * 1000), 0.1, format="%.4f",
                                               key=f"dyn_mass_{plot_pick}")
                        d_m = d_mg / 1000 if d_mg > 0 else None
                        st.markdown(f'<div class="sf-note">{html.escape(str(dr["mass_src"]))}</div>', unsafe_allow_html=True)
                with out_col:
                    if d_fn <= 0:
                        st.info(f"No resonant frequency available: {dr['notes']}.")
                    else:
                        d_fs = d_num(dr["fs_g"])
                        P = sensor_model.derive(d_fn, d_zeta, d_m, d_fs)
                        d_bw = d_num(dr["bw_hz"])
                        d_rb = sensor_model.r_plus3db(d_zeta)
                        if d_bw and d_rb and d_fn < d_bw / d_rb:
                            st.warning(f"fₙ = {d_fn:,.0f} Hz is below {d_bw / d_rb:,.0f} Hz, the lowest value consistent with the datasheet "
                                       f"band of {d_bw:,.0f} Hz at ζ = {d_zeta:g}. The response would peak inside the stated band.")
                        d_tab = [
                            ("Natural frequency ωₙ = 2πfₙ", f"{P['wn']:,.0f} rad/s", "from fₙ"),
                            ("Damping ratio ζ / Q", f"{P['zeta']:.4g} / {P['Q']:.3g}", "ζ = 1/(2Q)"),
                            ("Proof mass m", f"{d_m*1e9:,.4g} µg" if d_m and d_m < 1e-4 else (f"{d_m*1e3:,.4g} g" if d_m else "n/s"), "see inputs"),
                            ("Stiffness k = m·ωₙ²", f"{P['k']:,.4g} N/m" if "k" in P else "needs m", "derived"),
                            ("Damping coeff. c = 2ζ√(mk) = 2ζmωₙ", f"{P['c']:,.4g} N·s/m" if "c" in P else "needs m", "derived"),
                            ("Deflection per g = g/ωₙ²", f"{P['static_um_per_g']*1e3:,.4g} nm/g", "derived, no m needed"),
                            ("Resonance peak", f"{P['peak_db']:.1f} dB", "derived"),
                            ("Step overshoot / 2 % settling", f"{P['overshoot_pct']:.1f} % / {P['t_settle_ms']:.3g} ms", "derived"),
                            ("Amplitude error at 20 / 100 Hz", f"{P['err_20_pct']:+.4f} % / {P['err_100_pct']:+.4f} %", "derived"),
                            ("Phase at 20 / 100 Hz", f"{P['phase_20_deg']:.4f}° / {P['phase_100_deg']:.4f}°", "derived"),
                        ]
                        st.dataframe(pd.DataFrame(d_tab, columns=["Parameter", "Value", "Basis"]), hide_index=True, width="stretch", height=390)
                        st.caption("The normalised response depends only on fₙ and ζ; the mass only sets k and c.")
                if d_fn > 0:
                    d_figs = {
                        "bode": sensor_model.fig_bode(d_fn, d_zeta, d_name, d_bw),
                        "err": sensor_model.fig_band_error(d_fn, d_zeta, d_name),
                        "step": sensor_model.fig_step(d_fn, d_zeta, d_name),
                        "defl": sensor_model.fig_deflection(d_fn, d_name, d_fs or 16),
                    }
                    d_keys = list(d_figs)
                    for start in range(0, 4, 2):
                        for d_col, d_k in zip(st.columns(2, gap="medium"), d_keys[start:start + 2]):
                            with d_col.container(border=True):
                                st.plotly_chart(d_figs[d_k], width="stretch", key=f"dyn_{plot_pick}_{d_k}")
                with st.expander("Equations used"):
                    st.latex(r"\omega_n = 2\pi f_n \qquad \zeta = \frac{1}{2Q}")
                    st.latex(r"k = m\,\omega_n^2 \qquad c = 2\zeta\sqrt{mk} = 2\zeta m\,\omega_n")
                    st.latex(r"\frac{x_{rel}}{a_{base}} = \frac{1}{\omega_n^2}\cdot\frac{1}{1 - r^2 + j\,2\zeta r},\quad r = \frac{f}{f_n}")
                    st.latex(r"m = L\,W\,t\,\rho \quad\text{(die-geometry estimate)}\qquad k = \frac{F_{max}}{\Delta x_{max}}\ \text{(load cells; not used here)}")
            elif d_type == "electrical2":
                st.caption(f"{dr['notes']}. Modelled as a second-order low-pass: fₙ = {d_num(dr['fn_hz']):g} Hz, ζ = {d_num(dr['zeta']):g} "
                           f"({dr['zeta_src']}). There is no moving mass on a spring, so m, k and c do not apply.")
                e_figs = [("bode", sensor_model.fig_bode(d_num(dr["fn_hz"]), d_num(dr["zeta"]), d_name, None)),
                          ("err", sensor_model.fig_band_error(d_num(dr["fn_hz"]), d_num(dr["zeta"]), d_name)),
                          ("step", sensor_model.fig_step(d_num(dr["fn_hz"]), d_num(dr["zeta"]), d_name))]
                for start in range(0, 3, 2):
                    for e_col, (e_k, e_f) in zip(st.columns(2, gap="medium"), e_figs[start:start + 2]):
                        with e_col.container(border=True):
                            st.plotly_chart(e_f, width="stretch", key=f"dyn_{plot_pick}_{e_k}")
            elif d_type == "sampled":
                st.caption(f"{dr['notes']}. Source: {dr['bw_src']}. Mass, stiffness and damping do not apply.")
                s_col, _ = st.columns(2, gap="medium")
                with s_col.container(border=True):
                    st.plotly_chart(sensor_model.fig_sampled(1 / d_num(dr["bw_hz"]), d_name), width="stretch", key=f"dyn_{plot_pick}_samp")
            else:
                st.info(f"{dr['notes']}. A mass–spring–damper model does not apply to this sensor.")

    st.write("")
    st.info("Open the **2 · Report** tab for the comparison, commercial study and recommendation.", icon="📄")

    with hero_slot.container():
        five = "—"
        if top_primary is not None:
            Cdef = dict(duty=10, assembly_s=30, rate=4.0, warranty=2, fail_rate=0.5, service_cost=25, fixture=3000,
                        pcb=8000, tooling=5000, software=10000, emc=6000, susp_rate=3, detect=50, visit=60, premium=2)
            five = money(commercial(top_primary["row"], 10000 * 5, Cdef)["total"])
        st.markdown(
            f"""<div class="sf-card"><div class="sf-note" style="margin-bottom:10px">Live result for your limits</div>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:12px">
<div class="sf-kpi"><div class="l">Sensors scanned</div><div class="v">{len(SPECS)}</div></div>
<div class="sf-kpi"><div class="l">Passed your limits</div><div class="v">{len(survivors)}</div></div>
<div class="sf-kpi hl"><div class="l">Top pick · {html.escape(primary)}</div><div class="v">{html.escape(top_primary["model"].split(" (")[0]) if top_primary else "None"}</div></div>
<div class="sf-kpi"><div class="l">5-yr cost @10k/yr (default model)</div><div class="v">{five}</div></div>
</div></div>""",
            unsafe_allow_html=True,
        )

# ================================================================ REPORT
def render_report():
    plist = [d for d in by_role.get(primary, []) if d["status"] != "fail"]
    st.markdown('<div class="sf-eyebrow">Sensor selection report</div>', unsafe_allow_html=True)
    if not plist:
        st.markdown(f"## No {primary.lower()} sensor passes your limits")
        st.write("Relax the limits in the Selector tab. Closest misses:")
        for d in by_role.get(primary, [])[:5]:
            st.markdown(f"- **{d['model']}**: fails on {', '.join(d['fails'])}")
        return

    best = plist[0]
    runner = plist[1] if len(plist) > 1 else None
    tgt_txt = ", ".join(
        f"{FACTORS[k][0].lower()} {FACTORS[k][3].replace('>=','≥').replace('<=','≤')} {fmt(T[k], FACTORS[k][4])}"
        for k in active if FACTORS[k][5] is None or primary in FACTORS[k][5]
        if k != "analog"
    )
    st.markdown(f'<div class="sf-hero" style="font-size:2.3rem">{html.escape(best["model"])} is the best fit for your limits</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="sf-lead">{html.escape(machine)} · {primary} role · based on {html.escape(tgt_txt)}.</div>', unsafe_allow_html=True)

    # ---- comparison
    st.markdown("### Comparison on your factors")
    st.caption("Values from the Egypt/China sensor database. Pass/Fail against your targets; n/s = not specified in the source.")
    cands = [d for d in by_role[primary] if d["status"] != "fail"][:3] + [d for d in by_role[primary] if d["status"] == "fail"][:max(0, 4 - len(plist[:3]))]
    fac_keys = [k for k in active if FACTORS[k][5] is None or primary in FACTORS[k][5]]
    hdr = "".join(f"<th>{html.escape(d['model'].split(' (')[0])}</th>" for d in cands)
    body = ""
    export_rows = []
    for k in fac_keys:
        label, region, col, direction, unit, _ = FACTORS[k]
        tgt = "required" if k == "analog" else f"{direction.replace('>=','≥').replace('<=','≤')} {fmt(T[k], unit)}"
        cells = ""
        erow = {"Factor": label, "Region": region, "Target": tgt}
        for d in cands:
            v = d["row"][col]
            s = d["res"].get(k, ("n/s", None))[0] if k in d["res"] else ("n/s" if pd.isna(v) else ("pass" if (v >= T[k] if direction == ">=" else v <= T[k]) else "fail"))
            shown = ("yes" if v == 1 else "binary") if k == "analog" and not pd.isna(v) else fmt(v, unit)
            cls = {"pass": "c-pass", "fail": "c-fail", "n/s": "c-ns"}[s]
            word = {"pass": "Pass", "fail": "Fail", "n/s": "n/s"}[s]
            cells += f'<td><span class="{cls}">{word}</span> · {html.escape(shown)}</td>'
            erow[d["model"]] = f"{word} ({shown})"
        body += f"<tr><td>{html.escape(label)}<div class='sf-note'>{region}</div></td><td>{html.escape(tgt)}</td>{cells}</tr>"
        export_rows.append(erow)
    body += "<tr class='tot'><td>Weighted score</td><td></td>" + "".join(f"<td>{d['score'] if d['status']!='fail' else '—'}</td>" for d in cands) + "</tr>"
    body += "<tr><td>Status</td><td></td>" + "".join(f"<td>{badge(d)}</td>" for d in cands) + "</tr>"
    st.markdown(f'<table class="sf-t"><tr><th>Factor</th><th>Target</th>{hdr}</tr>{body}</table>', unsafe_allow_html=True)
    export_rows.append({"Factor": "Weighted score", **{d["model"]: d["score"] for d in cands}})

    if len(plist) >= 2:
        fig = go.Figure()
        cols_ = [TEAL, DUSK, SKY]
        cats = [FACTORS[k][0] for k in fac_keys]
        for d, c in zip(plist[:3], cols_):
            vals = [(0.35 if d["res"].get(k, ("n/s", 0))[0] == "n/s" else d["res"].get(k, ("n/s", 0.35))[1] or 0) * 10 for k in fac_keys]
            fig.add_trace(go.Scatterpolar(r=vals + vals[:1], theta=cats + cats[:1], name=d["model"], line=dict(color=c, width=2), fill="toself", opacity=0.55))
        fig.update_layout(height=380, margin=dict(l=40, r=40, t=30, b=20), polar=dict(radialaxis=dict(range=[0, 10], showticklabels=False)),
                          legend=dict(orientation="h", y=-0.1), paper_bgcolor="rgba(0,0,0,0)", font=dict(family="Inter", color=INK))
        st.markdown("##### Margin against target, per factor (10 = a decade of headroom, 3.5 = n/s)")
        st.plotly_chart(fig, width="stretch")

    # ---- commercial study
    st.markdown("### Commercial study")
    cc1, cc2, cc3, cc4 = st.columns([1.2, 1, 1, 1.2])
    study_opts = [d["model"] for d in plist[:3]] + (["Complete sensor set (top pick per role)"] if len(roles) > 1 else [])
    study = cc1.selectbox("Study for", study_opts)
    volume = cc2.number_input("Units per year", 10, 2_000_000, 10000, 1000)
    years = cc3.number_input("Years", 1, 15, 5)
    scenario = cc4.radio("Scenario", ["Best case", "Base case", "Worst case"], index=1, horizontal=True)

    with st.expander("Cost assumptions (editable): CAPEX, OPEX and benefit inputs"):
        a1, a2, a3 = st.columns(3)
        C = {}
        a1.markdown("**CAPEX, one-time (USD)**")
        C["pcb"] = a1.number_input("Integration & PCB redesign", 0, 200000, 8000, 500)
        C["tooling"] = a1.number_input("Mounting & housing tooling", 0, 200000, 5000, 500)
        C["fixture"] = a1.number_input("Calibration fixture (2-point baseline)", 0, 100000, 3000, 500)
        C["software"] = a1.number_input("Software & algorithm work", 0, 200000, 10000, 1000)
        C["emc"] = a1.number_input("EMC & CE certification", 0, 100000, 6000, 500)
        a2.markdown("**OPEX, per unit**")
        C["duty"] = a2.number_input("Import duty & freight (% for China/Import)", 0.0, 60.0, 10.0, 1.0)
        C["rate"] = a2.number_input("Labour rate (USD/h)", 0.5, 50.0, 4.0, 0.5)
        C["assembly_s"] = a2.number_input("Assembly time per unit (s)", 0, 600, 30, 5)
        C["warranty"] = a2.number_input("Warranty allowance (% of parts)", 0.0, 20.0, 2.0, 0.5)
        C["fail_rate"] = a2.number_input("Sensor field failure rate (%)", 0.0, 20.0, 0.5, 0.1)
        C["service_cost"] = a2.number_input("Replacement service cost (USD)", 0.0, 500.0, 25.0, 5.0)
        a3.markdown("**Benefit per unit (for break-even)**")
        C["susp_rate"] = a3.number_input("Suspension faults in warranty (% of machines)", 0.0, 30.0, 3.0, 0.5)
        C["detect"] = a3.number_input("Faults caught early / avoided (%)", 0.0, 100.0, 50.0, 5.0)
        C["visit"] = a3.number_input("Cost of a late-detected fault visit (USD)", 0.0, 1000.0, 60.0, 5.0)
        C["premium"] = a3.number_input("Feature value / price premium per unit (USD)", 0.0, 100.0, 2.0, 0.5)
        st.caption("Defaults are planning assumptions, not quotes. Quantity breaks on sensor price: <100 ×1.0, <1k ×0.85, <10k ×0.70, ≥10k ×0.60.")

    units = int(volume * years)
    if study.startswith("Complete"):
        picks = [next((d for d in by_role[r] if d["status"] != "fail"), None) for r in roles]
        picks = [p for p in picks if p]
        parts = [commercial(p["row"], units, C, scenario) for p in picks]
        cm = dict(
            capex={k: sum(p["capex"][k] for p in parts) * (1 if len(parts) == 1 else 0.6) for k in parts[0]["capex"]},
            opex={k: sum(p["opex"][k] for p in parts) for k in parts[0]["opex"]},
        )
        cm["capex_t"] = sum(cm["capex"].values()); cm["opex_u"] = sum(cm["opex"].values())
        cm["total"] = cm["capex_t"] + cm["opex_u"] * units
        cm["benefit"] = parts[0]["benefit"]
        margin = cm["benefit"] - cm["opex_u"]
        cm["breakeven"] = cm["capex_t"] / margin if margin > 0 else None
        study_name = " + ".join(p["model"].split(" (")[0] for p in picks)
        st.caption("Sensor set: shared integration work is assumed to cut the summed CAPEX by 40 %.")
        study_rows = [p["row"] for p in picks]
    else:
        srow = next(d for d in plist if d["model"] == study)["row"]
        cm = commercial(srow, units, C, scenario)
        study_name = study
        study_rows = [srow]

    st.caption(f"{study_name} at {volume:,} units per year over {years} years ({units:,} units), {scenario.lower()}.")
    k1, k2, k3, k4 = st.columns(4)
    be_txt = f"{math.ceil(cm['breakeven']):,} units" if cm["breakeven"] else "Not reached"
    be_sub = (f"≈ {cm['breakeven']/volume*12:.1f} months at your volume" if cm["breakeven"] else
              f"OPEX ${cm['opex_u']:.2f} > benefit ${cm['benefit']:.2f}/unit")
    for col, l, v, s in [(k1, "CAPEX, one-time", money(cm["capex_t"]), "integration, tooling, cal, software, EMC"),
                         (k2, "OPEX per unit", f"${cm['opex_u']:,.2f}", "sensor + add-ons + labour + warranty"),
                         (k3, f"Total cost, {years} years", money(cm["total"]), f"{units:,} units"),
                         (k4, "Break-even", be_txt, be_sub)]:
        col.markdown(f'<div class="sf-card"><div class="sf-note">{l}</div><div style="font-size:1.6rem;font-weight:700;color:{SLATE}">{v}</div><div class="sf-note">{s}</div></div>', unsafe_allow_html=True)

    st.write("")
    b1, b2 = st.columns(2, gap="large")
    with b1:
        with st.container(border=True):
            st.markdown("**CAPEX, one-time**")
            st.dataframe(pd.DataFrame({"Item": list(cm["capex"]), "USD": [round(v) for v in cm["capex"].values()]}),
                         hide_index=True, width="stretch")
            st.markdown("**OPEX, recurring per unit**")
            st.dataframe(pd.DataFrame({"Item": list(cm["opex"]), "USD / unit": [round(v, 3) for v in cm["opex"].values()]}),
                         hide_index=True, width="stretch")
    with b2:
        with st.container(border=True):
            st.markdown("**Total cost by volume**")
            vols = [("Prototype, 20", 20), ("Pilot, 1,000", 1000), (f"Production, {units:,}", units)]
            tots = []
            for name, u in vols:
                if study.startswith("Complete"):
                    tots.append(sum(commercial(r, u, C, scenario)["opex_u"] for r in study_rows) * u + cm["capex_t"])
                else:
                    tots.append(commercial(study_rows[0], u, C, scenario)["total"])
            fig = go.Figure(go.Bar(x=tots, y=[v[0] for v in vols], orientation="h", marker_color=[SKY, TEAL, SLATE],
                                   text=[money(t) for t in tots], textposition="auto"))
            fig.update_layout(height=220, margin=dict(l=10, r=10, t=10, b=10), xaxis_title="USD (CAPEX + OPEX × units)",
                              paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Inter", color=INK),
                              yaxis=dict(autorange="reversed"))
            st.plotly_chart(fig, width="stretch")

            st.markdown("**Cumulative cost vs. benefit**")
            xs = [int(units * i / 40) for i in range(41)]
            fig2 = go.Figure()
            fig2.add_trace(go.Scatter(x=xs, y=[cm["capex_t"] + cm["opex_u"] * x for x in xs], name="Cumulative cost", line=dict(color=MAUVE, width=2.5)))
            fig2.add_trace(go.Scatter(x=xs, y=[cm["benefit"] * x for x in xs], name="Cumulative benefit", line=dict(color=TEAL, width=2.5)))
            if cm["breakeven"] and cm["breakeven"] <= units:
                fig2.add_vline(x=cm["breakeven"], line_dash="dot", line_color=DUSK, annotation_text="break-even")
            fig2.update_layout(height=240, margin=dict(l=10, r=10, t=10, b=10), xaxis_title="Units shipped", yaxis_title="USD",
                               legend=dict(orientation="h", y=1.15), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                               font=dict(family="Inter", color=INK))
            st.plotly_chart(fig2, width="stretch")

    # top-3 total cost comparison
    if len(plist) > 1:
        st.markdown(f"##### Total {years}-year cost across the {primary.lower()} shortlist ({scenario.lower()})")
        comp = [(d["model"], commercial(d["row"], units, C, scenario)) for d in plist[:4]]
        fig3 = go.Figure(go.Bar(x=[c[0] for c in comp], y=[c[1]["total"] for c in comp],
                                marker_color=[TEAL] + [DUSK] * (len(comp) - 1), text=[money(c[1]["total"]) for c in comp], textposition="outside"))
        fig3.update_layout(height=300, margin=dict(l=10, r=10, t=30, b=10), yaxis_title="USD", paper_bgcolor="rgba(0,0,0,0)",
                           plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Inter", color=INK))
        st.plotly_chart(fig3, width="stretch")

    # ---- sensor set summary
    if len(roles) > 1:
        st.markdown("### Recommended sensor set")
        set_rows = []
        for r in roles:
            ok = [d for d in by_role[r] if d["status"] != "fail"]
            set_rows.append({"Role": r, "Purpose": ROLES[r], "Best": ok[0]["model"] if ok else "none passes",
                             "Runner-up": ok[1]["model"] if len(ok) > 1 else "—",
                             "Unit price (USD)": f"{ok[0]['row'].price_low:g}–{ok[0]['row'].price_high:g}" if ok else "—"})
        st.dataframe(pd.DataFrame(set_rows), hide_index=True, width="stretch")

    # ---- recommendation
    risks = []
    br = best["row"]
    if best["unknown"]:
        risks.append(f"Unverified data (n/s): {', '.join(best['unknown'])}.")
    risks.append(f"{br.key_risk}.")
    if "Egypt" in br.channels:
        risks.append("Egyptian stock is unverified: confirm a local second source; China fallback lead time ~2–4 weeks.")
    else:
        risks.append(f"No Egyptian stock: {br.channels} channel only, exposed to import duty and FX.")
    if br.price_source == "estimate":
        risks.append(f"Price ${br.price_low:g}–{br.price_high:g} is a planning estimate, not a quote.")
    risks.append(f"Data confidence: {br.confidence.lower()}; verify against the datasheet before design freeze.")
    if primary == "Vibration":
        risks.append("A single accelerometer may confuse worn damping with load imbalance: pair it with the speed reference (and displacement if budget allows).")
    if not cm["breakeven"]:
        risks.append("No break-even at the current benefit assumptions: the business case needs a higher feature value or fewer service visits.")
    why = f"Score {best['score']}/10, {('passes every limit' if best['status']=='pass' else 'passes with unverified fields')}, OPEX ${commercial(br, units, C, scenario)['opex_u']:.2f}/unit."
    rup = f", with {runner['model']} as runner-up" if runner else " (no runner-up passes)"
    rup_why = f" Runner-up score {runner['score']}/10." if runner else ""
    st.write("")
    st.markdown(
        f"""<div class="sf-dark"><div class="e">Recommendation</div>
<div class="h">{html.escape(best['model'])}{html.escape(rup)}</div>
<div class="p">{html.escape(why)}{html.escape(rup_why)} Next step: validate on the test rig against a lab reference (piezo IEPE / LVDT).</div>
<div class="p" style="margin-top:10px"><b style="color:{SKY}">Risks</b><ul>{''.join(f'<li>{html.escape(x)}</li>' for x in risks)}</ul></div></div>""",
        unsafe_allow_html=True,
    )

    # ---- exports
    st.write("")
    report_html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>SenseFit report</title>
<style>body{{font-family:Inter,Arial,sans-serif;color:{INK};max-width:900px;margin:40px auto;padding:0 20px}}
h1,h2{{color:{SLATE}}} table{{border-collapse:collapse;width:100%}} td,th{{border-bottom:1px solid #ddd;padding:6px 8px;text-align:left;font-size:13px}}
th{{background:#F3F5F5}} .box{{background:{SLATE};color:#fff;padding:18px 22px;border-radius:12px}}</style></head><body>
<p style="color:{TEAL};font-weight:600">SenseFit · Sensor selection report</p>
<h1>{html.escape(best['model'])} is the best fit for your limits</h1>
<p>{html.escape(machine)} · {primary} role · {html.escape(tgt_txt)}.</p>
<h2>Comparison</h2>{pd.DataFrame(export_rows).to_html(index=False, border=0)}
<h2>Commercial study: {html.escape(study_name)}</h2>
<p>{volume:,} units/yr × {years} yr, {scenario.lower()}.</p>
<table><tr><th>CAPEX, one-time</th><td>{money(cm['capex_t'])}</td></tr><tr><th>OPEX per unit</th><td>${cm['opex_u']:.2f}</td></tr>
<tr><th>Total cost</th><td>{money(cm['total'])}</td></tr><tr><th>Break-even</th><td>{be_txt}</td></tr></table>
<h3>CAPEX items</h3>{pd.DataFrame({'Item': list(cm['capex']), 'USD': [round(v) for v in cm['capex'].values()]}).to_html(index=False, border=0)}
<h3>OPEX items (per unit)</h3>{pd.DataFrame({'Item': list(cm['opex']), 'USD': [round(v, 3) for v in cm['opex'].values()]}).to_html(index=False, border=0)}
<h2>Recommendation</h2><div class="box"><b>{html.escape(best['model'])}{html.escape(rup)}</b><p>{html.escape(why)}</p>
<ul>{''.join(f'<li>{html.escape(x)}</li>' for x in risks)}</ul></div>
<p style="font-size:11px;color:{DUSK}">Cost inputs are planning assumptions. Print this page to PDF from your browser.</p></body></html>"""
    e1, e2, _ = st.columns([1, 1, 2])
    e1.download_button("Export report (HTML → print to PDF)", report_html, "sensefit_report.html", "text/html", type="primary", width="stretch")
    e2.download_button("Download comparison CSV", pd.DataFrame(export_rows).to_csv(index=False), "sensefit_comparison.csv", "text/csv", width="stretch")


with tab_rep:
    render_report()


# ================================================================ DATABASE
with tab_db:
    st.markdown("### Sensor market candidates")
    st.caption("Egyptian and Chinese market candidates (source CSV). Each sensor's status reflects your current limits.")
    status_map = {d["id"]: ("✅ pass" if d["status"] == "pass" else "🟦 unverified" if d["status"] == "unverified" else "✖ " + ", ".join(d["fails"][:2])) for d in rows}
    view = SPECS[["id", "model", "type_short", "role", "channels", "range_val", "lod_mg", "bandwidth_hz", "temp_min", "temp_max",
                  "ip", "interface", "price_low", "price_high", "price_source", "lead_time_wks", "confidence"]].copy()
    view.insert(2, "status (your limits)", view["id"].map(status_map).fillna("role not selected"))
    st.dataframe(view, hide_index=True, width="stretch")
    st.markdown("##### Full source table")
    st.dataframe(RAW, hide_index=True, width="stretch")
    st.markdown("### Sweep ranges")
    st.caption("Basis types: CAND = candidate datasheets, APP = application literature, DERIVED = computed, AS = assumption.")
    st.dataframe(SWEEP, hide_index=True, width="stretch")

# ================================================================ METHOD
with tab_method:
    st.markdown("### How SenseFit decides")
    m1, m2 = st.columns(2, gap="large")
    with m1:
        st.markdown(
            """
**Internal sensor sets (by role)**
- **Vibration** (amplitude, frequency, decay): MEMS accelerometer is the product candidate; piezo IEPE is the lab reference.
- **Displacement** (phase): ToF / optical is non-contact and easy to retrofit; capacitive or inductive are rugged in wet conditions; potentiometer / LVDT are rig-only.
- **Speed** (reference for r = ω/ωn): Hall is the product candidate; encoder / tachometer is the higher-resolution alternative.

**Selection factors (Venn regions)**
- *Performance*: range, sensitivity, resolution / LOD, accuracy, noise, bandwidth
- *Environment & reliability*: temperature, humidity, shock, EMI, lifetime
- *Integration & cost*: interface, power, unit cost, supply
- *Stability* (Perf × Env): drift over temperature
- *Calibration* (Perf × Integration): per-unit tuning, test time
- *Packaging* (Env × Integration): sealing / IP, mounting stress
- **Centre: the right sensor meets spec at target cost.**
"""
        )
    with m2:
        st.markdown(
            """
**Scoring**
1. *Gates*: role, market channel, interface, supply rail, lab-only exclusion.
2. *Pass / fail* on every factor you selected. Fields marked **n/s** are flagged as unverified, or rejected if you choose that.
3. *Weighted score (0–10)*: each passing factor scores 0.5–1.0 by its log margin over your target (a decade of headroom = 1.0); n/s scores 0.35. Factors are weighted by Venn region.
4. Ranking: pass › unverified › fail, then score, then price.

**Commercial model**
- CAPEX = integration/PCB + tooling + calibration fixture (scaled by calibration points) + software + EMC/CE.
- OPEX/unit = sensor price × quantity break × (1 + duty) + add-ons + (assembly + test time) × labour rate + warranty + service.
- Benefit/unit = fault rate × early-detection share × visit cost + feature premium.
- Break-even units = CAPEX ÷ (benefit − OPEX).

**Data notes**: Prices marked *estimate* are planning assumptions where the source table says n/s; *listing* prices come from distributor or marketplace listings. Egyptian stock is unverified throughout. Verify datasheet values before citing.
"""
        )
    st.markdown("##### Palette")
    st.markdown("".join(f'<span style="display:inline-block;width:110px;height:48px;background:{c};border-radius:8px;margin-right:8px;color:{"#fff" if i<3 else INK};font-size:.75rem;padding:28px 8px 0 8px">{c}</span>'
                        for i, c in enumerate([SLATE, MAUVE, DUSK, TEAL, SKY])), unsafe_allow_html=True)
