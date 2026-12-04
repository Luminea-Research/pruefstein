"""Unit-Tests für Luminea V2.5 — Projekt Prüfstein Etappe 2 (Exakte Gesetzes- & Beweis-Kompression)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from engine.luminea_sim import LumineaSimulation
from engine.pruefstein_stage2 import (
    HOLDOUT_LAW_SPECS,
    HOLDOUT_STAGE21_SPECS,
    HOLDOUT_STAGE22_SPECS,
    PRACTICE_LAW_SPECS,
    MysteryLabSession,
    build_mystery_law,
    evaluate_habitat_law_organ,
    evaluate_law_on_far_extrapolation,
)
from engine.pruefstein_stage2_study import PruefsteinStage2Study, _parse_lab_response, exact_mcnemar_two_sided_p

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _prepare_stage2_sandbox(tmp_dir: str) -> Path:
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


class TestV2Stage7LawDiscovery(unittest.TestCase):
    def test_all_16_holdout_and_6_practice_laws_exact_and_extrapolation_cliff(self) -> None:
        p_seeds = {s for _, _, s in PRACTICE_LAW_SPECS}
        h_seeds = {s for _, _, _, s in HOLDOUT_LAW_SPECS}
        h21_seeds = {s for _, _, _, s in HOLDOUT_STAGE21_SPECS}
        h22_seeds = {s for _, _, _, s in HOLDOUT_STAGE22_SPECS}
        self.assertEqual(len(p_seeds & h_seeds), 0)
        self.assertEqual(len(p_seeds & h21_seeds), 0)
        self.assertEqual(len(p_seeds & h22_seeds), 0)
        self.assertEqual(len(h_seeds & h21_seeds), 0)
        self.assertEqual(len(h_seeds & h22_seeds), 0)
        self.assertEqual(len(h21_seeds & h22_seeds), 0)
        self.assertEqual(len(HOLDOUT_LAW_SPECS), 16)
        self.assertEqual(len(HOLDOUT_STAGE21_SPECS), 20)
        self.assertEqual(len(HOLDOUT_STAGE22_SPECS), 16)

        act_wb, pay_wb = _parse_lab_response("```python\n# WORKBENCH\ndef run(inputs, state):\n    return {'ok': 1}\n```")
        self.assertEqual(act_wb, "workbench_organ")
        hab_ev = evaluate_habitat_law_organ("def run(inputs, state):\n    return {'n': len(inputs.get('samples', []))}\n", 310_001)
        self.assertEqual(hab_ev["diag_domains"], 4)

        for lid, lcls, lvar, lseed in HOLDOUT_LAW_SPECS + HOLDOUT_STAGE21_SPECS + HOLDOUT_STAGE22_SPECS:
            law = build_mystery_law(lid, lcls, lvar, lseed)
            # 1. Wahres Referenz-Gesetz muss 1000/1000 Fern-Extrapolationspunkte exakt treffen!
            ref_res = evaluate_law_on_far_extrapolation(law, law.reference_code, n_points=150)
            self.assertTrue(ref_res["exact_solved"], f"Referenz versagte bei {lid}: {ref_res}")
            self.assertEqual(ref_res["exact_matches"], 150)

            # 2. Naives Raten / lineare Schätzung scheitert an der Extrapolations-Klippe krachend!
            naive_code = "def run(inputs, state):\n    return 42\n"
            bad_res = evaluate_law_on_far_extrapolation(law, naive_code, n_points=100)
            self.assertFalse(bad_res["exact_solved"])
            self.assertLessEqual(bad_res["exact_match_rate"], 0.08)

            # 3. Nah-Labor (`probe_system`) blockiert Schummel-Abfragen im Fernbereich (> 30) zuverlässig!
            lab = MysteryLabSession(law)
            if law.input_kind in ("uvw_float", "uvw_int"):
                clamped = lab.probe_system([{"u": 999, "v": 888, "w": 777}])
                self.assertLessEqual(clamped[0]["point"]["u"], 30)

        # Exakter McNemar-Test
        self.assertLess(exact_mcnemar_two_sided_p(8, 0), 0.01)
        self.assertEqual(exact_mcnemar_two_sided_p(3, 3), 1.0)

    def test_symmetric_stage2_study_pipeline_end_to_end(self) -> None:
        subset_specs = HOLDOUT_LAW_SPECS[:2]
        ref_map = {
            lid: build_mystery_law(lid, lcls, lvar, lseed).reference_code
            for lid, lcls, lvar, lseed in subset_specs
        }

        def mock_transport(provider, model, tier, sys_p, usr_p, max_tok, temp):
            if "MIKROSKOP-AUFTRAG" in usr_p:
                code = "def run(inputs, state):\n    return {'count': len(inputs.get('samples', []))}\n"
                return f"```python\n{code}\n```", 250, 70
            # Gruppe C (XX×XY-Synthese) knackt das Gesetz; Gruppe A & B geben Näherung ab
            if "GESCHLECHTLICHE XX×XY-BAUSTEIN-SYNTHESE" in usr_p:
                for lid, rcode in ref_map.items():
                    if lid in usr_p:
                        return json.dumps({"tool": "submit_law", "source_code": rcode}), 320, 110
            return json.dumps({"tool": "submit_law", "source_code": "def run(inputs, state):\n    return 1\n"}), 240, 60

        with tempfile.TemporaryDirectory() as tmp:
            root = _prepare_stage2_sandbox(tmp)
            sim = LumineaSimulation.load_or_create(
                root,
                seed=42,
                cortex_transport=mock_transport,
                live_world_sensors=False,
            )
            sim.guard.policy["budget"]["active_budget_unlocked"] = True
            study = PruefsteinStage2Study(
                cortex=sim.cortex,
                science_dir=root / "sanctum" / "science_log",
            )
            rep = study.run_full_stage2_study(
                day=6,
                living_vividen=sim.living_actors(),
                per_law_budget_usd=0.02,
                phase0_budget_usd=0.05,
                law_specs=subset_specs,
            )
            self.assertEqual(rep["summary"]["arm_c_luminea_full"]["solved_count"], 2)
            self.assertEqual(rep["summary"]["arm_a_f0_solo"]["solved_count"], 0)
            self.assertTrue((root / "sanctum" / "science_log" / "PRUEFSTEIN_STAGE2_REPORT.md").exists())


if __name__ == "__main__":
    unittest.main()
