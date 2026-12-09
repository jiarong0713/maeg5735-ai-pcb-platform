"""IEC 60617 / IEEE Std 315 / IPC-2612 Compliant System Schematic Block Diagram & Official Protocol ERC Engine."""
from __future__ import annotations

import html
from core.i18n import cat_label, t
from core.knowledge_base import evaluate_erc_rules


# Standard Reference Designator Prefixes per IEC 81346 / IEEE Std 315 / IPC-2612
REFDES_PREFIX = {
    "MCU": "U",
    "FPGA_SoC": "U",
    "DSP_AI": "U",
    "Memory_Flash": "U",
    "Memory_RAM": "U",
    "Clock_Timing": "Y",
    "DCDC_BuckBoost": "U",
    "LDO_Regulator": "U",
    "PMIC_BMS": "U",
    "Power_MOSFET": "Q",
    "ESD_TVS": "D",
    "Digital_Isolator": "U",
    "IMU_Motion": "U",
    "Env_Sensor": "U",
    "ADC_DAC": "U",
    "OpAmp_AFE": "U",
    "Motor_Driver": "U",
    "Relay_Switch": "K",
    "RF_WiFi_BLE": "U",
    "RF_LPWAN_GNSS": "U",
    "Industrial_Bus": "U",
    "USB_Ethernet": "U",
    "Audio_Video": "U",
    "Display_HMI": "J",
}

ZONE_ACCENTS = {
    "Power": ("#FFF7ED", "#C2410C", "#EA580C"),
    "Power_High": ("#FEF2F2", "#B91C1C", "#DC2626"),
    "Digital": ("#EFF6FF", "#1D4ED8", "#2563EB"),
    "RF_Digital": ("#EEF2FF", "#4338CA", "#4F46E5"),
    "RF": ("#FAF5FF", "#7E22CE", "#9333EA"),
    "Analog_Sensor": ("#F0FDF4", "#15803D", "#16A34A"),
    "Protection": ("#F8FAFC", "#334155", "#475569"),
    "Connector": ("#ECFEFF", "#0E7490", "#0891B2"),
}


def assign_refdes(bom: list[dict]) -> dict[str, str]:
    """Assign IEEE 315 / IEC 81346 standard reference designators (U1, U2, D1, J1, K1, Q1, Y1...)."""
    counters = {"U": 0, "D": 0, "J": 0, "K": 0, "Q": 0, "Y": 0}
    mapping: dict[str, str] = {}
    priority = {"MCU": 0, "FPGA_SoC": 0, "DSP_AI": 0, "DCDC_BuckBoost": 1, "LDO_Regulator": 2, "PMIC_BMS": 3}
    ordered = sorted(bom, key=lambda r: priority.get(r["category"], 10))
    for r in ordered:
        prefix = REFDES_PREFIX.get(r["category"], "U")
        counters[prefix] = counters.get(prefix, 0) + 1
        mapping[r["category"]] = f"{prefix}{counters[prefix]}"
    return mapping


def build_netlist_and_rules(bom: list[dict], lang: str = "en", kb: dict | None = None) -> tuple[list[dict], list[str]]:
    """Build standard power/signal netlist and evaluate externalized ERC & enterprise rules."""
    refdes = assign_refdes(bom)
    by_cat = {r["category"]: r for r in bom}
    nets: list[dict] = []

    mcu = by_cat.get("MCU") or by_cat.get("FPGA_SoC") or by_cat.get("DSP_AI")
    pwr = by_cat.get("DCDC_BuckBoost") or by_cat.get("LDO_Regulator") or by_cat.get("PMIC_BMS")
    prot = by_cat.get("ESD_TVS")

    # 1. Power Rails
    if pwr:
        for r in bom:
            if r["id"] == pwr["id"]:
                continue
            rail = f"+{r['voltage_v']}V_VDD"
            nets.append({
                "net_name": rail,
                "net_type": "Power",
                "source": f"{refdes[pwr['category']]} ({pwr['mpn']})",
                "target": f"{refdes[r['category']]} ({r['mpn']})",
                "source_cat": pwr["category"],
                "target_cat": r["category"],
                "bus": f"+{r['voltage_v']}V",
                "standard": "IPC-2221B / TI SLVA157",
                "weight": 2.2,
            })
        if prot:
            nets.append({
                "net_name": "VIN_ESD_PROT",
                "net_type": "Power",
                "source": f"{refdes[prot['category']]} ({prot['mpn']})",
                "target": f"{refdes[pwr['category']]} ({pwr['mpn']})",
                "source_cat": prot["category"],
                "target_cat": pwr["category"],
                "bus": "VIN/TVS",
                "standard": "IEC 61000-4-2",
                "weight": 2.5,
            })

    # 2. Signal Buses
    hub = mcu if mcu else bom[0]
    for r in bom:
        if r["id"] == hub["id"] or r["category"] in ("DCDC_BuckBoost", "LDO_Regulator"):
            continue
        iface_raw = r["interface"]
        iface = iface_raw.split("/")[0]
        if r["category"] == "ESD_TVS":
            bus_label, std, w = "ESD_CLAMP", "IEC 61000-4-2", 1.6
        elif "I2C" in iface_raw:
            bus_label, std, w = "I2C (SDA/SCL)", "NXP UM10204", 2.0
        elif "SPI" in iface_raw:
            bus_label, std, w = "SPI (4-Wire)", "Motorola/TI SPI", 2.1
        elif "CAN" in iface_raw:
            bus_label, std, w = "CAN_H / CAN_L", "ISO 11898-2", 2.2
        elif "RS485" in iface_raw:
            bus_label, std, w = "RS485 (A/B)", "TIA/EIA-485-A", 2.1
        elif "USB" in iface_raw:
            bus_label, std, w = "USB (D+/D-)", "USB-IF 2.0", 2.2
        elif "PWM" in iface_raw:
            bus_label, std, w = "PWM_GATE", "TI SLVA773", 2.4
        elif "ADC" in iface_raw:
            bus_label, std, w = "AIN_SENSE", "ADI MT-031", 2.0
        else:
            bus_label, std, w = iface, "IEEE 315", 1.6

        nets.append({
            "net_name": f"{bus_label.split(' ')[0]}_{refdes[r['category']]}",
            "net_type": "Signal",
            "source": f"{refdes[hub['category']]} ({hub['mpn']})",
            "target": f"{refdes[r['category']]} ({r['mpn']})",
            "source_cat": hub["category"],
            "target_cat": r["category"],
            "bus": bus_label.split(" ")[0],
            "standard": std,
            "weight": w,
        })

    # 3. Externalized International Standards & Enterprise ERC Knowledge Base
    notes = evaluate_erc_rules(bom, lang=lang, kb=kb)
    return nets, notes


