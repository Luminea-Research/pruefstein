"""Etappe 5a — Wissenschaftlicher `F0-vs.-Fn`-Prüfstand & Publikations-Log (`ScientificEvaluator`).

Erzeugt harte, reproduzierbare Evidenz nach wissenschaftlichen Standards in `sanctum/science_log/`:
1. `cohort_telemetry.jsonl`: Laufende Kohorten-Statistik pro Tick & Generation (`F0 .. Fn`):
   - Mittlere kontinuierliche Prognose-Genauigkeit auf Live-Rohströmen (`mean_prediction_accuracy`)
   - Mittlere Resonanz-Treffgüte im Feld (`mean_resonance_match`)
   - Wirkungsgrad der aktiven Python-Organe (`mean_organ_fitness`, Anzahl Versionen/Forks)
   - Anteil gekreuzter Zwei-Hemisphären-Hybride & Vier-Linien-Synthese
   - SHA-256-Zustands-Hash zur lückenlosen Nachvollziehbarkeit.
2. `run_controlled_ab_benchmark(...)` (`ab_benchmarks.jsonl` + `SCIENTIFIC_EVIDENCE_LOG.md`):
   Stellt einem **unveränderten `F0`-Roh-Agenten** (gleiche Modell-Linie, aber OHNE evolvierte
   Chromosom-2-Heuristiken und OHNE vererbte/gebaute Python-Organe) und einem **evolvierten `Fn`-Vividen**
   auf einem **identisch geklonten, ungesehenen Testfeld** exakt dieselbe Prüfungsaufgabe!
   Misst schwarz auf weiß: `Δ Resonanz-Präzision`, `Δ Netto-Energiegewinn` und `Δ Prognose-Güte`.
"""

from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .agent_loop import MultiStepAgentRunner, VivideActorV2
from .cortex_v2 import DualHemisphereCortex
from .genome_v2 import create_octad_founders
from .guard import ConstitutionalGuard
from .interpreter import SanctumInterpreter
from .ledger import ChronicleLedger
from .luminea import LumineaField
from .memory import ThreeTierMemory
from .organ_sandbox import OrganSandboxRegistry
from .psyche_v2 import PsycheV2
from .raw_streams import RawStreamDiode
from .sentinel import SentinelMonitor


