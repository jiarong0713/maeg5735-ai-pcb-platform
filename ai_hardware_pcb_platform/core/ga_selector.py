"""Multi-Objective Component Selection Engine: GA, Random Search, Pure SA, and Hybrid GA-SA.
Aligns with Chapter 6 (SA), Chapter 8 (GA), Section 12.3 (Hybrid GA-SA), and Section 12.5 (MOO).
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass
import numpy as np
import pandas as pd

from core.nn_surrogate import HardwareMLPSurrogate, extract_bom_features


@dataclass
class DesignConstraints:
    selected_categories: list[str]
    max_budget_hkd: float
    max_power_mw: float
    ambient_temp_c: float
    board_w_mm: float
    board_h_mm: float
    w_cost: float
    w_power: float
    w_area: float
    w_perf: float


def _build_pools(df: pd.DataFrame, categories: list[str]) -> list[list[dict]]:
    pools = []
    for cat in categories:
        sub = df[df["category"] == cat].to_dict(orient="records")
        if not sub:
            raise ValueError(f"No components found for category: {cat}")
        pools.append(sub)
    return pools


def evaluate_chromosome(
    chrom: list[int],
    pools: list[list[dict]],
    constraints: DesignConstraints,
    surrogate: HardwareMLPSurrogate,
) -> dict:
    """Evaluate a candidate BOM chromosome. Lower scalar objective `cost_score` is better."""
    bom = [pools[i][gene] for i, gene in enumerate(chrom)]
    total_cost = sum(r["price_hkd"] for r in bom)
    total_power = sum(r["power_mw"] for r in bom)
    total_area = sum(r["area_mm2"] for r in bom)
    avg_perf = float(np.mean([r["perf_score"] for r in bom]))
    board_area = constraints.board_w_mm * constraints.board_h_mm

    # NN surrogate inference (Ch. 12.1)
    feats = extract_bom_features(bom, board_area, constraints.ambient_temp_c)
    pred = surrogate.predict(feats)[0]
    thermal_risk = float(pred[0])
    reliability = float(pred[1])

    # Normalized objectives
    cost_norm = total_cost / max(constraints.max_budget_hkd, 1.0)
    power_norm = total_power / max(constraints.max_power_mw, 1.0)
    area_norm = total_area / max(board_area * 0.55, 1.0)
    perf_loss = 1.0 - (0.5 * (avg_perf / 100.0) + 0.5 * reliability)

    # Hard & soft engineering constraint penalties
    penalty = 0.0
    if total_cost > constraints.max_budget_hkd:
        penalty += 1.8 * ((total_cost - constraints.max_budget_hkd) / max(constraints.max_budget_hkd, 1.0))
    if total_power > constraints.max_power_mw:
        penalty += 1.8 * ((total_power - constraints.max_power_mw) / max(constraints.max_power_mw, 1.0))
    if total_area > board_area * 0.65:
        penalty += 2.0 * ((total_area - board_area * 0.65) / max(board_area, 1.0))

    # Temperature rating check
    for r in bom:
        if constraints.ambient_temp_c > r["temp_max_c"] - 10 or constraints.ambient_temp_c < r["temp_min_c"]:
            penalty += 0.6

    # Voltage domain compatibility penalty (penalize mismatched rails without dedicated power management)
    voltages = {r["voltage_v"] for r in bom}
    has_pwr = any(r["category"] in ("DCDC_BuckBoost", "LDO_Regulator", "PMIC_BMS") for r in bom)
    if len(voltages) > 2 and not has_pwr:
        penalty += 0.45

    # Thermal risk penalty from NN surrogate
    if thermal_risk > 0.65:
        penalty += 1.2 * (thermal_risk - 0.65)

    w_sum = max(constraints.w_cost + constraints.w_power + constraints.w_area + constraints.w_perf, 1e-6)
    obj = (
        (constraints.w_cost / w_sum) * cost_norm
        + (constraints.w_power / w_sum) * power_norm
        + (constraints.w_area / w_sum) * area_norm
        + (constraints.w_perf / w_sum) * (perf_loss + 0.45 * thermal_risk)
        + penalty
    )
    fitness = 1.0 / (obj + 1e-4)

    return {
        "chrom": list(chrom),
        "bom": bom,
        "objective": float(obj),
        "fitness": float(fitness),
        "total_cost": round(total_cost, 2),
        "total_power": round(total_power, 2),
        "total_area": round(total_area, 1),
        "avg_perf": round(avg_perf, 1),
        "thermal_risk": round(thermal_risk * 100.0, 1),
        "reliability": round(reliability * 100.0, 1),
        "penalty": round(penalty, 3),
    }


def run_ga_selection(
    df: pd.DataFrame,
    constraints: DesignConstraints,
    surrogate: HardwareMLPSurrogate,
    pop_size: int = 50,
    generations: int = 60,
    crossover_rate: float = 0.85,
    mutation_rate: float = 0.18,
    min_diff_ratio: float = 0.35,
    seed: int = 5735,
) -> dict:
    """Standard Genetic Algorithm with Tournament Selection, Single-Point Crossover, Mutation & Elitism."""
    t0 = time.perf_counter()
    rng = np.random.default_rng(seed)
    pools = _build_pools(df, constraints.selected_categories)
    n_genes = len(pools)

    def rand_chrom():
        return [int(rng.integers(0, len(pools[i]))) for i in range(n_genes)]

    population = [rand_chrom() for _ in range(pop_size)]
    evals = [evaluate_chromosome(c, pools, constraints, surrogate) for c in population]

    best_obj_history = []
    best_fit_history = []
    archive: dict[tuple[int, ...], dict] = {}

    for _ in range(generations):
        evals.sort(key=lambda x: x["objective"])
        for e in evals[:6]:
            archive[tuple(e["chrom"])] = e
        best_obj_history.append(evals[0]["objective"])
        best_fit_history.append(evals[0]["fitness"])

        # Elitism: keep top 2
        next_pop = [list(evals[0]["chrom"]), list(evals[1]["chrom"])]

        while len(next_pop) < pop_size:
            # Tournament selection (size 3)
            t1 = min(rng.choice(pop_size, size=3, replace=False), key=lambda idx: evals[idx]["objective"])
            t2 = min(rng.choice(pop_size, size=3, replace=False), key=lambda idx: evals[idx]["objective"])
            p1, p2 = evals[t1]["chrom"], evals[t2]["chrom"]

            # Single-point crossover
            if rng.random() < crossover_rate and n_genes > 1:
                pt = int(rng.integers(1, n_genes))
                c1 = p1[:pt] + p2[pt:]
                c2 = p2[:pt] + p1[pt:]
            else:
                c1, c2 = list(p1), list(p2)

            # Random gene mutation
            for child in (c1, c2):
                for g in range(n_genes):
                    if rng.random() < mutation_rate:
                        child[g] = int(rng.integers(0, len(pools[g])))
                if len(next_pop) < pop_size:
                    next_pop.append(child)

        population = next_pop
        evals = [evaluate_chromosome(c, pools, constraints, surrogate) for c in population]

    evals.sort(key=lambda x: x["objective"])
    for e in evals[:12]:
        archive[tuple(e["chrom"])] = e

    # Build 3 genuinely diverse Pareto-distinct solutions (Balanced/Best, Economy/Low-Power, High-Reliability/Perf)
    best_overall = min(archive.values(), key=lambda x: x["objective"])

    def _diverse_bom(score_fn, exclude_mpns: list[set[str]]) -> dict:
        # Search archive first for a meaningfully distinct candidate; also synthesize a Pareto-pole candidate
        pole_chrom = []
        for g_idx, pool in enumerate(pools):
            best_g = min(range(len(pool)), key=lambda idx: score_fn(pool[idx]))
            pole_chrom.append(best_g)
        pole_eval = evaluate_chromosome(pole_chrom, pools, constraints, surrogate)
        candidates = list(archive.values()) + [pole_eval]
        # Prefer candidates that differ from excluded BOMs in at least `min_diff_ratio` of parts
        min_diff = max(1, int(math.ceil(n_genes * min_diff_ratio)))
        diverse = [
            c for c in candidates
            if all(len({r["mpn"] for r in c["bom"]} - ex) >= min_diff for ex in exclude_mpns)
        ]
        pool_use = diverse if diverse else candidates
        return min(pool_use, key=lambda c: sum(score_fn(r) for r in c["bom"]))

    ex0 = {r["mpn"] for r in best_overall["bom"]}
    # Option 2: Cost & Power lean alternative (noticeably cheaper / lower power)
    opt_lean = _diverse_bom(
        lambda r: r["price_hkd"] * 1.15 + r["power_mw"] * 0.08,
        [ex0],
    )
    ex1 = {r["mpn"] for r in opt_lean["bom"]}
    # Option 3: High-Reliability / Performance industrial-grade alternative
    opt_pro = _diverse_bom(
        lambda r: -(r["perf_score"] * 2.0 + r["temp_max_c"] * 0.35) + r["price_hkd"] * 0.08,
        [ex0, ex1],
    )

    top_candidates = [best_overall, opt_lean, opt_pro]
    runtime_ms = (time.perf_counter() - t0) * 1000.0
    return {
        "method": "GA",
        "best": top_candidates[0],
        "top3": top_candidates,
        "obj_history": best_obj_history,
        "fit_history": best_fit_history,
        "runtime_ms": round(runtime_ms, 1),
    }


def run_random_selection(
    df: pd.DataFrame,
    constraints: DesignConstraints,
    surrogate: HardwareMLPSurrogate,
    steps: int = 60,
    samples_per_step: int = 20,
    seed: int = 5735,
) -> dict:
    """Baseline Random Search for benchmark comparison."""
    t0 = time.perf_counter()
    rng = np.random.default_rng(seed + 1)
    pools = _build_pools(df, constraints.selected_categories)
    n_genes = len(pools)

    best = None
    history = []
    for _ in range(steps):
        for _ in range(samples_per_step):
            c = [int(rng.integers(0, len(pools[i]))) for i in range(n_genes)]
            ev = evaluate_chromosome(c, pools, constraints, surrogate)
            if best is None or ev["objective"] < best["objective"]:
                best = ev
        history.append(best["objective"])

    return {
        "method": "Random Search",
        "best": best,
        "obj_history": history,
        "runtime_ms": round((time.perf_counter() - t0) * 1000.0, 1),
    }


def run_sa_selection(
    df: pd.DataFrame,
    constraints: DesignConstraints,
    surrogate: HardwareMLPSurrogate,
    steps: int = 60,
    inner_iters: int = 20,
    t0_temp: float = 1.5,
    alpha: float = 0.93,
    seed: int = 5735,
    init_chrom: list[int] | None = None,
) -> dict:
    """Pure Simulated Annealing component selector (also used as local refiner in Hybrid GA-SA)."""
    t_start = time.perf_counter()
    rng = np.random.default_rng(seed + 2)
    pools = _build_pools(df, constraints.selected_categories)
    n_genes = len(pools)

    curr_chrom = list(init_chrom) if init_chrom is not None else [int(rng.integers(0, len(pools[i]))) for i in range(n_genes)]
    curr = evaluate_chromosome(curr_chrom, pools, constraints, surrogate)
    best = curr
    T = t0_temp
    history = []

    for _ in range(steps):
        for _ in range(inner_iters):
            cand_chrom = list(curr["chrom"])
            g = int(rng.integers(0, n_genes))
            cand_chrom[g] = int(rng.integers(0, len(pools[g])))
            cand = evaluate_chromosome(cand_chrom, pools, constraints, surrogate)
            delta = cand["objective"] - curr["objective"]
            if delta < 0 or rng.random() < math.exp(-delta / max(T, 1e-6)):
                curr = cand
                if curr["objective"] < best["objective"]:
                    best = curr
        T *= alpha
        history.append(best["objective"])

    return {
        "method": "Pure SA",
        "best": best,
        "obj_history": history,
        "runtime_ms": round((time.perf_counter() - t_start) * 1000.0, 1),
    }


def run_hybrid_ga_sa_selection(
    df: pd.DataFrame,
    constraints: DesignConstraints,
    surrogate: HardwareMLPSurrogate,
    pop_size: int = 40,
    total_steps: int = 60,
    seed: int = 5735,
) -> dict:
    """Hybrid GA-SA (Section 12.3): GA global exploration (first 65%) followed by SA local refinement (last 35%)."""
    t_start = time.perf_counter()
    ga_gens = max(10, int(total_steps * 0.65))
    sa_steps = max(5, total_steps - ga_gens)

    ga_res = run_ga_selection(df, constraints, surrogate, pop_size=pop_size, generations=ga_gens, seed=seed)
    sa_res = run_sa_selection(
        df, constraints, surrogate,
        steps=sa_steps, inner_iters=25, t0_temp=0.45, alpha=0.90,
        seed=seed + 9, init_chrom=ga_res["best"]["chrom"],
    )
    best = sa_res["best"] if sa_res["best"]["objective"] <= ga_res["best"]["objective"] else ga_res["best"]
    combined_history = ga_res["obj_history"] + sa_res["obj_history"]
    return {
        "method": "Hybrid GA-SA",
        "best": best,
        "obj_history": combined_history,
        "runtime_ms": round((time.perf_counter() - t_start) * 1000.0, 1),
    }