def _signal_bus_color(bus: str) -> tuple[str, str]:
    """Return distinct high-contrast (stroke_hex, marker_id) per protocol so lines are unmistakably clear."""
    b = bus.upper()
    if "I2C" in b:
        return "#2563EB", "arrI2C"      # Royal Blue
    if "SPI" in b or "QSPI" in b:
        return "#059669", "arrSPI"      # Emerald Green
    if "UART" in b or "BLE" in b or "WIFI" in b or "LORA" in b or "GNSS" in b:
        return "#7C3AED", "arrUART"     # Vivid Violet
    if "USB" in b or "ETH" in b:
        return "#0891B2", "arrUSB"      # Teal Cyan
    if "I2S" in b or "MIPI" in b or "DVP" in b or "AUDIO" in b:
        return "#DB2777", "arrAV"       # Magenta Rose
    if "CAN" in b or "RS485" in b or "PWM" in b:
        return "#D97706", "arrIND"      # Amber Gold
    if "ESD" in b or "TVS" in b or "ISO" in b:
        return "#475569", "arrESD"      # Slate Gray
    return "#0F766E", "arrGEN"          # Deep Teal


def render_schematic_svg(bom: list[dict], nets: list[dict], lang: str = "en") -> str:
    """Render a clean, non-overlapping IEC 60617 / IEEE 315 Schematic with consolidated power trunk & color-coded buses."""
    refdes = assign_refdes(bom)
    left_cats = {"DCDC_BuckBoost", "LDO_Regulator", "PMIC_BMS", "ESD_TVS", "Digital_Isolator"}
    center_cats = {"MCU", "FPGA_SoC", "DSP_AI", "Memory_Flash", "Memory_RAM", "Clock_Timing"}

    left_nodes = [r for r in bom if r["category"] in left_cats]
    center_nodes = [r for r in bom if r["category"] in center_cats]
    right_nodes = [r for r in bom if r["category"] not in left_cats and r["category"] not in center_cats]

    if not center_nodes and right_nodes:
        center_nodes = [right_nodes.pop(0)]

    box_w, box_h = 228, 86
    col_x = {"left": 56, "center": 418, "right": 826}
    max_rows = max(len(left_nodes), len(center_nodes), len(right_nodes), 1)
    svg_w = 1110
    svg_h = max(510, 195 + max_rows * 124)

    coords: dict[str, tuple[float, float]] = {}

    def place_column(nodes: list[dict], x: float):
        n = len(nodes)
        if n == 0:
            return
        usable_h = svg_h - 170
        total_h = n * box_h + (n - 1) * 38
        start_y = 84.0 + max(0.0, (usable_h - total_h) / 2.0)
        for idx, r in enumerate(nodes):
            coords[r["category"]] = (x, start_y + idx * (box_h + 38))

    place_column(left_nodes, col_x["left"])
    place_column(center_nodes, col_x["center"])
    place_column(right_nodes, col_x["right"])

    c1_hdr = html.escape(t("schem_col_pwr", lang))
    c2_hdr = html.escape(t("schem_col_mcu", lang))
    c3_hdr = html.escape(t("schem_col_periph", lang))
    fx0, fy0, fx1, fy1 = 24, 24, svg_w - 24, svg_h - 24

    markers_spec = [
        ("arrPwr", "#DC2626"),
        ("arrI2C", "#2563EB"),
        ("arrSPI", "#059669"),
        ("arrUART", "#7C3AED"),
        ("arrUSB", "#0891B2"),
        ("arrAV", "#DB2777"),
        ("arrIND", "#D97706"),
        ("arrESD", "#475569"),
        ("arrGEN", "#0F766E"),
    ]
    marker_defs = "".join(
        f'<marker id="{mid}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
        f'<path d="M 0 1 L 10 5 L 0 9 z" fill="{col}"/></marker>'
        for mid, col in markers_spec
    )

    svg_parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {svg_w} {svg_h}" '
        f'style="width:100%;height:auto;background:#FFFFFF;border:1px solid #CBD5E1;border-radius:10px;font-family:-apple-system,BlinkMacSystemFont,Inter,Segoe UI,PingFang SC,Microsoft JhengHei,sans-serif;">',
        '<defs>'
        '<pattern id="engGrid" width="20" height="20" patternUnits="userSpaceOnUse">'
        '<path d="M 20 0 L 0 0 0 20" fill="none" stroke="#E2E8F0" stroke-width="0.6"/></pattern>'
        f'{marker_defs}'
        '</defs>',
        f'<rect x="{fx0}" y="{fy0}" width="{fx1-fx0}" height="{fy1-fy0}" fill="url(#engGrid)"/>',
        f'<rect x="6" y="6" width="{svg_w-12}" height="{svg_h-12}" fill="none" stroke="#334155" stroke-width="1.2"/>',
        f'<rect x="{fx0}" y="{fy0}" width="{fx1-fx0}" height="{fy1-fy0}" fill="none" stroke="#0F172A" stroke-width="1.8"/>',
    ]

    # IEC 61082-1 zone grid indices
    for idx, num in enumerate(["1", "2", "3", "4", "5", "6"]):
        zx = fx0 + (fx1 - fx0) * (idx + 0.5) / 6.0
        svg_parts.append(f'<text x="{zx:.1f}" y="19" text-anchor="middle" font-size="10" font-weight="600" fill="#475569">{num}</text>')
        svg_parts.append(f'<text x="{zx:.1f}" y="{svg_h-10}" text-anchor="middle" font-size="10" font-weight="600" fill="#475569">{num}</text>')
        if idx > 0:
            tx_line = fx0 + (fx1 - fx0) * idx / 6.0
            svg_parts.append(f'<line x1="{tx_line:.1f}" y1="6" x2="{tx_line:.1f}" y2="{fy0}" stroke="#334155" stroke-width="0.9"/>')
            svg_parts.append(f'<line x1="{tx_line:.1f}" y1="{fy1}" x2="{tx_line:.1f}" y2="{svg_h-6}" stroke="#334155" stroke-width="0.9"/>')

    for idx, ltr in enumerate(["A", "B", "C", "D"]):
        zy = fy0 + (fy1 - fy0) * (idx + 0.5) / 4.0
        svg_parts.append(f'<text x="15" y="{zy+3:.1f}" text-anchor="middle" font-size="10" font-weight="600" fill="#475569">{ltr}</text>')
        svg_parts.append(f'<text x="{svg_w-15}" y="{zy+3:.1f}" text-anchor="middle" font-size="10" font-weight="600" fill="#475569">{ltr}</text>')
        if idx > 0:
            ty_line = fy0 + (fy1 - fy0) * idx / 4.0
            svg_parts.append(f'<line x1="6" y1="{ty_line:.1f}" x2="{fx0}" y2="{ty_line:.1f}" stroke="#334155" stroke-width="0.9"/>')
            svg_parts.append(f'<line x1="{fx1}" y1="{ty_line:.1f}" x2="{svg_w-6}" y2="{ty_line:.1f}" stroke="#334155" stroke-width="0.9"/>')

    # Column banners
    svg_parts.extend([
        f'<text x="{col_x["left"] + box_w/2}" y="46" text-anchor="middle" font-size="11.5" font-weight="700" fill="#DC2626">{c1_hdr}</text>',
        f'<text x="{col_x["center"] + box_w/2}" y="46" text-anchor="middle" font-size="11.5" font-weight="700" fill="#2563EB">{c2_hdr}</text>',
        f'<text x="{col_x["right"] + box_w/2}" y="46" text-anchor="middle" font-size="11.5" font-weight="700" fill="#059669">{c3_hdr}</text>',
    ])

    # ---------- 1. CONSOLIDATED SINGLE POWER BUS TRUNK (ZERO STACKED DASHED LINES!) ----------
    pwr_nets = [n for n in nets if n["net_type"] == "Power" and n["source_cat"] in coords and n["target_cat"] in coords]
    sig_nets = [n for n in nets if n["net_type"] == "Signal" and n["source_cat"] in coords and n["target_cat"] in coords]

    vdd_nets = [n for n in pwr_nets if n["bus"] != "VIN/TVS"]
    prot_pwr_nets = [n for n in pwr_nets if n["bus"] == "VIN/TVS"]

    for pn in prot_pwr_nets:
        sx, sy = coords[pn["source_cat"]]
        tx, ty = coords[pn["target_cat"]]
        lx_loop = sx - 18
        pts = f"{sx:.1f},{sy+44:.1f} {lx_loop:.1f},{sy+44:.1f} {lx_loop:.1f},{ty+44:.1f} {tx:.1f},{ty+44:.1f}"
        svg_parts.append(
            f'<polyline points="{pts}" fill="none" stroke="#DC2626" stroke-width="2.0" stroke-dasharray="5,3" marker-end="url(#arrPwr)"/>'
            f'<circle cx="{sx:.1f}" cy="{sy+44:.1f}" r="3" fill="#DC2626"/>'
        )

    if vdd_nets:
        src_cat = vdd_nets[0]["source_cat"]
        sx, sy = coords[src_cat]
        trunk_x_left = col_x["left"] + box_w + 34
        trunk_y_top = 62.0
        right_feeder_x = col_x["right"] - 22
        center_feeder_x = col_x["center"] - 22

        left_t = [n for n in vdd_nets if coords[n["target_cat"]][0] == col_x["left"]]
        center_t = [n for n in vdd_nets if coords[n["target_cat"]][0] == col_x["center"]]
        right_t = [n for n in vdd_nets if coords[n["target_cat"]][0] == col_x["right"]]

        svg_parts.append(
            f'<polyline points="{sx+box_w:.1f},{sy+24:.1f} {trunk_x_left:.1f},{sy+24:.1f} {trunk_x_left:.1f},{trunk_y_top:.1f}" '
            f'fill="none" stroke="#DC2626" stroke-width="2.2" stroke-dasharray="6,3"/>'
            f'<circle cx="{sx+box_w:.1f}" cy="{sy+24:.1f}" r="3.2" fill="#DC2626"/>'
        )

        max_trunk_x = right_feeder_x if right_t else (center_feeder_x if center_t else trunk_x_left)
        if max_trunk_x > trunk_x_left:
            rails_lbl = "/".join(sorted({n["bus"] for n in vdd_nets}))
            svg_parts.append(
                f'<line x1="{trunk_x_left:.1f}" y1="{trunk_y_top:.1f}" x2="{max_trunk_x:.1f}" y2="{trunk_y_top:.1f}" '
                f'stroke="#DC2626" stroke-width="2.2" stroke-dasharray="6,3"/>'
                f'<rect x="{(trunk_x_left+max_trunk_x)/2 - 48:.1f}" y="{trunk_y_top-10:.1f}" width="96" height="18" rx="4" fill="#FEF2F2" stroke="#DC2626" stroke-width="1.1"/>'
                f'<text x="{(trunk_x_left+max_trunk_x)/2:.1f}" y="{trunk_y_top+2.5:.1f}" text-anchor="middle" font-size="9.5" font-weight="800" fill="#DC2626">PWR {html.escape(rails_lbl)}</text>'
            )

        for ln in left_t:
            tx, ty = coords[ln["target_cat"]]
            svg_parts.append(
                f'<polyline points="{trunk_x_left:.1f},{sy+24:.1f} {trunk_x_left:.1f},{ty+24:.1f} {tx+box_w:.1f},{ty+24:.1f}" '
                f'fill="none" stroke="#DC2626" stroke-width="1.8" stroke-dasharray="5,3" marker-end="url(#arrPwr)"/>'
                f'<circle cx="{trunk_x_left:.1f}" cy="{ty+24:.1f}" r="3" fill="#DC2626"/>'
            )

        if center_t:
            max_cy = max(coords[n["target_cat"]][1] + 24 for n in center_t)
            svg_parts.append(
                f'<line x1="{center_feeder_x:.1f}" y1="{trunk_y_top:.1f}" x2="{center_feeder_x:.1f}" y2="{max_cy:.1f}" '
                f'stroke="#DC2626" stroke-width="1.9" stroke-dasharray="5,3"/>'
                f'<circle cx="{center_feeder_x:.1f}" cy="{trunk_y_top:.1f}" r="3.2" fill="#DC2626"/>'
            )
            for cn in center_t:
                tx, ty = coords[cn["target_cat"]]
                svg_parts.append(
                    f'<line x1="{center_feeder_x:.1f}" y1="{ty+24:.1f}" x2="{tx:.1f}" y2="{ty+24:.1f}" '
                    f'stroke="#DC2626" stroke-width="1.8" stroke-dasharray="5,3" marker-end="url(#arrPwr)"/>'
                    f'<circle cx="{center_feeder_x:.1f}" cy="{ty+24:.1f}" r="3" fill="#DC2626"/>'
                )

        if right_t:
            max_ry = max(coords[n["target_cat"]][1] + 24 for n in right_t)
            svg_parts.append(
                f'<line x1="{right_feeder_x:.1f}" y1="{trunk_y_top:.1f}" x2="{right_feeder_x:.1f}" y2="{max_ry:.1f}" '
                f'stroke="#DC2626" stroke-width="1.9" stroke-dasharray="5,3"/>'
                f'<circle cx="{right_feeder_x:.1f}" cy="{trunk_y_top:.1f}" r="3.2" fill="#DC2626"/>'
            )
            for rn in right_t:
                tx, ty = coords[rn["target_cat"]]
                svg_parts.append(
                    f'<line x1="{right_feeder_x:.1f}" y1="{ty+24:.1f}" x2="{tx:.1f}" y2="{ty+24:.1f}" '
                    f'stroke="#DC2626" stroke-width="1.8" stroke-dasharray="5,3" marker-end="url(#arrPwr)"/>'
                    f'<circle cx="{right_feeder_x:.1f}" cy="{ty+24:.1f}" r="3" fill="#DC2626"/>'
                )

    # ---------- 2. COLOR-CODED, NON-CROSSING SIGNAL BUSES ----------
    right_sigs = sorted([n for n in sig_nets if coords[n["source_cat"]][0] < coords[n["target_cat"]][0]], key=lambda n: coords[n["target_cat"]][1])
    left_sigs = sorted([n for n in sig_nets if coords[n["source_cat"]][0] > coords[n["target_cat"]][0]], key=lambda n: coords[n["target_cat"]][1])
    same_col_sigs = [n for n in sig_nets if coords[n["source_cat"]][0] == coords[n["target_cat"]][0]]

    n_rs = len(right_sigs)
    for idx, net in enumerate(right_sigs):
        sx, sy = coords[net["source_cat"]]
        tx, ty = coords[net["target_cat"]]
        stroke, mid = _signal_bus_color(net["bus"])
        pin_y = sy + 28 + (idx + 0.5) * (box_h - 34) / max(n_rs, 1)
        target_y = ty + 56
        lane_step = min(14.0, 82.0 / max(n_rs, 1))
        lane_x = 668.0 + idx * lane_step
        pts = f"{sx+box_w:.1f},{pin_y:.1f} {lane_x:.1f},{pin_y:.1f} {lane_x:.1f},{target_y:.1f} {tx:.1f},{target_y:.1f}"
        svg_parts.append(
            f'<polyline points="{pts}" fill="none" stroke="{stroke}" stroke-width="2.0" marker-end="url(#{mid})"/>'
            f'<circle cx="{sx+box_w:.1f}" cy="{pin_y:.1f}" r="2.8" fill="{stroke}"/>'
        )
        lx = tx - 56
        ly = target_y
        lbl = html.escape(net["bus"][:9])
        svg_parts.append(
            f'<rect x="{lx-28:.1f}" y="{ly-9:.1f}" width="56" height="17" rx="3.5" fill="#FFFFFF" stroke="{stroke}" stroke-width="1.1"/>'
            f'<text x="{lx:.1f}" y="{ly+3:.1f}" text-anchor="middle" font-size="9" font-weight="700" fill="{stroke}">{lbl}</text>'
        )

    n_ls = len(left_sigs)
    for idx, net in enumerate(left_sigs):
        sx, sy = coords[net["source_cat"]]
        tx, ty = coords[net["target_cat"]]
        stroke, mid = _signal_bus_color(net["bus"])
        pin_y = sy + 32 + (idx + 0.5) * (box_h - 38) / max(n_ls, 1)
        target_y = ty + 56
        lane_x = 372.0 - idx * 14.0
        pts = f"{sx:.1f},{pin_y:.1f} {lane_x:.1f},{pin_y:.1f} {lane_x:.1f},{target_y:.1f} {tx+box_w:.1f},{target_y:.1f}"
        svg_parts.append(
            f'<polyline points="{pts}" fill="none" stroke="{stroke}" stroke-width="2.0" marker-end="url(#{mid})"/>'
            f'<circle cx="{sx:.1f}" cy="{pin_y:.1f}" r="2.8" fill="{stroke}"/>'
        )
        lx = tx + box_w + 34
        ly = target_y
        lbl = html.escape(net["bus"][:9])
        svg_parts.append(
            f'<rect x="{lx-28:.1f}" y="{ly-9:.1f}" width="56" height="17" rx="3.5" fill="#FFFFFF" stroke="{stroke}" stroke-width="1.1"/>'
            f'<text x="{lx:.1f}" y="{ly+3:.1f}" text-anchor="middle" font-size="9" font-weight="700" fill="{stroke}">{lbl}</text>'
        )

    for idx, net in enumerate(same_col_sigs):
        sx, sy = coords[net["source_cat"]]
        tx, ty = coords[net["target_cat"]]
        stroke, mid = _signal_bus_color(net["bus"])
        loop_x = sx - 36 - idx * 14
        pts = f"{sx:.1f},{sy+58:.1f} {loop_x:.1f},{sy+58:.1f} {loop_x:.1f},{ty+58:.1f} {tx:.1f},{ty+58:.1f}"
        svg_parts.append(
            f'<polyline points="{pts}" fill="none" stroke="{stroke}" stroke-width="2.0" marker-end="url(#{mid})"/>'
            f'<circle cx="{sx:.1f}" cy="{sy+58:.1f}" r="2.8" fill="{stroke}"/>'
        )
        lx = loop_x
        ly = (sy + ty) / 2.0 + 58
        lbl = html.escape(net["bus"][:9])
        svg_parts.append(
            f'<rect x="{lx-26:.1f}" y="{ly-9:.1f}" width="52" height="17" rx="3.5" fill="#FFFFFF" stroke="{stroke}" stroke-width="1.1"/>'
            f'<text x="{lx:.1f}" y="{ly+3:.1f}" text-anchor="middle" font-size="9" font-weight="700" fill="{stroke}">{lbl}</text>'
        )

    # ---------- 3. STANDARD IEC 60617 RECTANGULAR FUNCTIONAL BLOCKS ----------
    for r in bom:
        x, y = coords[r["category"]]
        soft_bg, dark_txt, accent = ZONE_ACCENTS.get(r["emi_zone"], ("#F8FAFC", "#334155", "#475569"))
        rd = refdes[r["category"]]
        cat_txt = html.escape(cat_label(r["category"], lang))
        mpn_txt = html.escape(r["mpn"][:22])
        meta_txt = html.escape(f"{r['manufacturer']} · {r['voltage_v']}V · {r['power_mw']}mW")
        bus_txt = html.escape(r["interface"].split("/")[0])

        gx, gy = x + box_w / 2.0, y + box_h
        gnd_svg = (
            f'<line x1="{gx:.1f}" y1="{gy:.1f}" x2="{gx:.1f}" y2="{gy+8:.1f}" stroke="#0F172A" stroke-width="1.4"/>'
            f'<line x1="{gx-8:.1f}" y1="{gy+8:.1f}" x2="{gx+8:.1f}" y2="{gy+8:.1f}" stroke="#0F172A" stroke-width="1.5"/>'
            f'<line x1="{gx-5:.1f}" y1="{gy+11.5:.1f}" x2="{gx+5:.1f}" y2="{gy+11.5:.1f}" stroke="#0F172A" stroke-width="1.3"/>'
            f'<line x1="{gx-2:.1f}" y1="{gy+15:.1f}" x2="{gx+2:.1f}" y2="{gy+15:.1f}" stroke="#0F172A" stroke-width="1.1"/>'
        )
        vx, vy = x + box_w / 2.0, y
        vdd_svg = (
            f'<line x1="{vx:.1f}" y1="{vy:.1f}" x2="{vx:.1f}" y2="{vy-7:.1f}" stroke="#DC2626" stroke-width="1.4"/>'
            f'<line x1="{vx-7:.1f}" y1="{vy-7:.1f}" x2="{vx+7:.1f}" y2="{vy-7:.1f}" stroke="#DC2626" stroke-width="1.8"/>'
            f'<text x="{vx+10:.1f}" y="{vy-4:.1f}" font-size="8.5" font-weight="700" fill="#DC2626">+{r["voltage_v"]}V</text>'
        )

        svg_parts.append(
            f'<g>'
            f'{vdd_svg}{gnd_svg}'
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{box_w}" height="{box_h}" rx="3" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.6"/>'
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{box_w}" height="22" fill="{soft_bg}" stroke="#0F172A" stroke-width="1.2"/>'
            f'<text x="{x + 8:.1f}" y="{y + 15:.1f}" font-size="11" font-weight="800" fill="{dark_txt}">{rd} · {cat_txt}</text>'
            f'<text x="{x + box_w - 8:.1f}" y="{y + 15:.1f}" text-anchor="end" font-size="9.5" font-weight="700" fill="{accent}">{bus_txt}</text>'
            f'<text x="{x + 10:.1f}" y="{y + 46:.1f}" font-size="13" font-weight="700" fill="#0F172A">{mpn_txt}</text>'
            f'<text x="{x + 10:.1f}" y="{y + 66:.1f}" font-size="10.5" fill="#475569">{meta_txt}</text>'
            f'</g>'
        )

    # ---------- 4. COLOR-CODED PROTOCOL LEGEND & ISO 7200 TITLE BLOCK ----------
    legend_entries = [
        ("#DC2626", True, "PWR"),
        ("#2563EB", False, "I2C"),
        ("#059669", False, "SPI"),
        ("#7C3AED", False, "UART/RF"),
        ("#0891B2", False, "USB/ETH"),
        ("#DB2777", False, "I2S/AV"),
        ("#D97706", False, "CAN/PWM"),
    ]
    svg_parts.append(f'<rect x="{fx0+10}" y="{fy1-36}" width="670" height="26" rx="4" fill="#FFFFFF" stroke="#CBD5E1"/>')
    lx_cur = fx0 + 22
    for lcol, ldash, ltxt in legend_entries:
        d_attr = 'stroke-dasharray="5,3"' if ldash else ""
        svg_parts.append(
            f'<line x1="{lx_cur}" y1="{fy1-23}" x2="{lx_cur+20}" y2="{fy1-23}" stroke="{lcol}" stroke-width="2.2" {d_attr}/>'
            f'<text x="{lx_cur+25}" y="{fy1-19.5}" font-size="9.8" font-weight="700" fill="#334155">{ltxt}</text>'
        )
        lx_cur += 92

    tb_w, tb_h = 340, 50
    tb_x, tb_y = fx1 - tb_w, fy1 - tb_h
    svg_parts.extend([
        f'<rect x="{tb_x}" y="{tb_y}" width="{tb_w}" height="{tb_h}" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.5"/>',
        f'<line x1="{tb_x}" y1="{tb_y+25}" x2="{fx1}" y2="{tb_y+25}" stroke="#0F172A" stroke-width="1"/>',
        f'<line x1="{tb_x+195}" y1="{tb_y+25}" x2="{tb_x+195}" y2="{fy1}" stroke="#0F172A" stroke-width="1"/>',
        f'<text x="{tb_x+10}" y="{tb_y+16}" font-size="11" font-weight="800" fill="#0F172A">SYSTEM BLOCK SCHEMATIC</text>',
        f'<text x="{tb_x+10}" y="{tb_y+41}" font-size="9.5" font-weight="600" fill="#334155">STD: IEC 60617 / IEEE 315 / IPC-2612</text>',
        f'<text x="{tb_x+204}" y="{tb_y+41}" font-size="9.5" font-weight="600" fill="#334155">REV: A  |  SHEET 1/1</text>',
    ])

    svg_parts.append("</svg>")
    return "".join(svg_parts)


