"""SenseFit per-sensor plots, simulated from datasheet parameters (sensor_plot_parameters.csv).
Use: row = load_params().loc["S01"]; figs = all_plots(row)  # dict name -> plotly Figure
Every figure carries the footer 'Simulated from datasheet values'."""
import numpy as np, pandas as pd, plotly.graph_objects as go
from plotly.subplots import make_subplots

TAG = "Simulated from datasheet values"
C = dict(data="#2563eb", fit="#dc2626", band="rgba(37,99,235,0.18)", ok="#16a34a", grey="#6b7280")

def load_params(path="sensor_plot_parameters.csv"):
    d = pd.read_csv(path, encoding="utf-8-sig").set_index("id")
    return d

def _f(v):
    try:
        x = float(v); return x if np.isfinite(x) else None
    except (TypeError, ValueError):
        return None

def _na(title, why="not available from datasheet"):
    fig = go.Figure()
    fig.add_annotation(text=f"<b>{title}</b><br>{why}", showarrow=False, font=dict(size=15, color=C["grey"]))
    fig.update_xaxes(visible=False); fig.update_yaxes(visible=False)
    fig.update_layout(height=320, template="plotly_white")
    return fig

def _foot(fig, row):
    fig.add_annotation(text=f"{TAG} · {row['model']} · status: {row['status']}", xref="paper", yref="paper",
                       x=0, y=0, yshift=-72, showarrow=False, font=dict(size=10, color=C["grey"]), xanchor="left", yanchor="top")
    fig.update_layout(template="plotly_white", margin=dict(l=60, r=20, t=60, b=95))
    return fig

def sigma_of(row, bw=None, x=None):
    """Output-referred noise in measurand units."""
    mode = row["noise_mode"]
    if mode == "fixed":
        s = _f(row["sigma_fixed"])
        if bw is not None and _f(row["app_bw_hz"]) and _f(row["sigma_fixed"]) and row["family"] == "accel_digital":
            pass
        return s
    if mode == "density":
        bw = bw or _f(row["app_bw_hz"])
        return _f(row["noise_density"]) * 1e-3 * np.sqrt(bw)  # ug/rtHz -> mg
    if mode == "pct_reading":
        p = _f(row["sigma_pct_reading"]) / 100
        return p * (x if x is not None else _f(row["fs"]) / 2)
    return None

def _unit_small(row):
    return "mg" if row["fs_unit"] == "g" else row["fs_unit"]

def _scale(row):  # measurand units used on the plots (mg for accelerometers)
    return 1000.0 if row["fs_unit"] == "g" else 1.0

def simulate(row, n_levels=11, n_rep=10, seed=7, bw=None):
    rng = np.random.default_rng(seed)
    fs = _f(row["fs"]) * _scale(row)
    x = np.linspace(0, fs, n_levels)
    nl = (_f(row["nonlin_pct_fs"]) or 0) / 100
    u = x / fs
    bow = nl * fs * 4 * u * (1 - u) * 0.5   # peak bow = half the quoted +/- band
    if row["noise_mode"] == "pct_reading":
        sig = np.maximum(_f(row["sigma_pct_reading"]) / 100 * x, 0.0)
    else:
        s = sigma_of(row, bw)
        sig = np.full_like(x, s if s is not None else 0.0)
    Y = x[:, None] + bow[:, None] + rng.normal(0, 1, (n_levels, n_rep)) * sig[:, None]
    m, sd = Y.mean(1), Y.std(1, ddof=1)
    p = np.polyfit(x, m, 1)
    return dict(x=x, Y=Y, mean=m, sd=sd, fit=np.polyval(p, x), slope=p[0], icpt=p[1], fs=fs, sigma=sig)

