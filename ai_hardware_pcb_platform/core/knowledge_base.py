"""External Standards & Enterprise Knowledge Base Engine (100% Local, Zero External APIs).

Loads `data/standards_kb.json`, resolves all official PDF standard documents in `data/knowledge/`,
evaluates ERC & PCB layout rules dynamically, and supports merging user-uploaded enterprise JSON rulebooks.
"""
from __future__ import annotations

import copy
import json
import os
from typing import Any


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_KB_PATH = os.path.join(BASE_DIR, "data", "standards_kb.json")
DEFAULT_KNOWLEDGE_DIR = os.path.join(BASE_DIR, "data", "knowledge")


def _pick_lang(text_map: dict[str, str] | str, lang: str) -> str:
    if isinstance(text_map, str):
        return text_map
    if lang in text_map:
        return text_map[lang]
    if "en" in text_map:
        return text_map["en"]
    return next(iter(text_map.values()), "")


def load_knowledge_base(kb_path: str | None = None, custom_payload: dict[str, Any] | None = None) -> dict[str, Any]:
    """Load the external JSON knowledge base from disk and enrich each document with local file status."""
    path = kb_path or DEFAULT_KB_PATH
    with open(path, "r", encoding="utf-8") as f:
        kb = json.load(f)

    kb_dir_rel = kb.get("metadata", {}).get("knowledge_dir", "data/knowledge")
    kb_root = os.path.join(BASE_DIR, kb_dir_rel) if not os.path.isabs(kb_dir_rel) else kb_dir_rel

    enriched_docs = []
    for doc in kb.get("documents", []):
        rel_p = doc.get("relative_path", "")
        abs_p = os.path.join(kb_root, rel_p)
        exists = os.path.isfile(abs_p)
        size_kb = round(os.path.getsize(abs_p) / 1024.0, 1) if exists else 0.0
        enriched_docs.append({
            **doc,
            "abs_path": abs_p,
            "exists_on_disk": exists,
            "size_kb": size_kb,
        })
    kb["documents"] = enriched_docs

    if custom_payload:
        kb = merge_custom_kb(kb, custom_payload)

    return kb


def merge_custom_kb(base_kb: dict[str, Any], custom_payload: dict[str, Any]) -> dict[str, Any]:
    """Non-destructively merge user-uploaded enterprise rules/documents on top of the base knowledge base."""
    merged = copy.deepcopy(base_kb)
    if not isinstance(custom_payload, dict):
        return merged

    if isinstance(custom_payload.get("documents"), list):
        existing_ids = {d.get("doc_id") for d in merged.get("documents", [])}
        for d in custom_payload["documents"]:
            if isinstance(d, dict) and d.get("doc_id") and d["doc_id"] not in existing_ids:
                merged.setdefault("documents", []).append({
                    **d,
                    "abs_path": "",
                    "exists_on_disk": False,
                    "size_kb": 0.0,
                })
                existing_ids.add(d["doc_id"])

    if isinstance(custom_payload.get("erc_rules"), list):
        by_id = {r.get("rule_id"): idx for idx, r in enumerate(merged.get("erc_rules", []))}
        for r in custom_payload["erc_rules"]:
            if not isinstance(r, dict) or not r.get("rule_id"):
                continue
            r_copy = {**r, "source": r.get("source", "enterprise_policy")}
            if r["rule_id"] in by_id:
                merged["erc_rules"][by_id[r["rule_id"]]] = r_copy
            else:
                merged.setdefault("erc_rules", []).append(r_copy)

    if isinstance(custom_payload.get("enterprise_custom_rules"), list):
        by_id = {r.get("rule_id"): idx for idx, r in enumerate(merged.get("enterprise_custom_rules", []))}
        for r in custom_payload["enterprise_custom_rules"]:
            if not isinstance(r, dict) or not r.get("rule_id"):
                continue
            r_copy = {**r, "source": "enterprise_policy"}
            if r["rule_id"] in by_id:
                merged["enterprise_custom_rules"][by_id[r["rule_id"]]] = r_copy
            else:
                merged.setdefault("enterprise_custom_rules", []).append(r_copy)

    if isinstance(custom_payload.get("layout_rules"), dict):
        custom_cat_rules = custom_payload["layout_rules"].get("category_rules", [])
        if isinstance(custom_cat_rules, list):
            base_cats = merged.setdefault("layout_rules", {}).setdefault("category_rules", [])
            by_id = {r.get("rule_id"): idx for idx, r in enumerate(base_cats)}
            for r in custom_cat_rules:
                if not isinstance(r, dict) or not r.get("rule_id"):
                    continue
                if r["rule_id"] in by_id:
                    base_cats[by_id[r["rule_id"]]] = r
                else:
                    base_cats.append(r)

    return merged


