"""Luminea V2.5 („Projekt Prüfstein“ — Etappe 1):
Mehrdimensionales Echtzeit-Ressourcen- & Container-Packing unter Stör-/Phasen-Kopplung (CVBP-TI).

Wissenschaftlicher Prüfstein mit 100 % exaktem, deterministischem Wahrheits-Orakel:
- Keinerlei Spielzeug-Näherung und 0 % Trainingsdaten-Auswendiglernen (kryptographisch abgeleitete Live-Ströme).
- Reales NP-hartes Online-Entscheidungsproblem aus Rechenzentren-Scheduling, Container-Stauung & Chip-Belegung:
  Aufträge treffen einzeln in Echtzeit ein (`r0`: Compute, `r1`: Memory, `r2`: I/O, `phi`: Phasen-/Abwärme-Profil)
  und müssen sofort einem offenen Server/Container zugewiesen werden (oder `-1` öffnet gezielt einen neuen Container).
- Nichtlineare Phasen-Interferenz: Treffen gleichphasige Spitzenlasten im selben Container aufeinander, entsteht
  reale thermische/Cache-Zusatzlast (`therm_penalty`); gegenphasige Lasten (`Δphi ≈ 0.5`) koexistieren verlustfrei!
- Vier etablierte menschliche Industrie-Referenzalgorithmen als harte Null-Linie (`0,00 USD`):
  1. `First-Fit` (FF)
  2. `Best-Fit L1` (BF-L1)
  3. `Best-Fit L2` (BF-L2)
  4. `Dot-Product` (DP — Microsoft Research Mehrkomponenten-Standardheuristik nach Panigrahy et al.)
"""

from __future__ import annotations

import hashlib
import math
import random
import time
from dataclasses import dataclass
from typing import Any

from .organ_sandbox import (
    ALLOWED_CONTAINER_METHODS,
    ALLOWED_MATH_ATTRS,
    ALLOWED_STATS_ATTRS,
    MAX_EXECUTION_STEPS,
    OrganExecutionError,
    _safe_pow,
    _safe_range,
    validate_and_compile_organ_ast,
)
import statistics

# Strikt getrennte Seed-Räume (verhindert jegliches Daten-Leakage in die Abschluss-Studie!):
# - Live-Luminea-Evolution: 100_000 .. 499_999
# - Kontroll-Validierung (für Arm A / B / C Modellwahl): 500_001 .. 500_006
# - Gesperrte Blind-Abschlussstudie (N = 30): 900_001 .. 900_030
VALIDATION_SEEDS: tuple[int, ...] = (500_001, 500_002, 500_003, 500_004, 500_005, 500_006)
HOLDOUT_STUDY_SEEDS: tuple[int, ...] = tuple(900_001 + i for i in range(30))


@dataclass(frozen=True)
class WorkloadItem:
    step: int
    r0: float   # Compute-Bedarf
    r1: float   # Memory-Bedarf
    r2: float   # I/O-Bandbreiten-Bedarf
    phi: float  # Zyklische Last-/Thermik-Phase in [0.0, 1.0)


def count_clean_loc(source_code: str) -> int:
    """Zählt echte ausführbare Code-Zeilen (ohne Leerzeilen & reine Kommentare) als Nachvollziehbarkeits-KPI."""
    cnt = 0
    for ln in (source_code or "").splitlines():
        s = ln.strip()
        if s and not s.startswith("#"):
            cnt += 1
    return cnt


def _seeded_rng(domain: str, seed: int) -> random.Random:
    digest = hashlib.sha256(f"pruefstein-cvbp-v1::{domain}::{seed}".encode("utf-8")).digest()
    return random.Random(int.from_bytes(digest[:16], "big"))