def render_power_tree_svg(bom: list[dict], lang: str = "en") -> str:
    """Render an international-standard Multi-Stage Power Tree (Input -> Multi-Regulators -> Color-Coded Rails -> Loads)."""
    refdes = assign_refdes(bom)
    pwr_nodes = [r for r in bom if r["category"] in ("DCDC_BuckBoost", "LDO_Regulator", "PMIC_BMS")]
    prot_nodes = [r for r in bom if r["category"] in ("ESD_TVS", "Digital_Isolator")]
    loads = [r for r in bom if r["category"] not in ("DCDC_BuckBoost", "LDO_Regulator", "PMIC_BMS", "ESD_TVS", "Digital_Isolator")]

    rails: dict[float, list[dict]] = {}
    for r in loads:
        rails.setdefault(float(r["voltage_v"]), []).append(r)
    sorted_rails = sorted(rails.keys(), reverse=True)

    rail_palette = {
        5.0: ("#DC2626", "#FEF2F2", "#991B1B"),
        3.3: ("#D97706", "#FFFBEB", "#92400E"),
        1.8: ("#4F46E5", "#EEF2FF", "#3730A3"),
    }

    svg_w = 1080
    total_rows = max(len(loads), len(pwr_nodes), 2)
    svg_h = max(440, 155 + total_rows * 68)
    fx0, fy0, fx1, fy1 = 20, 20, svg_w - 20, svg_h - 20

    total_mw = round(sum(r["power_mw"] for r in bom), 1)
    total_ma = round(sum(r["power_mw"] / max(r["voltage_v"], 1.0) for r in loads), 1)

    hdr_in = "INPUT &amp; PROTECTION" if lang == "en" else ("外部输入与防护" if lang == "zh_CN" else "外部輸入與防護")
    hdr_reg = "REGULATION STAGES" if lang == "en" else ("多级电源变换" if lang == "zh_CN" else "多級電源變換")
    hdr_rail = "VOLTAGE RAILS" if lang == "en" else ("分色电压轨" if lang == "zh_CN" else "分色電壓軌")
    hdr_load = "SYSTEM LOADS (I_max)" if lang == "en" else ("负载电流明细" if lang == "zh_CN" else "負載電流明細")

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {svg_w} {svg_h}" '
        f'style="width:100%;height:auto;background:#FFFFFF;border:1px solid #CBD5E1;border-radius:10px;font-family:-apple-system,BlinkMacSystemFont,Inter,PingFang SC,Microsoft JhengHei,sans-serif;">',
        '<defs>'
        '<pattern id="ptGrid" width="20" height="20" patternUnits="userSpaceOnUse">'
        '<path d="M 20 0 L 0 0 0 20" fill="none" stroke="#F1F5F9" stroke-width="0.7"/></pattern>'
        '<marker id="ptArrRed" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M 0 1 L 10 5 L 0 9 z" fill="#DC2626"/></marker>'
        '<marker id="ptArrAmb" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M 0 1 L 10 5 L 0 9 z" fill="#D97706"/></marker>'
        '<marker id="ptArrInd" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M 0 1 L 10 5 L 0 9 z" fill="#4F46E5"/></marker>'
        '</defs>',
        f'<rect x="{fx0}" y="{fy0}" width="{fx1-fx0}" height="{fy1-fy0}" fill="url(#ptGrid)"/>',
        f'<rect x="{fx0}" y="{fy0}" width="{fx1-fx0}" height="{fy1-fy0}" fill="none" stroke="#0F172A" stroke-width="1.6"/>',
        f'<text x="125" y="46" text-anchor="middle" font-size="11" font-weight="800" fill="#475569">{hdr_in}</text>',
        f'<text x="368" y="46" text-anchor="middle" font-size="11" font-weight="800" fill="#DC2626">{hdr_reg}</text>',
        f'<text x="608" y="46" text-anchor="middle" font-size="11" font-weight="800" fill="#D97706">{hdr_rail}</text>',
        f'<text x="885" y="46" text-anchor="middle" font-size="11" font-weight="800" fill="#2563EB">{hdr_load}</text>',
    ]

    mid_y = (svg_h - 45) / 2.0
    in_x, in_y, in_w, in_h = 42, mid_y - 38, 166, 76
    in_sub = f"{refdes[prot_nodes[0]['category']]}: {prot_nodes[0]['mpn'][:14]}" if prot_nodes else "TVS + Fuse (IEC 61000)"
    parts.append(
        f'<rect x="{in_x}" y="{in_y:.1f}" width="{in_w}" height="{in_h}" rx="4" fill="#FEF2F2" stroke="#DC2626" stroke-width="1.8"/>'
        f'<text x="{in_x+10}" y="{in_y+24:.1f}" font-size="11.5" font-weight="800" fill="#991B1B">VIN: 5V / 12V-24V</text>'
        f'<text x="{in_x+10}" y="{in_y+45:.1f}" font-size="10.5" font-weight="600" fill="#0F172A">{html.escape(in_sub)}</text>'
        f'<text x="{in_x+10}" y="{in_y+63:.1f}" font-size="9.5" fill="#64748B">Total: {total_mw} mW</text>'
    )

    reg_x, reg_w, reg_h = 272, 192, 70
    reg_list = pwr_nodes if pwr_nodes else [{"category": "EXT", "mpn": "External Regulated", "manufacturer": "Direct", "interface": "Power Rail", "voltage_v": 3.3}]
    reg_centers: list[tuple[float, float]] = []
    reg_total_h = len(reg_list) * reg_h + (len(reg_list) - 1) * 18
    reg_start_y = 70.0 + max(0.0, (svg_h - 140 - reg_total_h) / 2.0)

    for r_idx, pnode in enumerate(reg_list):
        ry = reg_start_y + r_idx * (reg_h + 18)
        rcy = ry + reg_h / 2.0
        reg_centers.append((float(pnode["voltage_v"]), rcy))
        stage_lbl = (
            "DC-DC SWITCHING" if pnode["category"] == "DCDC_BuckBoost"
            else ("LOW-NOISE LDO" if pnode["category"] == "LDO_Regulator"
                  else ("BMS / CHARGER" if pnode["category"] == "PMIC_BMS" else "REGULATION"))
        )
        r_stroke, r_bg, r_txt = ("#DC2626", "#FEF2F2", "#991B1B") if pnode["category"] == "DCDC_BuckBoost" else (("#D97706", "#FFFBEB", "#92400E") if pnode["category"] == "LDO_Regulator" else ("#7C3AED", "#F5F3FF", "#5B21B6"))
        rd_lbl = f"{refdes[pnode['category']]} · " if pnode["category"] in refdes else ""
        ch_in_x = in_x + in_w + 28
        parts.append(
            f'<polyline points="{in_x+in_w},{mid_y:.1f} {ch_in_x},{mid_y:.1f} {ch_in_x},{rcy:.1f} {reg_x},{rcy:.1f}" '
            f'fill="none" stroke="#DC2626" stroke-width="2.0" marker-end="url(#ptArrRed)"/>'
            f'<circle cx="{ch_in_x}" cy="{mid_y:.1f}" r="3" fill="#DC2626"/>'
            f'<rect x="{reg_x}" y="{ry:.1f}" width="{reg_w}" height="{reg_h}" rx="4" fill="#FFFFFF" stroke="{r_stroke}" stroke-width="1.7"/>'
            f'<rect x="{reg_x}" y="{ry:.1f}" width="{reg_w}" height="21" fill="{r_bg}" stroke="{r_stroke}" stroke-width="1"/>'
            f'<text x="{reg_x+9}" y="{ry+14:.1f}" font-size="9.5" font-weight="800" fill="{r_txt}">{stage_lbl}</text>'
            f'<text x="{reg_x+9}" y="{ry+41:.1f}" font-size="11.5" font-weight="700" fill="#0F172A">{html.escape(rd_lbl + pnode["mpn"][:14])}</text>'
            f'<text x="{reg_x+9}" y="{ry+59:.1f}" font-size="9.5" fill="#475569">{html.escape(pnode["manufacturer"])} · +{pnode["voltage_v"]}V</text>'
        )

    usable_h = svg_h - 140
    load_slot_h = usable_h / max(len(loads), 1)
    load_cursor = 0
    for r_i, rail_v in enumerate(sorted_rails):
        r_loads = rails[rail_v]
        rail_ma = round(sum(x["power_mw"] / max(x["voltage_v"], 1.0) for x in r_loads), 1)
        start_idx = load_cursor
        end_idx = load_cursor + len(r_loads) - 1
        rail_cy = 70.0 + ((start_idx + end_idx) / 2.0 + 0.5) * load_slot_h

        col_s, col_bg, col_t = rail_palette.get(rail_v, ("#D97706", "#FFFBEB", "#92400E"))
        m_id = "ptArrRed" if rail_v >= 4.5 else ("ptArrInd" if rail_v <= 2.0 else "ptArrAmb")
        src_rcy = min(reg_centers, key=lambda pair: abs(pair[0] - rail_v))[1]

        rx, ry, rw, rh = 538, rail_cy - 22, 140, 44
        ch_x = reg_x + reg_w + 26 + r_i * 12
        parts.append(
            f'<polyline points="{reg_x+reg_w},{src_rcy:.1f} {ch_x},{src_rcy:.1f} {ch_x},{rail_cy:.1f} {rx},{rail_cy:.1f}" '
            f'fill="none" stroke="{col_s}" stroke-width="2.0" marker-end="url(#{m_id})"/>'
            f'<rect x="{rx}" y="{ry:.1f}" width="{rw}" height="{rh}" rx="22" fill="{col_bg}" stroke="{col_s}" stroke-width="1.7"/>'
            f'<text x="{rx+rw/2:.1f}" y="{ry+19:.1f}" text-anchor="middle" font-size="12" font-weight="800" fill="{col_t}">+{rail_v}V RAIL</text>'
            f'<text x="{rx+rw/2:.1f}" y="{ry+35:.1f}" text-anchor="middle" font-size="10" font-weight="600" fill="{col_s}">Σ {rail_ma} mA</text>'
        )

        for lr in r_loads:
            ly_c = 70.0 + (load_cursor + 0.5) * load_slot_h
            lx, ly, lw, lh = 755, ly_c - 22, 265, 44
            l_ma = round(lr["power_mw"] / max(lr["voltage_v"], 1.0), 1)
            ch2_x = rx + rw + 32
            parts.append(
                f'<polyline points="{rx+rw},{rail_cy:.1f} {ch2_x},{rail_cy:.1f} {ch2_x},{ly_c:.1f} {lx},{ly_c:.1f}" '
                f'fill="none" stroke="{col_s}" stroke-width="1.7" marker-end="url(#{m_id})"/>'
                f'<circle cx="{ch2_x}" cy="{rail_cy:.1f}" r="2.8" fill="{col_s}"/>'
                f'<rect x="{lx}" y="{ly:.1f}" width="{lw}" height="{lh}" rx="4" fill="#F8FAFC" stroke="{col_s}" stroke-width="1.3"/>'
                f'<text x="{lx+10}" y="{ly+18:.1f}" font-size="11" font-weight="700" fill="#0F172A">{refdes[lr["category"]]} · {html.escape(lr["mpn"][:18])}</text>'
                f'<text x="{lx+10}" y="{ly+35:.1f}" font-size="9.8" fill="#475569">{html.escape(cat_label(lr["category"], lang))} · {l_ma} mA ({lr["power_mw"]} mW)</text>'
            )
            load_cursor += 1

    tb_w, tb_h = 370, 42
    tb_x, tb_y = fx1 - tb_w, fy1 - tb_h
    parts.append(
        f'<rect x="{tb_x}" y="{tb_y}" width="{tb_w}" height="{tb_h}" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.4"/>'
        f'<text x="{tb_x+10}" y="{tb_y+17}" font-size="10.5" font-weight="800" fill="#0F172A">POWER DISTRIBUTION TREE · TOTAL LOAD ≈ {total_ma} mA</text>'
        f'<text x="{tb_x+10}" y="{tb_y+34}" font-size="9.5" fill="#475569">STD: TI SLVA157 / IPC-2152 / IEC 61082-1   |   SEQ: VIN → 5V → 3.3V</text>'
    )
    parts.append("</svg>")
    return "".join(parts)