# ---------- A: KPI cards ----------
def plot_A_kpis(row, bw=None):
    sc = _scale(row); u = _unit_small(row)
    sg = sigma_of(row, bw)
    kp = []
    sens = _f(row["sens"]); kp.append(("Sensitivity", f"{sens:g} {row['sens_unit']}" if sens else "n/s"))
    kp.append(("Noise σ", f"{sg:.3g} {u}" if sg else "n/s"))
    S = 1.0
    kp.append(("LOD (3σ/S)", f"{3*sg:.3g} {u}" if sg else "n/s"))
    kp.append(("Full-scale", f"±{_f(row['fs']):g} {row['fs_unit']}" if _f(row['fs']) else "n/s"))
    nl = _f(row["nonlin_pct_fs"]); kp.append(("Nonlinearity", f"±{nl:g} % FS" if nl is not None else "n/s"))
    b = _f(row["f_hi_hz"]) or _f(row["bw_hz"]); kp.append(("Bandwidth", f"{b:g} Hz" if b else "n/s"))
    fig = go.Figure(go.Table(
        header=dict(values=[k for k, _ in kp], fill_color="#f3f4f6", font=dict(size=12, color=C["grey"]), height=34, align="center"),
        cells=dict(values=[[v] for _, v in kp], fill_color="#ffffff", font=dict(size=17, color="#111827"), height=56, align="center")))
    fig.update_layout(height=220, title=f"A · KPIs — {row['model']}")
    return _foot(fig, row)

# ---------- B: calibration curve ----------
def plot_B_calibration(row, k=3, bw=None):
    if _f(row["fs"]) is None or _f(row["nonlin_pct_fs"]) is None and row["noise_mode"] == NS_: pass
    s = simulate(row, bw=bw); u = _unit_small(row)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=np.r_[s["x"], s["x"][::-1]], y=np.r_[s["mean"]+k*s["sd"], (s["mean"]-k*s["sd"])[::-1]],
                             fill="toself", fillcolor=C["band"], line=dict(width=0), name=f"mean ± {k}·SD", hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=s["x"], y=s["mean"], mode="markers", marker=dict(color=C["data"], size=8), name="mean of repeats"))
    fig.add_trace(go.Scatter(x=s["x"], y=s["fit"], mode="lines", line=dict(color=C["fit"], dash="dash"), name=f"fit y={s['slope']:.4f}x+{s['icpt']:.3g}"))
    fig.update_layout(title=f"B · Calibration curve — {row['model']}", xaxis_title=f"Reference ({u})", yaxis_title=f"Reading ({u})", height=380)
    if _f(row["nonlin_pct_fs"]) is None:
        fig.add_annotation(text="nonlinearity not in datasheet (assumed 0)", xref="paper", yref="paper", x=.02, y=.95, showarrow=False, font=dict(size=11, color=C["grey"]))
    return _foot(fig, row)
NS_ = "n/s"

# ---------- C: residuals ----------
def plot_C_residuals(row, k=3, bw=None):
    s = simulate(row, bw=bw); u = _unit_small(row); r = s["mean"] - s["fit"]
    fig = go.Figure()
    fig.add_hline(y=0, line_color=C["grey"])
    fig.add_trace(go.Scatter(x=s["x"], y=r, mode="markers+lines", error_y=dict(type="data", array=k*s["sd"], visible=True),
                             marker=dict(color=C["data"], size=8), name=f"mean − fit (±{k}·SD)"))
    fig.update_layout(title=f"C · Residuals — {row['model']}", xaxis_title=f"Reference ({u})", yaxis_title=f"Residual ({u})", height=340)
    return _foot(fig, row)

# ---------- D: SD at each level ----------
def plot_D_sd(row, bw=None):
    if row["noise_mode"] == NS_: return _na("D · SD at each level")
    s = simulate(row, bw=bw); u = _unit_small(row)
    fig = go.Figure(go.Bar(x=np.round(s["x"], 1), y=s["sd"], marker_color=C["data"]))
    fig.update_layout(title=f"D · SD at each calibration level — {row['model']}", xaxis_title=f"Level ({u})", yaxis_title=f"SD ({u})", height=320)
    return _foot(fig, row)