def generate_workload_stream(seed: int, n_items: int = 120) -> list[WorkloadItem]:
    """Erzeugt einen realistischen, nicht-stationären Industrie-Auftragsstrom mit Phasen-Wellen & Engpass-Wechseln."""
    rng = _seeded_rng("stream", seed)
    wave_period = rng.uniform(16.0, 34.0)
    phase_drift = rng.uniform(0.0, 1.0)
    skew_mode = seed % 4

    items: list[WorkloadItem] = []
    for t in range(n_items):
        wave = 0.5 + 0.5 * math.sin(2.0 * math.pi * t / wave_period)
        archetype_roll = rng.random()

        # Wechselnde reale Last-Archetypen (Compute-Spitzen, Memory-Container, I/O-Streams, Mikroservices)
        if archetype_roll < (0.36 if wave > 0.55 else 0.18):
            # Compute-lastiger Burst-Job (hohe Thermik-Empfindlichkeit bei Phasengleichlauf!)
            r0 = rng.uniform(0.34, 0.58)
            r1 = rng.uniform(0.07, 0.23)
            r2 = rng.uniform(0.07, 0.22)
            base_phi = (phase_drift + 0.12 * wave + rng.gauss(0.0, 0.06)) % 1.0
        elif archetype_roll < 0.58:
            # Memory-intensiver Analyse-/Datenbank-Job (oft gegenphasig nutzbar!)
            r0 = rng.uniform(0.08, 0.24)
            r1 = rng.uniform(0.34, 0.58)
            r2 = rng.uniform(0.09, 0.26)
            base_phi = (phase_drift + 0.50 + rng.gauss(0.0, 0.09)) % 1.0
        elif archetype_roll < 0.80:
            # I/O-intensiver Streaming-Knoten
            r0 = rng.uniform(0.09, 0.25)
            r1 = rng.uniform(0.09, 0.25)
            r2 = rng.uniform(0.34, 0.59)
            base_phi = (phase_drift + 0.28 + rng.gauss(0.0, 0.12)) % 1.0
        else:
            # Kompakte Ausgleichs-Mikroservices
            r0 = rng.uniform(0.12, 0.31)
            r1 = rng.uniform(0.12, 0.31)
            r2 = rng.uniform(0.12, 0.31)
            base_phi = rng.random()

        # Leichte stromspezifische Ressourcen-Knappheitsdrift
        if skew_mode == 1:
            r0 = min(0.64, r0 * 1.08)
        elif skew_mode == 2:
            r1 = min(0.64, r1 * 1.08)
        elif skew_mode == 3:
            r2 = min(0.64, r2 * 1.08)

        items.append(
            WorkloadItem(
                step=t,
                r0=round(r0, 4),
                r1=round(r1, 4),
                r2=round(r2, 4),
                phi=round(base_phi % 1.0, 4),
            )
        )
    return items


def _bin_candidate_eval(bin_state: list[float], item: WorkloadItem) -> tuple[bool, float, float, float, float]:
    """Prüft exakt die physikalische Zulässigkeit & thermische Phasen-Interferenz in Container `bin_state`.
    `bin_state = [u0, u1, u2, count, cos_sum, sin_sum]`
    Rückgabe: `(feasible, eff0, eff1, therm_total, phase_align)`
    """
    u0, u1, u2, cnt, c_sum, s_sum = bin_state
    if cnt <= 0.0:
        align = 0.0
        therm0 = 0.0
        therm1 = 0.0
    else:
        mean_phi = (math.atan2(s_sum, c_sum) / (2.0 * math.pi)) % 1.0
        align = max(0.0, math.cos(2.0 * math.pi * (item.phi - mean_phi)))
        scale = min(3.0, cnt) * (align * align)
        therm0 = 0.28 * item.r0 * scale
        therm1 = 0.16 * item.r1 * scale

    eff0 = item.r0 + therm0
    eff1 = item.r1 + therm1
    eff2 = item.r2
    if (u0 + eff0 <= 1.000001) and (u1 + eff1 <= 1.000001) and (u2 + eff2 <= 1.000001):
        return True, eff0, eff1, (therm0 + therm1), align
    return False, eff0, eff1, (therm0 + therm1), align


def _apply_placement(bins: list[list[float]], chosen_idx: int, item: WorkloadItem) -> float:
    """Führt eine Platzierung aus (oder öffnet bei Ungültigkeit / `-1` deterministisch einen neuen Container)."""
    ang = 2.0 * math.pi * item.phi
    c_i, s_i = math.cos(ang), math.sin(ang)
    if 0 <= chosen_idx < len(bins):
        ok, eff0, eff1, therm, _ = _bin_candidate_eval(bins[chosen_idx], item)
        if ok:
            b = bins[chosen_idx]
            b[0] += eff0
            b[1] += eff1
            b[2] += item.r2
            b[3] += 1.0
            b[4] += c_i
            b[5] += s_i
            return therm

    # Neuer Container (0 Phasen-Interferenz beim Erstbezug)
    bins.append([item.r0, item.r1, item.r2, 1.0, c_i, s_i])
    return 0.0


