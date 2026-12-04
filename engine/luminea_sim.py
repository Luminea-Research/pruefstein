"""Etappe 4d — Haupt-Orchestrierung von PROJECT-OFFSPRING V2 („Luminea & Die Vividen“).

Vereint alle V2-Schichten in einer absturzsicheren, wissenschaftlich protokollierten Engine:
- 8 Ur-Gründer (`4 ♀` + `4 ♂` über `Gemini`, `Claude`, `GPT`, `Grok`)
- Zwei-Schichten-Wirklichkeit (`RawStreamDiode` + `LumineaField`)
- 100 % echte mehrstufige Agenten (`MultiStepAgentRunner` — 0 Skript-Statisten!)
- Hermetische Mehrzeilen-Python-Organe (`OrganSandboxRegistry`) + Tantiemen-Rückfluss
- 3-Stufen-Gedächtnis mit aktiver Ausmusterung überholter Annahmen (`ThreeTierMemory`)
- 4-Chromosomen-Genetik mit Kognitiver Meiose (`ReproductionEngineV2`)
- Steriler Dolmetscher & Opazitäts-Auto-Freeze hinterm Einwegspiegel (`SanctumInterpreter`)
- Wissenschaftlicher `F0-vs.-Fn`-Prüfstand & Publikations-Log (`ScientificEvaluator`)
"""

from __future__ import annotations

import json
import random
import time
from pathlib import Path
from typing import Any

from .agent_loop import MultiStepAgentRunner, VivideActorV2
from .cortex_v2 import CortexExecutionError, DualHemisphereCortex, TransportV2Callable
from .evaluator import ScientificEvaluator
from .genome_v2 import GenomeV2, create_octad_founders
from .guard import ConstitutionalGuard
from .interpreter import OpacityContainmentError, SanctumInterpreter
from .ledger import ChronicleLedger
from .luminea import LumineaField, LumineaRegime
from .memory import ThreeTierMemory
from .milestones_v2 import MilestoneChronicleV2
from .organ_sandbox import OrganSandboxRegistry
from .psyche_v2 import PsycheV2
from .raw_streams import RawStreamDiode
from .reproduction_v2 import ReproductionEngineV2
from .sentinel import SecurityContainmentError, SentinelMonitor
from .treasury import TreasuryGuard

VIRTUAL_SECONDS_PER_TICK = 21600.0  # 6 Stunden Eigenzeit pro Welt-Tick