# ---------- E: statistics table ----------
def stats_E(row, bw=None):
    s = simulate(row, bw=bw); u = _unit_small(row); fs = s["fs"]
    sg = float(np.mean(s["sigma"])) if row["noise_mode"] != NS_ else None
    ss_res = np.sum((s["mean"] - s["fit"])**2); ss_tot = np.sum((s["mean"] - s["mean"].mean())**2)
    d = {
     "LOD (3σ/S)": f"{3*sg:.3g} {u}" if sg else "n/s",
     "LOQ (10σ/S)": f"{10*sg:.3g} {u}" if sg else "n/s",
     "SNR at FS": f"{20*np.log10(fs/sg):.1f} dB" if sg else "n/s",
     "Dynamic range": f"{20*np.log10(fs/(3*sg)):.1f} dB" if sg else "n/s",
     "Accuracy after calibration (RMS)": f"{np.sqrt(np.mean((s['mean']-s['fit'])**2)):.3g} {u}",
     "R²": f"{1-ss_res/ss_tot:.6f}"}
    return d

def plot_E_table(row, bw=None):
    d = stats_E(row, bw)
    fig = go.Figure(go.Table(header=dict(values=["Statistic", "Value"], fill_color="#111827", font=dict(color="white")),
                             cells=dict(values=[list(d), list(d.values())], fill_color="#f9fafb", height=28, align="left")))
    fig.update_layout(title=f"E · Statistics — {row['model']}", height=330)
    return _foot(fig, row)

# ---------- F: temperature drift ----------
def plot_F_temp(row):
    t0, t1, tr = _f(row["t_min"]), _f(row["t_max"]), _f(row["t_ref"]) or 25
    if t0 is None: return _na("F · Temperature drift")
    T = np.linspace(t0, t1, 60)
    pts = row["sens_T_points"]
    if isinstance(pts, str) and ":" in pts:
        P = sorted((float(a), float(b)) for a, b in (q.split(":") for q in pts.split(";")))
        dS = np.interp(T, [p[0] for p in P], [p[1] for p in P])
    elif _f(row["dS_pct_per_C"]) is not None:
        dS = _f(row["dS_pct_per_C"]) * (T - tr)
    else:
        dS = None
    z = _f(row["zero_shift_per_C"])
    if row["family"] == "lvdt" and z: z = z * _f(row["fs"])
    zu = "mm" if row["fs_unit"] == "mm" else "mg"
    fig = make_subplots(rows=1, cols=2, subplot_titles=("Sensitivity change (%)", f"Zero shift ({zu})"))
    if dS is not None: fig.add_trace(go.Scatter(x=T, y=dS, line=dict(color=C["data"]), name="Δ sensitivity"), 1, 1)
    else: fig.add_annotation(text="n/s", xref="x domain", yref="y domain", x=.5, y=.5, showarrow=False, row=1, col=1)
    if z is not None: fig.add_trace(go.Scatter(x=T, y=z*(T-tr), line=dict(color=C["fit"]), name="Δ zero"), 1, 2)
    else: fig.add_annotation(text="n/s", xref="x2 domain", yref="y2 domain", x=.5, y=.5, showarrow=False)
    fig.update_xaxes(title_text="Temperature (°C)"); fig.update_layout(title=f"F · Temperature drift — {row['model']} (ref {tr:g} °C)", height=340, showlegend=False)
    return _foot(fig, row)

# ---------- Family extras ----------
def plot_freq_response(row):
    lo, hi = _f(row["f_lo_hz"]) or 0, _f(row["f_hi_hz"])
    if hi is None: return _na("Frequency response")
    f = np.logspace(-1, np.log10(hi*10), 300)
    H = 1/np.sqrt(1+(f/hi)**2)
    if lo > 0: H *= (f/lo)/np.sqrt(1+(f/lo)**2)
    fig = go.Figure(go.Scatter(x=f, y=20*np.log10(H), line=dict(color=C["data"])))
    fig.add_hline(y=-3, line_dash="dot", line_color=C["grey"])
    fig.add_vline(x=20, line_dash="dash", line_color=C["ok"], annotation_text="20 Hz (1200 rpm)")
    fig.update_xaxes(type="log", title="Frequency (Hz)"); fig.update_yaxes(title="Gain (dB)", range=[-30, 3])
    fig.update_layout(title=f"Frequency response — {row['model']} (first-order model of quoted −3 dB corner)", height=340)
    return _foot(fig, row)

