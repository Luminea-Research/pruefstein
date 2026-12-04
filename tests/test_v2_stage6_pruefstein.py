"""Unit-Tests für Luminea V2.5 („Projekt Prüfstein“ — Etappe 1: 3D-Online-Packing & 3-Wege-Studie)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from engine.luminea_sim import LumineaSimulation
from engine.pruefstein_study import PruefsteinThreeWayStudy, paired_wilcoxon_and_ttest
from engine.pruefstein_v1 import (
    HOLDOUT_STUDY_SEEDS,
    VALIDATION_SEEDS,
    evaluate_human_baselines,
    evaluate_organ_on_streams,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _prepare_pruefstein_sandbox(tmp_dir: str) -> Path:
    root = Path(tmp_dir)
    (root / "sanctum" / "ledger").mkdir(parents=True)
    (root / "sanctum" / "state").mkdir(parents=True)
    (root / "sanctum" / "science_log").mkdir(parents=True)
    (root / "engine").mkdir(parents=True)
    (root / "luminea").mkdir(parents=True)
    (root / "sanctum" / "policy.json").write_text(
        (PROJECT_ROOT / "sanctum" / "policy.json").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    return root


class TestV2Stage6Pruefstein(unittest.TestCase):
    def test_oracle_seed_isolation_and_wilcoxon_statistics(self) -> None:
        self.assertEqual(len(set(VALIDATION_SEEDS) & set(HOLDOUT_STUDY_SEEDS)), 0)
        hb = evaluate_human_baselines(VALIDATION_SEEDS[:3], n_items=80)
        self.assertGreater(hb["mean_human_sota"], 15.0)
        self.assertLessEqual(hb["mean_human_sota"], hb["mean_first_fit"])

        # Gepaarter Wilcoxon-Test erkennt klaren Vorsprung auf N=20 Strömen mit p < 0.01
        bins_fn = [38, 39, 37, 40, 38, 39, 36, 41, 38, 37, 39, 38, 40, 37, 38, 39, 37, 38, 40, 38]
        bins_f0 = [40, 41, 39, 41, 40, 40, 39, 42, 40, 39, 41, 40, 40, 39, 40, 41, 39, 40, 42, 40]
        st = paired_wilcoxon_and_ttest(bins_fn, bins_f0)
        self.assertTrue(st["significant_p01"])
        self.assertGreater(st["mean_bins_saved"], 1.5)

    def test_luminea_pruefstein_evolution_and_three_way_study(self) -> None:
        strong_solver = (
            "def run(inputs, state):\n"
            "    it = inputs['item']\n"
            "    sen = inputs['sensor']\n"
            "    w0 = sen.get('w0', 1.1)\n"
            "    best_i = -1\n"
            "    best_sc = -9999.0\n"
            "    for b in inputs['feasible_bins']:\n"
            "        fit = w0 * it['r0'] * b['rem0'] + it['r1'] * b['rem1'] + it['r2'] * b['rem2']\n"
            "        rem_sum = b['after_rem0'] + b['after_rem1'] + b['after_rem2']\n"
            "        sc = 2.2 * fit - 0.65 * rem_sum - 3.6 * b['therm_penalty']\n"
            "        if sc > best_sc:\n"
            "            best_sc = sc\n"
            "            best_i = b['idx']\n"
            "    return best_i\n"
        )
        weak_solver = (
            "def run(inputs, state):\n"
            "    return inputs['feasible_bins'][0]['idx']\n"
        )
        sensor_code = (
            "def run(inputs, state):\n"
            "    rec = inputs['recent_items']\n"
            "    if not rec:\n"
            "        return {'w0': 1.0}\n"
            "    m0 = sum(x['r0'] for x in rec) / len(rec)\n"
            "    return {'w0': 1.0 + m0}\n"
        )

        def mock_transport(provider, model, tier, sys_p, usr_p, max_tok, temp):
            if "ASEXUELLE WEITERENTWICKLUNG" in usr_p or "F0-Solo" in sys_p or "AUFGABE (Reale 3D-Online" in usr_p:
                return f"```python\n{weak_solver}\n```", 300, 90
            if "AGENTEN-SCHRITT 1" in usr_p:
                act = {
                    "tool": "forge_organ",
                    "name": "StreamSkewSensor",
                    "kind": "sensor",
                    "purpose": "Misst Compute-Last-Schiefe",
                    "source_code": sensor_code,
                }
                return f"[NAME] KaelPionier\n[SELBSTKRITIK & HYPOTHESE]\nBaue Sensor.\n[AKTION]\n{json.dumps(act)}", 320, 110
            if "AGENTEN-SCHRITT 2" in usr_p:
                act = {
                    "tool": "forge_organ",
                    "name": "PhaseVectorPacker",
                    "kind": "actuator_tuner",
                    "purpose": "Minimiert Thermik & Vektor-Verschnitt",
                    "source_code": strong_solver,
                }
                return f"[SELBSTKRITIK & HYPOTHESE]\nBaue Solver.\n[AKTION]\n{json.dumps(act)}", 350, 130
            return "[SELBSTKRITIK & HYPOTHESE]\nFertig.\n[AKTION]\n{\"tool\": \"conclude_turn\"}", 180, 40

        with tempfile.TemporaryDirectory() as tmp:
            root = _prepare_pruefstein_sandbox(tmp)
            sim = LumineaSimulation.load_or_create(
                root,
                seed=42,
                cortex_transport=mock_transport,
                live_world_sensors=False,
                pruefstein_override=True,
            )
            out = sim.step_tick(authorize_session_budget=True)
            self.assertEqual(out["tick"], 1)
            self.assertGreaterEqual(len(sim.runner.pruefstein_records), 2)

            # Starte die 3-Wege-Studie mit Mock-Transport
            sim.guard.policy["budget"]["active_budget_unlocked"] = True
            study = PruefsteinThreeWayStudy(
                cortex=sim.cortex,
                science_dir=root / "sanctum" / "science_log",
            )
            arm_a = study.run_arm_a_f0_solo(day=6, target_budget_usd=0.002)
            arm_b = study.run_arm_b_asexual_funsearch(day=6, target_budget_usd=0.002)
            best_c = min(sim.runner.pruefstein_records.values(), key=lambda r: r["val_mean_bins"])
            arm_c = {
                "budget_spent_usd": 0.004,
                "champion": {
                    "author_or_provider": best_c["author_name"],
                    "generation": best_c["generation"],
                    "code": best_c["solver_code"],
                    "sensor_code": best_c.get("sensor_code"),
                },
            }
            rep = study.evaluate_final_holdout_suite(
                arm_a=arm_a,
                arm_b=arm_b,
                arm_c_iso=arm_c,
                arm_c_full=arm_c,
            )
            self.assertLess(
                rep["arms"]["arm_c_luminea_full"]["mean_bins"],
                rep["arms"]["arm_a_f0_solo"]["mean_bins"],
            )
            self.assertTrue((root / "sanctum" / "science_log" / "PRUEFSTEIN_STAGE1_REPORT.md").exists())


if __name__ == "__main__":
    unittest.main()