def render_clock_reset_tree_svg(bom: list[dict], lang: str = "en") -> str:
    """Render an international-standard Color-Coded Clock, Reset & Debug Tree (ST AN2867 / IEEE 315)."""
    refdes = assign_refdes(bom)
    by_cat = {r["category"]: r for r in bom}
    mcu = by_cat.get("MCU") or by_cat.get("FPGA_SoC") or by_cat.get("DSP_AI") or bom[0]
    periphs = [r for r in bom if r["category"] not in ("MCU", "FPGA_SoC", "DSP_AI", "DCDC_BuckBoost", "LDO_Regulator", "PMIC_BMS", "ESD_TVS")]

    svg_w = 1080
    svg_h = max(440, 160 + max(len(periphs), 3) * 66)
    fx0, fy0, fx1, fy1 = 20, 20, svg_w - 20, svg_h - 20
    mid_y = (svg_h - 45) / 2.0

    hdr_src = "CLOCK &amp; RESET SOURCES" if lang == "en" else ("晶振、复位与调试源" if lang == "zh_CN" else "晶振、重設與除錯源")
    hdr_pll = "MCU CLOCK TREE &amp; PLL" if lang == "en" else ("主控时钟树与 PLL" if lang == "zh_CN" else "主控時脈樹與 PLL")
    hdr_dst = "PERIPHERAL BUS CLOCKS" if lang == "en" else ("外设总线时钟分发" if lang == "zh_CN" else "週邊匯流排時脈分發")

    m_defs = "".join(
        f'<marker id="{mid}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
        f'<path d="M 0 1 L 10 5 L 0 9 z" fill="{col}"/></marker>'
        for mid, col in [
            ("ckBlue", "#2563EB"), ("ckGrn", "#059669"), ("ckPurp", "#7C3AED"),
            ("ckAmb", "#D97706"), ("ckTeal", "#0F766E"), ("ckPink", "#DB2777"),
        ]
    )

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {svg_w} {svg_h}" '
        f'style="width:100%;height:auto;background:#FFFFFF;border:1px solid #CBD5E1;border-radius:10px;font-family:-apple-system,BlinkMacSystemFont,Inter,PingFang SC,Microsoft JhengHei,sans-serif;">',
        '<defs>'
        '<pattern id="ckGrid" width="20" height="20" patternUnits="userSpaceOnUse">'
        '<path d="M 20 0 L 0 0 0 20" fill="none" stroke="#F1F5F9" stroke-width="0.7"/></pattern>'
        f'{m_defs}'
        '</defs>',
        f'<rect x="{fx0}" y="{fy0}" width="{fx1-fx0}" height="{fy1-fy0}" fill="url(#ckGrid)"/>',
        f'<rect x="{fx0}" y="{fy0}" width="{fx1-fx0}" height="{fy1-fy0}" fill="none" stroke="#0F172A" stroke-width="1.6"/>',
        f'<text x="155" y="46" text-anchor="middle" font-size="11" font-weight="800" fill="#0F766E">{hdr_src}</text>',
        f'<text x="495" y="46" text-anchor="middle" font-size="11" font-weight="800" fill="#2563EB">{hdr_pll}</text>',
        f'<text x="875" y="46" text-anchor="middle" font-size="11" font-weight="800" fill="#059669">{hdr_dst}</text>',
    ]

    sources = [
        ("Y1 · HSE Crystal", "8 / 16 / 24 MHz (±10 ppm)", "CL1/CL2 = 12–18 pF (ST AN2867)", "#2563EB", "#EFF6FF", "ckBlue"),
        ("Y2 · LSE RTC XTAL", "32.768 kHz (±20 ppm)", "Low-Power Sleep &amp; RTC Wake", "#7C3AED", "#F5F3FF", "ckPurp"),
        ("nRST · POR Reset", "10 kΩ Pull-up + 100 nF", "Active-Low Hardware Reset", "#0F766E", "#F0FDFA", "ckTeal"),
        ("J_DBG · SWD / JTAG", "SWDIO / SWCLK / GND", "ARM 10-pin 1.27mm Debug", "#475569", "#F8FAFC", "ckTeal"),
    ]
    mcu_x, mcu_y, mcu_w, mcu_h = 385, mid_y - 68, 224, 136
    src_gap = (svg_h - 140) / len(sources)
    for idx, (stitle, sfreq, snote, scol, sbg, smark) in enumerate(sources):
        sy = 70.0 + idx * src_gap
        sx, sw, sh = 46, 222, 56
        cy = sy + sh / 2.0
        ty = mcu_y + 20 + idx * 30
        mx = sx + sw + 42 + idx * 10
        parts.append(
            f'<polyline points="{sx+sw},{cy:.1f} {mx},{cy:.1f} {mx},{ty:.1f} {mcu_x},{ty:.1f}" '
            f'fill="none" stroke="{scol}" stroke-width="1.9" marker-end="url(#{smark})"/>'
            f'<rect x="{sx}" y="{sy:.1f}" width="{sw}" height="{sh}" rx="4" fill="{sbg}" stroke="{scol}" stroke-width="1.5"/>'
            f'<text x="{sx+10}" y="{sy+19:.1f}" font-size="11" font-weight="800" fill="{scol}">{stitle}</text>'
            f'<text x="{sx+10}" y="{sy+35:.1f}" font-size="10.5" font-weight="600" fill="#0F172A">{sfreq}</text>'
            f'<text x="{sx+10}" y="{sy+50:.1f}" font-size="9" fill="#64748B">{snote}</text>'
        )

    parts.append(
        f'<rect x="{mcu_x}" y="{mcu_y:.1f}" width="{mcu_w}" height="{mcu_h}" rx="5" fill="#FFFFFF" stroke="#2563EB" stroke-width="2"/>'
        f'<rect x="{mcu_x}" y="{mcu_y:.1f}" width="{mcu_w}" height="26" fill="#DBEAFE" stroke="#2563EB" stroke-width="1.2"/>'
        f'<text x="{mcu_x+10}" y="{mcu_y+17:.1f}" font-size="11" font-weight="800" fill="#1E3A8A">{refdes[mcu["category"]]} · PLL &amp; CLOCK GEN</text>'
        f'<text x="{mcu_x+10}" y="{mcu_y+50:.1f}" font-size="13" font-weight="700" fill="#0F172A">{html.escape(mcu["mpn"][:20])}</text>'
        f'<text x="{mcu_x+10}" y="{mcu_y+74:.1f}" font-size="10.5" fill="#334155">SYSCLK / AHB / APB Prescalers</text>'
        f'<text x="{mcu_x+10}" y="{mcu_y+95:.1f}" font-size="10" fill="#475569">Internal Watchdog (IWDG) Active</text>'
        f'<text x="{mcu_x+10}" y="{mcu_y+116:.1f}" font-size="9.5" fill="#64748B">Series 22–33 Ω on High-Speed Clks</text>'
    )

    p_gap = (svg_h - 140) / max(len(periphs), 1)
    n_p = max(len(periphs), 1)
    for idx, pr in enumerate(periphs):
        py_c = 70.0 + (idx + 0.5) * p_gap
        px, py, pw, ph = 735, py_c - 24, 288, 48
        iface = pr["interface"]
        if "SPI" in iface or "QSPI" in iface:
            clk_txt, pcol, pmark = "SPI SCLK (8–24 MHz)", "#059669", "ckGrn"
        elif "I2C" in iface:
            clk_txt, pcol, pmark = "I2C SCL (400 kHz Fast-Mode)", "#2563EB", "ckBlue"
        elif "CAN" in iface or "PWM" in iface:
            clk_txt, pcol, pmark = "CAN / TIM PWM Carrier", "#D97706", "ckAmb"
        elif "I2S" in iface or "MIPI" in iface:
            clk_txt, pcol, pmark = "I2S BCLK / MIPI CLK", "#DB2777", "ckPink"
        elif pr["emi_zone"] == "RF":
            clk_txt, pcol, pmark = "Dedicated 26/32 MHz TCXO (±10 ppm)", "#7C3AED", "ckPurp"
        else:
            clk_txt, pcol, pmark = "UART / GPIO Sync Clock", "#0F766E", "ckTeal"

        src_y = mcu_y + 30 + (idx + 0.5) * (mcu_h - 38) / n_p
        ch_x = mcu_x + mcu_w + 30 + idx * min(12.0, 76.0 / n_p)
        parts.append(
            f'<polyline points="{mcu_x+mcu_w},{src_y:.1f} {ch_x:.1f},{src_y:.1f} {ch_x:.1f},{py_c:.1f} {px},{py_c:.1f}" '
            f'fill="none" stroke="{pcol}" stroke-width="1.9" marker-end="url(#{pmark})"/>'
            f'<circle cx="{mcu_x+mcu_w}" cy="{src_y:.1f}" r="2.6" fill="{pcol}"/>'
            f'<rect x="{px}" y="{py:.1f}" width="{pw}" height="{ph}" rx="4" fill="#F8FAFC" stroke="{pcol}" stroke-width="1.4"/>'
            f'<text x="{px+10}" y="{py+19:.1f}" font-size="11" font-weight="700" fill="#0F172A">{refdes[pr["category"]]} · {html.escape(pr["mpn"][:18])}</text>'
            f'<text x="{px+10}" y="{py+38:.1f}" font-size="10" font-weight="700" fill="{pcol}">{clk_txt}</text>'
        )

    tb_w, tb_h = 370, 42
    tb_x, tb_y = fx1 - tb_w, fy1 - tb_h
    parts.append(
        f'<rect x="{tb_x}" y="{tb_y}" width="{tb_w}" height="{tb_h}" fill="#FFFFFF" stroke="#0F172A" stroke-width="1.4"/>'
        f'<text x="{tb_x+10}" y="{tb_y+17}" font-size="10.5" font-weight="800" fill="#0F172A">CLOCK, RESET &amp; DEBUG DISTRIBUTION TREE</text>'
        f'<text x="{tb_x+10}" y="{tb_y+34}" font-size="9.5" fill="#475569">STD: ST AN2867 / IEEE Std 315 / IEC 61082-1   |   REV: A</text>'
    )
    parts.append("</svg>")
    return "".join(parts)