def get_kb_stats(kb: dict[str, Any]) -> dict[str, int]:
    docs = kb.get("documents", [])
    present_pdfs = sum(1 for d in docs if d.get("exists_on_disk"))
    erc_cnt = sum(1 for r in kb.get("erc_rules", []) if r.get("enabled", True))
    lay_cnt = len(kb.get("layout_rules", {}).get("category_rules", [])) + 1
    ent_cnt = sum(1 for r in kb.get("enterprise_custom_rules", []) if r.get("enabled", True))
    return {
        "total_docs": len(docs),
        "present_pdfs": present_pdfs,
        "erc_rules": erc_cnt,
        "layout_rules": lay_cnt,
        "enterprise_rules": ent_cnt,
    }


def _condition_matches(
    cond: dict[str, Any],
    bom: list[dict],
    cats_present: set[str],
    all_ifaces: str,
    voltages: list[float],
    has_pwr: bool,
) -> bool:
    ctype = cond.get("type", "always")
    if ctype == "always":
        return True
    if ctype == "no_power_ic":
        return not has_pwr
    if ctype == "multi_voltage":
        return len(voltages) > 1
    if ctype == "single_voltage":
        return len(voltages) == 1
    if ctype == "categories_any":
        return bool(cats_present & set(cond.get("categories", [])))
    if ctype == "interface_contains":
        return any(kw.upper() in all_ifaces for kw in cond.get("keywords", []))
    if ctype == "interface_or_categories":
        kw_hit = any(kw.upper() in all_ifaces for kw in cond.get("keywords", []))
        cat_hit = bool(cats_present & set(cond.get("categories", [])))
        return kw_hit or cat_hit
    if ctype == "emi_zones_any":
        zones = set(cond.get("zones", []))
        return any(r.get("emi_zone") in zones for r in bom)
    return False


def evaluate_erc_rules(
    bom: list[dict],
    lang: str = "en",
    kb: dict[str, Any] | None = None,
    include_enterprise: bool = True,
) -> list[str]:
    """Evaluate externalized ERC & enterprise rules against the active BOM."""
    active_kb = kb if kb is not None else load_knowledge_base()
    if not bom:
        return []

    by_cat = {r["category"]: r for r in bom}
    has_pwr = bool(by_cat.get("DCDC_BuckBoost") or by_cat.get("LDO_Regulator") or by_cat.get("PMIC_BMS"))
    voltages = sorted({float(r["voltage_v"]) for r in bom})
    all_ifaces = " ".join(str(r.get("interface", "")) for r in bom).upper()
    cats_present = {r["category"] for r in bom}
    total_mw = round(sum(float(r.get("power_mw", 0.0)) for r in bom), 1)

    ctx = {
        "v_str": ", ".join(f"{v}V" for v in voltages),
        "v_single": voltages[0] if voltages else 3.3,
        "bom_count": len(bom),
        "total_mw": total_mw,
    }

    rules_pool = list(active_kb.get("erc_rules", []))
    if include_enterprise:
        for er in active_kb.get("enterprise_custom_rules", []):
            if er.get("scope", "erc") == "erc":
                rules_pool.append(er)

    notes: list[str] = []
    for rule in rules_pool:
        if not rule.get("enabled", True):
            continue
        cond = rule.get("condition", {"type": "always"})
        if _condition_matches(cond, bom, cats_present, all_ifaces, voltages, has_pwr):
            tpl = _pick_lang(rule.get("text", {}), lang)
            try:
                notes.append(tpl.format(**ctx))
            except Exception:
                notes.append(tpl)

    return notes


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


def _resolve_doc_label(rule: dict[str, Any], r: dict) -> tuple[str, str]:
    resolver = rule.get("doc_resolver")
    mpn = str(r.get("mpn", ""))
    mfr = str(r.get("manufacturer", ""))
    iface = str(r.get("interface", ""))
    doc = rule.get("doc_default", f"{mfr} HW Guide")
    std = doc

    if resolver == "compute":
        if "STM32" in mpn:
            doc = "ST AN2586 / AN1709"
        elif "ESP32" in mpn:
            doc = "Espressif ESP32 HW v1.9"
        elif "XC7" in mpn:
            doc = "AMD UG483"
        else:
            doc = f"{mfr} HW Guide / ADI MT-101"
    elif resolver == "power":
        doc = "TI SLVA773 / SLYT614" if mfr == "TI" else f"{mfr} Power AN / ADI MT-101"
    elif resolver == "rf":
        if "ESP32" in mpn:
            doc = "Espressif ESP32 HW v1.9 / FCC 15"
        elif mfr == "Semtech":
            doc = "Semtech AN1200.40"
        elif "nRF" in mpn:
            doc = "Nordic nWP-017 / FCC 15"
        else:
            doc = "FCC Part 15 / TI AN043"
    elif resolver == "motor":
        doc = "IPC-2152 / Infineon AN2015-10" if mfr == "Infineon" else "IPC-2152 / TI SLVA773"
    elif resolver == "sensor":
        doc = "Bosch Thermal AN / ADI MT-031" if mfr == "Bosch" else f"{mfr} Sensor AN / ADI MT-031"
    elif resolver == "bus":
        if "CAN" in iface:
            std = "ISO 11898-2 / TI SLLA270 · SLLA479 (120 Ω)"
        elif "RS485" in iface:
            std = "TIA/EIA-485-A / TI SLLA272D (120 Ω)"
        elif "USB" in iface:
            std = "USB-IF 90 Ω / ST AN4879"
        else:
            std = "IEEE 802.3 100 Ω / TI SNLA387"
        doc = std

    return doc, std


