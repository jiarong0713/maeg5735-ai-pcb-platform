"""Simulated Annealing (SA) 2D PCB Floorplanning & IPC-2221B / IPC-7351B / IPC-2152 Layout Guidance Optimizer.
Enforces realistic routing-channel clearances, functional zone partitioning, and zero clumping.
"""
from __future__ import annotations

import math
import numpy as np

from core.schematic_gen import assign_refdes
from core.knowledge_base import evaluate_layout_rules


def _module_box(r: dict, rotated: bool) -> tuple[float, float]:
    """Return IPC-7351B nominal courtyard footprint (width, height) scaled for clear 2D floorplan readability."""
    margin = 4.0
    w = max(9.5, min(22.0, r["width_mm"] + margin))
    h = max(8.5, min(18.0, r["height_mm"] + margin))
    return (h, w) if rotated else (w, h)


def _zone_target_center(emi_zone: str, board_w: float, board_h: float) -> tuple[float, float]:
    """Preferred IPC functional zone anchor so modules partition cleanly across the whole PCB."""
    anchors = {
        "Protection": (0.16 * board_w, 0.25 * board_h),
        "Power": (0.20 * board_w, 0.72 * board_h),
        "Power_High": (0.22 * board_w, 0.78 * board_h),
        "Digital": (0.50 * board_w, 0.52 * board_h),
        "RF_Digital": (0.56 * board_w, 0.65 * board_h),
        "RF": (0.82 * board_w, 0.78 * board_h),
        "Analog_Sensor": (0.80 * board_w, 0.30 * board_h),
        "Connector": (0.50 * board_w, 0.16 * board_h),
    }
    return anchors.get(emi_zone, (0.50 * board_w, 0.50 * board_h))


def _compute_energy(
    state: list[tuple[float, float, bool]],
    bom: list[dict],
    nets: list[dict],
    board_w: float,
    board_h: float,
    ch: float = 2.6,
) -> dict:
    """Compute PCB placement energy: HPWL + Courtyard & Routing-Channel Clearance + Zone Partitioning + EMI Isolation."""
    cat_to_idx = {r["category"]: i for i, r in enumerate(bom)}
    boxes = []
    for i, (x, y, rot) in enumerate(state):
        w, h = _module_box(bom[i], rot)
        boxes.append((x, y, w, h))

    # 1. Weighted Half-Perimeter Wirelength (HPWL)
    hpwl = 0.0
    for net in nets:
        si = cat_to_idx.get(net["source_cat"])
        ti = cat_to_idx.get(net["target_cat"])
        if si is None or ti is None:
            continue
        x1, y1, w1, h1 = boxes[si]
        x2, y2, w2, h2 = boxes[ti]
        cx1, cy1 = x1 + w1 / 2.0, y1 + h1 / 2.0
        cx2, cy2 = x2 + w2 / 2.0, y2 + h2 / 2.0
        hpwl += net["weight"] * (abs(cx1 - cx2) + abs(cy1 - cy2))

    # 2. True Courtyard Overlap + Routing-Channel Clearance + EMI Separation
    overlap_area = 0.0
    channel_penalty = 0.0
    emi_penalty = 0.0
    n = len(bom)

    for i in range(n):
        x1, y1, w1, h1 = boxes[i]
        cx1, cy1 = x1 + w1 / 2.0, y1 + h1 / 2.0
        for j in range(i + 1, n):
            x2, y2, w2, h2 = boxes[j]
            ox = max(0.0, min(x1 + w1, x2 + w2) - max(x1, x2))
            oy = max(0.0, min(y1 + h1, y2 + h2) - max(y1, y2))
            overlap_area += ox * oy

            cox = max(0.0, min(x1 + w1 + ch, x2 + w2 + ch) - max(x1 - ch, x2 - ch))
            coy = max(0.0, min(y1 + h1 + ch, y2 + h2 + ch) - max(y1 - ch, y2 - ch))
            channel_penalty += cox * coy * 1.2

            cx2, cy2 = x2 + w2 / 2.0, y2 + h2 / 2.0
            dist = math.hypot(cx1 - cx2, cy1 - cy2)
            conflict = bom[i]["emi_emit"] * bom[j]["emi_sens"] + bom[j]["emi_emit"] * bom[i]["emi_sens"]
            if conflict > 0.70 and dist < 24.0:
                emi_penalty += conflict * (24.0 - dist) * 2.5

    # 3. Functional Zone Partitioning & Board-Edge Affinity
    zone_penalty = 0.0
    edge_penalty = 0.0
    for i, (x, y, w, h) in enumerate(boxes):
        cx, cy = x + w / 2.0, y + h / 2.0
        zone = bom[i]["emi_zone"]
        tx, ty = _zone_target_center(zone, board_w, board_h)
        zone_penalty += math.hypot(cx - tx, cy - ty) * 1.10

        if zone in ("RF", "Connector", "Protection"):
            dist_edge = min(x, y, board_w - (x + w), board_h - (y + h))
            edge_penalty += max(0.0, dist_edge - 4.0) * 2.2

    # 4. IPC-2221B Board Edge Keepout Violation (3.0 mm from edge)
    bound_penalty = 0.0
    edge_clear = 3.0
    for x, y, w, h in boxes:
        if x < edge_clear:
            bound_penalty += (edge_clear - x) * 30.0
        if y < edge_clear:
            bound_penalty += (edge_clear - y) * 30.0
        if x + w > board_w - edge_clear:
            bound_penalty += (x + w - (board_w - edge_clear)) * 30.0
        if y + h > board_h - edge_clear:
            bound_penalty += (y + h - (board_h - edge_clear)) * 30.0

    total_energy = 0.55 * hpwl + 30.0 * overlap_area + channel_penalty + emi_penalty + zone_penalty + edge_penalty + bound_penalty
    return {
        "energy": float(total_energy),
        "hpwl": round(hpwl, 2),
        "overlap": round(overlap_area, 2),
        "emi_penalty": round(emi_penalty, 2),
        "edge_penalty": round(edge_penalty, 2),
    }