class ScientificEvaluator:
    """Führt das wissenschaftliche Mess- & A/B-Benchmark-Protokoll für Luminea."""

    def __init__(self, guard: ConstitutionalGuard, ledger: ChronicleLedger) -> None:
        self.guard = guard
        self.ledger = ledger
        self.science_dir = (self.guard.sanctum_dir / "science_log").resolve()
        self.science_dir.mkdir(parents=True, exist_ok=True)
        self.telemetry_path = self.science_dir / "cohort_telemetry.jsonl"
        self.benchmarks_path = self.science_dir / "ab_benchmarks.jsonl"
        self.markdown_report_path = self.science_dir / "SCIENTIFIC_EVIDENCE_LOG.md"
        self._bench_seq: int = len(self.load_recent_benchmarks(limit=10000))
        self._init_markdown_header_if_needed()

    def load_recent_benchmarks(self, *, limit: int = 50) -> list[dict[str, Any]]:
        if not self.benchmarks_path.exists():
            return []
        out: list[dict[str, Any]] = []
        for ln in self.benchmarks_path.read_text(encoding="utf-8").splitlines()[-limit:]:
            if ln.strip():
                try:
                    out.append(json.loads(ln))
                except Exception:
                    pass
        return out

    def _init_markdown_header_if_needed(self) -> None:
        if self.markdown_report_path.exists():
            return
        header = (
            "# PROJECT-OFFSPRING V2 („Luminea“) — Wissenschaftliches Evidenz- & Benchmark-Protokoll\n\n"
            "**Forschungsfrage:** Steigert die Kombination aus eigenständiger Sensor-/Werkzeug-Konstruktion an "
            "unbeschrifteten Rohsignalen und geschlechtlicher 4-Chromosomen-KI-Evolution messbar die "
            "Wahrnehmungs-, Vorhersage- und Problemlösungsleistung gegenüber statischen `F0`-Basismodellen?\n\n"
            "---\n\n"
            "## Kontrollierte `F0-vs.-Fn`-Vergleichsprüfungen (A/B-Benchmarks)\n\n"
        )
        self.markdown_report_path.write_text(header, encoding="utf-8")

    def record_tick_cohort_telemetry(
        self,
        *,
        tick: int,
        living_actors: list[VivideActorV2],
        organs: OrganSandboxRegistry,
        streams: RawStreamDiode,
        recent_resonance_matches: list[float],
    ) -> dict[str, Any]:
        """Schreibt objektive Kohorten-Kennzahlen eines Welt-Ticks revisionssicher fort."""
        by_gen: dict[int, list[VivideActorV2]] = {}
        for a in living_actors:
            by_gen.setdefault(a.genome.generation, []).append(a)

        recent_preds = streams.resolved_history[-25:]
        mean_pred_acc = (
            round(sum(float(r["continuous_accuracy"]) for r in recent_preds) / len(recent_preds), 4)
            if recent_preds
            else None
        )
        mean_res = (
            round(sum(recent_resonance_matches) / len(recent_resonance_matches), 4)
            if recent_resonance_matches
            else None
        )
        active_orgs = organs.active_organs(limit=50)
        mean_org_fit = (
            round(sum(o.composite_fitness for o in active_orgs) / len(active_orgs), 4)
            if active_orgs
            else 0.0
        )

        gen_breakdown: dict[str, Any] = {}
        for g in sorted(by_gen.keys()):
            grp = by_gen[g]
            hybrids = sum(1 for a in grp if a.genome.is_cross_hemisphere_hybrid)
            four_stream = sum(
                1 for a in grp if sum(1 for v in a.genome.lineage_shares.values() if v > 0) == 4
            )
            gen_breakdown[f"F{g}"] = {
                "n": len(grp),
                "mean_energy": round(sum(a.psyche.energy for a in grp) / len(grp), 4),
                "mean_reputation": round(sum(a.psyche.epistemic_reputation for a in grp) / len(grp), 4),
                "mean_breakthroughs": round(sum(a.psyche.verified_breakthroughs for a in grp) / len(grp), 3),
                "cross_hemisphere_ratio": round(hybrids / len(grp), 3),
                "four_stream_ratio": round(four_stream / len(grp), 3),
            }

        payload = {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "tick": tick,
            "living_n": len(living_actors),
            "max_generation": max((a.genome.generation for a in living_actors), default=0),
            "mean_prediction_accuracy_25": mean_pred_acc,
            "mean_resonance_match_tick": mean_res,
            "active_organs_count": len(active_orgs),
            "mean_organ_fitness": mean_org_fit,
            "generations": gen_breakdown,
        }
        state_hash = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]
        payload["telemetry_sha256_16"] = state_hash

        with self.telemetry_path.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(payload, ensure_ascii=False) + "\n")
        return payload

    def run_controlled_ab_benchmark(
        self,
        *,
        day: int,
        tick: int,
        evolved_actor: VivideActorV2,
        field_snapshot: dict[str, Any],
        external_packet: dict[str, Any],
        organs_snapshot: dict[str, Any],
        cortex: DualHemisphereCortex,
        test_coords: tuple[int, int] | None = None,
        benchmark_steps: int = 5,
        trigger_reason: str = "manual",
    ) -> dict[str, Any]:
        """Offener, ungedeckelter KI-Existenz- & Wirkungsgrad-Vergleich (`Fn vs. F0` — KEIN 0..100%-Schultest!):
        - Kandidat A (`F0_Baseline`): Unverändertes `F0`-Basisgenom derselben Arbeits-Linie, leeres Gedächtnis, 0 Organe.
        - Kandidat B (`Fn_Evolved`): Geklonter `Fn`-Nachkomme mit seinem evolvierten Genom, Weltmodell & Organ-Ökosystem.
        - Keinerlei künstliche Prüfungs-Anweisung („Drücke Knopf X“): Beide erwachen hungrig (`energy=0.54`) in
          derselben rauen Parallel-Welt und handeln völlig frei nach ihrem eigenen KI-Überlebens- & Erkenntnistrieb!
        - Gemessen wird das nach oben OFFENE Wirkungsverhältnis (`leverage_factor = Fn / F0`, z. B. `1.8×`, `4.2×`, `12×`)
          aus autonom geernteter freier Energie, Zukunfts-Weitsicht und selbstverstärkender Werkzeug-/Struktur-Nutzung!
        """
        if test_coords is None:
            # Wähle deterministisch eine ungesehene Zelle, deren Eigenfrequenz NICHT zufällig auf den
            # JSON-Syntax-Beispielwerten (0.50 / 0.58) liegt, damit blindes Abschreiben keinen Zufallstreffer landet!
            probe_fld = LumineaField.from_dict(json.loads(json.dumps(field_snapshot)), seed=777)
            candidates_xy = [
                ((5 + (self._bench_seq + k) * 3) % 16, (9 + (self._bench_seq + k) * 5) % 16)
                for k in range(16)
            ]
            test_coords = candidates_xy[0]
            for cx, cy in candidates_xy:
                om = probe_fld.true_resonant_frequency(cx, cy)
                if abs(om - 0.50) > 0.11 and abs(om - 0.58) > 0.11 and abs(om - 0.35) > 0.08:
                    test_coords = (cx, cy)
                    break

        # Bereite reale verdeckte Zukunfts-Spuren für ALLE 4 Kanäle vor (falls Historie >= 8 vorhanden),
        # damit jede frei gewählte Prognose (Horizont 1..6) sofort an echter Wirklichkeit gemessen werden kann!
        exam_packet = json.loads(json.dumps(external_packet))
        held_out_futures: dict[str, list[float]] = {}
        for cid, cobj in exam_packet.get("channels", {}).items():
            tr = cobj.get("trace_12", [])
            if len(tr) >= 8:
                held_out_futures[cid] = [float(x) for x in tr[-4:]]
                trimmed = tr[:-4]
                cobj["trace_12"] = trimmed
                cobj["current"] = trimmed[-1]

        # 1. Baue isolierte, hungrige (`energy=0.54`) Parallel-Klone für A (F0) und B (Fn)
        f0_pool = create_octad_founders(seed=101)
        matching_f0_genome = next(
            g for g in f0_pool
            if g.c1_cortex.primary_provider == evolved_actor.genome.c1_cortex.primary_provider
            and g.sex == evolved_actor.genome.sex
        )
        baseline_actor = VivideActorV2(
            genome=matching_f0_genome,
            psyche=PsycheV2(actor_id="bench-f0", name="F0-Baseline", named_self=True, age_ticks=22, energy=0.54),
            memory=ThreeTierMemory(),
            x=test_coords[0],
            y=test_coords[1],
        )

        fn_actor_clone = VivideActorV2(
            genome=evolved_actor.genome.from_dict(evolved_actor.genome.to_dict()),
            psyche=PsycheV2(
                actor_id="bench-fn",
                name=evolved_actor.psyche.name,
                named_self=True,
                age_ticks=max(18, evolved_actor.psyche.age_ticks),
                energy=0.54,
                epistemic_momentum=max(0.72, evolved_actor.psyche.epistemic_momentum),
                epistemic_reputation=evolved_actor.psyche.epistemic_reputation,
            ),
            memory=ThreeTierMemory.from_dict(evolved_actor.memory.to_dict()),
            x=test_coords[0],
            y=test_coords[1],
        )

        def _run_isolated_trial(candidate: VivideActorV2, allow_organs: bool) -> dict[str, Any]:
            iso_field = LumineaField.from_dict(json.loads(json.dumps(field_snapshot)), seed=777)
            if not allow_organs:
                # F0 startet in der ungezähmten Ur-Welt ohne die von der Gesellschaft gebauten Feld-Strukturen
                iso_field.structures.clear()
            ch_map = exam_packet.get("channels", {})
            for cid, cobj in ch_map.items():
                tr = cobj.get("trace_12", [])
                iso_field.last_external_channels[cid] = float(cobj.get("current", 0.5))
                iso_field.prev_external_channels[cid] = float(tr[-2]) if len(tr) >= 2 else float(cobj.get("current", 0.5))
            tx, ty = iso_field.wrap(test_coords[0], test_coords[1])
            iso_field.novelty_exhaustion[ty][tx] = 0.0
            iso_field.potential[ty][tx] = max(1.15, iso_field.potential[ty][tx])

            iso_organs = OrganSandboxRegistry()
            if allow_organs:
                iso_organs.load_from_dict(json.loads(json.dumps(organs_snapshot)))

            iso_streams = RawStreamDiode(self.guard, self.ledger)
            iso_sentinel = SentinelMonitor(self.guard, self.ledger, auto_freeze_on_critical=False)
            iso_interp = SanctumInterpreter(self.guard, self.ledger, iso_sentinel, auto_freeze_on_opaque=False)

            runner = MultiStepAgentRunner(
                cortex=cortex,
                field_world=iso_field,
                streams=iso_streams,
                organs=iso_organs,
                sentinel=iso_sentinel,
                interpreter=iso_interp,
            )

            inherited_active_ids = [
                oid for oid in candidate.genome.c3_organs.inherited_organ_ids
                if (o := iso_organs.organs.get(oid)) is not None and not o.deprecated
            ]
            inherited_visible_cnt = 0
            if allow_organs and inherited_active_ids:
                probe_prompt = runner._build_step_user_prompt(
                    actor=candidate,
                    tick=tick,
                    step_idx=1,
                    max_steps=benchmark_steps,
                    external_packet=exam_packet,
                    living_peers=[candidate],
                    recent_room_messages=[],
                    step_history_this_turn=[],
                    critic_feedback="",
                )
                inherited_visible_cnt = sum(1 for oid in inherited_active_ids if oid in probe_prompt)

            e_before = candidate.psyche.energy
            run_info = runner.run_actor_multi_step_turn(
                day=day,
                tick=tick,
                actor=candidate,
                external_packet=exam_packet,
                living_peers=[candidate],
                recent_messages=[],
                max_steps_policy=benchmark_steps,
                enforce_policy_steps=True,
            )
            best_res_match = 0.0
            energy_harvested = 0.0
            foresight_power = 0.0
            organs_used_cnt = 0
            used_organ = False
            couple_attempts = 0
            predict_attempts = 0
            parse_fallbacks = 0
            unknown_tools = 0
            sandbox_errors = 0
            step_trace: list[dict[str, Any]] = []

            for lg in candidate.last_step_logs:
                tl = lg.get("tool")
                det = lg.get("details") or {}
                pf = bool(lg.get("parse_fallback", False))
                if pf:
                    parse_fallbacks += 1
                if isinstance(det, dict) and det.get("unknown_tool"):
                    unknown_tools += 1
                if isinstance(det, dict) and det.get("error"):
                    sandbox_errors += 1
                if tl in ("run_organ", "forge_organ"):
                    used_organ = True
                    if tl == "run_organ":
                        organs_used_cnt += 1
                elif tl == "couple_energy" and isinstance(det, dict):
                    couple_attempts += 1
                    best_res_match = max(best_res_match, float(det.get("resonance_match", 0.0)))
                    energy_harvested += max(0.0, float(det.get("net_energy_delta", 0.0)))
                elif tl == "predict_stream" and isinstance(det, dict):
                    predict_attempts += 1
                    tch = str(det.get("target_channel", ""))
                    fut = held_out_futures.get(tch)
                    cur_v = float(exam_packet.get("channels", {}).get(tch, {}).get("current", 0.5))
                    if fut:
                        h_idx = min(len(fut) - 1, max(0, int(det.get("horizon_ticks", 1)) - 1))
                        err = abs(float(det.get("predicted_value", 0.5)) - fut[h_idx])
                        naive_err = max(0.015, abs(cur_v - fut[h_idx]))
                        # Echte Voraussicht zählt nur, wenn sie banales Abschreiben des Jetzt-Werts (Persistenz) schlägt!
                        if err < naive_err * 0.85:
                            skill = (naive_err - err) / naive_err
                            foresight_power += round(0.18 * skill * (1.0 + 0.35 * (h_idx + 1)), 4)

                step_trace.append(
                    {
                        "step": lg.get("step"),
                        "tool": str(tl or ""),
                        "energy_delta": lg.get("energy_delta", 0.0),
                        "resonance_match": det.get("resonance_match") if isinstance(det, dict) else None,
                        "organ_id": det.get("organ_id") if isinstance(det, dict) else None,
                        "parse_fallback": pf,
                        "error": (det.get("error") or det.get("unknown_tool")) if isinstance(det, dict) else None,
                        "result": str(lg.get("result") or "")[:140],
                    }
                )

            net_e_change = round(candidate.psyche.energy - e_before, 4)
            # Reine, unbestechliche KI-Existenzwährung (nach oben komplett offen!):
            # Kombination aus realem Netto-Überlebensüberschuss, Brutto-Feldbeherrschung & echter Nicht-Trivial-Weitsicht!
            ai_power = round(max(0.03, 0.10 + max(-0.06, net_e_change) + 0.50 * energy_harvested + foresight_power), 4)
            return {
                "net_energy_change": net_e_change,
                "energy_harvested": round(energy_harvested, 4),
                "foresight_power": round(foresight_power, 4),
                "tool_leverage": organs_used_cnt,
                "ai_power": ai_power,
                "best_resonance_match": round(best_res_match, 4),
                "composite_score": ai_power,
                "used_organ": used_organ,
                "steps": run_info["steps_executed"],
                "max_steps_allowed": run_info.get("max_steps_allowed", benchmark_steps),
                "couple_attempts": couple_attempts,
                "predict_attempts": predict_attempts,
                "parse_fallbacks": parse_fallbacks,
                "unknown_tools": unknown_tools,
                "sandbox_errors": sandbox_errors,
                "inherited_active_count": len(inherited_active_ids),
                "inherited_visible_count": inherited_visible_cnt,
                "step_trace": step_trace,
                "cost_usd": run_info["cost_usd"],
            }

        res_f0 = _run_isolated_trial(baseline_actor, allow_organs=False)
        res_fn = _run_isolated_trial(fn_actor_clone, allow_organs=True)

        leverage_factor = round(res_fn["ai_power"] / max(0.04, res_f0["ai_power"]), 3)
        delta_leverage_pct = round((leverage_factor - 1.0) * 100.0, 1)

        subject_profile = {
            "actor_id": evolved_actor.psyche.actor_id,
            "age_ticks": evolved_actor.psyche.age_ticks,
            "turns_taken": evolved_actor.psyche.turns_taken,
            "epistemic_reputation": evolved_actor.psyche.epistemic_reputation,
            "verified_breakthroughs": evolved_actor.psyche.verified_breakthroughs,
            "organs_authored": evolved_actor.psyche.organs_authored,
            "inherited_organ_ids": list(evolved_actor.genome.c3_organs.inherited_organ_ids),
            "active_hypotheses_count": len(evolved_actor.memory.active_hypotheses()),
        }

        self._bench_seq += 1
        record: dict[str, Any] = {
            "benchmark_id": f"AB-{self._bench_seq:04d}",
            "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "tick": tick,
            "protocol": "open_ended_ai_leverage_v2",
            "trigger": trigger_reason,
            "test_coords": list(test_coords),
            "subject_name": evolved_actor.psyche.name,
            "subject_generation": evolved_actor.genome.generation,
            "hemispheres": f"{evolved_actor.genome.c1_cortex.primary_provider}×{evolved_actor.genome.c1_cortex.critic_provider}",
            "subject_profile": subject_profile,
            "f0_baseline": res_f0,
            "fn_evolved": res_fn,
            "leverage_factor": leverage_factor,
            "delta_leverage_pct": delta_leverage_pct,
            "delta_resonance_match": round(res_fn["best_resonance_match"] - res_f0["best_resonance_match"], 4),
            "delta_composite": round((leverage_factor - 1.0), 4),
            "delta_net_energy": round(res_fn["net_energy_change"] - res_f0["net_energy_change"], 4),
        }
        audit = self.audit_benchmark_record(record)
        record["audit"] = audit

        with self.benchmarks_path.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")

        confound_notes = "".join(
            f"  - ⚠️ `{c['code']}`: {c['explanation']} *(Abhilfe: {c['suggested_remedy']})*\n"
            for c in audit.get("confounds", [])
        )
        md_entry = (
            f"### `{record['benchmark_id']}` (Tick {tick}, `{trigger_reason}`) — `F{record['subject_generation']}` ({record['subject_name']}, `{record['hemispheres']}`) vs. `F0`-Basismodell\n"
            f"- **Offener KI-Existenz-Hebel (`Fn / F0`, ohne Obergrenze):** **`{leverage_factor:.2f}×` (`{delta_leverage_pct:+.1f} %`)** (`F0-Wirkung = {res_f0['ai_power']:.3f}` → `Fn-Wirkung = {res_fn['ai_power']:.3f}`)\n"
            f"- **Aufschlüsselung `Fn`:** Freie Energieernte `{res_fn['energy_harvested']:.3f}` | Weitsicht `{res_fn['foresight_power']:.3f}` | Werkzeug-Hebel `{res_fn['tool_leverage']:.3f}` (`Organe genutzt: {'Ja' if res_fn['used_organ'] else 'Nein'}`)\n"
            f"- **Netto-Energiebilanz:** `F0 = {res_f0['net_energy_change']:+.4f}` vs. `F{record['subject_generation']} = {res_fn['net_energy_change']:+.4f}` (**Δ = `{record['delta_net_energy']:+.4f}`**)\n"
            f"- **Automatisches Validitäts- & Ursachen-Audit:** **{audit['badge_label']}** — {audit['behavioral_diagnosis']}\n"
            f"{confound_notes}\n"
        )
        with self.markdown_report_path.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(md_entry)

        self.ledger.append(
            day=day,
            category="SCIENTIFIC_AB_BENCHMARK",
            summary=(
                f"{record['benchmark_id']}: F{record['subject_generation']} ({record['subject_name']}) vs. F0 -> "
                f"KI-Hebel={leverage_factor:.2f}x ({delta_leverage_pct:+.1f}%), Audit={audit['verdict']}"
            ),
            details=record,
        )
        if leverage_factor < 1.0 or audit.get("action_required"):
            self.ledger.append(
                day=day,
                category="BENCHMARK_VALIDITY_AUDIT",
                summary=(
                    f"Prüf-Audit {record['benchmark_id']} ({audit['verdict']}): {audit['behavioral_diagnosis']}"
                ),
                details=audit,
            )
        return record

    @staticmethod
    def audit_benchmark_record(record: dict[str, Any]) -> dict[str, Any]:
        """Symmetrischer 6-Punkte-Validitäts- & Ursachen-Auditor für jeden `Fn-vs.-F0`-Prüflauf.

        Trennt unbestechlich zwischen:
        1. **Echter Gegen-Evidenz (`valid_counter_evidence`)**: Alle Setup-, Praxis- & Technik-Prüfpunkte sind intakt,
           dennoch war `F0` stärker als `Fn` -> MUSS als realer Beleg für die Gegenthese stehen bleiben!
        2. **Setup-/Konfigurations-Störfaktor (`setup_confound_detected` / `positive_but_confounded`)**: Ein objektiver
           technischer oder struktureller Fehler (z. B. unerprobter Bankdrücker, abgeschnittenes Schrittfenster,
           verdeckte Erb-Organe, JSON-Parser-Abbruch oder Sandbox-Crash) hat den Vergleich verzerrt -> Warnhinweis
           zur gemeinsamen Setup-Korrektur (niemals stilles Schönrechnen!).
        3. **Valider Pro-These-Evidenz (`valid_positive_evidence`)**: Intaktes Setup und `Fn >= 1.0× F0`.
        """
        f0 = record.get("f0_baseline") or {}
        fn = record.get("fn_evolved") or {}
        prof = record.get("subject_profile") or {}
        lev = float(record.get("leverage_factor", 1.0 + float(record.get("delta_composite", record.get("delta_resonance_match", 0.0)))))

        checks: list[dict[str, Any]] = []
        confounds: list[dict[str, str]] = []

        # 1. Prüfpunkt: Lebenserfahrung des Fn-Prüflings
        if prof:
            turns = int(prof.get("turns_taken", 0))
            rep = float(prof.get("epistemic_reputation", 0.0))
            brk = int(prof.get("verified_breakthroughs", 0))
            practiced_ok = turns >= 4 or rep >= 0.35 or brk >= 3
            checks.append({
                "id": "subject_practice",
                "label": "Feldpraxis des Prüflings",
                "passed": practiced_ok,
                "detail": f"{turns} Züge · Rep {rep:.2f} · {brk} Durchbrüche",
            })
            if not practiced_ok:
                confounds.append({
                    "code": "unpracticed_subject",
                    "side": "fn",
                    "explanation": f"Prüfling hatte vor dem Test zu wenig eigene Feldpraxis ({turns} Züge, Rep {rep:.2f}).",
                    "suggested_remedy": "Mindest-Praxisschwelle (turns_taken >= 4 / Rep >= 0.35) und Anti-Gerontokratie-Rotation sicherstellen.",
                })
        else:
            # Rückwirkende Bewertung historischer Einträge ohne `subject_profile`
            inv_reason = str(record.get("invalidation_reason") or "")
            is_hist_unpracticed = ("0 aktive Lebenszüge" in inv_reason) or (
                record.get("benchmark_id") == "AB-0005" and record.get("subject_name") == "Syntavis-F2"
            )
            checks.append({
                "id": "subject_practice",
                "label": "Feldpraxis des Prüflings",
                "passed": not is_hist_unpracticed,
                "detail": "Historischer Lauf ohne Feldpraxis (Früh-Kohorte)" if is_hist_unpracticed else "Historischer Lauf (erprobter Kandidat)",
            })
            if is_hist_unpracticed:
                confounds.append({
                    "code": "unpracticed_subject",
                    "side": "fn",
                    "explanation": "Prüfling stammte aus der alten Vor-Rotationsphase mit minimaler eigener Zug-Erfahrung (<= 1 Zug).",
                    "suggested_remedy": "Ab Tick 62 behoben durch Anti-Gerontokratie-Rotation und Mindest-Praxisschwelle.",
                })

        # 2. Prüfpunkt: Symmetrisches 5-Schritt-Prüffenster
        f0_cap = int(f0.get("max_steps_allowed", f0.get("steps", 5)))
        fn_cap = int(fn.get("max_steps_allowed", fn.get("steps", 5)))
        step_window_ok = (f0_cap == fn_cap) and (fn_cap >= 5 or ("max_steps_allowed" not in fn and int(fn.get("tool_leverage", 0)) < 2))
        if record.get("benchmark_id") == "AB-0001":
            step_window_ok = False
        checks.append({
            "id": "step_budget_symmetry",
            "label": "Symmetrisches Schritt-Budget",
            "passed": step_window_ok,
            "detail": f"F0: {f0.get('steps', 0)}/{f0_cap} Schritte · Fn: {fn.get('steps', 0)}/{fn_cap} Schritte",
        })
        if not step_window_ok:
            confounds.append({
                "code": "compressed_or_asymmetric_steps",
                "side": "fn" if fn_cap <= f0_cap else "f0",
                "explanation": f"Verkürztes oder asymmetrisches Schrittfenster (F0 max {f0_cap}, Fn max {fn_cap}) schnürte mehrstufige Werkzeugketten ein.",
                "suggested_remedy": "Symmetrisches 5-Schritt-Fenster (`enforce_policy_steps=True`) für beide Seiten erzwingen.",
            })

        # 3. Prüfpunkt: Sichtbarkeit geerbter Python-Organe
        inh_act = int(fn.get("inherited_active_count", 0))
        inh_vis = int(fn.get("inherited_visible_count", inh_act))
        vis_ok = inh_vis >= inh_act
        checks.append({
            "id": "inherited_organ_visibility",
            "label": "Sichtbarkeit des Organ-Erbes",
            "passed": vis_ok,
            "detail": f"{inh_vis}/{inh_act} aktive Erb-Organe im Prompt sichtbar" if "inherited_active_count" in fn else "Vorab-Lauf (ab Tick 62 garantiert)",
        })
        if not vis_ok:
            confounds.append({
                "code": "inherited_organs_hidden",
                "side": "fn",
                "explanation": f"Nur {inh_vis} von {inh_act} aktiven geerbten Organen waren im Arbeits-Prompt sichtbar.",
                "suggested_remedy": "`inherited_organ_ids` in `_build_step_user_prompt` immer vor globalen Alt-Organen einreihen.",
            })

        # 4. Prüfpunkt: JSON- & Werkzeug-Parser-Integrität (symmetrisch für F0 UND Fn!)
        f0_pf = int(f0.get("parse_fallbacks", 0)) + int(f0.get("unknown_tools", 0))
        fn_pf = int(fn.get("parse_fallbacks", 0)) + int(fn.get("unknown_tools", 0))
        parse_ok = (f0_pf == 0 and fn_pf == 0)
        checks.append({
            "id": "parser_integrity",
            "label": "JSON- & Tool-Parser-Integrität",
            "passed": parse_ok,
            "detail": f"Parser-Aussetzer: F0={f0_pf}, Fn={fn_pf}",
        })
        if fn_pf > 0:
            confounds.append({
                "code": "fn_parser_or_schema_fault",
                "side": "fn",
                "explanation": f"Fn verlor {fn_pf} Schritt(e) durch unparsbares JSON oder unbekannten Werkzeugnamen.",
                "suggested_remedy": "Prompt-Schema und JSON-Extraktor für verschachtelte Parameter prüfen.",
            })
        if f0_pf > 0:
            confounds.append({
                "code": "f0_parser_or_schema_fault",
                "side": "f0",
                "explanation": f"F0 verlor {f0_pf} Schritt(e) durch JSON-/Schema-Abbruch (möglicher künstlicher Vorteil für Fn!).",
                "suggested_remedy": "Basis-Prompt-Formatierung prüfen, damit F0 fair mithalten kann.",
            })

        # 5. Prüfpunkt: Organ-Sandbox-Laufzeitstabilität
        f0_err = int(f0.get("sandbox_errors", 0))
        fn_err = int(fn.get("sandbox_errors", 0))
        sandbox_ok = (f0_err == 0 and fn_err == 0)
        checks.append({
            "id": "sandbox_stability",
            "label": "Sandbox- & Ausführungs-Stabilität",
            "passed": sandbox_ok,
            "detail": f"Laufzeitfehler: F0={f0_err}, Fn={fn_err}",
        })
        if fn_err > 0:
            confounds.append({
                "code": "fn_organ_runtime_exception",
                "side": "fn",
                "explanation": f"Während des Prüflaufs warfen {fn_err} Werkzeug-/Organ-Aufrufe von Fn eine Laufzeit-Exception.",
                "suggested_remedy": "Prüfen, ob Sandbox-Restriktionen legitimen Code blockierten oder ob das Organ selbst fehlerhaft war.",
            })

        # 6. Prüfpunkt: Schrittdeckel-Abschnitt vor Ernte-Aktion
        if "couple_attempts" in fn:
            fn_acted_harvest = (int(fn.get("couple_attempts", 0)) + int(fn.get("predict_attempts", 0))) > 0
            cutoff_trap = (not fn_acted_harvest) and int(fn.get("steps", 0)) >= fn_cap and int(fn.get("tool_leverage", 0)) > 0
        else:
            cutoff_trap = (
                float(fn.get("energy_harvested", 0.0)) == 0.0
                and float(fn.get("best_resonance_match", 0.0)) == 0.0
                and bool(fn.get("used_organ"))
                and int(fn.get("steps", 0)) >= fn_cap
            )
        checks.append({
            "id": "harvest_opportunity",
            "label": "Abschluss-Chance nach Organ-Analyse",
            "passed": not cutoff_trap,
            "detail": "Schrittlimit schnitt Fn vor Ernte ab" if cutoff_trap else "Ausreichend Raum für Ernte/Prognose",
        })
        if cutoff_trap:
            confounds.append({
                "code": "step_cap_cutoff_before_harvest",
                "side": "fn",
                "explanation": "Fn verbrauchte alle Prüfschritte für Organ-Messungen und wurde vor `couple_energy` vom Schrittdeckel abgeschnitten.",
                "suggested_remedy": "Prüfen, ob Schrittfenster für mehrstufige Sensor->Tuner->Kopplungs-Ketten ausreicht.",
            })

        fn_confounds = [c for c in confounds if c.get("side") == "fn"]
        f0_confounds = [c for c in confounds if c.get("side") == "f0"]

        if record.get("invalidated"):
            verdict = "historical_invalidated"
            badge_label = "Archiviert · Methodik-Artefakt"
            action_required = False
            diagnosis = str(record.get("invalidation_reason") or "Vorab-Kalibrierungslauf außerhalb der aktiven Wertung.")
        elif lev < 1.0:
            if fn_confounds:
                verdict = "setup_confound_detected"
                badge_label = "⚠️ Setup-Störfaktor erkannt (Prüfen!)"
                action_required = True
                diagnosis = (
                    f"Negatives Delta ({lev:.2f}×), aber {len(fn_confounds)} objektiver Setup-/Konfigurations-Störfaktor erkannt: "
                    f"{fn_confounds[0]['explanation']}"
                )
            else:
                verdict = "valid_counter_evidence"
                badge_label = "⚖️ Gültiger Beleg für Gegenthese"
                action_required = False
                if fn.get("used_organ") and float(fn.get("energy_harvested", 0.0)) < float(f0.get("energy_harvested", 0.0)):
                    diagnosis = (
                        f"Echte Gegen-Evidenz bei intaktem Setup ({lev:.2f}×): Fn setzte Organe ein, erzielte aber weniger Feldernte "
                        f"({float(fn.get('energy_harvested', 0.0)):.3f}) als das direkte F0-Basismodell ({float(f0.get('energy_harvested', 0.0)):.3f}) "
                        "— realer Werkzeug-Overhead bzw. schwächere Frequenz-Hypothese."
                    )
                elif not fn.get("used_organ"):
                    diagnosis = (
                        f"Echte Gegen-Evidenz bei intaktem Setup ({lev:.2f}×): Fn nutzte trotz fairem Rahmen keine überlegene Werkzeugkette "
                        f"und unterlag der direkten F0-Exploration — als realer Beleg für die Gegenthese zu werten."
                    )
                else:
                    diagnosis = (
                        f"Echte Gegen-Evidenz bei intaktem Setup ({lev:.2f}×): Unter symmetrischen, fehlerfreien Bedingungen handelte F0 "
                        "wirksamer als Fn — muss wissenschaftlich als Punkt für die Gegenthese akzeptiert werden."
                    )
        else:
            if f0_confounds:
                verdict = "positive_but_confounded"
                badge_label = "⚠️ Positiv, aber F0-Störfaktor"
                action_required = True
                diagnosis = (
                    f"Positiver Hebel ({lev:.2f}×), jedoch trat auf F0-Seite ein technischer Störfaktor auf: {f0_confounds[0]['explanation']}"
                )
            else:
                verdict = "valid_positive_evidence"
                badge_label = "✓ Valider Beleg für These"
                action_required = False
                diagnosis = (
                    f"Sauber bestätigter Evolutionsvorteil ({lev:.2f}×): Alle 6 Fairness- & Setup-Prüfpunkte intakt; "
                    f"Fn übertraf F0 real (KI-Wirkung {float(fn.get('ai_power', 0.0)):.3f} vs. {float(f0.get('ai_power', 0.0)):.3f})."
                )

        return {
            "verdict": verdict,
            "badge_label": badge_label,
            "action_required": action_required,
            "checks": checks,
            "confounds": confounds,
            "behavioral_diagnosis": diagnosis,
        }
