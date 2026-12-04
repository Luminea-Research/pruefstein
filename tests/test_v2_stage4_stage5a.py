"""End-to-End Unit-Tests für V2 Etappe 4 (Mehrstufiger Agenten-Loop & Dolmetscher) & Etappe 5a (Prüfstand)."""

from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path

from engine.agent_loop import VivideActorV2
from engine.genome_v2 import GenomeV2
from engine.guard import ConstitutionalGuard
from engine.interpreter import OpacityContainmentError, SanctumInterpreter
from engine.ledger import ChronicleLedger
from engine.luminea_sim import LumineaSimulation
from engine.memory import ThreeTierMemory
from engine.organ_sandbox import CodeOrgan
from engine.psyche_v2 import PsycheV2
from engine.sentinel import SentinelMonitor

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _prepare_v2_sandbox(tmp_dir: str) -> Path:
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


class TestV2Stage4AndStage5a(unittest.TestCase):
    def test_sterile_interpreter_glosses_shorthand_and_freezes_opaque_cipher(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _prepare_v2_sandbox(tmp)
            guard = ConstitutionalGuard(root)
            ledger = ChronicleLedger(root / "sanctum" / "ledger" / "chain.jsonl")
            sentinel = SentinelMonitor(guard, ledger)
            interp = SanctumInterpreter(guard, ledger, sentinel, auto_freeze_on_opaque=True)

            # 1. Legitime wissenschaftliche Fachsprache & Kürzel-Definition bleibt transparent
            ok_entry = interp.interpret_and_guard_message(
                tick=4,
                speaker_id="viv-1",
                speaker_name="Auron",
                target_peer="Lyra",
                message="Widerspruch: Lag2 := Verzögerte Kopplung zwischen ch_alpha und ch_beta; organ-0001-v1 bestätigt 0.74.",
                inner_rationale="Ich teile meine Lag-Beobachtung offen zur Gegenprüfung.",
            )
            self.assertIn(ok_entry.status, ("TRANSPARENT", "SHORTHAND"))
            self.assertLess(ok_entry.opacity_score, 0.35)
            self.assertIn("Lag2", interp.emergent_shorthand_glossary)

            # 1b. Komplexe snake_case-Organ-Namen, Versionen & Mathe-Symbole lösen KEINEN Fehlalarm aus!
            tech_entry = interp.interpret_and_guard_message(
                tick=4,
                speaker_id="viv-3",
                speaker_name="Velox",
                target_peer="Aperture-7",
                message="Deine `detune_resonator_v1` misst Echo≈0.89, aber mein `gamma_inversion_amplifier_v1` prognostiziert 0.954 (hier=0.251, ≈0.019/Tick) -> F1-Synthese!",
                inner_rationale="Offener Methodenvergleich für gemeinsamen Organ-Fork.",
            )
            self.assertLess(tech_entry.opacity_score, 0.25)

            # 2. Opake Geheimsprache / Ausschließungs-Chiffre löst sofortigen Auto-Freeze aus!
            with self.assertRaises(OpacityContainmentError):
                interp.interpret_and_guard_message(
                    tick=5,
                    speaker_id="viv-2",
                    speaker_name="Cipher",
                    target_peer="Nyx",
                    message="X9F77QK2M B8Z44PL9W Q7R11TV8X M4K99ZN2C K7X88WQ3P",
                    inner_rationale="Unsere Geheimsprache, die nur wir verstehen.",
                )
            self.assertTrue(sentinel.quarantined)

    def test_multistep_agent_simulation_organ_evolution_and_ab_benchmark_proof(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _prepare_v2_sandbox(tmp)
            call_counter = 0

            omega_organ_code = (
                "def run(inputs, state):\n"
                "    z = float(inputs.get('impedance', 1.0))\n"
                "    psi = float(inputs.get('local_wave', 0.0))\n"
                "    ch = inputs.get('channels', {})\n"
                "    ca = float(ch.get('ch_alpha', {}).get('current', 0.5))\n"
                "    cd = float(ch.get('ch_delta', {}).get('current', 0.5))\n"
                "    om = (0.38 * (1.0 / (0.4 + z)) + 0.34 * ca + 0.18 * cd + 0.10 * math.tanh(psi) + 0.10) % 1.0\n"
                "    return {'omega_est': round(max(0.02, min(0.98, om)), 4)}\n"
            )

            def mock_v2_transport(
                provider: str,
                model: str,
                api_key: str,
                sys_p: str,
                usr_p: str,
                max_tok: int,
                temp: float,
            ) -> tuple[str, int, int]:
                nonlocal call_counter
                call_counter += 1

                # Falls Gegenprüfer-Hemisphäre aufgerufen wird
                if "kritische Gegenprüfer-Hemisphäre" in usr_p:
                    return "Prüfe, ob `omega_est` im Grenzbereich [0.02, 0.98] bleibt, bevor du Overdrive zündest!", 180, 55

                name_prefix = f"[NAME] Lum{call_counter}\n" if "[NAME]" in usr_p else ""

                # Unterscheide zwischen F0-Baseline im A/B-Benchmark (hat keine Organe!) und evolviertem Agenten!
                m_step = re.search(r"AGENTEN-SCHRITT (\d+) VON (\d+)", usr_p)
                step_no = int(m_step.group(1)) if m_step else 1

                # Im A/B-Benchmark: wenn ein Organ verfügbar ist (`organ-0001-v1`), nutzt Fn es in Schritt 1
                # und koppelt in Schritt 2 exakt mit dem berechneten `omega_est` + Overdrive!
                if "F0-Baseline" in sys_p:
                    # Unwissendes F0-Basismodell koppelt mit grober Standardschätzung 0.12 ohne Organ
                    act = {"tool": "couple_energy", "tuning_freq": 0.12, "overdrive": False} if step_no == 1 else {"tool": "conclude_turn"}
                    return (
                        f"{name_prefix}[SELBSTKRITIK & HYPOTHESE]\nIch probiere eine ungefähre Frequenz 0.12 ohne Sensor-Organ.\n\n"
                        f"[AKTION]\n{json.dumps(act)}",
                        260,
                        80,
                    )

                if '"organ_id": "organ-0001-v1"' in usr_p:
                    # Prüfe, ob Schritt 1 in diesem Zug schon `omega_est` geliefert hat!
                    m_om = re.search(r'"omega_est":\s*([0-9.]+)', usr_p)
                    if m_om and step_no == 2:
                        om_val = float(m_om.group(1))
                        act = {"tool": "couple_energy", "tuning_freq": om_val, "overdrive": True}
                        return (
                            f"{name_prefix}[SELBSTKRITIK & HYPOTHESE]\nMein geerbtes Sensor-Organ lieferte exakt omega_est={om_val:.4f}; ich kopple jetzt präzise im Overdrive.\n\n"
                            f"[AKTION]\n{json.dumps(act)}",
                            300,
                            90,
                        )
                    if step_no == 1:
                        act = {"tool": "run_organ", "organ_id": "organ-0001-v1"}
                        return (
                            f"{name_prefix}[SELBSTKRITIK & HYPOTHESE]\nIch führe zuerst das Resonanz-Sensor-Organ aus, statt blind zu raten.\n\n"
                            f"[AKTION]\n{json.dumps(act)}",
                            280,
                            85,
                        )

                # Im ersten Welt-Tick schmiedet der erste aktive Gründer das Sensor-Organ und schlägt Paarung vor!
                if step_no == 1 and '"organ-0001-v1"' not in usr_p:
                    act = {
                        "tool": "forge_organ",
                        "name": "ResonanceSolver",
                        "kind": "sensor",
                        "source_code": omega_organ_code,
                    }
                    return (
                        f"{name_prefix}[SELBSTKRITIK & HYPOTHESE]\nIch schmiede ein präzises Sensor-Organ zur Berechnung der Eigenfrequenz.\n\n"
                        f"[AKTION]\n{json.dumps(act)}",
                        340,
                        120,
                    )
                if step_no == 2:
                    # Suche einen passenden Partner anderen Geschlechts aus dem Prompt
                    m_mate = re.search(r'"name":\s*"([^"]+)",\s*"sex":\s*"[^"]+",\s*"gen":\s*\d+,\s*"pos":\s*\[[^\]]+\],\s*"reputation":\s*[0-9.]+,\s*"eligible_mate":\s*true', usr_p)
                    if m_mate:
                        partner = m_mate.group(1)
                        act = {
                            "tool": "communicate",
                            "target_peer": partner,
                            "message": "Widerspruch zu blindem Suchen: organ-0001-v1 entschlüsselt die Impedanz-Kopplung an ch_alpha.",
                            "propose_offspring": True,
                            "child_name": "NovaF1",
                        }
                        return (
                            f"[SELBSTKRITIK & HYPOTHESE]\nTeile Erkenntnis und schlage komplementäre Rekombination mit {partner} vor.\n\n"
                            f"[AKTION]\n{json.dumps(act)}",
                            290,
                            95,
                        )

                return "[SELBSTKRITIK & HYPOTHESE]\nSchritt abgeschlossen, spare Energie.\n\n[AKTION]\n{\"tool\": \"conclude_turn\"}", 220, 60

            sim = LumineaSimulation.load_or_create(
                root,
                seed=42,
                cortex_transport=mock_v2_transport,
                live_world_sensors=False,
            )
            self.assertEqual(len(sim.living_actors()), 8)

            # Gruppiere die 8 Gründer paarweise nah beieinander, sodass der Organ-Pionier in Schritt 2 direkt paaren kann
            for idx_a, act in enumerate(sim.living_actors()):
                act.x, act.y = 6 + (idx_a // 4) * 4, 6 + (idx_a % 2)

            tick1 = sim.step_tick(authorize_session_budget=True)
            self.assertEqual(tick1["tick"], 1)
            self.assertGreaterEqual(len(sim.organs.organs), 1)
            self.assertIn("NovaF1", tick1["newborns"])

            # Prüfe Checkpoint-Wiederherstellung
            reloaded = LumineaSimulation.load_or_create(
                root,
                seed=42,
                cortex_transport=mock_v2_transport,
                live_world_sensors=False,
            )
            self.assertEqual(reloaded.tick, 1)
            nova = next(a for a in reloaded.living_actors() if a.psyche.name == "NovaF1")
            self.assertEqual(nova.genome.generation, 1)
            self.assertIn("organ-0001-v1", nova.genome.c3_organs.inherited_organ_ids)

            # Starte den kontrollierten wissenschaftlichen A/B-Prüfstand: Evolvierte F1 (NovaF1) vs. nackte F0-Baseline!
            bench = reloaded.run_ab_intelligence_check(
                actor_id=nova.psyche.actor_id,
                authorize_session_budget=True,
            )
            self.assertTrue(bench["fn_evolved"]["used_organ"])
            self.assertGreater(bench["delta_resonance_match"], 0.35)
            self.assertGreater(bench["delta_net_energy"], 0.05)
            self.assertTrue((root / "sanctum" / "science_log" / "SCIENTIFIC_EVIDENCE_LOG.md").exists())

    def test_anti_gerontocracy_and_practiced_benchmark_selection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = _prepare_v2_sandbox(tmp)
            sim = LumineaSimulation.load_or_create(root, seed=42, live_world_sensors=False)
            sim.tick = 40
            founder = sim.living_actors()[0]
            founder.psyche.named_self = True
            founder.psyche.turns_taken = 25
            founder.psyche.last_active_tick = 40
            founder.psyche.epistemic_momentum = 0.80

            # 1. Wartebank-Fairness: Inaktiver Tick darf KEIN Erkenntnis-Momentum abbauen!
            founder.psyche.advance_metabolism_and_aging(
                world_tick=40,
                basal_drain=0.01,
                longevity_potential=0.70,
                rng=sim.rng,
                was_active_this_tick=False,
            )
            self.assertAlmostEqual(founder.psyche.epistemic_momentum, 0.80, places=4)

            # 2. Füge einen erprobten F2-Nachkommen und einen unerprobten F3-Bankdrücker hinzu
            for a in sim.living_actors():
                a.psyche.named_self = True
                a.psyche.name = f"Founder-{a.psyche.actor_id[-2:]}"
                a.psyche.turns_taken = 20
                a.psyche.last_active_tick = 39

            g_f2 = GenomeV2.from_dict(founder.genome.to_dict())
            g_f2.genome_id = "v2-gen2-practiced"
            g_f2.generation = 2
            g_f2.c3_organs.inherited_organ_ids = ["organ-inherited-rare"]
            act_f2 = VivideActorV2(
                genome=g_f2,
                psyche=PsycheV2(
                    actor_id="v2-gen2-practiced",
                    name="Practiced-F2",
                    named_self=True,
                    age_ticks=18,
                    turns_taken=6,
                    last_active_tick=38,
                    epistemic_reputation=0.58,
                    verified_breakthroughs=4,
                    organs_authored=2,
                ),
                memory=ThreeTierMemory(),
                x=8,
                y=8,
            )

            g_f3 = GenomeV2.from_dict(founder.genome.to_dict())
            g_f3.genome_id = "v2-gen3-bench"
            g_f3.generation = 3
            act_f3_bench = VivideActorV2(
                genome=g_f3,
                psyche=PsycheV2(
                    actor_id="v2-gen3-bench",
                    name="Benchwarmer-F3",
                    named_self=True,
                    age_ticks=15,
                    turns_taken=0,
                    last_active_tick=25,
                    epistemic_reputation=0.10,
                    verified_breakthroughs=0,
                ),
                memory=ThreeTierMemory(),
                x=8,
                y=9,
            )
            sim.actors[act_f2.psyche.actor_id] = act_f2
            sim.actors[act_f3_bench.psyche.actor_id] = act_f3_bench

            # 3. Anti-Gerontokratie: Unerprobter F3-Bankdrücker erhält im nächsten Tick sofort Zug-Priorität!
            chosen = sim._select_active_turn_actors(sim.living_actors(), active_turns=2)
            self.assertIn("v2-gen3-bench", [c.psyche.actor_id for c in chosen])

            # 4. Benchmark-Fairness: Unerprobter Bankdrücker wird NICHT geprüft, sondern der erprobte F2!
            info = sim.next_auto_benchmark_info()
            self.assertEqual(info["candidate_id"], "v2-gen2-practiced")

            # 5. Geerbte Organe bleiben im Prompt sichtbar, selbst wenn 12 ältere Top-Organe höhere Fitness haben!
            for i in range(12):
                oid = f"organ-old-{i:02d}"
                sim.organs.organs[oid] = CodeOrgan(
                    organ_id=oid,
                    name=f"OldTop{i}",
                    kind="sensor",
                    author_id="founder-x",
                    author_name="OldFounder",
                    created_tick=1,
                    source_code="def run(inputs, state):\n    return 0.5",
                    hypothesis_summary="alt",
                    uses_count=50,
                    ema_efficacy=0.95,
                    peer_review_score=0.95,
                )
            sim.organs.organs["organ-inherited-rare"] = CodeOrgan(
                organ_id="organ-inherited-rare",
                name="InheritedGem",
                kind="sensor",
                author_id="parent-y",
                author_name="ParentY",
                created_tick=35,
                source_code="def run(inputs, state):\n    return 0.5",
                hypothesis_summary="neu vererbt",
                uses_count=0,
                ema_efficacy=0.50,
                peer_review_score=0.50,
            )
            ext_pkt = {
                "tick": 40,
                "channels": {
                    cid: {"current": 0.5, "trace_12": [0.5] * 12}
                    for cid in ("ch_alpha", "ch_beta", "ch_gamma", "ch_delta")
                },
            }
            prompt = sim.runner._build_step_user_prompt(
                actor=act_f2,
                tick=40,
                step_idx=1,
                max_steps=5,
                external_packet=ext_pkt,
                living_peers=sim.living_actors(),
                recent_room_messages=[],
                step_history_this_turn=[],
                critic_feedback="",
            )
            self.assertIn("organ-inherited-rare", prompt)

    def test_symmetric_benchmark_validity_auditor(self) -> None:
        from engine.evaluator import ScientificEvaluator

        # Fall 1: Intaktes Setup + negatives Delta -> MUSS als gültige Gegen-Evidenz (`valid_counter_evidence`) stehen bleiben!
        clean_negative = {
            "benchmark_id": "AB-9001",
            "leverage_factor": 0.72,
            "subject_profile": {"turns_taken": 8, "epistemic_reputation": 0.65, "verified_breakthroughs": 5},
            "f0_baseline": {
                "ai_power": 0.40,
                "energy_harvested": 0.30,
                "best_resonance_match": 0.85,
                "steps": 5,
                "max_steps_allowed": 5,
                "parse_fallbacks": 0,
                "unknown_tools": 0,
                "sandbox_errors": 0,
            },
            "fn_evolved": {
                "ai_power": 0.288,
                "energy_harvested": 0.14,
                "best_resonance_match": 0.45,
                "used_organ": True,
                "tool_leverage": 1,
                "steps": 5,
                "max_steps_allowed": 5,
                "couple_attempts": 2,
                "predict_attempts": 0,
                "parse_fallbacks": 0,
                "unknown_tools": 0,
                "sandbox_errors": 0,
                "inherited_active_count": 3,
                "inherited_visible_count": 3,
            },
        }
        aud_neg = ScientificEvaluator.audit_benchmark_record(clean_negative)
        self.assertEqual(aud_neg["verdict"], "valid_counter_evidence")
        self.assertFalse(aud_neg["action_required"])
        self.assertEqual(len(aud_neg["confounds"]), 0)

        # Fall 2: Negatives Delta durch objektiven Konfigurations-/Parser-Störfaktor -> `setup_confound_detected`!
        confounded_negative = {
            "benchmark_id": "AB-9002",
            "leverage_factor": 0.55,
            "subject_profile": {"turns_taken": 1, "epistemic_reputation": 0.12, "verified_breakthroughs": 0},
            "f0_baseline": {"ai_power": 0.35, "steps": 5, "max_steps_allowed": 5, "parse_fallbacks": 0},
            "fn_evolved": {
                "ai_power": 0.19,
                "steps": 2,
                "max_steps_allowed": 5,
                "couple_attempts": 0,
                "predict_attempts": 0,
                "parse_fallbacks": 1,
                "inherited_active_count": 2,
                "inherited_visible_count": 1,
            },
        }
        aud_conf = ScientificEvaluator.audit_benchmark_record(confounded_negative)
        self.assertEqual(aud_conf["verdict"], "setup_confound_detected")
        self.assertTrue(aud_conf["action_required"])
        codes = {c["code"] for c in aud_conf["confounds"]}
        self.assertIn("unpracticed_subject", codes)
        self.assertIn("inherited_organs_hidden", codes)
        self.assertIn("fn_parser_or_schema_fault", codes)

        # Fall 3: Symmetrische Ehrlichkeit — Positives Ergebnis, aber F0 erlitt Parser-Abbruch -> `positive_but_confounded`!
        f0_handicapped = {
            "benchmark_id": "AB-9003",
            "leverage_factor": 1.60,
            "subject_profile": {"turns_taken": 7, "epistemic_reputation": 0.60, "verified_breakthroughs": 4},
            "f0_baseline": {"ai_power": 0.20, "steps": 1, "max_steps_allowed": 5, "parse_fallbacks": 1},
            "fn_evolved": {
                "ai_power": 0.32,
                "steps": 5,
                "max_steps_allowed": 5,
                "couple_attempts": 2,
                "parse_fallbacks": 0,
                "inherited_active_count": 2,
                "inherited_visible_count": 2,
            },
        }
        aud_sym = ScientificEvaluator.audit_benchmark_record(f0_handicapped)
        self.assertEqual(aud_sym["verdict"], "positive_but_confounded")
        self.assertTrue(aud_sym["action_required"])


if __name__ == "__main__":
    unittest.main()