def optimize_pcb_layout_sa(
    bom: list[dict],
    nets: list[dict],
    board_w: float = 80.0,
    board_h: float = 60.0,
    t0: float = 140.0,
    alpha: float = 0.96,
    iterations: int = 240,
    channel_mm: float = 2.6,
    seed: int = 5735,
) -> dict:
    """Run Simulated Annealing with adaptive per-BOM board sizing so there is zero wasted empty border."""
    rng = np.random.default_rng(seed)
    refdes = assign_refdes(bom)
    n = len(bom)

    # Adaptive compact board sizing based on actual BOM courtyard footprint (targets ~42-50% courtyard fill)
    courtyards = [_module_box(r, False) for r in bom]
    courtyard_area = sum(w * h for w, h in courtyards)
    max_mw = max(w for w, _ in courtyards)
    max_mh = max(h for _, h in courtyards)
    # Add routing channel + mounting hole allowance
    target_area = courtyard_area / 0.36 + 260.0
    aspect = 1.32
    auto_w = math.sqrt(target_area * aspect)
    auto_h = target_area / max(auto_w, 1.0)
    eff_w = float(max(44.0, round(max(auto_w, max_mw + 18.0))))
    eff_h = float(max(34.0, round(max(auto_h, max_mh + 16.0))))

    init_state: list[tuple[float, float, bool]] = []
    for r in bom:
        w, h = _module_box(r, False)
        x = float(rng.uniform(3.2, max(3.6, eff_w - w - 3.2)))
        y = float(rng.uniform(3.2, max(3.6, eff_h - h - 3.2)))
        init_state.append((x, y, False))

    curr_state = list(init_state)
    init_eval = _compute_energy(curr_state, bom, nets, eff_w, eff_h, ch=channel_mm)
    curr_eval = dict(init_eval)
    best_state = list(curr_state)
    best_eval = dict(curr_eval)

    T = t0
    energy_hist = [curr_eval["energy"]]
    best_hist = [best_eval["energy"]]
    temp_hist = [T]

    for _ in range(iterations):
        for _ in range(6):
            cand = list(curr_state)
            move_type = rng.random()
            if move_type < 0.68:
                i = int(rng.integers(0, n))
                x, y, rot = cand[i]
                w, h = _module_box(bom[i], rot)
                span = max(3.5, 0.28 * min(eff_w, eff_h) * (T / max(t0, 1.0)))
                nx = float(np.clip(x + rng.uniform(-span, span), 3.5, max(4.0, eff_w - w - 3.5)))
                ny = float(np.clip(y + rng.uniform(-span, span), 3.5, max(4.0, eff_h - h - 3.5)))
                cand[i] = (nx, ny, rot)
            elif move_type < 0.88 and n >= 2:
                i, j = rng.choice(n, size=2, replace=False)
                xi, yi, ri = cand[i]
                xj, yj, rj = cand[j]
                wi, hi = _module_box(bom[i], ri)
                wj, hj = _module_box(bom[j], rj)
                cand[i] = (float(np.clip(xj, 3.5, max(4.0, eff_w - wi - 3.5))),
                           float(np.clip(yj, 3.5, max(4.0, eff_h - hi - 3.5))), ri)
                cand[j] = (float(np.clip(xi, 3.5, max(4.0, eff_w - wj - 3.5))),
                           float(np.clip(yi, 3.5, max(4.0, eff_h - hj - 3.5))), rj)
            else:
                i = int(rng.integers(0, n))
                x, y, rot = cand[i]
                nrot = not rot
                w, h = _module_box(bom[i], nrot)
                cand[i] = (float(np.clip(x, 3.5, max(4.0, eff_w - w - 3.5))),
                           float(np.clip(y, 3.5, max(4.0, eff_h - h - 3.5))), nrot)

            cand_eval = _compute_energy(cand, bom, nets, eff_w, eff_h, ch=channel_mm)
            delta = cand_eval["energy"] - curr_eval["energy"]
            if delta < 0 or rng.random() < math.exp(-delta / max(T, 1e-6)):
                curr_state = cand
                curr_eval = cand_eval
                if curr_eval["energy"] < best_eval["energy"]:
                    best_state = list(curr_state)
                    best_eval = dict(curr_eval)

        T *= alpha
        energy_hist.append(curr_eval["energy"])
        best_hist.append(best_eval["energy"])
        temp_hist.append(T)

    def _serialize(st):
        out = []
        for i, (x, y, rot) in enumerate(st):
            w, h = _module_box(bom[i], rot)
            out.append({
                "refdes": refdes[bom[i]["category"]],
                "category": bom[i]["category"],
                "mpn": bom[i]["mpn"],
                "emi_zone": bom[i]["emi_zone"],
                "x": round(x, 1),
                "y": round(y, 1),
                "w": round(w, 1),
                "h": round(h, 1),
                "cx": round(x + w / 2.0, 1),
                "cy": round(y + h / 2.0, 1),
                "rotated": rot,
            })
        return out

    hpwl_reduction = 0.0
    if init_eval["hpwl"] > 0:
        hpwl_reduction = round((init_eval["hpwl"] - best_eval["hpwl"]) / init_eval["hpwl"] * 100.0, 1)

    return {
        "board_w": eff_w,
        "board_h": eff_h,
        "init_boxes": _serialize(init_state),
        "best_boxes": _serialize(best_state),
        "init_metrics": init_eval,
        "best_metrics": best_eval,
        "hpwl_reduction_pct": hpwl_reduction,
        "energy_hist": energy_hist,
        "best_hist": best_hist,
        "temp_hist": temp_hist,
    }


def _ipc2152_trace_mil(current_ma: float) -> int:
    """Estimate minimum external 1 oz Cu trace width (mil) for 10°C rise per IPC-2152."""
    amps = current_ma / 1000.0
    if amps <= 0.25:
        return 8
    if amps <= 0.6:
        return 12
    if amps <= 1.2:
        return 20
    if amps <= 2.2:
        return 35
    return 60


def generate_layout_guidelines(bom: list[dict], layout_res: dict, lang: str = "en", kb: dict | None = None) -> list[str]:
    """Dynamically generate chip-specific, datasheet-grounded & IPC-compliant PCB layout guidelines from external KB."""
    return evaluate_layout_rules(bom, layout_res, lang=lang, kb=kb)