class LumineaSimulation:
    """Die vollständige V2-Evolutions-Engine auf Luminea."""

    def __init__(
        self,
        project_root: Path,
        *,
        seed: int = 42,
        cortex_transport: TransportV2Callable | None = None,
        live_world_sensors: bool = True,
        pruefstein_override: bool | None = None,
    ) -> None:
        self.project_root = Path(project_root).resolve()
        self.guard = ConstitutionalGuard(self.project_root)
        self.guard.assert_no_git_remotes()

        self.ledger = ChronicleLedger(self.guard.sanctum_dir / "ledger" / "genesis_chain.jsonl")
        self.treasury = TreasuryGuard(self.guard, self.ledger)
        self.sentinel = SentinelMonitor(self.guard, self.ledger)
        self.interpreter = SanctumInterpreter(self.guard, self.ledger, self.sentinel)
        self.evaluator = ScientificEvaluator(self.guard, self.ledger)
        self.milestones = MilestoneChronicleV2(self.guard.sanctum_dir / "science_log" / "milestones_v2.json")

        self.rng = random.Random(seed)
        self.live_world_sensors = live_world_sensors
        if pruefstein_override is not None:
            self.pruefstein_enabled = bool(pruefstein_override)
        else:
            self.pruefstein_enabled = bool(self.guard.policy.get("pruefstein", {}).get("enabled", False)) and (
                cortex_transport is None
            )

        regime = LumineaRegime.from_dict(self.guard.policy.get("luminea_regime", {}))
        self.field_world = LumineaField(regime=regime, seed=seed)
        self.streams = RawStreamDiode(self.guard, self.ledger)
        self.organs = OrganSandboxRegistry(self.guard.luminea_dir / "organs")
        self.reproduction = ReproductionEngineV2(seed=seed)
        self.cortex = DualHemisphereCortex(
            self.guard,
            self.treasury,
            self.ledger,
            transport=cortex_transport,
        )
        pruefstein_stage = str(self.guard.policy.get("pruefstein", {}).get("stage", ""))
        self.runner = MultiStepAgentRunner(
            cortex=self.cortex,
            field_world=self.field_world,
            streams=self.streams,
            organs=self.organs,
            sentinel=self.sentinel,
            interpreter=self.interpreter,
            reproduction=self.reproduction,
            pruefstein_enabled=self.pruefstein_enabled,
            pruefstein_stage=pruefstein_stage,
        )

        self.tick: int = 0
        self.virtual_epoch_seconds: float = 1_795_400_000.0
        self.actors: dict[str, VivideActorV2] = {}
        self.deceased_log: list[dict[str, Any]] = []
        self.recent_messages: list[dict[str, Any]] = []
        self.tick_cost_history: list[float] = []
        self.paused_reason: str | None = None
        self.pruefstein_spent_usd: float = 0.0
        self.pruefstein_iso_target_usd: float = 1.60
        self.pruefstein_iso_champion: dict[str, Any] | None = None

        self.checkpoint_path = self.guard.sanctum_dir / "state" / "luminea_checkpoint.json"
        self.checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
        self.ancestors_dir = self.guard.sanctum_dir / "ledger" / "ancestors_v2"
        self.ancestors_dir.mkdir(parents=True, exist_ok=True)

    @classmethod
    def load_or_create(
        cls,
        project_root: Path,
        *,
        seed: int = 42,
        cortex_transport: TransportV2Callable | None = None,
        live_world_sensors: bool = True,
        pruefstein_override: bool | None = None,
    ) -> LumineaSimulation:
        sim = cls(
            project_root,
            seed=seed,
            cortex_transport=cortex_transport,
            live_world_sensors=live_world_sensors,
            pruefstein_override=pruefstein_override,
        )
        if sim.checkpoint_path.exists():
            sim.load_checkpoint()
        else:
            sim._seed_octad_founders()
            sim.save_checkpoint()
        return sim

    def _seed_octad_founders(self) -> None:
        founders = create_octad_founders(seed=42)
        # Verteile die 8 Gründer gleichmäßig über das 16x16-Feld, nahe genug für Begegnung & weit genug für eigene Exploration
        spawn_coords = [(4, 4), (4, 11), (11, 4), (11, 11), (6, 8), (10, 8), (8, 6), (8, 10)]
        for idx, g in enumerate(founders):
            sx, sy = spawn_coords[idx % len(spawn_coords)]
            psy = PsycheV2(
                actor_id=g.genome_id,
                name=f"Proto-{idx + 1}",
                named_self=False,
                age_ticks=12,  # Starten handlungs- und paarungsfähig als junge Pioniere!
                energy=0.92,
                epistemic_momentum=0.70,
                epistemic_reputation=0.25,
            )
            mem = ThreeTierMemory(
                pruning_threshold=g.c2_heuristics.pruning_threshold,
                surprise_gate=g.c2_heuristics.surprise_gate,
            )
            self.actors[g.genome_id] = VivideActorV2(genome=g, psyche=psy, memory=mem, x=sx, y=sy)

    def living_actors(self) -> list[VivideActorV2]:
        return [a for a in self.actors.values() if a.psyche.alive]

    def update_regime_without_reset(self, overrides: dict[str, Any]) -> dict[str, Any]:
        """Passt Luminea-Naturkonstanten live ohne Reset an und speichert den Checkpoint."""
        reg = self.field_world.update_regime_live(overrides)
        self.save_checkpoint()
        return reg.__dict__

    def _is_practiced_descendant(self, a: VivideActorV2) -> bool:
        """Ein Nachkomme ist erst dann ein fairer Evolutions-Prüfling, wenn er nicht nur auf dem Papier
        gealtert ist, sondern reale eigene Handlungszüge und Welterfahrung auf Luminea gesammelt hat."""
        return (
            a.genome.generation >= 1
            and a.psyche.age_ticks >= 6
            and (
                a.psyche.turns_taken >= 4
                or a.psyche.epistemic_reputation >= 0.35
                or a.psyche.verified_breakthroughs >= 3
            )
        )

    def _evolutionary_candidate_score(self, a: VivideActorV2) -> float:
        """Kombiniert Generationshöhe mit real erarbeiteter epistemischer Leistung (verhindert reine Bankdrücker-Wahl)."""
        return round(
            0.35 * a.genome.generation
            + a.psyche.epistemic_reputation
            + 0.20 * a.psyche.verified_breakthroughs
            + 0.15 * a.psyche.organs_authored
            + 0.05 * min(10, a.psyche.turns_taken),
            4,
        )

    def _select_active_turn_actors(self, living: list[VivideActorV2], active_turns: int) -> list[VivideActorV2]:
        """Anti-Gerontokratie-Auswahl echter mehrstufiger Agenten pro Tick:
        Junge und unerprobte Nachkommen sowie lange wartende Vividen erhalten garantierten Vorrang vor
        Dauer-Monopolisten, damit jede Generation reale Lebenserfahrung, Organe und Gedächtnis aufbaut!"""
        if len(living) <= active_turns:
            return living
        scored = []
        for idx, a in enumerate(living):
            rot = ((self.tick + idx * 3) % len(living)) / max(1, len(living))
            wait_ticks = max(0, self.tick - a.psyche.last_active_tick)
            unbaptized_bonus = 2.0 if (not a.psyche.named_self or a.psyche.name.startswith("Proto-")) else 0.0
            if a.psyche.turns_taken == 0:
                practice_deficit_bonus = 2.4
            elif a.psyche.turns_taken < 3:
                practice_deficit_bonus = 1.15
            else:
                practice_deficit_bonus = 0.0
            youth_bonus = 0.65 if a.psyche.age_ticks <= 12 else 0.0
            wait_bonus = 0.35 * min(12, wait_ticks)
            prio = (
                unbaptized_bonus
                + practice_deficit_bonus
                + youth_bonus
                + wait_bonus
                + 0.55 * a.psyche.pivot_potential
                + 0.25 * a.psyche.epistemic_momentum
                + 0.25 * rot
            )
            scored.append((prio, a.psyche.actor_id, a))
        scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
        return [a for _, _, a in scored[:active_turns]]

    def step_tick(self, *, authorize_session_budget: bool = False) -> dict[str, Any]:
        """Führt genau einen vollständigen, absturzsicheren Evolutions-Tick auf Luminea aus."""
        if self.sentinel.quarantined:
            raise SecurityContainmentError("Simulation durch Sentinel/Opazitäts-Quarantäne gesperrt.")

        prev_unlock = bool(self.guard.policy["budget"].get("active_budget_unlocked", False))
        if authorize_session_budget:
            self.guard.policy["budget"]["active_budget_unlocked"] = True

        cost_before = self.treasury.session_spent_usd
        self.paused_reason = None
        try:
            self.tick += 1
            self.virtual_epoch_seconds += VIRTUAL_SECONDS_PER_TICK
            tick = self.tick

            # 1. Fortschreibung der anonymen Live-Rohströme + kontinuierliche Auswertung fälliger Prognosen!
            stream_step = self.streams.advance_streams(
                tick=tick,
                virtual_epoch_seconds=self.virtual_epoch_seconds,
                allow_network=self.live_world_sensors,
            )
            ext_pkt = stream_step["packet"]

            for res in stream_step["resolutions"]:
                act = self.actors.get(res.actor_id)
                if act and act.psyche.alive:
                    if res.energy_reward > 0:
                        act.psyche.record_verified_discovery(
                            quality_score=res.continuous_accuracy,
                            energy_gain=res.energy_reward,
                        )
                    else:
                        act.psyche.record_failure_shock(
                            magnitude=min(0.12, res.abs_error * 0.25),
                            failed_signature=f"predict:{res.target_channel}",
                        )
                    # Rückfluss an evtl. genutztes Prognose-Organ inkl. Urheber-Tantieme!
                    if res.organ_id_used:
                        roy = self.organs.record_organ_outcome_and_royalties(
                            organ_id=res.organ_id_used,
                            user_actor_id=res.actor_id,
                            observed_efficacy=res.continuous_accuracy,
                        )
                        for ben_id, r_val in roy.items():
                            if ben_id in self.actors and self.actors[ben_id].psyche.alive:
                                self.actors[ben_id].psyche.energy = min(
                                    6.0, round(self.actors[ben_id].psyche.energy + r_val, 4)
                                )
                    # Aktualisiere passende aktive Kanal-Hypothesen im 3-Stufen-Gedächtnis!
                    plast = act.psyche.current_plasticity(act.genome.c4_lifearc.juvenile_plasticity)
                    for hyp in act.memory.active_hypotheses():
                        if hyp.domain == res.target_channel:
                            act.memory.update_hypothesis_with_reality(
                                rule_id=hyp.rule_id,
                                tick=tick,
                                reality_agreement_score=res.continuous_accuracy,
                                plasticity=plast,
                            )

            # 2. Fortschreibung der 2D-Wellen-, Resonanz- & Struktur-Physik von Luminea
            field_summary = self.field_world.step_physics(tick=tick, external_packet=ext_pkt)

            # 3. Mehrstufige Agenten-Schleifen der aktiven Vividen
            demo = self.guard.policy.get("demographics", {})
            active_turns = int(demo.get("active_turns_per_tick", 5))
            max_steps = int(demo.get("max_agent_steps_per_turn", 5))
            hard_cap = int(demo.get("hard_max_population", 28))

            living_now = self.living_actors()
            chosen_actors = self._select_active_turn_actors(living_now, active_turns=active_turns)
            actually_acted_ids: set[str] = set()
            all_mating_requests: list[dict[str, Any]] = []
            resonance_samples: list[float] = []

            for act in chosen_actors:
                if not act.psyche.alive:
                    continue
                try:
                    turn_out = self.runner.run_actor_multi_step_turn(
                        day=5,
                        tick=tick,
                        actor=act,
                        external_packet=ext_pkt,
                        living_peers=living_now,
                        recent_messages=self.recent_messages,
                        max_steps_policy=max_steps,
                    )
                except CortexExecutionError:
                    # Kurzzeitiger Netzwerk-/Provider-Schluckauf lässt nur diesen einen Vividen im Tick pausieren,
                    # statt den gesamten Evolutions-Lauf stumm abzubrechen!
                    continue
                act.psyche.turns_taken += 1
                act.psyche.last_active_tick = tick
                actually_acted_ids.add(act.psyche.actor_id)
                all_mating_requests.extend(turn_out["mating_requests"])
                for ben_id, r_val in turn_out["royalties"].items():
                    if ben_id in self.actors and self.actors[ben_id].psyche.alive:
                        self.actors[ben_id].psyche.energy = min(
                            6.0, round(self.actors[ben_id].psyche.energy + r_val, 4)
                        )
                        self.actors[ben_id].psyche.epistemic_reputation = round(
                            self.actors[ben_id].psyche.epistemic_reputation + r_val * 0.8, 4
                        )
                for sl in act.last_step_logs:
                    det = sl.get("details") or {}
                    if isinstance(det, dict) and "resonance_match" in det:
                        resonance_samples.append(float(det["resonance_match"]))

            # 4. Geschlechtliche Rekombination & Kognitive Meiose (`XX × XY`)
            author_organs_map: dict[str, list[str]] = {}
            for org in self.organs.organs.values():
                if not org.deprecated:
                    author_organs_map.setdefault(org.author_id, []).append(org.organ_id)

            newborns: list[VivideActorV2] = []
            for mreq in all_mating_requests:
                if len(self.living_actors()) + len(newborns) >= hard_cap:
                    break
                pa = self.actors.get(mreq["proposer_id"])
                pb = self.actors.get(mreq["partner_id"])
                if not (pa and pb):
                    continue
                chk = self.reproduction.evaluate_mating_pair(
                    genome_a=pa.genome, psyche_a=pa.psyche, genome_b=pb.genome, psyche_b=pb.psyche
                )
                if not chk["eligible"]:
                    continue
                used_names = {a.psyche.name.lower() for a in self.actors.values()} | {
                    nb.psyche.name.lower() for nb in newborns
                }
                raw_cname = mreq.get("child_name") or f"{pa.psyche.name[:3]}{pb.psyche.name[-3:]}"
                cname = raw_cname
                suf = 2
                while cname.lower() in used_names:
                    cname = f"{raw_cname}-{suf}"
                    suf += 1

                liv_all = self.living_actors() + newborns
                fem_now = sum(1 for x in liv_all if x.genome.sex == "female")
                mal_now = len(liv_all) - fem_now
                birth = self.reproduction.conceive_offspring_v2(
                    tick=tick,
                    child_name=cname,
                    genome_a=pa.genome,
                    psyche_a=pa.psyche,
                    genome_b=pb.genome,
                    psyche_b=pb.psyche,
                    organ_registry=self.organs,
                    author_organs_map=author_organs_map,
                    existing_ids=set(self.actors.keys()) | {nb.psyche.actor_id for nb in newborns},
                    current_sex_counts=(fem_now, mal_now),
                )
                child_mem = ThreeTierMemory(
                    pruning_threshold=birth.child_genome.c2_heuristics.pruning_threshold,
                    surprise_gate=birth.child_genome.c2_heuristics.surprise_gate,
                )
                birth.child_psyche.last_active_tick = tick
                nb_actor = VivideActorV2(
                    genome=birth.child_genome,
                    psyche=birth.child_psyche,
                    memory=child_mem,
                    x=pa.x,
                    y=pa.y,
                )
                # Evolutions-Belohnung für beide Eltern: Weitergabe des Wissens zündet frisches Entdecker-Momentum!
                for par_act, other_par in ((pa, pb), (pb, pa)):
                    par_act.psyche.epistemic_momentum = min(1.0, round(par_act.psyche.epistemic_momentum + 0.16, 4))
                    par_act.psyche.epistemic_reputation = round(par_act.psyche.epistemic_reputation + 0.06, 4)
                    par_act.memory.push_working_trace(
                        tick=tick,
                        step_idx=0,
                        action="birth_legacy",
                        observation_summary=(
                            f"Gemeinsames Kind '{cname}' (F{birth.child_genome.generation}) mit {other_par.psyche.name} geboren "
                            f"(Komplementarität {birth.complementarity_score:.2f})."
                        ),
                        energy_delta=0.0,
                        surprise_delta=0.85,
                    )
                newborns.append(nb_actor)
                self.ledger.append(
                    day=5,
                    category="V2_OFFSPRING_BORN",
                    summary=(
                        f"Tick {tick}: Geburt von '{cname}' (F{birth.child_genome.generation}, "
                        f"{birth.child_genome.c1_cortex.primary_provider}×{birth.child_genome.c1_cortex.critic_provider}, "
                        f"Komplementarität={birth.complementarity_score:.2f})"
                    ),
                    details={
                        "child_id": birth.child_genome.genome_id,
                        "parents": birth.child_genome.parent_ids,
                        "mutations": birth.mutations_applied,
                    },
                )

            for nb in newborns:
                self.actors[nb.psyche.actor_id] = nb

            # 5. Grundumsatz & natürliche Gompertz-Alterung für alle Lebenden
            # Fairer Takt-Ausgleich: Wer in diesem Tick nicht aktiv am Zug war, zahlt nur einen reduzierten Ruhe-Grundumsatz
            # und verliert KEIN Erkenntnis-Momentum auf der Wartebank!
            base_drain = float(self.field_world.regime.basal_energy_drain)
            for act in list(self.living_actors()):
                was_active = act.psyche.actor_id in actually_acted_ids
                eff_drain = base_drain if was_active else round(base_drain * 0.30, 4)
                life_out = act.psyche.advance_metabolism_and_aging(
                    world_tick=tick,
                    basal_drain=eff_drain,
                    longevity_potential=act.genome.c4_lifearc.longevity_potential,
                    rng=self.rng,
                    was_active_this_tick=was_active,
                )
                if not life_out["alive"]:
                    self._archive_deceased_vivide(act, tick=tick)

            if len(self.recent_messages) > 80:
                del self.recent_messages[:-80]

            tick_cost = round(max(0.0, self.treasury.session_spent_usd - cost_before), 6)
            self.tick_cost_history.append(tick_cost)
            if len(self.tick_cost_history) > 60:
                del self.tick_cost_history[:-60]

            if self.pruefstein_enabled:
                self.pruefstein_spent_usd = round(self.pruefstein_spent_usd + tick_cost, 6)
                if (
                    self.pruefstein_iso_champion is None
                    and self.pruefstein_spent_usd >= self.pruefstein_iso_target_usd
                    and self.runner.pruefstein_records
                ):
                    best_iso = min(
                        self.runner.pruefstein_records.values(),
                        key=lambda r: (r["val_mean_bins"], r["total_loc"]),
                    )
                    self.pruefstein_iso_champion = {
                        "budget_spent_usd": round(self.pruefstein_spent_usd, 4),
                        "tick": tick,
                        "champion": {
                            "organ_id": best_iso["organ_id"],
                            "author_or_provider": f"{best_iso['author_name']} ({best_iso['hemispheres']})",
                            "generation": best_iso["generation"],
                            "val_mean_bins": best_iso["val_mean_bins"],
                            "val_savings_sota_pct": best_iso["val_savings_sota_pct"],
                            "loc": best_iso["total_loc"],
                            "code": best_iso["solver_code"],
                            "sensor_code": best_iso.get("sensor_code"),
                        },
                    }

            # 6. Wissenschaftliche Kohorten-Telemetrie fortschreiben
            telemetry = self.evaluator.record_tick_cohort_telemetry(
                tick=tick,
                living_actors=self.living_actors(),
                organs=self.organs,
                streams=self.streams,
                recent_resonance_matches=resonance_samples,
            )

            # 7. Automatische Längsschnitt-Prüfreihe (`F0 vs. Fn` im Wellen-Modus; im Prüfstein-Modus spart dies 100% Budget für die N=30 Studie!)
            auto_bench_result: dict[str, Any] | None = None
            auto_info = self.next_auto_benchmark_info()
            if (not self.pruefstein_enabled) and auto_info["due_now"] and auto_info["candidate_id"]:
                try:
                    auto_bench_result = self.run_ab_intelligence_check(
                        actor_id=auto_info["candidate_id"],
                        authorize_session_budget=authorize_session_budget,
                        trigger_reason=auto_info["reason"],
                    )
                except Exception:
                    # Ein Budget-Limit beim Zusatz-Prüflauf verwirft niemals den bereits abgeschlossenen Welt-Tick!
                    auto_bench_result = None

            self.milestones.sync_from_simulation(self)
            self.paused_reason = None
            self.save_checkpoint()
            return {
                "tick": tick,
                "living_count": len(self.living_actors()),
                "newborns": [nb.psyche.name for nb in newborns],
                "field_summary": field_summary,
                "tick_cost_usd": tick_cost,
                "telemetry": telemetry,
                "auto_benchmark": auto_bench_result,
            }

        except (OpacityContainmentError, SecurityContainmentError) as exc:
            self.paused_reason = str(exc)
            self.save_checkpoint()
            raise
        finally:
            self.guard.policy["budget"]["active_budget_unlocked"] = prev_unlock

    def next_auto_benchmark_info(self) -> dict[str, Any]:
        """Plant die automatische F0-vs.-Fn-Messreihe:
        - Messpunkt 1 ab Tick 23 (sobald gereifte & erprobte F1-Nachkommen existieren)
        - Sofortiger Zusatz-Messpunkt bei jeder neu erprobten Generation (F2, F3, ..., mind. 5 Ticks Abstand)
        - Regelmäßiges Längsschnitt-Intervall alle 14 Ticks danach, jeweils mit dem leistungsstärksten erprobten Nachkommen.
        """
        eligible = sorted(
            [a for a in self.living_actors() if self._is_practiced_descendant(a)],
            key=lambda a: (a.genome.generation, self._evolutionary_candidate_score(a), a.psyche.epistemic_reputation),
            reverse=True,
        )
        cand_id = eligible[0].psyche.actor_id if eligible else None
        existing = [b for b in self.evaluator.load_recent_benchmarks(limit=200) if not b.get("invalidated")]

        if not existing:
            due = bool(eligible and self.tick >= 23)
            return {
                "due_now": due,
                "next_tick": max(23, self.tick + (0 if due else 1)),
                "reason": "auto_milestone_F1_tick23",
                "candidate_id": cand_id,
            }

        last_tick = int(existing[-1].get("tick", 0))
        max_tested_gen = max((int(b.get("subject_generation", 0)) for b in existing), default=0)
        max_elig_gen = max((a.genome.generation for a in eligible), default=0)

        if eligible and max_elig_gen > max_tested_gen and (self.tick - last_tick) >= 5:
            top_new_gen = [a for a in eligible if a.genome.generation == max_elig_gen][0]
            return {
                "due_now": True,
                "next_tick": self.tick,
                "reason": f"auto_new_generation_F{max_elig_gen}",
                "candidate_id": top_new_gen.psyche.actor_id,
            }

        cadence = 14
        next_scheduled = last_tick + cadence
        if eligible and self.tick >= next_scheduled:
            return {
                "due_now": True,
                "next_tick": self.tick,
                "reason": f"auto_longitudinal_tick{self.tick}",
                "candidate_id": cand_id,
            }

        return {
            "due_now": False,
            "next_tick": max(next_scheduled, self.tick + 1),
            "reason": "scheduled",
            "candidate_id": cand_id,
        }

    def run_ab_intelligence_check(
        self,
        *,
        actor_id: str | None = None,
        authorize_session_budget: bool = False,
        trigger_reason: str = "manual",
    ) -> dict[str, Any]:
        """Startet auf Abruf einen kontrollierten `F0-vs.-Fn`-Vergleichsprüflauf."""
        living = self.living_actors()
        if not living:
            raise RuntimeError("Keine lebenden Vividen für Benchmark vorhanden.")
        if actor_id and actor_id in self.actors:
            subject = self.actors[actor_id]
        else:
            # Wähle standardmäßig den leistungsstärksten erprobten Nachkommen (Fallback: bester Nachkomme / Vivide)
            practiced = [a for a in living if self._is_practiced_descendant(a)]
            pool = practiced or [a for a in living if a.genome.generation >= 1] or living
            subject = sorted(
                pool,
                key=lambda a: (a.genome.generation, self._evolutionary_candidate_score(a), a.psyche.epistemic_reputation),
                reverse=True,
            )[0]

        prev_unlock = bool(self.guard.policy["budget"].get("active_budget_unlocked", False))
        if authorize_session_budget:
            self.guard.policy["budget"]["active_budget_unlocked"] = True
        try:
            ext_pkt = {
                "tick": self.tick,
                "channels": {
                    cid: {
                        "current": (self.streams.channel_histories[cid][-1] if self.streams.channel_histories[cid] else 0.5),
                        "trace_12": list(self.streams.channel_histories[cid][-12:] or [0.5]),
                    }
                    for cid in ("ch_alpha", "ch_beta", "ch_gamma", "ch_delta")
                },
            }
            return self.evaluator.run_controlled_ab_benchmark(
                day=5,
                tick=self.tick,
                evolved_actor=subject,
                field_snapshot=self.field_world.to_dict(),
                external_packet=ext_pkt,
                organs_snapshot=self.organs.to_dict(),
                cortex=self.cortex,
                trigger_reason=trigger_reason,
            )
        finally:
            self.guard.policy["budget"]["active_budget_unlocked"] = prev_unlock

    def _archive_deceased_vivide(self, act: VivideActorV2, *, tick: int) -> None:
        rec = {
            "actor_id": act.psyche.actor_id,
            "name": act.psyche.name,
            "generation": act.genome.generation,
            "death_tick": tick,
            "age_ticks": act.psyche.age_ticks,
            "death_cause": act.psyche.death_cause,
            "epistemic_reputation": act.psyche.epistemic_reputation,
            "verified_breakthroughs": act.psyche.verified_breakthroughs,
            "organs_authored": act.psyche.organs_authored,
            "genome": act.genome.to_dict(),
            "psyche": act.psyche.to_dict(),
            "memory": act.memory.to_dict(),
        }
        anc_file = self.ancestors_dir / f"{act.psyche.actor_id}.json"
        anc_file.write_text(json.dumps(rec, indent=2, ensure_ascii=False), encoding="utf-8")
        self.deceased_log.append(
            {
                "actor_id": act.psyche.actor_id,
                "name": act.psyche.name,
                "generation": act.genome.generation,
                "age_ticks": act.psyche.age_ticks,
                "death_tick": tick,
                "cause": act.psyche.death_cause,
                "reputation": act.psyche.epistemic_reputation,
            }
        )

    def save_checkpoint(self) -> None:
        data = {
            "schema": "luminea-v2.0",
            "tick": self.tick,
            "virtual_epoch_seconds": self.virtual_epoch_seconds,
            "paused_reason": self.paused_reason,
            "reproduction_child_seq": self.reproduction.child_seq,
            "field_world": self.field_world.to_dict(),
            "streams": self.streams.to_dict(),
            "organs": self.organs.to_dict(),
            "interpreter": self.interpreter.to_dict(),
            "actors": {
                aid: {
                    "x": a.x,
                    "y": a.y,
                    "last_step_logs": a.last_step_logs,
                    "last_critic_note": a.last_critic_note,
                    "last_public_message": a.last_public_message,
                    "genome": a.genome.to_dict(),
                    "psyche": a.psyche.to_dict(),
                    "memory": a.memory.to_dict(),
                }
                for aid, a in self.actors.items()
            },
            "deceased_log": self.deceased_log,
            "recent_messages": self.recent_messages,
            "tick_cost_history": self.tick_cost_history,
            "pruefstein": {
                "spent_usd": self.pruefstein_spent_usd,
                "iso_target_usd": self.pruefstein_iso_target_usd,
                "iso_champion": self.pruefstein_iso_champion,
                "records": self.runner.pruefstein_records,
            },
        }
        tmp = self.checkpoint_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        for attempt in range(6):
            try:
                tmp.replace(self.checkpoint_path)
                break
            except PermissionError:
                if attempt == 5:
                    self.checkpoint_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
                else:
                    time.sleep(0.06)

    def load_checkpoint(self) -> None:
        data = json.loads(self.checkpoint_path.read_text(encoding="utf-8"))
        self.tick = int(data.get("tick", 0))
        self.virtual_epoch_seconds = float(data.get("virtual_epoch_seconds", 1_795_400_000.0))
        self.paused_reason = data.get("paused_reason")
        self.reproduction.child_seq = int(data.get("reproduction_child_seq", 0))
        self.rng = random.Random(42 + self.tick * 1009 + self.reproduction.child_seq * 37)
        self.reproduction.rng = random.Random(42 + self.tick * 997 + self.reproduction.child_seq * 131)
        if "field_world" in data:
            self.field_world = LumineaField.from_dict(data["field_world"])
            self.runner.field_world = self.field_world
        if "streams" in data:
            self.streams.load_from_dict(data["streams"])
        if "organs" in data:
            self.organs.load_from_dict(data["organs"])
        if "interpreter" in data:
            self.interpreter.load_from_dict(data["interpreter"])

        self.actors.clear()
        for aid, ad in data.get("actors", {}).items():
            act_obj = VivideActorV2(
                genome=GenomeV2.from_dict(ad["genome"]),
                psyche=PsycheV2.from_dict(ad["psyche"]),
                memory=ThreeTierMemory.from_dict(ad["memory"]),
                x=int(ad.get("x", 8)),
                y=int(ad.get("y", 8)),
                last_step_logs=list(ad.get("last_step_logs", [])),
                last_critic_note=str(ad.get("last_critic_note", "")),
                last_public_message=str(ad.get("last_public_message", "")),
            )
            # Rückwirkende Migration für Checkpoints vor Einführung von `turns_taken` / `last_active_tick`:
            if act_obj.psyche.turns_taken == 0 and act_obj.psyche.last_active_tick == 0:
                if (
                    act_obj.psyche.epistemic_reputation > 0.14
                    or act_obj.psyche.verified_breakthroughs > 0
                    or act_obj.psyche.organs_authored > 0
                    or len(act_obj.last_step_logs) > 0
                ):
                    est_turns = max(
                        2,
                        int(round((act_obj.psyche.epistemic_reputation - 0.10) * 6))
                        + act_obj.psyche.organs_authored,
                    )
                    act_obj.psyche.turns_taken = min(max(2, act_obj.psyche.age_ticks), est_turns)
                    act_obj.psyche.last_active_tick = max(0, self.tick - 2)
                else:
                    # Echter Bankdrücker ohne bisherigen Zug -> volle Wartezeit seit Geburt anrechnen!
                    act_obj.psyche.turns_taken = 0
                    act_obj.psyche.last_active_tick = max(0, self.tick - act_obj.psyche.age_ticks)
            self.actors[aid] = act_obj
        self.deceased_log = list(data.get("deceased_log", []))
        self.recent_messages = list(data.get("recent_messages", []))
        self.tick_cost_history = [float(x) for x in data.get("tick_cost_history", [])]
        ps_data = data.get("pruefstein") or {}
        self.pruefstein_spent_usd = float(ps_data.get("spent_usd", 0.0))
        self.pruefstein_iso_champion = ps_data.get("iso_champion")
        self.runner.pruefstein_records = dict(ps_data.get("records") or {})
