"""SenseFit dynamic sensor model: mass-spring-damper (second-order) per sensor.

Method (analytical, from datasheet specs):
  wn = 2*pi*fn            natural frequency
  zeta = 1/(2Q)           damping ratio (or from a quoted Q)
  m from datasheet, or estimated from die geometry x material density
  k = m*wn^2              stiffness
  c = 2*zeta*sqrt(m*k) = 2*zeta*m*wn   damping coefficient
Accelerometer (seismic) transfer function, normalised to the DC sensitivity:
  H(r) = 1 / (1 - r^2 + j*2*zeta*r),  r = f/fn
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

G0 = 9.80665
COL = dict(main="#646881", acc="#62BEC1", dark="#404E4D", muted="#63595C", sky="#5AD2F4")


def load_dynamics(path):
    return pd.read_csv(path, encoding="utf-8-sig").set_index("id")


def num(v):
    try:
        x = float(v)
        return x if math.isfinite(x) else None
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------------ core maths
def H(f, fn, zeta):
    r = np.asarray(f, dtype=float) / fn
    return 1.0 / (1 - r**2 + 2j * zeta * r)


def r_plus3db(zeta):
    """Lowest r where |H| reaches +3 dB (sqrt 2); None if the response never peaks that high."""
    r = np.linspace(1e-4, 1.0, 200001)
    mag = np.abs(1.0 / (1 - r**2 + 2j * zeta * r))
    idx = np.argmax(mag >= math.sqrt(2))
    return float(r[idx]) if mag[idx] >= math.sqrt(2) else None


def r_minus3db(zeta):
    r = np.linspace(1e-4, 10.0, 200001)
    mag = np.abs(1.0 / (1 - r**2 + 2j * zeta * r))
    idx = np.argmax(mag <= 1 / math.sqrt(2))
    return float(r[idx])


def mass_from_geometry(L_um, W_um, t_um, rho):
    return L_um * 1e-6 * W_um * 1e-6 * t_um * 1e-6 * rho


def derive(fn, zeta, m, fs_g=None):
    wn = 2 * math.pi * fn
    out = {"fn": fn, "wn": wn, "zeta": zeta, "Q": (1 / (2 * zeta)) if zeta > 0 else float("inf"), "m": m}
    if m:
        k = m * wn**2
        out.update(k=k, c=2 * zeta * math.sqrt(m * k))
    out["static_um_per_g"] = G0 / wn**2 * 1e6          # proof-mass deflection per g = m*g/k = g/wn^2
    if fs_g:
        out["defl_fs_um"] = fs_g * out["static_um_per_g"]
    if zeta < 1:
        out["wd"] = wn * math.sqrt(1 - zeta**2)
        out["overshoot_pct"] = 100 * math.exp(-math.pi * zeta / math.sqrt(1 - zeta**2))
        out["peak_db"] = 20 * math.log10(1 / (2 * zeta * math.sqrt(1 - zeta**2))) if zeta < 1 / math.sqrt(2) else 0.0
    else:
        out["overshoot_pct"] = 0.0
        out["peak_db"] = 0.0
    out["t_settle_ms"] = 4 / (zeta * wn) * 1e3 if zeta > 0 else float("inf")
    for fx in (20, 100):
        h = H(fx, fn, zeta)
        out[f"err_{fx}_pct"] = (abs(h) - 1) * 100
        out[f"phase_{fx}_deg"] = math.degrees(np.angle(h))
    return out


def step(fn, zeta, n=800):
    wn = 2 * math.pi * fn
    t_end = min(12 / (max(zeta, 0.02) * wn), 60 / wn * 2 * math.pi)
    t = np.linspace(0, t_end, n)
    if zeta < 1:
        wd = wn * math.sqrt(1 - zeta**2)
        y = 1 - np.exp(-zeta * wn * t) * (np.cos(wd * t) + zeta / math.sqrt(1 - zeta**2) * np.sin(wd * t))
    elif zeta == 1:
        y = 1 - np.exp(-wn * t) * (1 + wn * t)
    else:
        s1 = -wn * (zeta - math.sqrt(zeta**2 - 1))
        s2 = -wn * (zeta + math.sqrt(zeta**2 - 1))
        y = 1 + (s2 * np.exp(s1 * t) - s1 * np.exp(s2 * t)) / (s1 - s2)
    return t, y


# ------------------------------------------------------------ figures
def _lay(fig, title, h=360):
    fig.update_layout(title=title, height=h, template="plotly_white", margin=dict(l=60, r=20, t=60, b=50),
                      legend=dict(orientation="h", y=-0.22), font=dict(family="Inter", color="#2B3534"))
    return fig


def fig_bode(fn, zeta, model, bw_hz=None):
    f = np.logspace(0, math.log10(fn * 5), 600)
    h = H(f, fn, zeta)
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.08,
                        subplot_titles=("Magnitude (dB, re DC sensitivity)", "Phase (deg)"))
    fig.add_trace(go.Scatter(x=f, y=20 * np.log10(np.abs(h)), line=dict(color=COL["main"], width=2.5), name="|H|"), 1, 1)
    fig.add_trace(go.Scatter(x=f, y=np.degrees(np.angle(h)), line=dict(color=COL["acc"], width=2.5), name="phase"), 2, 1)
    for row in (1, 2):
        fig.add_vrect(x0=1, x1=100, fillcolor=COL["sky"], opacity=0.12, line_width=0, row=row, col=1)
        fig.add_vline(x=fn, line_dash="dot", line_color=COL["dark"], row=row, col=1)
        if bw_hz:
            fig.add_vline(x=bw_hz, line_dash="dash", line_color=COL["muted"], row=row, col=1)
    fig.add_annotation(x=math.log10(10), y=1.02, xref="x", yref="paper", text="washer band ≤100 Hz", showarrow=False, font=dict(size=10))
    fig.add_annotation(x=math.log10(fn), y=1.02, xref="x", yref="paper", text=f"fn {fn:,.0f} Hz", showarrow=False, font=dict(size=10))
    fig.update_xaxes(type="log", title_text="Frequency (Hz)", row=2, col=1)
    fig.update_xaxes(type="log", row=1, col=1)
    fig.update_yaxes(range=[-40, max(10, 20 * math.log10(np.abs(h).max()) + 3)], row=1, col=1)
    fig.update_layout(showlegend=False)
    return _lay(fig, f"Frequency response — {model} (ζ = {zeta:g})", 460)


def fig_band_error(fn, zeta, model):
    f = np.linspace(1, 500, 500)
    h = H(f, fn, zeta)
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Scatter(x=f, y=(np.abs(h) - 1) * 100, name="amplitude error (%)", line=dict(color=COL["main"], width=2.5)), secondary_y=False)
    fig.add_trace(go.Scatter(x=f, y=np.degrees(np.angle(h)), name="phase lag (deg)", line=dict(color=COL["acc"], width=2.5, dash="dash")), secondary_y=True)
    for fx, lab, pos in ((20, "20 Hz spin", "top right"), (100, "100 Hz · 5th harmonic", "bottom right")):
        fig.add_vline(x=fx, line_dash="dot", line_color=COL["dark"], annotation_text=lab, annotation_font_size=10,
                      annotation_position=pos)
    fig.update_xaxes(title_text="Frequency (Hz)")
    fig.update_yaxes(title_text="Amplitude error (%)", secondary_y=False)
    fig.update_yaxes(title_text="Phase (deg)", secondary_y=True)
    return _lay(fig, f"Error inside the washer band — {model}")


def fig_step(fn, zeta, model):
    t, y = step(fn, zeta)
    fig = go.Figure(go.Scatter(x=t * 1e3, y=y, line=dict(color=COL["main"], width=2.5), name="response"))
    fig.add_hline(y=1, line_dash="dot", line_color=COL["muted"])
    fig.add_hrect(y0=0.98, y1=1.02, fillcolor=COL["acc"], opacity=0.15, line_width=0)
    fig.update_xaxes(title_text="Time (ms)")
    fig.update_yaxes(title_text="Output / final value")
    return _lay(fig, f"Step response — {model} (unit step in acceleration)")


def fig_deflection(fn, model, fs_g=16):
    a = np.linspace(0, fs_g, 50)
    wn = 2 * math.pi * fn
    fig = go.Figure(go.Scatter(x=a, y=a * G0 / wn**2 * 1e9, line=dict(color=COL["main"], width=2.5)))
    fig.update_xaxes(title_text="Acceleration (g)")
    fig.update_yaxes(title_text="Proof-mass deflection (nm)")
    return _lay(fig, f"Static proof-mass deflection x = m·a/k = a/ωn² — {model}", 320)


def fig_sampled(T_s, model):
    f = np.linspace(0.1, 1.5 / T_s, 600)
    mag = np.abs(np.sinc(f * T_s))     # moving average over the timing budget
    fs = 1 / T_s
    fig = go.Figure(go.Scatter(x=f, y=20 * np.log10(np.maximum(mag, 1e-4)), line=dict(color=COL["main"], width=2.5), name="|H|"))
    fig.add_vline(x=fs / 2, line_dash="dash", line_color=COL["muted"], annotation_text=f"Nyquist {fs/2:.1f} Hz")
    fig.add_vline(x=20, line_dash="dot", line_color=COL["dark"], annotation_text="20 Hz spin")
    fig.update_xaxes(title_text="Frequency (Hz)")
    fig.update_yaxes(title_text="Gain (dB)", range=[-40, 3])
    return _lay(fig, f"Integrating-sampler model — {model} (window {T_s*1e3:.0f} ms)")