def run_human_heuristic_on_stream(stream: list[WorkloadItem], heuristic: str) -> dict[str, Any]:
    """Berechnet exakt eine der 4 menschlichen Referenz-Heuristiken auf `stream`."""
    bins: list[list[float]] = []
    total_therm = 0.0
    sum_r0, sum_r1, sum_r2 = 0.01, 0.01, 0.01

    for item in stream:
        sum_r0 += item.r0
        sum_r1 += item.r1
        sum_r2 += item.r2

        chosen = -1
        best_score = -1e18

        for idx, b in enumerate(bins):
            ok, eff0, eff1, therm, _ = _bin_candidate_eval(b, item)
            if not ok:
                continue
            if heuristic == "first_fit":
                chosen = idx
                break
            after0 = 1.0 - (b[0] + eff0)
            after1 = 1.0 - (b[1] + eff1)
            after2 = 1.0 - (b[2] + item.r2)
            if heuristic == "best_fit_l1":
                sc = -(after0 + after1 + after2)
            elif heuristic == "best_fit_l2":
                sc = -(after0 * after0 + after1 * after1 + after2 * after2)
            elif heuristic == "dot_product":
                # Microsoft Research Panigrahy et al.: Knappheitsgewichtetes Skalarprodukt
                rem0, rem1, rem2 = 1.0 - b[0], 1.0 - b[1], 1.0 - b[2]
                sc = sum_r0 * eff0 * rem0 + sum_r1 * eff1 * rem1 + sum_r2 * item.r2 * rem2
            else:
                raise ValueError(f"Unbekannte Referenz-Heuristik: {heuristic}")

            if sc > best_score:
                best_score = sc
                chosen = idx

        total_therm += _apply_placement(bins, chosen, item)

    return {
        "bins_used": len(bins),
        "total_thermal_waste": round(total_therm, 4),
    }


def evaluate_human_baselines(seeds: tuple[int, ...] | list[int], n_items: int = 120) -> dict[str, Any]:
    """Liefert die exakten menschlichen Industrie-Referenzwerte über alle angegebenen `seeds`."""
    per_seed: list[dict[str, Any]] = []
    for sd in seeds:
        st = generate_workload_stream(sd, n_items=n_items)
        ff = run_human_heuristic_on_stream(st, "first_fit")["bins_used"]
        bf1 = run_human_heuristic_on_stream(st, "best_fit_l1")["bins_used"]
        bf2 = run_human_heuristic_on_stream(st, "best_fit_l2")["bins_used"]
        dp = run_human_heuristic_on_stream(st, "dot_product")["bins_used"]
        per_seed.append(
            {
                "seed": sd,
                "first_fit": ff,
                "best_fit_l1": bf1,
                "best_fit_l2": bf2,
                "dot_product": dp,
                "human_sota_best": min(ff, bf1, bf2, dp),
            }
        )
    n = max(1, len(per_seed))
    return {
        "per_seed": per_seed,
        "mean_first_fit": round(sum(x["first_fit"] for x in per_seed) / n, 3),
        "mean_best_fit_l1": round(sum(x["best_fit_l1"] for x in per_seed) / n, 3),
        "mean_best_fit_l2": round(sum(x["best_fit_l2"] for x in per_seed) / n, 3),
        "mean_dot_product": round(sum(x["dot_product"] for x in per_seed) / n, 3),
        "mean_human_sota": round(sum(x["human_sota_best"] for x in per_seed) / n, 3),
    }


def _make_sandbox_runner(source_code: str):
    """Kompiliert AST-sicher ein Python-Organ für schnelle Mehr-Schritt-Prüfstein-Auswertung."""
    compiled = validate_and_compile_organ_ast(source_code)
    steps_left = [MAX_EXECUTION_STEPS]

    def _consume_fuel() -> None:
        steps_left[0] -= 1
        if steps_left[0] <= 0:
            raise OrganExecutionError(
                f"Schrittbudget ({MAX_EXECUTION_STEPS}) im Prüfstein-Organ überschritten."
            )

    safe_builtins = {
        "abs": abs,
        "min": min,
        "max": max,
        "sum": sum,
        "len": len,
        "round": round,
        "sorted": sorted,
        "range": _safe_range,
        "enumerate": enumerate,
        "zip": zip,
        "float": float,
        "int": int,
        "bool": bool,
        "list": list,
        "dict": dict,
    }
    sandbox_globals: dict[str, Any] = {
        "__builtins__": safe_builtins,
        "math": math,
        "statistics": statistics,
        "_consume_fuel": _consume_fuel,
        "_safe_pow": _safe_pow,
    }
    exec(compiled, sandbox_globals)  # noqa: S102
    run_fn = sandbox_globals["run"]

    def _call(inputs: dict[str, Any], state: dict[str, Any]) -> Any:
        steps_left[0] = MAX_EXECUTION_STEPS
        try:
            return run_fn(inputs, state)
        except OrganExecutionError:
            raise
        except Exception as exc:
            raise OrganExecutionError(f"{type(exc).__name__}: {exc}") from exc

    return _call


