"""Unit-Tests für V2 Etappe 2 (Organ-Schmiede & 3-Stufen-Gedächtnis) & Etappe 3 (V2-Genetik & Meiose)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from engine.genome_v2 import ALLOWED_PROVIDERS, create_octad_founders
from engine.memory import ThreeTierMemory
from engine.organ_sandbox import (
    OrganExecutionError,
    OrganSandboxRegistry,
    OrganSecurityError,
)
from engine.psyche_v2 import PsycheV2
from engine.reproduction_v2 import ReproductionEngineV2


class TestV2Stage2AndStage3(unittest.TestCase):
    def test_hermetic_multiline_organ_sandbox_peer_review_fork_and_royalties(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            reg = OrganSandboxRegistry(Path(tmp) / "organs")

            # 1. Sicherheits-Käfig blockiert Imports, Dunder-Zugriff und Endlosschleifen zuverlässig
            with self.assertRaises(OrganSecurityError):
                reg.register_or_fork_organ(
                    tick=1,
                    author_id="viv-1",
                    author_name="Nyx",
                    name="BreakoutImport",
                    kind="sensor",
                    source_code="import os\ndef run(inputs, state):\n    return os.getcwd()",
                )
            with self.assertRaises(OrganSecurityError):
                reg.register_or_fork_organ(
                    tick=1,
                    author_id="viv-1",
                    author_name="Nyx",
                    name="BreakoutDunder",
                    kind="sensor",
                    source_code="def run(inputs, state):\n    return inputs.__class__",
                )
            with self.assertRaises(OrganExecutionError):
                reg.register_or_fork_organ(
                    tick=1,
                    author_id="viv-1",
                    author_name="Nyx",
                    name="InfiniteLoop",
                    kind="sensor",
                    source_code="def run(inputs, state):\n    while True:\n        x = 1\n    return x",
                )

            # 2. Echter mehrzeiliger, zustandsfähiger Sensor-Algorithmus (gleitender Trend + Resonanz-Schätzer)
            v1_code = (
                "def run(inputs, state):\n"
                "    z = float(inputs.get('impedance', 1.0))\n"
                "    psi = float(inputs.get('local_wave', 0.0))\n"
                "    ch = inputs.get('channels', {})\n"
                "    ca = float(ch.get('ch_alpha', {}).get('current', 0.5))\n"
                "    cd = float(ch.get('ch_delta', {}).get('current', 0.5))\n"
                "    hist = state.get('ca_hist', [])\n"
                "    hist.append(ca)\n"
                "    state['ca_hist'] = hist[-6:]\n"
                "    omega_est = (0.38 * (1.0 / (0.4 + z)) + 0.34 * ca + 0.18 * cd + 0.10 * math.tanh(psi) + 0.10) % 1.0\n"
                "    return {'omega_est': round(omega_est, 4), 'samples': len(state['ca_hist'])}\n"
            )
            org_v1 = reg.register_or_fork_organ(
                tick=2,
                author_id="viv-author-a",
                author_name="Auron",
                name="OmegaEstimator",
                kind="sensor",
                source_code=v1_code,
                hypothesis_summary="Schätzt lokale Resonanzfrequenz aus Impedanz und Außenkanälen.",
            )
            res1 = reg.execute_organ(
                organ_id=org_v1.organ_id,
                user_actor_id="viv-author-a",
                inputs={
                    "impedance": 0.85,
                    "local_wave": 0.12,
                    "channels": {"ch_alpha": {"current": 0.6}, "ch_delta": {"current": 0.4}},
                },
            )
            res2 = reg.execute_organ(
                organ_id=org_v1.organ_id,
                user_actor_id="viv-author-a",
                inputs={
                    "impedance": 0.85,
                    "local_wave": 0.15,
                    "channels": {"ch_alpha": {"current": 0.65}, "ch_delta": {"current": 0.4}},
                },
            )
            self.assertEqual(res1["output"]["samples"], 1)
            self.assertEqual(res2["output"]["samples"], 2)

            # 3. Peer-Review durch Vivide B + verbesserter Fork v2 + 70/30-Urheber-Tantieme durch Vivide C!
            reg.submit_peer_review(
                organ_id=org_v1.organ_id,
                reviewer_id="viv-b",
                reviewer_name="Bera",
                tick=3,
                score=0.82,
                finding="Präzise auf freiem Feld, sollte aber noch auf [0.02, 0.98] geklemmt werden.",
                reviewer_credibility=0.8,
            )
            v2_code = v1_code.replace(
                "round(omega_est, 4)",
                "round(max(0.02, min(0.98, omega_est)), 4)",
            )
            org_v2 = reg.register_or_fork_organ(
                tick=4,
                author_id="viv-b",
                author_name="Bera",
                name="OmegaEstimatorClamped",
                kind="sensor",
                source_code=v2_code,
                parent_organ_id=org_v1.organ_id,
            )
            self.assertEqual(org_v2.version, 2)

            royalties = reg.record_organ_outcome_and_royalties(
                organ_id=org_v2.organ_id,
                user_actor_id="viv-c",
                observed_efficacy=0.92,
            )
            self.assertGreater(royalties["viv-b"], royalties["viv-author-a"])
            self.assertGreater(royalties["viv-author-a"], 0.0)

    def test_three_tier_memory_consolidation_and_active_dogma_pruning(self) -> None:
        mem = ThreeTierMemory(pruning_threshold=0.28, surprise_gate=0.25)

        # Belangloses Rauschen wird verworfen, starke Überraschung steigt als Episode auf
        mem.push_working_trace(
            tick=5, step_idx=1, action="move", observation_summary="Ruhiger Schritt ohne Besonderheit.",
            energy_delta=-0.008, surprise_delta=0.05,
        )
        mem.push_working_trace(
            tick=5, step_idx=2, action="couple_energy", observation_summary="Starker Resonanz-Lock bei freq=0.61!",
            energy_delta=0.19, surprise_delta=0.78,
        )
        cons = mem.consolidate_tick(tick=5, plasticity=0.90)
        self.assertEqual(cons["promoted"], 1)
        self.assertEqual(cons["discarded_noise"], 1)

        # Falsches Dogma scheitert mehrfach an der Realität -> wird aktiv in `refuted_archive` ausgemustert!
        bad_hyp = mem.upsert_hypothesis(
            tick=5,
            domain="resonance",
            statement="Immer blind mit Frequenz 0.99 koppeln funktioniert überall.",
            initial_confidence=0.60,
        )
        mem.update_hypothesis_with_reality(rule_id=bad_hyp.rule_id, tick=6, reality_agreement_score=0.10, plasticity=0.90)
        mem.update_hypothesis_with_reality(rule_id=bad_hyp.rule_id, tick=7, reality_agreement_score=0.08, plasticity=0.90)
        self.assertEqual(mem.hypotheses[bad_hyp.rule_id].status, "pruned")
        self.assertEqual(len(mem.active_hypotheses()), 0)
        self.assertEqual(len(mem.refuted_archive), 1)

    def test_octad_founders_triple_drive_and_cognitive_meiosis(self) -> None:
        founders = create_octad_founders(seed=11)
        self.assertEqual(len(founders), 8)
        females = [g for g in founders if g.sex == "female"]
        males = [g for g in founders if g.sex == "male"]
        self.assertEqual(len(females), 4)
        self.assertEqual(len(males), 4)
        self.assertEqual({g.c1_cortex.primary_provider for g in females}, set(ALLOWED_PROVIDERS))
        self.assertEqual({g.c1_cortex.primary_provider for g in males}, set(ALLOWED_PROVIDERS))

        # Dreifach-Antrieb: 1) Trotz-/Pivot-Schub nach Fehlschlag & 2) 0,00 für Harmonie-Echo!
        p_a = PsycheV2(actor_id=females[0].genome_id, name="Lyra", named_self=True, age_ticks=20, energy=0.80)
        p_b = PsycheV2(actor_id=males[3].genome_id, name="Kael", named_self=True, age_ticks=22, energy=0.82)

        charge = p_a.record_failure_shock(magnitude=0.20, failed_signature="overdrive_0.9")
        self.assertGreater(charge, 0.15)
        # Wiederholung desselben Fehlers zündet KEINEN Pivot-Schub
        self.assertEqual(p_a.claim_pivot_surge_if_changed_course("overdrive_0.9"), 0.0)
        # Echter Methodenwechsel wandelt den Fehlschlag sofort in frische Energie um!
        surge = p_a.claim_pivot_surge_if_changed_course("build_sensor_organ")
        self.assertGreater(surge, 0.10)

        echo_res = p_a.score_discourse_exchange(peer_psyche=p_b, message="Du hast völlig recht, ich stimme dir vollkommen zu!")
        self.assertEqual(echo_res["energy_delta"], 0.0)
        self.assertEqual(echo_res["reputation_delta"], 0.0)

        crit_res = p_a.score_discourse_exchange(
            peer_psyche=p_b,
            message="Widerspruch: Deine Hypothese zu ch_alpha übersieht die Abweichung in Messung pred-00012!",
        )
        self.assertGreater(crit_res["reputation_delta"], 0.02)

        # Kognitive Meiose: F0-Modell-Inzucht (gleicher Provider in F0) wird blockiert, Cross-Lineage erzeugt Hybrid!
        repro = ReproductionEngineV2(seed=99)
        p_same_m = PsycheV2(actor_id=males[0].genome_id, name="GooM", named_self=True, age_ticks=22, energy=0.82)
        inbred_chk = repro.evaluate_mating_pair(
            genome_a=females[0],
            psyche_a=p_a,
            genome_b=males[0],
            psyche_b=p_same_m,
        )
        self.assertFalse(inbred_chk["eligible"])
        self.assertEqual(inbred_chk["reason"], "f0_same_provider_inbreeding_excluded")
        self.assertGreater(p_a.prime_vitality_factor, 0.70)

        birth = repro.conceive_offspring_v2(
            tick=15,
            child_name="Noven",
            genome_a=females[0],
            psyche_a=p_a,
            genome_b=males[3],
            psyche_b=p_b,
        )
        cg = birth.child_genome
        self.assertEqual(cg.generation, 1)
        self.assertTrue(cg.is_cross_hemisphere_hybrid)
        self.assertEqual(len(birth.mutations_applied), 3)
        self.assertTrue(bool(cg.c2_heuristics.mutated_insight_gene))
        self.assertEqual(cg.lineage_shares["google"], 0.5)
        self.assertEqual(cg.lineage_shares["xai"], 0.5)

        # Prüfe echte Mendelsche Aufspaltung in F2: Ein rezessives Zweit-Allel (`openai` in `anthropic × openai`)
        # kann über Keimzellen sowohl in die 2. Hemisphäre als auch wieder dominant in `primary_provider` mendeln!
        p_f1_fem = PsycheV2(actor_id=cg.genome_id, name="Noven", named_self=True, age_ticks=20, energy=0.90)
        cg.c4_lifearc.sex = "female"
        p_oa_f = PsycheV2(actor_id=females[2].genome_id, name="Lum", named_self=True, age_ticks=22, energy=0.85)
        p_an_m = PsycheV2(actor_id=males[1].genome_id, name="Vel", named_self=True, age_ticks=22, energy=0.85)
        f1_male_out = repro.conceive_offspring_v2(
            tick=16, child_name="Vela", genome_a=females[2], psyche_a=p_oa_f, genome_b=males[1], psyche_b=p_an_m
        )
        f1_male_g = f1_male_out.child_genome
        f1_male_g.c4_lifearc.sex = "male"
        f1_male_g.c1_cortex.primary_provider = "anthropic"
        f1_male_g.c1_cortex.critic_provider = "openai"

        f2_primaries: set[str] = set()
        for k in range(25):
            p_f1_fem.maternal_cooldown_ticks = 0
            p_f1_fem.energy = 0.95
            p_f1_m = PsycheV2(actor_id=f1_male_g.genome_id, name="Vela", named_self=True, age_ticks=20, energy=0.95)
            b2 = repro.conceive_offspring_v2(
                tick=30 + k, child_name=f"F2-{k}", genome_a=cg, psyche_a=p_f1_fem, genome_b=f1_male_g, psyche_b=p_f1_m
            )
            f2_primaries.add(b2.child_genome.c1_cortex.primary_provider)
        self.assertIn("openai", f2_primaries)


if __name__ == "__main__":
    unittest.main()
