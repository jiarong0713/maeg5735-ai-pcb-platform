"""AI Hardware Architecture & PCB Synthesis Platform."""
from __future__ import annotations

import inspect
import json
import os
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

from core.i18n import (
    LANG_OPTIONS,
    LCSC_SHELVES,
    CATEGORY_LABELS,
    PRESET_PROFILES,
    PART_TIER_LABELS,
    EXAMPLE_PROMPTS,
    t,
    cat_label,
    part_cost_tier,
)
from core.llm_parser import parse_hardware_requirement
from core.nn_surrogate import HardwareMLPSurrogate, extract_bom_features
from core.ga_selector import DesignConstraints, run_ga_selection
from core.schematic_gen import (
    assign_refdes,
    build_netlist_and_rules,
    render_schematic_svg,
    render_power_tree_svg,
    render_clock_reset_tree_svg,
)
from core.sa_layout import optimize_pcb_layout_sa, generate_layout_guidelines
from core.knowledge_base import DEFAULT_KB_PATH, load_knowledge_base, merge_custom_kb, get_kb_stats
from data.generate_catalog import generate_catalog

st.set_page_config(
    page_title="AI Hardware & PCB Synthesis",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Linear / Vercel Obsidian-Indigo Design System
st.markdown(
    """
    <style>
    #MainMenu { visibility: hidden; }
    footer { visibility: hidden; }
    div[data-testid="stToolbar"] { visibility: hidden; }
    section[data-testid="stSidebar"] { display: none; }
    button[data-testid="stSidebarCollapsedControl"] { display: none; }
    header[data-testid="stHeader"] { background: transparent; }

    .stApp {
        background-color: #0A0A0C;
        background-image: radial-gradient(ellipse 75% 32% at 50% -6%, rgba(99, 102, 241, 0.14), transparent 70%);
        color: #EDEDEF;
        font-family: -apple-system, BlinkMacSystemFont, "Inter", "SF Pro Display", "PingFang SC", sans-serif;
    }
    .block-container {
        padding-top: 1.0rem;
        padding-bottom: 2.8rem;
        max-width: 1340px;
    }

    /* Functional Header Title */
    .cf-logo {
        font-family: "Inter", -apple-system, BlinkMacSystemFont, "SF Pro Display", sans-serif;
        font-size: 1.38rem;
        font-weight: 700;
        letter-spacing: 0.01em;
        color: #FAFAFA;
        display: inline-flex;
        align-items: center;
        gap: 9px;
        margin-bottom: 8px;
    }
    .cf-logo-mark {
        width: 10px;
        height: 10px;
        border-radius: 3px;
        background: #6366F1;
        box-shadow: 0 0 12px rgba(99, 102, 241, 0.75);
        display: inline-block;
    }

    /* Glass-Obsidian Card Container */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background: rgba(17, 17, 21, 0.88);
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        border-radius: 14px !important;
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.05), 0 8px 30px rgba(0, 0, 0, 0.35);
        padding: 18px 22px !important;
    }

    /* Minimal section labels */
    .cf-sec-lbl {
        font-size: 0.73rem;
        font-weight: 600;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        color: #8A8F98;
        margin-bottom: 6px;
    }
    .cf-shelf-hdr {
        font-size: 0.77rem;
        font-weight: 600;
        color: #D0D6E0;
        padding-bottom: 5px;
        margin-bottom: 6px;
        border-bottom: 1px solid rgba(255, 255, 255, 0.08);
    }

    /* Compact checkboxes for 24-category shelf */
    div[data-testid="stCheckbox"] {
        margin-bottom: -6px;
    }
    div[data-testid="stCheckbox"] label p {
        font-size: 0.82rem !important;
        color: #C9CDD4 !important;
    }

    /* Tiny ghost pill chips below search input */
    div.cf-tiny-ex button {
        font-size: 0.73rem !important;
        padding: 2px 10px !important;
        min-height: 26px !important;
        height: 26px !important;
        border-radius: 6px !important;
        background: rgba(255, 255, 255, 0.03) !important;
        border: 1px solid rgba(255, 255, 255, 0.09) !important;
        color: #9CA3AF !important;
        font-weight: 500 !important;
    }
    div.cf-tiny-ex button:hover {
        background: rgba(99, 102, 241, 0.14) !important;
        color: #E0E7FF !important;
        border-color: rgba(99, 102, 241, 0.50) !important;
    }

    /* Compact minimalist export download buttons */
    div[data-testid="stDownloadButton"] button {
        font-size: 0.75rem !important;
        padding: 4px 11px !important;
        min-height: 30px !important;
        height: 30px !important;
        border-radius: 7px !important;
        background: rgba(255, 255, 255, 0.03) !important;
        border: 1px solid rgba(255, 255, 255, 0.11) !important;
        color: #C9CDD4 !important;
        font-weight: 500 !important;
    }
    div[data-testid="stDownloadButton"] button:hover {
        background: rgba(99, 102, 241, 0.16) !important;
        border-color: rgba(129, 140, 248, 0.55) !important;
        color: #FFFFFF !important;
    }

    /* Linear Indigo Primary CTA */
    button[kind="primary"] {
        background: #5E6AD2 !important;
        border: 1px solid rgba(255, 255, 255, 0.16) !important;
        color: #FFFFFF !important;
        font-weight: 600 !important;
        border-radius: 8px !important;
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.22), 0 2px 12px rgba(94, 106, 210, 0.35) !important;
    }
    button[kind="primary"]:hover {
        background: #6D78E0 !important;
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.28), 0 4px 18px rgba(99, 102, 241, 0.48) !important;
    }

    /* Secondary buttons */
    button[kind="secondary"] {
        background: rgba(255, 255, 255, 0.03) !important;
        border: 1px solid rgba(255, 255, 255, 0.10) !important;
        color: #D0D6E0 !important;
        border-radius: 8px !important;
        font-weight: 500 !important;
    }
    button[kind="secondary"]:hover {
        border-color: rgba(99, 102, 241, 0.55) !important;
        color: #FFFFFF !important;
    }

    /* Candidate cards */
    .cf-card {
        background: #111115;
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px;
        padding: 16px 18px;
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.04);
    }
    .cf-card-active {
        background: #151621;
        border: 1.5px solid #6366F1;
        border-radius: 12px;
        padding: 15px 17px;
        box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.08), 0 0 24px rgba(99, 102, 241, 0.18);
    }
    .cf-badge {
        display: inline-block;
        font-size: 0.66rem;
        font-weight: 700;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        padding: 3px 8px;
        border-radius: 5px;
        background: rgba(255, 255, 255, 0.05);
        border: 1px solid rgba(255, 255, 255, 0.08);
        color: #8A8F98;
        margin-bottom: 8px;
    }
    .cf-badge-best {
        background: rgba(99, 102, 241, 0.16);
        border: 1px solid rgba(129, 140, 248, 0.45);
        color: #A5B4FC;
    }
    .cf-badge-mod {
        display: inline-block;
        font-size: 0.68rem;
        font-weight: 600;
        padding: 2px 8px;
        border-radius: 5px;
        background: rgba(245, 158, 11, 0.14);
        border: 1px solid rgba(245, 158, 11, 0.40);
        color: #FCD34D;
        margin-left: 8px;
    }
    .cf-cost-tier {
        font-size: 0.96rem;
        font-weight: 700;
        color: #FAFAFA;
        letter-spacing: 0.02em;
        margin: 2px 0 10px 0;
    }
    .cf-card-grid {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 8px 12px;
        font-size: 0.80rem;
        color: #8A8F98;
        border-top: 1px solid rgba(255, 255, 255, 0.07);
        padding-top: 10px;
    }
    .cf-card-grid b { color: #FAFAFA; font-weight: 600; }

    /* PCB Zone Legend */
    .cf-pcb-legend {
        display: flex;
        flex-wrap: wrap;
        gap: 14px;
        padding: 9px 14px;
        background: #111115;
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 9px;
        margin-bottom: 10px;
        font-size: 0.78rem;
        color: #C9CDD4;
    }
    .cf-leg-dot {
        display: inline-block;
        width: 10px;
        height: 10px;
        border-radius: 3px;
        margin-right: 5px;
        vertical-align: middle;
    }

    /* Count pill */
    .cf-count-pill {
        display: inline-block;
        background: rgba(99, 102, 241, 0.15);
        color: #A5B4FC;
        border: 1px solid rgba(129, 140, 248, 0.35);
        font-size: 0.78rem;
        font-weight: 600;
        padding: 5px 12px;
        border-radius: 6px;
    }

    /* Rule cards */
    .cf-rule-item {
        background: #111115;
        border-left: 3px solid #6366F1;
        border-top: 1px solid rgba(255, 255, 255, 0.07);
        border-right: 1px solid rgba(255, 255, 255, 0.07);
        border-bottom: 1px solid rgba(255, 255, 255, 0.07);
        border-radius: 8px;
        padding: 11px 15px;
        margin-bottom: 8px;
        font-size: 0.84rem;
        color: #E2E4E9;
        line-height: 1.55;
    }

    div[data-testid="stMetric"] {
        background: #111115;
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 10px;
        padding: 12px 16px;
    }
    .cf-flow-title {
        display: flex;
        align-items: center;
        gap: 10px;
        font-size: 1.02rem;
        font-weight: 700;
        color: #FAFAFA;
        letter-spacing: 0.02em;
    }
    .cf-flow-num {
        font-family: "SF Mono", "JetBrains Mono", monospace;
        font-size: 0.74rem;
        font-weight: 700;
        color: #A5B4FC;
        background: rgba(99, 102, 241, 0.16);
        border: 1px solid rgba(129, 140, 248, 0.35);
        padding: 2px 7px;
        border-radius: 5px;
    }
    .cf-flow-rule {
        height: 1px;
        background: rgba(255, 255, 255, 0.08);
        margin: 6px 0 14px 0;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CATALOG_PATH = os.path.join(BASE_DIR, "data", "components_3000.csv")


@st.cache_data
def load_base_catalog() -> pd.DataFrame:
    if not os.path.exists(CATALOG_PATH):
        generate_catalog(CATALOG_PATH)
    df = pd.read_csv(CATALOG_PATH)
    df["cost_tier"] = df["price_hkd"].map(part_cost_tier)
    return df


@st.cache_data
def load_base_kb() -> dict:
    return load_knowledge_base()


@st.cache_data
def read_file_bytes(path: str) -> bytes:
    with open(path, "rb") as f:
        return f.read()


@st.cache_data
def build_library_display_df(df: pd.DataFrame, lang: str) -> pd.DataFrame:
    disp = df[[
        "id", "category", "mpn", "manufacturer", "voltage_v", "cost_tier",
        "power_mw", "width_mm", "height_mm", "interface", "temp_min_c", "temp_max_c", "perf_score"
    ]].copy()
    disp["category"] = disp["category"].map(lambda c: cat_label(c, lang))
    disp["cost_tier"] = disp["cost_tier"].map(lambda k: PART_TIER_LABELS[k][lang])
    return disp.rename(columns={"cost_tier": t("col_cost_tier", lang)})


@st.cache_resource
def get_trained_surrogate(
    h1: int = 32,
    h2: int = 16,
    epochs: int = 80,
    lr: float = 0.015,
    batch_size: int = 64,
    seed: int = 5735,
) -> HardwareMLPSurrogate:
    model = HardwareMLPSurrogate(h1=h1, h2=h2, seed=seed)
    model.train(epochs=epochs, lr=lr, batch_size=batch_size, seed=seed)
    return model


EDA_FILL = {
    "Power": "rgba(249, 115, 22, 0.28)",
    "Power_High": "rgba(244, 63, 94, 0.28)",
    "Digital": "rgba(99, 102, 241, 0.28)",
    "RF_Digital": "rgba(56, 189, 248, 0.28)",
    "RF": "rgba(192, 132, 252, 0.30)",
    "Analog_Sensor": "rgba(16, 185, 129, 0.28)",
    "Protection": "rgba(148, 163, 184, 0.28)",
    "Connector": "rgba(20, 184, 166, 0.28)",
}

EDA_STROKE = {
    "Power": "#FB923C",
    "Power_High": "#FB7185",
    "Digital": "#818CF8",
    "RF_Digital": "#38BDF8",
    "RF": "#D8B4FE",
    "Analog_Sensor": "#34D399",
    "Protection": "#CBD5E1",
    "Connector": "#2DD4BF",
}


def relative_cost_label(cand_cost: float, min_cost: float, is_cheapest: bool, lang: str) -> str:
    if is_cheapest:
        return t("cost_rel_base", lang)
    pct = max(1, int(round((cand_cost / max(min_cost, 1e-6) - 1.0) * 100)))
    if pct <= 15:
        return f"{t('cost_rel_similar', lang)} (+{pct}%)"
    return f"{t('cost_rel_higher', lang)} (+{pct}%)"


def build_bom_csv(bom: list[dict], refdes: dict[str, str], lang: str) -> bytes:
    """Export JLCPCB / LCSC / DigiKey compatible BOM CSV (UTF-8-SIG for Excel)."""
    rows = []
    for r in bom:
        rows.append({
            "Designator": refdes.get(r["category"], "U?"),
            "Quantity": 1,
            "Manufacturer Part": r["mpn"],
            "Manufacturer": r["manufacturer"],
            "Category": cat_label(r["category"], lang),
            "Voltage (V)": r["voltage_v"],
            "Power (mW)": r["power_mw"],
            "Package Size (mm)": f"{r['width_mm']}x{r['height_mm']}",
            "Interface": r["interface"],
            "Temp Range (C)": f"{r['temp_min_c']} to {r['temp_max_c']}",
            "Cost Tier": part_cost_tier(r["price_hkd"]),
        })
    return pd.DataFrame(rows).to_csv(index=False).encode("utf-8-sig")


def build_netlist_csv(nets: list[dict]) -> bytes:
    """Export engineering Netlist CSV (UTF-8-SIG)."""
    df_n = pd.DataFrame(nets)[["net_name", "net_type", "source", "target", "bus", "standard"]].rename(
        columns={
            "net_name": "Net Name",
            "net_type": "Type",
            "source": "Source",
            "target": "Target",
            "bus": "Bus",
            "standard": "Standard",
        }
    )
    return df_n.to_csv(index=False).encode("utf-8-sig")


def build_svg_bytes(svg_markup: str) -> bytes:
    """Wrap inline SVG markup with XML header for crisp import into PowerPoint/Illustrator/Word."""
    return ('<?xml version="1.0" encoding="UTF-8"?>\n' + svg_markup).encode("utf-8")


def build_pnp_csv(boxes: list[dict], lang: str) -> bytes:
    """Export Pick-and-Place / CPL coordinate CSV (UTF-8-SIG)."""
    rows = []
    for b in sorted(boxes, key=lambda x: x["refdes"]):
        rows.append({
            "Designator": b["refdes"],
            "Manufacturer Part": b["mpn"],
            "Category": cat_label(b["category"], lang),
            "IPC Zone": b["emi_zone"],
            "Center X (mm)": b["cx"],
            "Center Y (mm)": b["cy"],
            "Rotation (deg)": 90 if b["rotated"] else 0,
            "Courtyard W (mm)": b["w"],
            "Courtyard H (mm)": b["h"],
        })
    return pd.DataFrame(rows).to_csv(index=False).encode("utf-8-sig")


def build_layout_rules_txt(rules: list[str], layout_res: dict) -> bytes:
    """Export plain-text PCB layout & IPC checklist."""
    header = (
        f"PCB Layout & IPC Guidelines ({int(layout_res['board_w'])}x{int(layout_res['board_h'])} mm)\n"
        f"HPWL: {layout_res['best_metrics']['hpwl']} mm | "
        f"Overlap: {layout_res['best_metrics']['overlap']} mm^2 | "
        f"EMI Score: {layout_res['best_metrics']['emi_penalty']}\n"
        + "=" * 72 + "\n\n"
    )
    body = "\n\n".join(f"{idx}. {r}" for idx, r in enumerate(rules, 1))
    return (header + body + "\n").encode("utf-8")


def _route_pcb_trace_45deg(
    s: dict,
    tg: dict,
    lane_idx: int,
    board_w: float,
    board_h: float,
) -> tuple[list[float], list[float], tuple[float, float], tuple[float, float]]:
    """Generate realistic PCB octilinear (horizontal/vertical + 45-degree chamfer) copper trace."""
    dx = tg["cx"] - s["cx"]
    dy = tg["cy"] - s["cy"]
    pin_shift = ((lane_idx % 5) - 2) * 1.15

    if abs(dx) >= abs(dy):
        if dx >= 0:
            x0 = s["x"] + s["w"] - 1.2
            y0 = max(s["y"] + 2.2, min(s["y"] + s["h"] - 2.2, s["cy"] + pin_shift))
            x3 = tg["x"] + 1.2
            y3 = max(tg["y"] + 2.2, min(tg["y"] + tg["h"] - 2.2, tg["cy"] + pin_shift))
        else:
            x0 = s["x"] + 1.2
            y0 = max(s["y"] + 2.2, min(s["y"] + s["h"] - 2.2, s["cy"] + pin_shift))
            x3 = tg["x"] + tg["w"] - 1.2
            y3 = max(tg["y"] + 2.2, min(tg["y"] + tg["h"] - 2.2, tg["cy"] + pin_shift))

        mid_x = max(2.8, min(board_w - 2.8, (x0 + x3) / 2.0 + ((lane_idx % 5) - 2) * 1.45))
        raw_pts = [(x0, y0), (mid_x, y0), (mid_x, y3), (x3, y3)]
    else:
        if dy >= 0:
            x0 = max(s["x"] + 2.2, min(s["x"] + s["w"] - 2.2, s["cx"] + pin_shift))
            y0 = s["y"] + s["h"] - 1.2
            x3 = max(tg["x"] + 2.2, min(tg["x"] + tg["w"] - 2.2, tg["cx"] + pin_shift))
            y3 = tg["y"] + 1.2
        else:
            x0 = max(s["x"] + 2.2, min(s["x"] + s["w"] - 2.2, s["cx"] + pin_shift))
            y0 = s["y"] + 1.2
            x3 = max(tg["x"] + 2.2, min(tg["x"] + tg["w"] - 2.2, tg["cx"] + pin_shift))
            y3 = tg["y"] + tg["h"] - 1.2

        mid_y = max(2.8, min(board_h - 2.8, (y0 + y3) / 2.0 + ((lane_idx % 5) - 2) * 1.45))
        raw_pts = [(x0, y0), (x0, mid_y), (x3, mid_y), (x3, y3)]

    chamfered = [raw_pts[0]]
    for k in range(1, len(raw_pts) - 1):
        px, py = raw_pts[k - 1]
        cx, cy = raw_pts[k]
        nx, ny = raw_pts[k + 1]
        v1x, v1y = cx - px, cy - py
        v2x, v2y = nx - cx, ny - cy
        l1 = abs(v1x) + abs(v1y)
        l2 = abs(v2x) + abs(v2y)
        ch = min(2.4, l1 * 0.35, l2 * 0.35)
        if ch > 0.35 and l1 > 0 and l2 > 0:
            chamfered.append((cx - (v1x / l1) * ch, cy - (v1y / l1) * ch))
            chamfered.append((cx + (v2x / l2) * ch, cy + (v2y / l2) * ch))
        else:
            chamfered.append((cx, cy))
    chamfered.append(raw_pts[-1])

    xs = [round(p[0], 2) for p in chamfered]
    ys = [round(p[1], 2) for p in chamfered]
    return xs, ys, (round(x0, 2), round(y0, 2)), (round(x3, 2), round(y3, 2))


def make_eda_pcb_figure(
    boxes: list[dict],
    nets: list[dict],
    board_w: float,
    board_h: float,
    title: str,
    lang: str,
    show_traces: bool = True,
    height: int = 540,
) -> go.Figure:
    fig = go.Figure()

    fig.add_shape(
        type="rect", x0=0, y0=0, x1=board_w, y1=board_h,
        line=dict(color="#EAB308", width=2.6),
        fillcolor="#0A1E17",
        layer="below",
    )
    fig.add_shape(
        type="rect", x0=2.0, y0=2.0, x1=board_w - 2.0, y1=board_h - 2.0,
        line=dict(color="rgba(255, 255, 255, 0.22)", width=1.0, dash="dot"),
        layer="below",
    )

    for hx, hy in [(3.5, 3.5), (board_w - 3.5, 3.5), (3.5, board_h - 3.5), (board_w - 3.5, board_h - 3.5)]:
        fig.add_trace(go.Scatter(
            x=[hx], y=[hy], mode="markers",
            marker=dict(size=12, color="#0A0A0C", line=dict(color="#EAB308", width=2.4)),
            hoverinfo="skip", showlegend=False,
        ))

    by_cat = {b["category"]: b for b in boxes}

    if show_traces:
        via_x: list[float] = []
        via_y: list[float] = []
        for idx, net in enumerate(nets):
            s = by_cat.get(net["source_cat"])
            tg = by_cat.get(net["target_cat"])
            if not s or not tg:
                continue
            is_pwr = net["net_type"] == "Power"
            xs, ys, p_start, p_end = _route_pcb_trace_45deg(s, tg, idx, board_w, board_h)
            via_x.extend([p_start[0], p_end[0]])
            via_y.extend([p_start[1], p_end[1]])

            fig.add_trace(go.Scatter(
                x=xs,
                y=ys,
                mode="lines",
                line=dict(
                    color="#F97316" if is_pwr else "#38BDF8",
                    width=2.6 if is_pwr else 1.7,
                ),
                opacity=0.88 if is_pwr else 0.80,
                hoverinfo="text",
                text=f"{net['net_name']} · {net['bus']} ({'Power Copper Pour' if is_pwr else '45° Signal Trace'} | {net.get('standard', '')})",
                showlegend=False,
            ))

        if via_x:
            fig.add_trace(go.Scatter(
                x=via_x,
                y=via_y,
                mode="markers",
                marker=dict(size=5.5, color="#0A1E17", line=dict(color="#FDE047", width=1.4)),
                hoverinfo="skip",
                showlegend=False,
            ))

    for b in boxes:
        zone = b["emi_zone"]
        stroke = EDA_STROKE.get(zone, "#FFFFFF")
        fill = EDA_FILL.get(zone, "rgba(148,163,184,0.30)")
        rd = b.get("refdes", "U?")

        fig.add_shape(
            type="rect",
            x0=b["x"], y0=b["y"], x1=b["x"] + b["w"], y1=b["y"] + b["h"],
            line=dict(color=stroke, width=1.8, dash="dash"),
            fillcolor=fill,
        )
        pad = 1.4
        if b["w"] > 4 and b["h"] > 4:
            fig.add_shape(
                type="rect",
                x0=b["x"] + pad, y0=b["y"] + pad,
                x1=b["x"] + b["w"] - pad, y1=b["y"] + b["h"] - pad,
                line=dict(color="#FFFFFF", width=1.5),
                fillcolor="rgba(10, 10, 12, 0.94)",
            )
            fig.add_trace(go.Scatter(
                x=[b["x"] + pad + 1.3],
                y=[b["y"] + b["h"] - pad - 1.3],
                mode="markers",
                marker=dict(size=6, color="#FACC15", line=dict(color="#000000", width=0.5)),
                hoverinfo="skip",
                showlegend=False,
            ))

        fig.add_trace(go.Scatter(
            x=[b["cx"]], y=[b["cy"]],
            mode="markers",
            marker=dict(size=18, opacity=0.0),
            hovertext=(
                f"<b>{rd} — {b['mpn']}</b><br>"
                f"{cat_label(b['category'], lang)}<br>"
                f"IPC Zone: {zone}<br>"
                f"XY: ({b['x']}, {b['y']}) mm · Courtyard: {b['w']}×{b['h']} mm"
            ),
            hoverinfo="text",
            showlegend=False,
        ))

        fig.add_annotation(
            x=b["cx"],
            y=b["cy"],
            text=f"<b>{rd}</b>",
            showarrow=False,
            font=dict(color="#FFFFFF", size=13, family="SF Mono, Inter, Arial, sans-serif"),
        )

    fig.update_layout(
        title=dict(text=title, font=dict(size=13.5, color="#EDEDEF")),
        xaxis=dict(title="X (mm)", color="#8A8F98", range=[-3, board_w + 3], scaleanchor="y", scaleratio=1, showgrid=True, gridcolor="rgba(255,255,255,0.06)", zeroline=False, fixedrange=True),
        yaxis=dict(title="Y (mm)", color="#8A8F98", range=[-3, board_h + 3], showgrid=True, gridcolor="rgba(255,255,255,0.06)", zeroline=False, fixedrange=True),
        dragmode=False,
        hovermode=False,
        height=height,
        margin=dict(l=45, r=20, t=42, b=40),
        plot_bgcolor="#08130F",
        paper_bgcolor="#111115",
    )
    return fig


def _init_session_defaults():
    defaults_mods = {"MCU", "DCDC_BuckBoost", "Env_Sensor", "RF_LPWAN_GNSS", "ESD_TVS", "Display_HMI"}
    for cat in CATEGORY_LABELS:
        k = f"chk_{cat}"
        if k not in st.session_state:
            st.session_state[k] = cat in defaults_mods
    if "cfg_goal" not in st.session_state:
        st.session_state["cfg_goal"] = "balanced"
    if "cfg_max_power" not in st.session_state:
        st.session_state["cfg_max_power"] = 450
    if "cfg_ambient" not in st.session_state:
        st.session_state["cfg_ambient"] = 35
    if "cfg_board_w" not in st.session_state:
        st.session_state["cfg_board_w"] = 85
    if "cfg_board_h" not in st.session_state:
        st.session_state["cfg_board_h"] = 65
    if "req_prompt" not in st.session_state:
        st.session_state["req_prompt"] = ""
    if "schem_mode" not in st.session_state:
        st.session_state["schem_mode"] = "block"
    if "layout_view_mode" not in st.session_state:
        st.session_state["layout_view_mode"] = "opt"
    if "layout_show_rats" not in st.session_state:
        st.session_state["layout_show_rats"] = True
    if "layout_cache" not in st.session_state:
        st.session_state["layout_cache"] = {}
    if "bom_overrides" not in st.session_state:
        st.session_state["bom_overrides"] = {}
    if "nn_params" not in st.session_state:
        st.session_state["nn_params"] = {"h1": 32, "h2": 16, "epochs": 80, "lr": 0.015, "batch_size": 64, "seed": 5735}
    if "ga_params" not in st.session_state:
        st.session_state["ga_params"] = {"pop_size": 50, "generations": 55, "crossover_rate": 0.85, "mutation_rate": 0.18, "min_diff_ratio": 0.35, "seed": 5735}
    if "sa_params" not in st.session_state:
        st.session_state["sa_params"] = {"t0": 140.0, "alpha": 0.96, "iterations": 240, "channel_mm": 2.6, "seed": 5735}
    if "algo_inspect" not in st.session_state:
        st.session_state["algo_inspect"] = None
    if "committed_cfg" not in st.session_state:
        st.session_state["committed_cfg"] = {
            "cats": sorted(defaults_mods),
            "goal": "balanced",
            "max_power": 450.0,
            "ambient": 35.0,
            "board_w": 85.0,
            "board_h": 65.0,
        }


def main():
    _init_session_defaults()
    base_df = load_base_catalog()
    nn_p = st.session_state["nn_params"]
    ga_p = st.session_state["ga_params"]
    sa_p = st.session_state["sa_params"]
    surrogate = get_trained_surrogate(**nn_p)

    if "custom_df" not in st.session_state:
        st.session_state["custom_df"] = None
    if "custom_kb" not in st.session_state:
        st.session_state["custom_kb"] = None
    if "active_cand" not in st.session_state:
        st.session_state["active_cand"] = 0

    df = st.session_state["custom_df"] if st.session_state["custom_df"] is not None else base_df
    base_kb = load_base_kb()
    active_kb = merge_custom_kb(base_kb, st.session_state["custom_kb"]) if st.session_state["custom_kb"] else base_kb

    # ---------------- Header + Instant Language Selector ----------------
    top_l, top_r = st.columns([4.6, 0.9], vertical_alignment="center")
    with top_r:
        lang_choice = st.selectbox(
            "Language",
            options=list(LANG_OPTIONS.keys()),
            index=0,
            label_visibility="collapsed",
            key="ui_lang_sel",
        )
    lang = LANG_OPTIONS[lang_choice]

    with top_l:
        st.markdown(
            f'<div class="cf-logo"><span class="cf-logo-mark"></span>{t("app_title", lang)}</div>',
            unsafe_allow_html=True,
        )

    # ---------------- TOP 3-PART CONFIGURATION CARD ----------------
    with st.container(border=True):
        def _load_example_preset(preset_text: str):
            st.session_state["req_prompt"] = preset_text
            parsed = parse_hardware_requirement(preset_text, lang=lang)
            parsed_set = set(parsed["modules"])
            for c in CATEGORY_LABELS:
                st.session_state[f"chk_{c}"] = c in parsed_set
            st.session_state["cfg_goal"] = parsed["goal"]
            st.session_state["cfg_max_power"] = parsed["max_power_mw"]
            st.session_state["cfg_ambient"] = parsed["ambient_temp_c"]
            st.session_state["cfg_board_w"] = parsed["board_w_mm"]
            st.session_state["cfg_board_h"] = parsed["board_h_mm"]
            st.session_state["committed_cfg"] = {
                "cats": sorted(parsed_set),
                "goal": parsed["goal"],
                "max_power": float(parsed["max_power_mw"]),
                "ambient": float(parsed["ambient_temp_c"]),
                "board_w": float(parsed["board_w_mm"]),
                "board_h": float(parsed["board_h_mm"]),
            }
            st.session_state["force_run_ga"] = True

        def _commit_and_generate():
            """Union manually checked components WITH parsed prompt requirements."""
            manual_checked = {c for c in CATEGORY_LABELS if st.session_state.get(f"chk_{c}", False)}
            txt = st.session_state.get("req_prompt", "").strip()
            goal = st.session_state.get("cfg_goal") or "balanced"
            max_p = float(st.session_state.get("cfg_max_power", 450))
            amb = float(st.session_state.get("cfg_ambient", 35))
            bw = float(st.session_state.get("cfg_board_w", 85))
            bh = float(st.session_state.get("cfg_board_h", 65))

            if txt:
                parsed = parse_hardware_requirement(txt, lang=lang)
                merged = manual_checked | set(parsed["modules"])
                for c in merged:
                    st.session_state[f"chk_{c}"] = True
                max_p = float(parsed["max_power_mw"])
                amb = float(parsed["ambient_temp_c"])
                bw = float(parsed["board_w_mm"])
                bh = float(parsed["board_h_mm"])
                st.session_state["cfg_max_power"] = parsed["max_power_mw"]
                st.session_state["cfg_ambient"] = parsed["ambient_temp_c"]
                st.session_state["cfg_board_w"] = parsed["board_w_mm"]
                st.session_state["cfg_board_h"] = parsed["board_h_mm"]
            else:
                merged = manual_checked

            if len(merged) >= 2:
                st.session_state["committed_cfg"] = {
                    "cats": sorted(merged),
                    "goal": goal,
                    "max_power": max_p,
                    "ambient": amb,
                    "board_w": bw,
                    "board_h": bh,
                }
                st.session_state["force_run_ga"] = True

        # PART 1: Wide Search Input + 6 Rich Industry Example Presets
        st.text_input(
            "Search",
            key="req_prompt",
            placeholder=t("prompt_ph", lang),
            label_visibility="collapsed",
        )
        st.markdown('<div class="cf-tiny-ex">', unsafe_allow_html=True)
        ex_keys = [
            ("iot", "ex_iot"),
            ("motor", "ex_motor"),
            ("edge", "ex_edge"),
            ("wearable", "ex_wearable"),
            ("auto", "ex_auto"),
            ("medical", "ex_medical"),
        ]
        ex_cols = st.columns([1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 2.0], vertical_alignment="center")
        for idx, (pkey, tkey) in enumerate(ex_keys):
            ex_cols[idx].button(
                t(tkey, lang),
                key=f"ex_btn_{pkey}",
                width="stretch",
                on_click=_load_example_preset,
                args=(EXAMPLE_PROMPTS[pkey][lang],),
            )
        st.markdown("</div>", unsafe_allow_html=True)

        def _clear_all_parts():
            for c in CATEGORY_LABELS:
                st.session_state[f"chk_{c}"] = False
            st.session_state["req_prompt"] = ""

        # PART 2: 24-Category 4x6 Engineering Component Shelves + Selected Count & Clear
        cnt_now = sum(1 for c in CATEGORY_LABELS if st.session_state.get(f"chk_{c}", False))
        p2_l, p2_r = st.columns([5.2, 0.8], vertical_alignment="center")
        with p2_l:
            st.markdown(
                f'<div class="cf-sec-lbl" style="margin-top:10px">{t("sec_parts", lang)} &nbsp;·&nbsp; <span style="color:#A5B4FC">{t("selected_cnt", lang)} {cnt_now}</span></div>',
                unsafe_allow_html=True,
            )
        with p2_r:
            st.button(t("clear_parts", lang), key="btn_clear_parts", width="stretch", on_click=_clear_all_parts)

        shelf_cols = st.columns(4)
        checked_now: list[str] = []
        for idx, shelf in enumerate(LCSC_SHELVES):
            with shelf_cols[idx]:
                st.markdown(f'<div class="cf-shelf-hdr">{shelf[lang]}</div>', unsafe_allow_html=True)
                for cat in shelf["items"]:
                    if st.checkbox(cat_label(cat, lang), key=f"chk_{cat}"):
                        checked_now.append(cat)

        # PART 3: 5 Simplified Preference Pills + Generate CTA
        st.markdown(f'<div class="cf-sec-lbl" style="margin-top:12px">{t("sec_pref", lang)}</div>', unsafe_allow_html=True)
        pref_c, btn_c = st.columns([4.4, 1.2], vertical_alignment="center")
        with pref_c:
            st.pills(
                "Preference",
                options=list(PRESET_PROFILES.keys()),
                selection_mode="single",
                format_func=lambda k: PRESET_PROFILES[k][lang],
                key="cfg_goal",
                label_visibility="collapsed",
            )
        with btn_c:
            st.button(
                t("parse_btn", lang),
                type="primary",
                width="stretch",
                on_click=_commit_and_generate,
            )

    if len(checked_now) < 2 and not st.session_state.get("req_prompt", "").strip():
        st.warning(t("need_two_modules", lang))

    # Run GA ONLY when committed_cfg changes or user clicks Generate
    cfg = st.session_state["committed_cfg"]
    selected_cats = cfg["cats"]
    preset_key = cfg["goal"] if cfg["goal"] in PRESET_PROFILES else "balanced"
    w_cost, w_power, w_area, w_perf = PRESET_PROFILES[preset_key]["weights"]
    board_w = float(cfg["board_w"])
    board_h = float(cfg["board_h"])
    max_power = float(cfg["max_power"])
    ambient_temp = float(cfg["ambient"])

    constraints = DesignConstraints(
        selected_categories=selected_cats,
        max_budget_hkd=320.0,
        max_power_mw=max_power,
        ambient_temp_c=ambient_temp,
        board_w_mm=board_w,
        board_h_mm=board_h,
        w_cost=float(w_cost),
        w_power=float(w_power),
        w_area=float(w_area),
        w_perf=float(w_perf),
    )

    nn_sig = tuple(sorted(nn_p.items()))
    ga_sig = tuple(sorted(ga_p.items()))
    sig = (tuple(selected_cats), preset_key, board_w, board_h, max_power, ambient_temp, len(df), nn_sig, ga_sig)
    force_run = st.session_state.pop("force_run_ga", False)
    if "synthesis_result" not in st.session_state or st.session_state.get("last_sig") != sig or force_run:
        with st.spinner("Synthesizing..."):
            ga_res = run_ga_selection(
                df, constraints, surrogate,
                pop_size=int(ga_p["pop_size"]),
                generations=int(ga_p["generations"]),
                crossover_rate=float(ga_p["crossover_rate"]),
                mutation_rate=float(ga_p["mutation_rate"]),
                min_diff_ratio=float(ga_p["min_diff_ratio"]),
                seed=int(ga_p["seed"]),
            )
            st.session_state["synthesis_result"] = {"ga_res": ga_res}
            st.session_state["last_sig"] = sig
            st.session_state["active_cand"] = 0
            st.session_state["layout_cache"] = {}
            st.session_state["bom_overrides"] = {}

    ga_res = st.session_state["synthesis_result"]["ga_res"]
    top3 = ga_res["top3"]
    sel_idx = min(st.session_state["active_cand"], len(top3) - 1)
    base_active = top3[sel_idx]
    overrides = st.session_state.get("bom_overrides", {})

    active_bom = [overrides.get(row["category"], row) for row in base_active["bom"]]
    if overrides:
        ov_power = round(sum(r["power_mw"] for r in active_bom), 2)
        ov_area = round(sum(r["area_mm2"] for r in active_bom), 1)
        ov_cost = round(sum(r["price_hkd"] for r in active_bom), 2)
        ov_pred = surrogate.predict(extract_bom_features(active_bom, board_w * board_h, ambient_temp))[0]
        active = {
            **base_active,
            "bom": active_bom,
            "total_cost": ov_cost,
            "total_power": ov_power,
            "total_area": ov_area,
            "thermal_risk": round(float(ov_pred[0]) * 100.0, 1),
            "reliability": round(float(ov_pred[1]) * 100.0, 1),
        }
    else:
        active = base_active

    refdes = assign_refdes(active["bom"])
    nets, schem_notes = build_netlist_and_rules(active["bom"], lang=lang, kb=active_kb)

    disp_costs = [active["total_cost"] if i == sel_idx else c["total_cost"] for i, c in enumerate(top3)]
    min_cand_cost = min(disp_costs)
    cheapest_idx = disp_costs.index(min_cand_cost)
    role_badges = {
        0: {"en": "TOP PICK", "zh_CN": "综合推荐", "zh_TW": "綜合推薦"},
        1: {"en": "LEAN & ECO", "zh_CN": "经济省电", "zh_TW": "經濟省電"},
        2: {"en": "PRO / RELIABILITY", "zh_CN": "高可靠旗舰", "zh_TW": "高可靠旗艦"},
    }

    # ==================== SECTION 01: BOM SELECTION ====================
    st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)
    h1_l, h1_r = st.columns([4.4, 1.15], vertical_alignment="center")
    with h1_l:
        mod_html = f'<span class="cf-badge-mod">{t("bom_modified", lang)}</span>' if overrides else ""
        st.markdown(
            f'<div class="cf-flow-title"><span class="cf-flow-num">01</span>{t("tab1", lang)}{mod_html}</div>',
            unsafe_allow_html=True,
        )
    with h1_r:
        st.download_button(
            t("exp_bom", lang),
            data=build_bom_csv(active["bom"], refdes, lang),
            file_name=f"hardware_bom_opt{sel_idx+1}.csv",
            mime="text/csv",
            use_container_width=True,
            key="dl_bom_csv",
        )
    st.markdown('<div class="cf-flow-rule"></div>', unsafe_allow_html=True)

    card_cols = st.columns(len(top3))
    for i, cand in enumerate(top3):
        with card_cols[i]:
            is_sel = (i == sel_idx)
            disp_c = active if is_sel else cand
            card_cls = "cf-card-active" if is_sel else "cf-card"
            badge_cls = "cf-badge cf-badge-best" if i == 0 else "cf-badge"
            badge_txt = role_badges.get(i, role_badges[0]).get(lang, role_badges[0]["en"])
            cost_rel_txt = relative_cost_label(disp_c["total_cost"], min_cand_cost, i == cheapest_idx, lang)
            st.markdown(
                f"""
                <div class="{card_cls}">
                    <span class="{badge_cls}">{badge_txt}</span>
                    <div class="cf-cost-tier">{cost_rel_txt}</div>
                    <div class="cf-card-grid">
                        <div>{t('metric_power', lang)}<br/><b>{disp_c['total_power']} mW</b></div>
                        <div>{t('metric_area', lang)}<br/><b>{disp_c['total_area']} mm²</b></div>
                        <div>{t('metric_rel', lang)}<br/><b>{disp_c['reliability']}%</b></div>
                        <div>{t('metric_thermal', lang)}<br/><b>{disp_c['thermal_risk']}%</b></div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            btn_lbl = t("picked_btn", lang) if is_sel else t("pick_btn", lang)
            if st.button(btn_lbl, key=f"pick_cand_{i}", width="stretch", type="primary" if is_sel else "secondary"):
                st.session_state["active_cand"] = i
                st.session_state["bom_overrides"] = {}
                st.rerun()

    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
    bom_df = pd.DataFrame(active["bom"]).copy()
    bom_df.insert(0, "RefDes", bom_df["category"].map(lambda c: refdes.get(c, "U?")))
    bom_df["cost_tier"] = bom_df["price_hkd"].map(lambda p: PART_TIER_LABELS[part_cost_tier(p)][lang])
    bom_df["category"] = bom_df["category"].map(lambda c: cat_label(c, lang))
    bom_view = bom_df[[
        "RefDes", "category", "mpn", "manufacturer", "voltage_v", "cost_tier",
        "power_mw", "width_mm", "height_mm", "interface", "perf_score"
    ]].rename(columns={"cost_tier": t("col_cost_tier", lang)})
    st.dataframe(bom_view, width="stretch", hide_index=True)

    bom_cats = [r["category"] for r in active["bom"]]
    sw1, sw2, sw3, sw4 = st.columns([1.4, 2.6, 0.85, 0.85], vertical_alignment="center")
    swap_cat = sw1.selectbox(
        t("swap_cat", lang),
        options=bom_cats,
        format_func=lambda c: cat_label(c, lang),
        key="swap_cat_sel",
        label_visibility="collapsed",
    )
    cand_pool = df[df["category"] == swap_cat].sort_values(["perf_score", "power_mw"], ascending=[False, True])
    pool_records = cand_pool.to_dict(orient="records")
    cur_mpn = next((r["mpn"] for r in active["bom"] if r["category"] == swap_cat), "")
    cur_idx = next((i for i, r in enumerate(pool_records) if r["mpn"] == cur_mpn), 0)
    chosen_alt = sw2.selectbox(
        t("swap_part", lang),
        options=range(len(pool_records)),
        index=cur_idx,
        format_func=lambda idx: f"{pool_records[idx]['mpn']} · {pool_records[idx]['manufacturer']} · {pool_records[idx]['voltage_v']}V · {pool_records[idx]['power_mw']}mW · {PART_TIER_LABELS[part_cost_tier(pool_records[idx]['price_hkd'])][lang]}",
        key=f"swap_part_sel_{swap_cat}",
        label_visibility="collapsed",
    )
    if sw3.button(t("swap_apply", lang), key="btn_swap_apply", width="stretch"):
        st.session_state["bom_overrides"][swap_cat] = pool_records[chosen_alt]
        st.rerun()
    if sw4.button(t("swap_reset", lang), key="btn_swap_reset", width="stretch", disabled=(len(overrides) == 0)):
        st.session_state["bom_overrides"] = {}
        st.rerun()

    # ==================== SECTION 02: SCHEMATIC ARCHITECTURE ====================
    schem_mode_cur = st.session_state.get("schem_mode", "block") or "block"
    if schem_mode_cur == "block":
        svg_html = render_schematic_svg(active["bom"], nets, lang=lang)
        h_svg = max(480, 180 + len(active["bom"]) * 70)
        svg_fname = "system_block_schematic.svg"
    elif schem_mode_cur == "power":
        svg_html = render_power_tree_svg(active["bom"], lang=lang)
        h_svg = max(450, 155 + len(active["bom"]) * 66)
        svg_fname = "power_distribution_tree.svg"
    else:
        svg_html = render_clock_reset_tree_svg(active["bom"], lang=lang)
        h_svg = max(450, 165 + len(active["bom"]) * 64)
        svg_fname = "clock_reset_tree.svg"

    st.markdown("<div style='height:22px'></div>", unsafe_allow_html=True)
    h2_l, h2_r1, h2_r2 = st.columns([3.55, 1.0, 1.05], vertical_alignment="center")
    with h2_l:
        st.markdown(f'<div class="cf-flow-title"><span class="cf-flow-num">02</span>{t("tab2", lang)}</div>', unsafe_allow_html=True)
    with h2_r1:
        st.download_button(
            t("exp_netlist", lang),
            data=build_netlist_csv(nets),
            file_name="hardware_netlist.csv",
            mime="text/csv",
            use_container_width=True,
            key="dl_netlist_csv",
        )
    with h2_r2:
        st.download_button(
            t("exp_svg", lang),
            data=build_svg_bytes(svg_html),
            file_name=svg_fname,
            mime="image/svg+xml",
            use_container_width=True,
            key="dl_schem_svg",
        )
    st.markdown('<div class="cf-flow-rule"></div>', unsafe_allow_html=True)

    st.pills(
        "Architecture View",
        options=["block", "power", "clock"],
        format_func=lambda m: t("schem_view_block", lang) if m == "block" else (t("schem_view_power", lang) if m == "power" else t("schem_view_clock", lang)),
        key="schem_mode",
        label_visibility="collapsed",
    )

    components.html(f'<div style="padding:2px;background:#0A0A0C">{svg_html}</div>', height=h_svg, scrolling=True)

    sc1, sc2 = st.columns([1.05, 1.0])
    with sc1:
        st.markdown(f"###### {t('schem_notes', lang)}")
        for note in schem_notes:
            st.markdown(f'<div class="cf-rule-item">{note}</div>', unsafe_allow_html=True)
    with sc2:
        st.markdown(f"###### {t('netlist_title', lang)}")
        st.dataframe(
            pd.DataFrame(nets)[["net_name", "net_type", "source", "target", "bus", "standard"]],
            width="stretch",
            hide_index=True,
        )

    # ==================== SECTION 03: PCB LAYOUT GUIDANCE ====================
    ov_sig = tuple(sorted((k, v["mpn"]) for k, v in overrides.items()))
    sa_sig = tuple(sorted(sa_p.items()))
    l_key = (sig, sel_idx, ov_sig, board_w, board_h, sa_sig)
    if l_key not in st.session_state["layout_cache"]:
        st.session_state["layout_cache"][l_key] = optimize_pcb_layout_sa(
            active["bom"], nets,
            board_w=board_w, board_h=board_h,
            t0=float(sa_p["t0"]),
            alpha=float(sa_p["alpha"]),
            iterations=int(sa_p["iterations"]),
            channel_mm=float(sa_p["channel_mm"]),
            seed=int(sa_p["seed"]) + sel_idx,
        )
    layout_res = st.session_state["layout_cache"][l_key]
    eff_w = layout_res["board_w"]
    eff_h = layout_res["board_h"]
    layout_rules = generate_layout_guidelines(active["bom"], layout_res, lang=lang, kb=active_kb)

    st.markdown("<div style='height:22px'></div>", unsafe_allow_html=True)
    h3_l, h3_r1, h3_r2 = st.columns([3.55, 1.0, 1.05], vertical_alignment="center")
    with h3_l:
        st.markdown(f'<div class="cf-flow-title"><span class="cf-flow-num">03</span>{t("tab3", lang)}</div>', unsafe_allow_html=True)
    with h3_r1:
        st.download_button(
            t("exp_pnp", lang),
            data=build_pnp_csv(layout_res["best_boxes"], lang),
            file_name="pcb_placement_coords.csv",
            mime="text/csv",
            use_container_width=True,
            key="dl_pnp_csv",
        )
    with h3_r2:
        st.download_button(
            t("exp_rules", lang),
            data=build_layout_rules_txt(layout_rules, layout_res),
            file_name="pcb_layout_guidelines.txt",
            mime="text/plain",
            use_container_width=True,
            key="dl_rules_txt",
        )
    st.markdown('<div class="cf-flow-rule"></div>', unsafe_allow_html=True)

    util_pct = round(active["total_area"] / max(eff_w * eff_h, 1.0) * 100.0, 1)
    k1, k2, k3, k4 = st.columns(4)
    k1.metric(t("kpi_hpwl", lang), f"{layout_res['best_metrics']['hpwl']} mm", delta=f"-{layout_res['hpwl_reduction_pct']}%")
    k2.metric(t("kpi_overlap", lang), f"{layout_res['best_metrics']['overlap']} mm²")
    k3.metric(t("kpi_emi", lang), f"{layout_res['best_metrics']['emi_penalty']}")
    k4.metric(t("kpi_util", lang), f"{util_pct}%")

    leg_items = (
        [("#818CF8", "Digital / Compute"), ("#FB923C", "Power / BMS"), ("#34D399", "Sensor / Analog"), ("#D8B4FE", "RF / Wireless"), ("#FB7185", "Motor / MOSFET"), ("#2DD4BF", "Connector / UI"), ("#CBD5E1", "ESD / Isolation"), ("#F97316", "Power Trace"), ("#38BDF8", "45° Signal Trace")]
        if lang == "en"
        else ([("#818CF8", "数字/计算"), ("#FB923C", "电源/BMS"), ("#34D399", "传感/模拟"), ("#D8B4FE", "射频"), ("#FB7185", "电机/功率"), ("#2DD4BF", "接口/屏幕"), ("#CBD5E1", "防护/隔离"), ("#F97316", "电源粗走线"), ("#38BDF8", "45°信号走线")]
              if lang == "zh_CN"
              else [("#818CF8", "數位/計算"), ("#FB923C", "電源/BMS"), ("#34D399", "感測/類比"), ("#D8B4FE", "射頻"), ("#FB7185", "馬達/功率"), ("#2DD4BF", "介面/螢幕"), ("#CBD5E1", "防護/隔離"), ("#F97316", "電源粗走線"), ("#38BDF8", "45°訊號走線")])
    )
    leg_html = "".join(f'<span><span class="cf-leg-dot" style="background:{c}"></span>{lbl}</span>' for c, lbl in leg_items)
    st.markdown(f'<div class="cf-pcb-legend">{leg_html}</div>', unsafe_allow_html=True)

    vc1, vc2 = st.columns([1.6, 1.0], vertical_alignment="center")
    view_mode = vc1.radio(
        "View",
        options=["opt", "cmp"],
        format_func=lambda m: t("layout_mode_opt", lang) if m == "opt" else t("layout_mode_cmp", lang),
        horizontal=True,
        key="layout_view_mode",
        label_visibility="collapsed",
    )
    show_traces = vc2.toggle(t("layout_show_rats", lang), key="layout_show_rats")

    if view_mode == "opt":
        p_left, p_right = st.columns([2.2, 1.0], vertical_alignment="top")
        with p_left:
            fig_opt = make_eda_pcb_figure(
                layout_res["best_boxes"], nets, eff_w, eff_h,
                f"{t('layout_after', lang)} ({int(eff_w)}×{int(eff_h)} mm)", lang, show_traces=show_traces, height=540,
            )
            st.plotly_chart(fig_opt, use_container_width=True, config={"staticPlot": True, "displayModeBar": False})
        with p_right:
            for b in sorted(layout_res["best_boxes"], key=lambda x: x["refdes"]):
                col_dot = EDA_STROKE.get(b["emi_zone"], "#CBD5E1")
                st.markdown(
                    f'<div style="background:#111115;border:1px solid rgba(255,255,255,0.08);border-left:3px solid {col_dot};border-radius:8px;padding:8px 11px;margin-bottom:6px;font-size:0.80rem;">'
                    f'<b style="color:#FAFAFA">{b["refdes"]}</b> · <span style="color:#A5B4FC;font-weight:600">{b["mpn"][:18]}</span><br/>'
                    f'<span style="color:#8A8F98">{cat_label(b["category"], lang)} · ({b["x"]}, {b["y"]}) mm</span>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
    else:
        lc1, lc2 = st.columns(2)
        with lc1:
            st.plotly_chart(
                make_eda_pcb_figure(layout_res["init_boxes"], nets, eff_w, eff_h, t("layout_before", lang), lang, show_traces=show_traces, height=460),
                use_container_width=True,
                config={"staticPlot": True, "displayModeBar": False},
            )
        with lc2:
            st.plotly_chart(
                make_eda_pcb_figure(layout_res["best_boxes"], nets, eff_w, eff_h, t("layout_after", lang), lang, show_traces=show_traces, height=460),
                use_container_width=True,
                config={"staticPlot": True, "displayModeBar": False},
            )

    st.markdown(f"###### {t('layout_rules', lang)}")
    for rule in layout_rules:
        st.markdown(f'<div class="cf-rule-item">{rule}</div>', unsafe_allow_html=True)

    # ==================== COLLAPSED ALGORITHM CONVERGENCE & INTERACTIVE TUNING PANEL ====================
    st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)
    insp_cur = st.session_state.get("algo_inspect")
    with st.expander(t("algo_expander", lang), expanded=(insp_cur is not None)):
        def _toggle_inspect(which: str):
            st.session_state["algo_inspect"] = None if st.session_state.get("algo_inspect") == which else which

        ac1, ac2, ac3 = st.columns(3)
        with ac1:
            fig_nn = go.Figure()
            fig_nn.add_trace(go.Scatter(y=surrogate.train_losses, mode="lines", name="Train MSE", line=dict(color="#818CF8", width=2)))
            fig_nn.add_trace(go.Scatter(y=surrogate.val_losses, mode="lines", name="Val MSE", line=dict(color="#34D399", width=2, dash="dot")))
            fig_nn.update_layout(
                title=dict(text=t("algo_nn_title", lang), font=dict(size=12.5, color="#EDEDEF")),
                xaxis=dict(title="Epoch", color="#8A8F98", showgrid=True, gridcolor="rgba(255,255,255,0.06)"),
                yaxis=dict(title="MSE", color="#8A8F98", showgrid=True, gridcolor="rgba(255,255,255,0.06)"),
                height=260, margin=dict(l=40, r=12, t=38, b=36),
                plot_bgcolor="#0D0D11", paper_bgcolor="#111115",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(size=10, color="#C9CDD4")),
            )
            st.plotly_chart(fig_nn, use_container_width=True, config={"displayModeBar": False})
            st.button(
                t("algo_btn_nn", lang),
                key="btn_insp_nn",
                type="primary" if insp_cur == "nn" else "secondary",
                width="stretch",
                on_click=_toggle_inspect,
                args=("nn",),
            )
        with ac2:
            fig_ga = go.Figure()
            fig_ga.add_trace(go.Scatter(y=ga_res["obj_history"], mode="lines", name="Best Obj", line=dict(color="#38BDF8", width=2.2)))
            fig_ga.update_layout(
                title=dict(text=f"{t('algo_ga_title', lang)} ({ga_res['runtime_ms']} ms)", font=dict(size=12.5, color="#EDEDEF")),
                xaxis=dict(title="Generation", color="#8A8F98", showgrid=True, gridcolor="rgba(255,255,255,0.06)"),
                yaxis=dict(title="Objective ↓", color="#8A8F98", showgrid=True, gridcolor="rgba(255,255,255,0.06)"),
                height=260, margin=dict(l=40, r=12, t=38, b=36),
                plot_bgcolor="#0D0D11", paper_bgcolor="#111115", showlegend=False,
            )
            st.plotly_chart(fig_ga, use_container_width=True, config={"displayModeBar": False})
            st.button(
                t("algo_btn_ga", lang),
                key="btn_insp_ga",
                type="primary" if insp_cur == "ga" else "secondary",
                width="stretch",
                on_click=_toggle_inspect,
                args=("ga",),
            )
        with ac3:
            fig_sa = go.Figure()
            fig_sa.add_trace(go.Scatter(y=layout_res["energy_hist"], mode="lines", name="Current E", line=dict(color="rgba(251,146,60,0.45)", width=1.4)))
            fig_sa.add_trace(go.Scatter(y=layout_res["best_hist"], mode="lines", name="Best E", line=dict(color="#FB923C", width=2.2)))
            fig_sa.update_layout(
                title=dict(text=t("algo_sa_title", lang), font=dict(size=12.5, color="#EDEDEF")),
                xaxis=dict(title="Iteration", color="#8A8F98", showgrid=True, gridcolor="rgba(255,255,255,0.06)"),
                yaxis=dict(title="Energy ↓", color="#8A8F98", showgrid=True, gridcolor="rgba(255,255,255,0.06)"),
                height=260, margin=dict(l=40, r=12, t=38, b=36),
                plot_bgcolor="#0D0D11", paper_bgcolor="#111115",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(size=10, color="#C9CDD4")),
            )
            st.plotly_chart(fig_sa, use_container_width=True, config={"displayModeBar": False})
            st.button(
                t("algo_btn_sa", lang),
                key="btn_insp_sa",
                type="primary" if insp_cur == "sa" else "secondary",
                width="stretch",
                on_click=_toggle_inspect,
                args=("sa",),
            )

        # ---------- Interactive Hyperparameter Tuning + Live Source Code Inspector ----------
        if insp_cur == "nn":
            st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
            with st.container(border=True):
                p_col, c_col = st.columns([1.0, 1.55], vertical_alignment="top")
                with p_col:
                    st.markdown(f'<div class="cf-sec-lbl">{t("algo_param_hdr", lang)} · MLP Surrogate</div>', unsafe_allow_html=True)
                    m_tr, m_va = st.columns(2)
                    m_tr.metric("Final Train MSE", f"{surrogate.train_losses[-1]:.5f}")
                    m_va.metric("Final Val MSE", f"{surrogate.val_losses[-1]:.5f}")

                    arch_opts = {"16 → 8": (16, 8), "32 → 16": (32, 16), "64 → 32": (64, 32)}
                    cur_arch = next((k for k, v in arch_opts.items() if v == (nn_p["h1"], nn_p["h2"])), "32 → 16")
                    sel_arch = st.selectbox("Hidden Layers (h1 → h2)", list(arch_opts.keys()), index=list(arch_opts.keys()).index(cur_arch), key="ui_nn_arch")
                    sel_epochs = st.slider("Epochs", 20, 200, int(nn_p["epochs"]), step=10, key="ui_nn_epochs")
                    sel_lr = st.slider("Learning Rate (Adam lr)", 0.002, 0.050, float(nn_p["lr"]), step=0.001, format="%.3f", key="ui_nn_lr")
                    sel_bs = st.select_slider("Batch Size", options=[16, 32, 64, 128], value=int(nn_p["batch_size"]), key="ui_nn_bs")
                    sel_seed = st.number_input("Random Seed", min_value=1, max_value=99999, value=int(nn_p["seed"]), step=1, key="ui_nn_seed")

                    b1, b2 = st.columns([1.3, 0.9])
                    if b1.button(t("algo_apply_nn", lang), type="primary", width="stretch", key="apply_nn_btn"):
                        h1_v, h2_v = arch_opts[sel_arch]
                        st.session_state["nn_params"] = {
                            "h1": h1_v, "h2": h2_v, "epochs": int(sel_epochs),
                            "lr": round(float(sel_lr), 4), "batch_size": int(sel_bs), "seed": int(sel_seed),
                        }
                        st.rerun()
                    if b2.button(t("algo_reset_btn", lang), width="stretch", key="reset_nn_btn"):
                        st.session_state["nn_params"] = {"h1": 32, "h2": 16, "epochs": 80, "lr": 0.015, "batch_size": 64, "seed": 5735}
                        st.rerun()
                with c_col:
                    st.markdown(f'<div class="cf-sec-lbl">{t("algo_code_hdr", lang)} · core/nn_surrogate.py</div>', unsafe_allow_html=True)
                    st.code(
                        f"# Active runtime call:\n"
                        f"model = HardwareMLPSurrogate(input_dim=8, h1={nn_p['h1']}, h2={nn_p['h2']}, output_dim=2, seed={nn_p['seed']})\n"
                        f"model.train(epochs={nn_p['epochs']}, lr={nn_p['lr']}, batch_size={nn_p['batch_size']}, seed={nn_p['seed']})",
                        language="python",
                    )
                    st.code(inspect.getsource(HardwareMLPSurrogate.train), language="python")

        elif insp_cur == "ga":
            st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
            with st.container(border=True):
                p_col, c_col = st.columns([1.0, 1.55], vertical_alignment="top")
                with p_col:
                    st.markdown(f'<div class="cf-sec-lbl">{t("algo_param_hdr", lang)} · Genetic Algorithm</div>', unsafe_allow_html=True)
                    m_obj, m_rt = st.columns(2)
                    m_obj.metric("Best Objective", f"{ga_res['best']['objective']:.4f}")
                    m_rt.metric("Runtime", f"{ga_res['runtime_ms']} ms")

                    sel_pop = st.slider("Population Size", 20, 120, int(ga_p["pop_size"]), step=5, key="ui_ga_pop")
                    sel_gen = st.slider("Generations", 20, 150, int(ga_p["generations"]), step=5, key="ui_ga_gen")
                    sel_cr = st.slider("Crossover Rate", 0.50, 0.98, float(ga_p["crossover_rate"]), step=0.02, format="%.2f", key="ui_ga_cr")
                    sel_mr = st.slider("Mutation Rate", 0.02, 0.45, float(ga_p["mutation_rate"]), step=0.02, format="%.2f", key="ui_ga_mr")
                    sel_div = st.slider("Pareto Min Diversity", 0.15, 0.65, float(ga_p["min_diff_ratio"]), step=0.05, format="%.2f", key="ui_ga_div")
                    sel_gseed = st.number_input("Random Seed", min_value=1, max_value=99999, value=int(ga_p["seed"]), step=1, key="ui_ga_seed")

                    b1, b2 = st.columns([1.3, 0.9])
                    if b1.button(t("algo_apply_ga", lang), type="primary", width="stretch", key="apply_ga_btn"):
                        st.session_state["ga_params"] = {
                            "pop_size": int(sel_pop), "generations": int(sel_gen),
                            "crossover_rate": round(float(sel_cr), 2), "mutation_rate": round(float(sel_mr), 2),
                            "min_diff_ratio": round(float(sel_div), 2), "seed": int(sel_gseed),
                        }
                        st.session_state["force_run_ga"] = True
                        st.rerun()
                    if b2.button(t("algo_reset_btn", lang), width="stretch", key="reset_ga_btn"):
                        st.session_state["ga_params"] = {"pop_size": 50, "generations": 55, "crossover_rate": 0.85, "mutation_rate": 0.18, "min_diff_ratio": 0.35, "seed": 5735}
                        st.session_state["force_run_ga"] = True
                        st.rerun()
                with c_col:
                    st.markdown(f'<div class="cf-sec-lbl">{t("algo_code_hdr", lang)} · core/ga_selector.py</div>', unsafe_allow_html=True)
                    st.code(
                        f"# Active runtime call:\n"
                        f"run_ga_selection(df, constraints, surrogate, pop_size={ga_p['pop_size']}, generations={ga_p['generations']},\n"
                        f"                 crossover_rate={ga_p['crossover_rate']}, mutation_rate={ga_p['mutation_rate']}, min_diff_ratio={ga_p['min_diff_ratio']}, seed={ga_p['seed']})",
                        language="python",
                    )
                    st.code(inspect.getsource(run_ga_selection), language="python")

        elif insp_cur == "sa":
            st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
            with st.container(border=True):
                p_col, c_col = st.columns([1.0, 1.55], vertical_alignment="top")
                with p_col:
                    st.markdown(f'<div class="cf-sec-lbl">{t("algo_param_hdr", lang)} · Simulated Annealing</div>', unsafe_allow_html=True)
                    m_en, m_hp = st.columns(2)
                    m_en.metric("Best Energy", f"{layout_res['best_metrics']['energy']:.1f}")
                    m_hp.metric("HPWL Drop", f"-{layout_res['hpwl_reduction_pct']}%")

                    sel_t0 = st.slider("Initial Temp (T0)", 40.0, 300.0, float(sa_p["t0"]), step=10.0, key="ui_sa_t0")
                    sel_alpha = st.slider("Cooling Rate (alpha)", 0.90, 0.99, float(sa_p["alpha"]), step=0.01, format="%.2f", key="ui_sa_alpha")
                    sel_iter = st.slider("Iterations", 80, 500, int(sa_p["iterations"]), step=20, key="ui_sa_iter")
                    sel_ch = st.slider("Routing Channel ch (mm)", 1.5, 4.5, float(sa_p["channel_mm"]), step=0.1, format="%.1f", key="ui_sa_ch")
                    sel_sseed = st.number_input("Random Seed", min_value=1, max_value=99999, value=int(sa_p["seed"]), step=1, key="ui_sa_seed")

                    b1, b2 = st.columns([1.3, 0.9])
                    if b1.button(t("algo_apply_sa", lang), type="primary", width="stretch", key="apply_sa_btn"):
                        st.session_state["sa_params"] = {
                            "t0": round(float(sel_t0), 1), "alpha": round(float(sel_alpha), 2),
                            "iterations": int(sel_iter), "channel_mm": round(float(sel_ch), 1), "seed": int(sel_sseed),
                        }
                        st.session_state["layout_cache"] = {}
                        st.rerun()
                    if b2.button(t("algo_reset_btn", lang), width="stretch", key="reset_sa_btn"):
                        st.session_state["sa_params"] = {"t0": 140.0, "alpha": 0.96, "iterations": 240, "channel_mm": 2.6, "seed": 5735}
                        st.session_state["layout_cache"] = {}
                        st.rerun()
                with c_col:
                    st.markdown(f'<div class="cf-sec-lbl">{t("algo_code_hdr", lang)} · core/sa_layout.py</div>', unsafe_allow_html=True)
                    st.code(
                        f"# Active runtime call:\n"
                        f"optimize_pcb_layout_sa(bom, nets, board_w={int(eff_w)}, board_h={int(eff_h)},\n"
                        f"                       t0={sa_p['t0']}, alpha={sa_p['alpha']}, iterations={sa_p['iterations']}, channel_mm={sa_p['channel_mm']}, seed={sa_p['seed']})",
                        language="python",
                    )
                    st.code(inspect.getsource(optimize_pcb_layout_sa), language="python")

    # ==================== COLLAPSED COMPONENT LIBRARY ====================
    with st.expander(t("tab4", lang), expanded=False):
        r1_c1, r1_c2, r1_c3 = st.columns([2.2, 1.3, 1.2])
        search_q = r1_c1.text_input("Search", placeholder=t("lib_search_ph", lang), key="lib_q", label_visibility="collapsed")
        cat_filter = r1_c2.multiselect(
            t("lib_cat", lang),
            options=list(CATEGORY_LABELS.keys()),
            format_func=lambda c: cat_label(c, lang),
            key="lib_cat_sel",
            placeholder=t("lib_cat", lang),
            label_visibility="collapsed",
        )
        mfr_filter = r1_c3.multiselect(
            t("lib_mfr", lang),
            options=sorted(df["manufacturer"].unique()),
            key="lib_mfr_sel",
            placeholder=t("lib_mfr", lang),
            label_visibility="collapsed",
        )

        r2_c1, r2_c2, r2_c3, r2_c4 = st.columns([1.1, 1.3, 1.3, 1.2])
        volt_filter = r2_c1.multiselect(
            t("lib_volt", lang),
            options=sorted(df["voltage_v"].unique()),
            key="lib_v_sel",
            placeholder=t("lib_volt", lang),
            label_visibility="collapsed",
        )
        bus_keywords = ["I2C", "SPI", "QSPI", "UART", "CAN", "RS485", "USB", "ETH", "PWM", "ADC", "DAC", "WiFi", "BLE", "LoRa", "GNSS", "I2S", "MIPI", "ISO", "BUCK", "LDO", "ESD"]
        bus_filter = r2_c2.multiselect(t("lib_bus", lang), options=bus_keywords, key="lib_bus_sel", placeholder=t("lib_bus", lang), label_visibility="collapsed")

        tier_filter = r2_c3.multiselect(
            t("lib_tier", lang),
            options=["$", "$$", "$$$", "$$$$"],
            format_func=lambda k: PART_TIER_LABELS[k][lang],
            key="lib_tier_sel",
            placeholder=t("lib_tier", lang),
            label_visibility="collapsed",
        )

        pw_min, pw_max = float(df["power_mw"].min()), float(df["power_mw"].max())
        power_rng = r2_c4.slider(t("lib_power", lang), min_value=pw_min, max_value=pw_max, value=(pw_min, pw_max), key="lib_pwr_rng")

        r3_c1, r3_c2, r3_c3 = st.columns([1.5, 1.5, 0.8], vertical_alignment="center")
        sort_options = {
            "cost_asc": "Cost ↑" if lang == "en" else ("成本 ↑" if lang == "zh_CN" else "成本 ↑"),
            "power_asc": "Power ↑" if lang == "en" else ("功耗 ↑" if lang == "zh_CN" else "功耗 ↑"),
            "perf_desc": "Perf ↓" if lang == "en" else ("性能 ↓" if lang == "zh_CN" else "效能 ↓"),
            "area_asc": "Area ↑" if lang == "en" else ("面积 ↑" if lang == "zh_CN" else "面積 ↑"),
        }
        sort_choice = r3_c1.selectbox(t("lib_sort", lang), options=list(sort_options.keys()), format_func=lambda k: sort_options[k], key="lib_sort_sel", label_visibility="collapsed")

        view_df = df
        if "cost_tier" not in view_df.columns:
            view_df = view_df.copy()
            view_df["cost_tier"] = view_df["price_hkd"].map(part_cost_tier)
        if cat_filter:
            view_df = view_df[view_df["category"].isin(cat_filter)]
        if mfr_filter:
            view_df = view_df[view_df["manufacturer"].isin(mfr_filter)]
        if volt_filter:
            view_df = view_df[view_df["voltage_v"].isin(volt_filter)]
        if bus_filter:
            pattern = "|".join(bus_filter)
            view_df = view_df[view_df["interface"].str.contains(pattern, case=False, na=False)]
        if tier_filter:
            view_df = view_df[view_df["cost_tier"].isin(tier_filter)]
        if power_rng[0] > pw_min or power_rng[1] < pw_max:
            view_df = view_df[(view_df["power_mw"] >= power_rng[0]) & (view_df["power_mw"] <= power_rng[1])]
        if search_q.strip():
            q = search_q.strip().lower()
            view_df = view_df[
                view_df["mpn"].str.lower().str.contains(q)
                | view_df["manufacturer"].str.lower().str.contains(q)
                | view_df["interface"].str.lower().str.contains(q)
                | view_df["category"].str.lower().str.contains(q)
            ]

        if sort_choice == "cost_asc":
            view_df = view_df.sort_values("price_hkd", ascending=True)
        elif sort_choice == "power_asc":
            view_df = view_df.sort_values("power_mw", ascending=True)
        elif sort_choice == "perf_desc":
            view_df = view_df.sort_values("perf_score", ascending=False)
        elif sort_choice == "area_asc":
            view_df = view_df.sort_values("area_mm2", ascending=True)

        r3_c2.markdown(f'<span class="cf-count-pill">{len(view_df)} / {len(df)}</span>', unsafe_allow_html=True)
        if r3_c3.button(t("lib_reset", lang), width="stretch"):
            for k in ("lib_q", "lib_cat_sel", "lib_mfr_sel", "lib_v_sel", "lib_bus_sel", "lib_tier_sel", "lib_pwr_rng"):
                st.session_state.pop(k, None)
            st.rerun()

        lib_disp_all = build_library_display_df(df, lang)
        disp_df = lib_disp_all.loc[view_df.index]
        st.dataframe(disp_df, width="stretch", hide_index=True, height=460)

        with st.expander(t("lib_upload_exp", lang), expanded=False):
            up = st.file_uploader("CSV", type=["csv"], label_visibility="collapsed")
            if up is not None:
                try:
                    user_df = pd.read_csv(up)
                    req_cols = {"id", "category", "mpn", "manufacturer", "voltage_v", "price_hkd", "power_mw", "width_mm", "height_mm", "area_mm2", "interface", "emi_zone", "thermal_mw", "emi_emit", "emi_sens", "temp_min_c", "temp_max_c", "perf_score"}
                    if req_cols.issubset(set(user_df.columns)):
                        merged = pd.concat([base_df, user_df], ignore_index=True).drop_duplicates(subset=["mpn"])
                        merged["cost_tier"] = merged["price_hkd"].map(part_cost_tier)
                        st.session_state["custom_df"] = merged
                        st.success(f"+{len(user_df)} ({len(merged)})")
                    else:
                        st.error(f"Missing: {sorted(req_cols - set(user_df.columns))}")
                except Exception as exc:
                    st.error(f"CSV error: {exc}")

    # ==================== COLLAPSED EXTERNAL STANDARDS & ENTERPRISE KNOWLEDGE BASE ====================
    kb_stats = get_kb_stats(active_kb)
    kb_exp_title = (
        f"External Standards & Enterprise Knowledge Base ({kb_stats['present_pdfs']} PDFs · {kb_stats['erc_rules'] + kb_stats['layout_rules'] + kb_stats['enterprise_rules']} Rules)"
        if lang == "en"
        else (
            f"外置国际标准与企业规范知识库（{kb_stats['present_pdfs']} 份官方 PDF · {kb_stats['erc_rules'] + kb_stats['layout_rules'] + kb_stats['enterprise_rules']} 条规则 · 纯本地零 API）"
            if lang == "zh_CN"
            else f"外置國際標準與企業規範知識庫（{kb_stats['present_pdfs']} 份官方 PDF · {kb_stats['erc_rules'] + kb_stats['layout_rules'] + kb_stats['enterprise_rules']} 條規則 · 純本地零 API）"
        )
    )
    with st.expander(kb_exp_title, expanded=False):
        km1, km2, km3, km4 = st.columns(4)
        km1.metric("Official PDFs" if lang == "en" else ("官方标准 PDF" if lang == "zh_CN" else "官方標準 PDF"), f"{kb_stats['present_pdfs']} / {kb_stats['total_docs']}")
        km2.metric("ERC Rules" if lang == "en" else ("ERC 电气规则" if lang == "zh_CN" else "ERC 電氣規則"), f"{kb_stats['erc_rules']}")
        km3.metric("PCB Layout Rules" if lang == "en" else ("PCB 布局规范" if lang == "zh_CN" else "PCB 佈局規範"), f"{kb_stats['layout_rules']}")
        km4.metric("Enterprise Rules" if lang == "en" else ("企业自定义规则" if lang == "zh_CN" else "企業自訂規則"), f"{kb_stats['enterprise_rules']}")

        kb_t1, kb_t2, kb_t3 = st.tabs([
            "Official PDF Library (data/knowledge/)" if lang == "en" else ("官方标准 PDF 文档库" if lang == "zh_CN" else "官方標準 PDF 文件庫"),
            "External Rulebook (standards_kb.json)" if lang == "en" else ("外置规则库明细 (JSON)" if lang == "zh_CN" else "外置規則庫明細 (JSON)"),
            "Enterprise Custom Rules Upload" if lang == "en" else ("导入企业自定义规范" if lang == "zh_CN" else "匯入企業自訂規範"),
        ])

        with kb_t1:
            docs_list = active_kb.get("documents", [])
            domains = sorted({d.get("domain", "Other") for d in docs_list})
            kf1, kf2 = st.columns([1.4, 2.2])
            sel_doms = kf1.multiselect(
                "Domain",
                options=domains,
                placeholder="Filter by domain" if lang == "en" else ("按领域筛选" if lang == "zh_CN" else "按領域篩選"),
                key="kb_dom_filter",
                label_visibility="collapsed",
            )
            kb_q = kf2.text_input(
                "Search PDF",
                placeholder="Search standard code, issuer, or title (e.g., IEC 61000, TI, ST, CAN)..." if lang == "en" else ("搜索标准编号、厂商或标题（如 IEC 61000、TI、ST、CAN）..." if lang == "zh_CN" else "搜尋標準編號、廠商或標題（如 IEC 61000、TI、ST、CAN）..."),
                key="kb_doc_q",
                label_visibility="collapsed",
            )
            filt_docs = docs_list
            if sel_doms:
                filt_docs = [d for d in filt_docs if d.get("domain") in sel_doms]
            if kb_q.strip():
                q_low = kb_q.strip().lower()
                filt_docs = [
                    d for d in filt_docs
                    if q_low in str(d.get("code", "")).lower()
                    or q_low in str(d.get("title", "")).lower()
                    or q_low in str(d.get("issuer", "")).lower()
                    or q_low in str(d.get("domain", "")).lower()
                ]
            docs_df = pd.DataFrame([
                {
                    "Code": d.get("code", ""),
                    "Domain": d.get("domain", ""),
                    "Issuer": d.get("issuer", ""),
                    "Title": d.get("title", ""),
                    "Size (KB)": d.get("size_kb", 0.0),
                    "Status": "Local PDF" if d.get("exists_on_disk") else "Reference",
                }
                for d in filt_docs
            ])
            st.dataframe(docs_df, width="stretch", hide_index=True, height=340)

            avail_pdfs = [d for d in filt_docs if d.get("exists_on_disk")]
            if avail_pdfs:
                dl_c1, dl_c2 = st.columns([3.0, 1.2], vertical_alignment="center")
                pick_idx = dl_c1.selectbox(
                    "Select PDF",
                    options=range(len(avail_pdfs)),
                    format_func=lambda idx: f"{avail_pdfs[idx]['code']} — {avail_pdfs[idx]['title']} ({avail_pdfs[idx]['size_kb']} KB)",
                    key="kb_pdf_pick",
                    label_visibility="collapsed",
                )
                chosen_doc = avail_pdfs[pick_idx]
                chosen_id = chosen_doc.get("doc_id") or chosen_doc["abs_path"]
                if st.session_state.get("kb_pdf_ready_id") == chosen_id:
                    dl_c2.download_button(
                        "Download PDF" if lang == "en" else ("下载选中 PDF" if lang == "zh_CN" else "下載選中 PDF"),
                        data=read_file_bytes(chosen_doc["abs_path"]),
                        file_name=os.path.basename(chosen_doc["abs_path"]),
                        mime="application/pdf",
                        use_container_width=True,
                        key="btn_dl_kb_pdf",
                    )
                else:
                    if dl_c2.button(
                        "Prepare PDF" if lang == "en" else ("准备下载 PDF" if lang == "zh_CN" else "準備下載 PDF"),
                        use_container_width=True,
                        key="btn_prep_kb_pdf",
                    ):
                        st.session_state["kb_pdf_ready_id"] = chosen_id
                        st.rerun()

        with kb_t2:
            rule_rows = []
            for r in active_kb.get("erc_rules", []):
                rule_rows.append({
                    "Rule ID": r.get("rule_id", ""),
                    "Type": "ERC",
                    "Source": r.get("source", "international_standard"),
                    "Standard Ref": r.get("standard_ref", ""),
                    "Linked PDFs": ", ".join(r.get("source_doc_ids", [])),
                    "Enabled": r.get("enabled", True),
                })
            for r in active_kb.get("layout_rules", {}).get("category_rules", []):
                rule_rows.append({
                    "Rule ID": r.get("rule_id", ""),
                    "Type": "PCB Layout",
                    "Source": "international_standard",
                    "Standard Ref": ", ".join(r.get("categories", [])),
                    "Linked PDFs": ", ".join(r.get("source_doc_ids", [])),
                    "Enabled": True,
                })
            for r in active_kb.get("enterprise_custom_rules", []):
                rule_rows.append({
                    "Rule ID": r.get("rule_id", ""),
                    "Type": f"Enterprise ({r.get('scope', 'erc').upper()})",
                    "Source": "enterprise_policy",
                    "Standard Ref": r.get("standard_ref", ""),
                    "Linked PDFs": ", ".join(r.get("source_doc_ids", [])),
                    "Enabled": r.get("enabled", True),
                })
            st.dataframe(pd.DataFrame(rule_rows), width="stretch", hide_index=True, height=320)
            kb_json_bytes = read_file_bytes(DEFAULT_KB_PATH)
            st.download_button(
                "Download standards_kb.json" if lang == "en" else ("下载外置规则库 standards_kb.json" if lang == "zh_CN" else "下載外置規則庫 standards_kb.json"),
                data=kb_json_bytes,
                file_name="standards_kb.json",
                mime="application/json",
                key="btn_dl_kb_json",
            )

        with kb_t3:
            st.caption(
                "Upload a custom enterprise JSON file to append or override ERC / PCB Layout rules locally (zero external APIs required)."
                if lang == "en"
                else (
                    "上传企业自定义 JSON 规则文件即可本地热合并 ERC 与 PCB 布局规范（纯本地运行，无需任何外部 API）。"
                    if lang == "zh_CN"
                    else "上傳企業自訂 JSON 規則檔案即可本地熱合併 ERC 與 PCB 佈局規範（純本地執行，無需任何外部 API）。"
                )
            )
            u_c1, u_c2 = st.columns([3.0, 1.0], vertical_alignment="center")
            up_kb = u_c1.file_uploader("Enterprise JSON", type=["json"], key="kb_json_uploader", label_visibility="collapsed")
            if up_kb is not None:
                try:
                    parsed_custom = json.loads(up_kb.read().decode("utf-8"))
                    if isinstance(parsed_custom, dict):
                        st.session_state["custom_kb"] = parsed_custom
                        st.success("Custom enterprise rules merged!" if lang == "en" else ("企业自定义规则已实时合并生效！" if lang == "zh_CN" else "企業自訂規則已即時合併生效！"))
                    else:
                        st.error("JSON root must be an object.")
                except Exception as exc:
                    st.error(f"JSON parse error: {exc}")
            if u_c2.button(
                "Reset KB" if lang == "en" else ("恢复默认知识库" if lang == "zh_CN" else "恢復預設知識庫"),
                width="stretch",
                disabled=(st.session_state.get("custom_kb") is None),
                key="btn_reset_kb",
            ):
                st.session_state["custom_kb"] = None
                st.rerun()


if __name__ == "__main__":
    main()