def _extract_chosen_bin_idx(raw_out: Any) -> int:
    if isinstance(raw_out, bool) or raw_out is None:
        return -1
    if isinstance(raw_out, (int, float)):
        return int(raw_out)
    if isinstance(raw_out, dict):
        for k in ("bin_idx", "idx", "choice", "selected_bin"):
            if k in raw_out and raw_out[k] is not None:
                return int(raw_out[k])
    return -1


def evaluate_organ_on_streams(
    *,
    solver_code: str,
    seeds: tuple[int, ...] | list[int],
    sensor_code: str | None = None,
    n_items: int = 120,
) -> dict[str, Any]:
    """Wertet ein `(Sensor-Organ, Solver-Organ)`-Paar exakt und deterministisch gegen alle 4 menschlichen
    Industrie-Referenzalgorithmen aus und liefert harte Realwelt-KPIs + physikalische Engpass-Forensik!"""
    t0 = time.perf_counter()
    solver_fn = _make_sandbox_runner(solver_code)
    sensor_fn = _make_sandbox_runner(sensor_code) if sensor_code else None
    solver_loc = count_clean_loc(solver_code)
    sensor_loc = count_clean_loc(sensor_code) if sensor_code else 0

    human_ref = evaluate_human_baselines(seeds, n_items=n_items)
    ref_by_seed = {r["seed"]: r for r in human_ref["per_seed"]}

    per_seed_bins: list[int] = []
    per_seed_details: list[dict[str, Any]] = []
    total_therm_all = 0.0
    stranded_sums = [0.0, 0.0, 0.0]
    total_bins_opened = 0
    deliberate_new_bins = 0

    for sd in seeds:
        stream = generate_workload_stream(sd, n_items=n_items)
        bins: list[list[float]] = []
        solver_state: dict[str, Any] = {}
        sensor_state: dict[str, Any] = {}
        recent_items: list[dict[str, float]] = []
        stream_therm = 0.0

        for idx_step, item in enumerate(stream):
            progress = round(idx_step / max(1, n_items), 4)
            feasible_list: list[dict[str, Any]] = []
            for b_idx, b in enumerate(bins):
                ok, eff0, eff1, therm, align = _bin_candidate_eval(b, item)
                if ok:
                    rem0 = round(1.0 - b[0], 5)
                    rem1 = round(1.0 - b[1], 5)
                    rem2 = round(1.0 - b[2], 5)
                    feasible_list.append(
                        {
                            "idx": b_idx,
                            "rem0": rem0,
                            "rem1": rem1,
                            "rem2": rem2,
                            "after_rem0": round(1.0 - (b[0] + eff0), 5),
                            "after_rem1": round(1.0 - (b[1] + eff1), 5),
                            "after_rem2": round(1.0 - (b[2] + item.r2), 5),
                            "therm_penalty": round(therm, 5),
                            "phase_align": round(align, 4),
                            "count": int(b[3]),
                        }
                    )

            sensor_out: dict[str, Any] = {}
            if sensor_fn is not None:
                n_b = len(bins)
                m0 = round(sum(1.0 - b[0] for b in bins) / n_b, 4) if n_b else 1.0
                m1 = round(sum(1.0 - b[1] for b in bins) / n_b, 4) if n_b else 1.0
                m2 = round(sum(1.0 - b[2] for b in bins) / n_b, 4) if n_b else 1.0
                s_raw = sensor_fn(
                    {
                        "mode": "pruefstein_sensor",
                        "recent_items": recent_items[-16:],
                        "open_bins_summary": {"count": n_b, "mean_rem0": m0, "mean_rem1": m1, "mean_rem2": m2},
                        "progress": progress,
                    },
                    sensor_state,
                )
                if isinstance(s_raw, dict):
                    sensor_out = s_raw

            if feasible_list:
                raw_choice = solver_fn(
                    {
                        "mode": "pruefstein_solver",
                        "item": {
                            "r0": item.r0,
                            "r1": item.r1,
                            "r2": item.r2,
                            "phi": item.phi,
                            "progress": progress,
                        },
                        "feasible_bins": feasible_list,
                        "sensor": sensor_out,
                        "open_bins_count": len(bins),
                    },
                    solver_state,
                )
                chosen_idx = _extract_chosen_bin_idx(raw_choice)
                if chosen_idx < 0:
                    deliberate_new_bins += 1
            else:
                chosen_idx = -1

            stream_therm += _apply_placement(bins, chosen_idx, item)
            recent_items.append({"r0": item.r0, "r1": item.r1, "r2": item.r2, "phi": item.phi})

        b_cnt = len(bins)
        per_seed_bins.append(b_cnt)
        total_therm_all += stream_therm
        total_bins_opened += b_cnt
        for b in bins:
            stranded_sums[0] += max(0.0, 1.0 - b[0])
            stranded_sums[1] += max(0.0, 1.0 - b[1])
            stranded_sums[2] += max(0.0, 1.0 - b[2])

        ref = ref_by_seed[sd]
        per_seed_details.append(
            {
                "seed": sd,
                "bins_used": b_cnt,
                "best_fit_l1": ref["best_fit_l1"],
                "dot_product": ref["dot_product"],
                "human_sota_best": ref["human_sota_best"],
            }
        )

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    n_s = max(1, len(per_seed_bins))
    mean_bins = round(sum(per_seed_bins) / n_s, 3)
    mean_bf = human_ref["mean_best_fit_l1"]
    mean_dp = human_ref["mean_dot_product"]
    mean_sota = human_ref["mean_human_sota"]
    mean_ff = human_ref["mean_first_fit"]

    sav_vs_bf_pct = round(((mean_bf - mean_bins) / max(1.0, mean_bf)) * 100.0, 2)
    sav_vs_sota_pct = round(((mean_sota - mean_bins) / max(1.0, mean_sota)) * 100.0, 2)
    sav_vs_ff_pct = round(((mean_ff - mean_bins) / max(1.0, mean_ff)) * 100.0, 2)

    tb = max(1, total_bins_opened)
    stranded = [round(s / tb, 3) for s in stranded_sums]
    util_pct = round((1.0 - sum(stranded) / 3.0) * 100.0, 1)
    mean_therm_per_stream = round(total_therm_all / n_s, 3)

    dim_names = ("Compute r0", "Memory r1", "I/O r2")
    worst_dim_i = max(range(3), key=lambda k: stranded[k])
    if mean_therm_per_stream > 2.1:
        hint = (
            f"Hoher Phasen-Interferenzverlust ({mean_therm_per_stream:.2f}/Strom): Paare stärker gegenphasige Jobs "
            f"(`phase_align` klein halten, `therm_penalty` bestrafen)!"
        )
    elif deliberate_new_bins > n_items * n_s * 0.14:
        hint = (
            f"Zu häufiges Öffnen neuer Container ({deliberate_new_bins}× `-1`): Reserviere neue Container nur bei "
            "extremer Phasen-Kollision!"
        )
    else:
        hint = (
            f"Größter ungenutzter Restraum liegt auf `{dim_names[worst_dim_i]}` ({stranded[worst_dim_i]*100:.0f}% frei): "
            "Gewichte knappe Dimensionen asymmetrisch (Vektor-Komplementarität statt bloßem Rest-Minimum)!"
        )

    return {
        "mean_bins": mean_bins,
        "mean_first_fit": mean_ff,
        "mean_best_fit_l1": mean_bf,
        "mean_dot_product": mean_dp,
        "mean_human_sota": mean_sota,
        "savings_vs_first_fit_pct": sav_vs_ff_pct,
        "savings_vs_best_fit_pct": sav_vs_bf_pct,
        "savings_vs_human_sota_pct": sav_vs_sota_pct,
        "utilization_pct": util_pct,
        "total_loc": solver_loc + sensor_loc,
        "solver_loc": solver_loc,
        "sensor_loc": sensor_loc,
        "eval_ms": elapsed_ms,
        "per_seed": per_seed_details,
        "forensics": {
            "mean_thermal_waste": mean_therm_per_stream,
            "stranded_capacity_by_dim": stranded,
            "deliberate_new_bins": deliberate_new_bins,
            "engineering_hint": hint,
        },
    }