def plot_tof_rate(row):
    s0, f0 = _f(row["sigma_pct_reading"]), _f(row["update_hz"]) or 33
    rate = np.linspace(5, 50, 100); sig = s0*np.sqrt(f0/rate)   # sigma ~ 1/sqrt(budget)
    fig = go.Figure(go.Scatter(x=rate, y=sig, line=dict(color=C["data"])))
    fig.add_vline(x=40, line_dash="dash", line_color=C["ok"], annotation_text="2×20 Hz Nyquist")
    fig.update_layout(title=f"Noise vs update rate — {row['model']}", xaxis_title="Update rate (Hz)", yaxis_title="σ (% of reading)", height=340)
    return _foot(fig, row)

def plot_hysteresis(row):
    h = _f(row["hyst"]); fs = _f(row["fs"]) or 1
    if h is None: return _na("Switch hysteresis")
    if row["family"] == "hall_switch": op, rel, u = 350, 350-h, "G"
    else: op, rel, u = fs, fs*(1-h/100), row["fs_unit"]
    x = np.linspace(0, op*1.3, 200)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[0, op, op, op*1.3], y=[0, 0, 1, 1], name="turn-on", line=dict(color=C["data"])))
    fig.add_trace(go.Scatter(x=[op*1.3, rel, rel, 0], y=[1, 1, 0, 0], name="turn-off", line=dict(color=C["fit"], dash="dash")))
    fig.update_layout(title=f"Switch hysteresis — {row['model']}", xaxis_title=f"Stimulus ({u})", yaxis_title="Output", height=320)
    return _foot(fig, row)

def plot_encoder_rpm(row, spin_rpm=1400):
    fmax = _f(row["f_hi_hz"])
    if fmax is None: return _na("Max rpm vs pulses per rev")
    ppr = np.array([10, 20, 50, 100, 200, 500, 1000, 2000])
    rpm = fmax/ppr*60
    fig = go.Figure(go.Scatter(x=ppr, y=rpm, mode="lines+markers", line=dict(color=C["data"])))
    fig.add_hline(y=spin_rpm, line_dash="dash", line_color=C["ok"], annotation_text=f"{spin_rpm} rpm spin")
    fig.update_xaxes(type="log", title="Pulses per revolution"); fig.update_yaxes(type="log", title="Max rpm")
    fig.update_layout(title=f"Max rpm vs P/R — {row['model']}", height=330)
    return _foot(fig, row)

def all_plots(row, bw=None):
    fam, st = row["family"], row["status"]
    if st == "none": return {"all": _na(f"{row['model']}")}
    out = {}
    if fam in ("accel_digital", "accel_iepe", "tof_distance", "linear_pot", "lvdt"):
        out["A_kpis"] = plot_A_kpis(row, bw)
        out["B_calibration"] = plot_B_calibration(row, bw=bw)
        out["C_residuals"] = plot_C_residuals(row, bw=bw)
        out["D_sd"] = plot_D_sd(row, bw)
        out["E_stats"] = plot_E_table(row, bw)
        out["F_temp"] = plot_F_temp(row)
        if fam.startswith("accel") or fam == "lvdt": out["X_freq"] = plot_freq_response(row)
        if fam == "tof_distance": out["X_rate"] = plot_tof_rate(row)
    elif fam in ("inductive_switch", "hall_switch"): out["X_hyst"] = plot_hysteresis(row)
    elif fam == "encoder": out["X_rpm"] = plot_encoder_rpm(row)
    return out