def evaluate_layout_rules(
    bom: list[dict],
    layout_res: dict,
    lang: str = "en",
    kb: dict[str, Any] | None = None,
    include_enterprise: bool = True,
) -> list[str]:
    """Evaluate externalized IPC/vendor/enterprise PCB layout guidelines for the active BOM & SA placement."""
    active_kb = kb if kb is not None else load_knowledge_base()
    best_metrics = layout_res["best_metrics"]
    boxes = layout_res["best_boxes"]
    by_cat = {b["category"]: b for b in boxes}
    total_mw = round(sum(float(r.get("power_mw", 0.0)) for r in bom), 1)
    layers = 6 if (any(r["category"] in ("FPGA_SoC", "DSP_AI", "Memory_RAM") for r in bom) or len(bom) >= 9) else 4

    rules_out: list[str] = []
    layout_cfg = active_kb.get("layout_rules", {})

    # 1. Global stackup & board summary rule
    stackup_rule = layout_cfg.get("stackup_rule")
    if stackup_rule:
        tpl = _pick_lang(stackup_rule.get("text", {}), lang)
        try:
            rules_out.append(
                tpl.format(
                    layers=layers,
                    board_w=int(layout_res["board_w"]),
                    board_h=int(layout_res["board_h"]),
                    bom_count=len(bom),
                    total_mw=total_mw,
                    hpwl=best_metrics["hpwl"],
                    overlap=best_metrics["overlap"],
                )
            )
        except Exception:
            rules_out.append(tpl)

    # 2. Per-component category rules
    cat_rule_map: dict[str, dict[str, Any]] = {}
    for cr in layout_cfg.get("category_rules", []):
        for c in cr.get("categories", []):
            cat_rule_map[c] = cr

    for r in bom:
        cat = r["category"]
        b = by_cat.get(cat)
        cr = cat_rule_map.get(cat)
        if not b or not cr:
            continue
        i_ma = round(float(r["power_mw"]) / max(float(r["voltage_v"]), 1.0), 1)
        w_mil = _ipc2152_trace_mil(i_ma)
        vias = max(2, int(float(r.get("thermal_mw", 0.0)) // 35) + 2)
        doc, std = _resolve_doc_label(cr, r)
        ctx = {
            "rd": b["refdes"],
            "mpn": r["mpn"],
            "doc": doc,
            "std": std,
            "pos": f"({b['x']}, {b['y']}) mm",
            "i_ma": i_ma,
            "w_mil": w_mil,
            "w_mil_25": max(w_mil, 25),
            "w_mil_35": max(w_mil, 35),
            "vias": vias,
            "thermal_mw": r.get("thermal_mw", 0),
            "interface": r.get("interface", ""),
        }
        tpl = _pick_lang(cr.get("text", {}), lang)
        try:
            rules_out.append(tpl.format(**ctx))
        except Exception:
            rules_out.append(tpl)

    # 3. Enterprise layout/DFM custom rules
    if include_enterprise:
        cats_present = {r["category"] for r in bom}
        all_ifaces = " ".join(str(r.get("interface", "")) for r in bom).upper()
        voltages = sorted({float(r["voltage_v"]) for r in bom})
        has_pwr = bool(cats_present & {"DCDC_BuckBoost", "LDO_Regulator", "PMIC_BMS"})
        ent_ctx = {"bom_count": len(bom), "total_mw": total_mw, "layers": layers}
        for er in active_kb.get("enterprise_custom_rules", []):
            if er.get("scope") != "layout" or not er.get("enabled", True):
                continue
            if _condition_matches(er.get("condition", {"type": "always"}), bom, cats_present, all_ifaces, voltages, has_pwr):
                tpl = _pick_lang(er.get("text", {}), lang)
                try:
                    rules_out.append(tpl.format(**ent_ctx))
                except Exception:
                    rules_out.append(tpl)

    return rules_out
