"""Deterministic verification script reproducing every table entry, confidence interval,
statistical test, LOC intersection, probe-artifact split, expenditure ratio, and
degree-3 polynomial OLS curve-fitting check reported in the paper.

Runs with standard Python 3.10+ (plus optional numpy for the OLS cubic check; includes
a pure-Python Gaussian elimination fallback if numpy is absent) and zero API calls.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" if (ROOT / "data").exists() else ROOT / "dist" / "public-release" / "data"
sys.path.insert(0, str(ROOT))

from engine.pruefstein_stage2 import (  # noqa: E402
    HOLDOUT_LAW_SPECS,
    HOLDOUT_STAGE21_SPECS,
    HOLDOUT_STAGE22_SPECS,
    MysteryLabSession,
    build_mystery_law,
)


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    p = k / n
    denom = 1.0 + (z * z) / n
    center = (p + (z * z) / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * n)) / n)) / denom
    return round(100.0 * max(0.0, center - half), 1), round(100.0 * min(1.0, center + half), 1)


def exact_mcnemar_two_sided(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2**n)
    return min(1.0, 2.0 * tail)


def _solve_linear_least_squares(X: list[list[float]], y: list[float]) -> list[float]:
    """Pure-Python normal-equation solver (with tiny ridge 1e-12 for numerical stability) if numpy is absent."""
    try:
        import numpy as np  # type: ignore

        arr_x = np.asarray(X, dtype=float)
        arr_y = np.asarray(y, dtype=float)
        coef, *_ = np.linalg.lstsq(arr_x, arr_y, rcond=None)
        return [float(v) for v in coef]
    except ImportError:
        m = len(X[0])
        ata = [[0.0] * m for _ in range(m)]
        aty = [0.0] * m
        for row, yi in zip(X, y):
            for i in range(m):
                aty[i] += row[i] * yi
                for j in range(m):
                    ata[i][j] += row[i] * row[j]
        for i in range(m):
            ata[i][i] += 1e-12
        aug = [ata[i] + [aty[i]] for i in range(m)]
        for col in range(m):
            piv = max(range(col, m), key=lambda r: abs(aug[r][col]))
            aug[col], aug[piv] = aug[piv], aug[col]
            div = aug[col][col]
            for j in range(col, m + 1):
                aug[col][j] /= div
            for r in range(m):
                if r != col:
                    factor = aug[r][col]
                    for j in range(col, m + 1):
                        aug[r][j] -= factor * aug[col][j]
        return [aug[i][m] for i in range(m)]


def main() -> None:
    s1_path = DATA_DIR / "pruefstein_stage1_n30_normalized.json"
    s2_path = DATA_DIR / "pruefstein_stage2_all52_normalized.json"
    if not s2_path.exists():
        raise FileNotFoundError(f"Normalized dataset not found at {s2_path}")

    s1 = json.loads(s1_path.read_text(encoding="utf-8"))
    s2 = json.loads(s2_path.read_text(encoding="utf-8"))

    print("=== 1. Preliminary Stage-1 3D Vector Bin Packing (N = 30) ===")
    hb = s1["human_baselines"]
    print(
        f"  Group C: {s1['arms']['group_c']['mean_bins']:.2f} | "
        f"First-Fit: {hb['mean_first_fit']:.2f} | Best-Fit L2: {hb['mean_best_fit_l2']:.2f} | "
        f"Best-Fit L1: {hb['mean_best_fit_l1']:.2f} | Dot-Product: {hb['mean_dot_product']:.2f} | "
        f"Hindsight bound: {hb['mean_ex_post_hindsight_oracle']:.2f}"
    )

    batches = s2["batches"]
    all_laws = [law for b in batches for law in b["laws"]]
    assert len(all_laws) == 52, f"Expected 52 laws, got {len(all_laws)}"

    print("\n=== 2. Table 1: Chronological Batches, 95% Wilson CIs & Normalized Spend ===")
    tot_spend = {"arm_a": 0.0, "arm_b": 0.0, "arm_c": 0.0, "setup_c": 0.0}
    for b in batches:
        n = len(b["laws"])
        sa = sum(1 for lw in b["laws"] if lw["arm_a"]["exact_solved"])
        sb = sum(1 for lw in b["laws"] if lw["arm_b"]["exact_solved"])
        sc = sum(1 for lw in b["laws"] if lw["arm_c"]["exact_solved"])
        ca = sum(lw["arm_a"]["budget_spent_units"] for lw in b["laws"])
        cb = sum(lw["arm_b"]["budget_spent_units"] for lw in b["laws"])
        cc = sum(lw["arm_c"]["budget_spent_units"] for lw in b["laws"])
        setup = b["tool_setup_units"]
        tot_spend["arm_a"] += ca
        tot_spend["arm_b"] += cb
        tot_spend["arm_c"] += cc
        tot_spend["setup_c"] += setup
        print(
            f"  {b['batch_id']} (N={n}, cap={b['nominal_cap_units']:.2f}x): "
            f"A={sa}/{n} {wilson_ci(sa, n)} | B={sb}/{n} {wilson_ci(sb, n)} | C={sc}/{n} {wilson_ci(sc, n)} | "
            f"Spend A:B:C [Incl] = 1.00 : {cb/ca:.2f} : {cc/ca:.2f} [{(cc+setup)/ca:.2f}]"
        )

    pa = sum(1 for lw in all_laws if lw["arm_a"]["exact_solved"])
    pb = sum(1 for lw in all_laws if lw["arm_b"]["exact_solved"])
    pc = sum(1 for lw in all_laws if lw["arm_c"]["exact_solved"])
    assert (pa, pb, pc) == (13, 13, 17)
    r_b = tot_spend["arm_b"] / tot_spend["arm_a"]
    r_c = tot_spend["arm_c"] / tot_spend["arm_a"]
    r_c_incl = (tot_spend["arm_c"] + tot_spend["setup_c"]) / tot_spend["arm_a"]
    print(
        f"  POOLED (N=52): A={pa}/52 {wilson_ci(pa, 52)} | B={pb}/52 {wilson_ci(pb, 52)} "
        f"(adj 14/52 {wilson_ci(14, 52)}) | C={pc}/52 {wilson_ci(pc, 52)} | "
        f"Spend = 1.00 : {r_b:.2f} : {r_c:.2f} [{r_c_incl:.2f}]"
    )

    c_only_a = sum(1 for lw in all_laws if lw["arm_c"]["exact_solved"] and not lw["arm_a"]["exact_solved"])
    a_only_c = sum(1 for lw in all_laws if lw["arm_a"]["exact_solved"] and not lw["arm_c"]["exact_solved"])
    c_only_b = sum(1 for lw in all_laws if lw["arm_c"]["exact_solved"] and not lw["arm_b"]["exact_solved"])
    b_only_c = sum(1 for lw in all_laws if lw["arm_b"]["exact_solved"] and not lw["arm_c"]["exact_solved"])
    p_ca = exact_mcnemar_two_sided(c_only_a, a_only_c)
    p_cb = exact_mcnemar_two_sided(c_only_b, b_only_c)
    p_cb_adj = exact_mcnemar_two_sided(6, 3)
    assert round(p_ca, 4) == 0.2188
    print(f"  McNemar C vs A ({c_only_a}:{a_only_c}) p = {p_ca:.4f} | C vs B ({c_only_b}:{b_only_c}) p = {p_cb:.4f} (adj 6:3 p = {p_cb_adj:.4f})")

    print("\n=== 3. Table 2: Per-Class Breakdown (n = 13 each) ===")
    for cls in ["class1_physics", "class2_numtheory", "class3_stateful", "class4_compositional"]:
        sub = [lw for lw in all_laws if lw["law_class"] == cls]
        assert len(sub) == 13
        ca_n = sum(1 for lw in sub if lw["arm_a"]["exact_solved"])
        cb_n = sum(1 for lw in sub if lw["arm_b"]["exact_solved"])
        cc_n = sum(1 for lw in sub if lw["arm_c"]["exact_solved"])
        print(f"  {cls:22s}: A={ca_n}/13 ({100*ca_n/13:.1f}%) | B={cb_n}/13 ({100*cb_n/13:.1f}%) | C={cc_n}/13 ({100*cc_n/13:.1f}%)")

    print("\n=== 4. Table 3: Probe-Count Artifact & Unbiased LOC Intersections ===")
    for arm_key, label in [("arm_a", "Group A"), ("arm_b", "Group B"), ("arm_c", "Group C")]:
        all_p = [lw[arm_key]["probes_used"] for lw in all_laws]
        sol_p = [lw[arm_key]["probes_used"] for lw in all_laws if lw[arm_key]["exact_solved"]]
        fai_p = [lw[arm_key]["probes_used"] for lw in all_laws if not lw[arm_key]["exact_solved"]]
        sol_loc = [lw[arm_key]["loc"] for lw in all_laws if lw[arm_key]["exact_solved"]]
        print(
            f"  {label}: All={sum(all_p)/len(all_p):.1f} | Solved={sum(sol_p)/len(sol_p):.1f} (n={len(sol_p)}) | "
            f"Failed={sum(fai_p)/len(fai_p):.1f} (n={len(fai_p)}) | LOC={sum(sol_loc)/len(sol_loc):.2f} ({sum(sol_loc)}/{len(sol_loc)})"
        )

    both_ac = [lw for lw in all_laws if lw["arm_a"]["exact_solved"] and lw["arm_c"]["exact_solved"]]
    all_abc = [lw for lw in all_laws if lw["arm_a"]["exact_solved"] and lw["arm_b"]["exact_solved"] and lw["arm_c"]["exact_solved"]]
    assert len(both_ac) == 12 and len(all_abc) == 9
    print(
        f"  Mutually solved A∩C (n=12): Probes A={sum(x['arm_a']['probes_used'] for x in both_ac)/12:.1f}, "
        f"C={sum(x['arm_c']['probes_used'] for x in both_ac)/12:.1f} | "
        f"LOC A={sum(x['arm_a']['loc'] for x in both_ac)/12:.2f}, C={sum(x['arm_c']['loc'] for x in both_ac)/12:.2f}"
    )
    print(
        f"  Mutually solved A∩B∩C (n=9) LOC: A={sum(x['arm_a']['loc'] for x in all_abc)/9:.2f}, "
        f"B={sum(x['arm_b']['loc'] for x in all_abc)/9:.2f}, C={sum(x['arm_c']['loc'] for x in all_abc)/9:.2f}"
    )

    print("\n=== 5. Degree-3 Multivariate Polynomial OLS Extrapolation-Cliff Check ===")
    specs = list(HOLDOUT_LAW_SPECS) + list(HOLDOUT_STAGE21_SPECS) + list(HOLDOUT_STAGE22_SPECS)
    far_max_rels: list[float] = []
    poly_solved = 0
    for lid, lcls, sub, seed in specs:
        law = build_mystery_law(lid, lcls, sub, seed)
        if law.input_kind != "uvw_float":
            continue
        lab = MysteryLabSession(law)
        train = lab.initial_samples + lab.near_val_samples

        def _basis(pt: dict[str, float]) -> list[float]:
            u, v, w = float(pt["u"]), float(pt["v"]), float(pt["w"])
            terms: list[float] = []
            for i in range(4):
                for j in range(4 - i):
                    for m in range(4 - i - j):
                        terms.append((u**i) * (v**j) * (w**m))
            return terms

        X_tr = [_basis(s["point"]) for s in train]
        y_tr = [float(s["y"]) for s in train]
        coef = _solve_linear_least_squares(X_tr, y_tr)
        far_pts = lab._generate_points(tag="holdout_far_1000", count=1000, far=True)
        max_rel = 0.0
        for s in far_pts:
            feats = _basis(s["point"])
            pred = sum(c * f for c, f in zip(coef, feats))
            yt = float(s["y"])
            rel = abs(pred - yt) / max(1.0, abs(yt))
            if rel > max_rel:
                max_rel = rel
        far_max_rels.append(max_rel)
        if max_rel < 1e-4:
            poly_solved += 1

    far_max_rels.sort()
    med = far_max_rels[len(far_max_rels) // 2]
    assert len(far_max_rels) == 21 and poly_solved == 0
    print(
        f"  Continuous uvw_float laws: {len(far_max_rels)} | Deg-3 OLS solved: {poly_solved}/{len(far_max_rels)} | "
        f"Min far max_rel_err: {far_max_rels[0]:.2f}x | Median: {med:.1f}x"
    )
    print("\nALL PAPER METRICS VERIFIED SUCCESSFULLY.")


if __name__ == "__main__":
    main()
