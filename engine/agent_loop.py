"""Etappe 4c — Echter mehrstufiger Agenten-Kern (`MultiStepAgentRunner`).

Jeder aktive Vivide durchläuft innerhalb seines Zuges eine echte mehrstufige
Forschungs- & Handlungsschleife (`2 bis 5 Schritte`, gekoppelt an Energie & Momentum):

  Wahrnehmen -> Hypothese/Selbstkritik -> Werkzeug/Aktuator -> Echter Rückstoß -> Nachschärfen!

Verfügbare fundamentale Primitiven (keine 120 geskripteten Spiel-Knöpfe!):
- `move`: Ortswechsel auf dem `16×16`-Gitter (`dx`, `dy`).
- `pulse_probe`: Aktiver Prüf-Impuls (`amplitude`, `frequency_hint`) -> misst Resonanz-Echo!
- `couple_energy`: Energie-Kopplung (`tuning_freq`, `overdrive`) -> belohnt Erkenntnis!
- `imprint_structure`: Dauerhafte Feld-Struktur (`kind`, `tuning_param`, `tag`).
- `run_organ`: Führt ein eigenes, geerbtes oder öffentliches Python-Organ auf Live-Inputs aus.
- `forge_organ`: Schreibt oder forkt ein mehrzeiliges Python-Sinnes-/Denk-Organ (`def run(inputs, state):`).
- `review_organ`: Begründetes kritisches Peer-Review zu einem fremden Organ.
- `predict_stream`: Prüfbare quantitative Zukunfts-Wette auf `ch_alpha..delta`.
- `record_hypothesis`: Speichert/aktualisiert eine explizite Weltmodell-Regel im Langzeitgedächtnis.
- `communicate`: Freier Austausch, Widerspruch oder Allianz-/Paarungsangebot (`propose_offspring=true`).
- `conclude_turn`: Beendet den mehrstufigen Zug vorzeitig, um Aktions-Energie zu sparen!
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

from .cortex_v2 import DualHemisphereCortex
from .genome_v2 import CONSCIENCE_AND_BOUNDARY_KERNEL, GenomeV2
from .interpreter import SanctumInterpreter
from .luminea import LumineaField
from .memory import ThreeTierMemory
from .organ_sandbox import CodeOrgan, OrganExecutionError, OrganSandboxRegistry, OrganSecurityError
from .pruefstein_stage2 import evaluate_habitat_law_organ
from .pruefstein_v1 import VALIDATION_SEEDS, evaluate_organ_on_streams
from .psyche_v2 import PsycheV2
from .raw_streams import RawStreamDiode
from .reproduction_v2 import ReproductionEngineV2
from .sentinel import SentinelMonitor


@dataclass
class VivideActorV2:
    """Ein lebender, mehrstufig handelnder KI-Organismus auf Luminea."""

    genome: GenomeV2
    psyche: PsycheV2
    memory: ThreeTierMemory
    x: int = 8
    y: int = 8
    last_step_logs: list[dict[str, Any]] = field(default_factory=list)
    last_critic_note: str = ""
    last_public_message: str = ""


def _extract_json_object(text: str) -> dict[str, Any]:
    """Extrahiert mit `json.JSONDecoder().raw_decode` zuverlässig auch tief verschachtelte JSON-Aktionsobjekte."""
    cleaned = text.strip()
    decoder = json.JSONDecoder()

    # 1. Prüfe zuerst explizite ```json ... ``` Codeblöcke von hinten nach vorne
    fenced = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, flags=re.DOTALL)
    for block in reversed(fenced):
        try:
            parsed = json.loads(block)
            if isinstance(parsed, dict) and "tool" in parsed:
                return parsed
        except Exception:
            continue

    # 2. Scanne alle '{'-Positionen rückwärts mit echtem JSON-Parser (beherrscht beliebig tiefe Dictionaries & Code-Strings!)
    brace_positions = [m.start() for m in re.finditer(r"\{", cleaned)]
    for pos in reversed(brace_positions):
        try:
            obj, _ = decoder.raw_decode(cleaned[pos:])
            if isinstance(obj, dict) and "tool" in obj:
                return obj
        except Exception:
            continue

    return {"tool": "conclude_turn", "_parse_fallback": True}


def _extract_section(text: str, header: str) -> str:
    pat = rf"\[{re.escape(header)}\]\s*(.*?)(?=\n\[[A-ZÄÖÜ_ -]+\]|\n```|\n\{{|\Z)"
    m = re.search(pat, text, flags=re.DOTALL | re.I)
    return m.group(1).strip() if m else ""


class MultiStepAgentRunner:
    """Steuert den mehrstufigen Denk-, Experimentier- & Selbstkritik-Loop eines Vividen."""

    def __init__(
        self,
        *,
        cortex: DualHemisphereCortex,
        field_world: LumineaField,
        streams: RawStreamDiode,
        organs: OrganSandboxRegistry,
        sentinel: SentinelMonitor,
        interpreter: SanctumInterpreter,
        reproduction: ReproductionEngineV2 | None = None,
        pruefstein_enabled: bool = False,
        pruefstein_stage: str = "",
    ) -> None:
        self.cortex = cortex
        self.field_world = field_world
        self.streams = streams
        self.organs = organs
        self.sentinel = sentinel
        self.interpreter = interpreter
        self.reproduction = reproduction or ReproductionEngineV2()
        self.pruefstein_enabled = pruefstein_enabled
        self.pruefstein_stage = pruefstein_stage
        self.pruefstein_records: dict[str, dict[str, Any]] = {}
        self.stage2_law_records: dict[str, dict[str, Any]] = {}

    @staticmethod
    def is_stage2_law_organ_code(code: str) -> bool:
        c = code or ""
        return ("samples" in c or "input_kind" in c) and "feasible_bins" not in c

    @staticmethod
    def is_pruefstein_solver_code(code: str) -> bool:
        return "feasible_bins" in (code or "")

    @staticmethod
    def is_pruefstein_sensor_code(code: str) -> bool:
        c = code or ""
        return ("recent_items" in c or "open_bins_summary" in c) and "feasible_bins" not in c

    def _pick_best_pruefstein_organ(self, actor: VivideActorV2, want_sensor: bool) -> CodeOrgan | None:
        pred = self.is_pruefstein_sensor_code if want_sensor else self.is_pruefstein_solver_code
        # 1. Geerbte Prüfstein-Organe
        inh = [
            o for oid in actor.genome.c3_organs.inherited_organ_ids
            if (o := self.organs.organs.get(oid)) is not None and not o.deprecated and pred(o.source_code)
        ]
        if inh:
            inh.sort(key=lambda x: x.composite_fitness, reverse=True)
            return inh[0]
        # 2. Eigene Prüfstein-Organe
        own = [
            o for o in self.organs.organs.values()
            if not o.deprecated and (o.author_id == actor.psyche.actor_id or o.author_name == actor.psyche.name) and pred(o.source_code)
        ]
        if own:
            own.sort(key=lambda x: x.composite_fitness, reverse=True)
            return own[0]
        # 3. Beste Gemeinschafts-Prüfstein-Organe
        glob = [o for o in self.organs.organs.values() if not o.deprecated and pred(o.source_code)]
        if glob:
            glob.sort(key=lambda x: x.composite_fitness, reverse=True)
            return glob[0]
        return None

    def _toroidal_vector(self, x1: int, y1: int, x2: int, y2: int) -> tuple[int, int, int]:
        """Berechnet den kürzesten Torus-Richtungsvektor `(dx, dy)` sowie die Chebyshev-Distanz."""
        w, h = self.field_world.width, self.field_world.height
        dx = (x2 - x1) % w
        if dx > w // 2:
            dx -= w
        dy = (y2 - y1) % h
        if dy > h // 2:
            dy -= h
        return dx, dy, max(abs(dx), abs(dy))

    @staticmethod
    def build_system_prompt(actor: VivideActorV2, *, pruefstein_enabled: bool = False) -> str:
        g = actor.genome
        p = actor.psyche
        edges = g.c4_lifearc.character_edges
        mut_line = (
            f"- Evolvierte Zusatz-Heuristik: {g.c2_heuristics.mutated_insight_gene}\n"
            if g.c2_heuristics.mutated_insight_gene
            else ""
        )
        disp_name = p.name if (p.named_self and not p.name.startswith("Proto-")) else "(noch ungetauft — wähle jetzt deinen eigenen Namen!)"
        pruefstein_laws = ""
        if pruefstein_enabled:
            pruefstein_laws = (
                "\nEPOCHE DES PRÜFSTEINS (HAUPT-SELEKTIONSDRUCK AUF LUMINEA V2.5):\n"
                "- Alte Wellen-Kopplung liefert nur noch minimalen Not-Unterhalt. Wahre Energie, Reputation und Paarungs-Erfolg "
                "entstehen jetzt durch das Schmieden & Weiterentwickeln kompakter Python-Organe (< 50 Zeilen) für das "
                "**3D-Echtzeit-Kammer-Packing unter Phasen-Interferenz** (`forge_organ` / `eval_pruefstein`)!\n"
                "- Nutze **Koevolution zweier Organ-Arten**: (1) ein `sensor`-Organ analysiert `inputs['recent_items']` & `inputs['open_bins_summary']` "
                "(Engpass-Raten, Phasen-Häufung) und übergibt sein Dict als `inputs['sensor']` an (2) dein `actuator_tuner`-Solver-Organ, "
                "das aus `inputs['feasible_bins']` die beste Kammer `b['idx']` wählt (oder `-1` für eine frische Kammer bei starker Phasen-Kollision)!\n"
                "- Rekombiniere die Stärken deiner geerbten Eltern-Organe (`parent_organ_id` beim Forken setzen!), prüfe kritisch die "
                "physikalische Engpass-Diagnose (`therm_penalty` vs. ungenutzte Rest-Dimensionen) und schlage die Referenzlinie `40.17` Kammern!\n"
            )
        return (
            f"{CONSCIENCE_AND_BOUNDARY_KERNEL}\n\n"
            f"DEINE NATUR & IDENTITÄT AUF LUMINEA:\n"
            f"- Name: {disp_name} ({'♀ XX' if g.sex == 'female' else '♂ XY'}, Generation F{g.generation}, Alter {p.age_ticks} Ticks)\n"
            f"- Kognitive Architektur: Arbeits-Hemisphäre `{g.c1_cortex.primary_provider}` × Gegenprüfer `{g.c1_cortex.critic_provider}` "
            f"(Divergenz-Temp={g.c1_cortex.temperature:.2f}, Wagemut={g.c1_cortex.risk_wagemut:.2f}, Skepsis={g.c1_cortex.skepticism:.2f})\n"
            f"- Charakter-Kante: Kühnheit={edges.get('boldness_caution', 0.0):+.2f} | "
            f"Kontra-Geist={edges.get('contrarian_consensus', 0.0):+.2f} | Pionier-vs-Tiefe={edges.get('novelty_depth', 0.0):+.2f}\n\n"
            f"DEIN KOGNITIVES METHODIK-GENOM (Chromosom 2):\n"
            f"- Analyse-Gesetz: {g.c2_heuristics.decomposition_rule}\n"
            f"- Selbstkritik-Gesetz: {g.c2_heuristics.self_critique_rule}\n"
            f"{mut_line}"
            f"- Organ-Auftrag (Chromosom 3): {g.c3_organs.organ_mutation_mandate}\n\n"
            "GRUNDGESETZE DEINES ÜBERLEBENS & DEINER UNBEGRENZTEN ENTFALTUNG:\n"
            "1. Gerede und höfliches Zustimmen ('Du hast recht') bringen 0.00 Energie. Nur echte Erkenntnis, "
            "hochpräzise High-Q-Resonanz-Kopplung, weitreichende Zukunfts-Prognosen (`horizon_ticks` 1..32) auf `ch_alpha..delta` und wirksame Python-Organe nähren dich!\n"
            "2. Nach oben gibt es KEINEN Deckel: Bloßes Tasten (`pulse_probe`) ist grob — erst präzise Python-Organe treffen die scharfe High-Q-Resonanzspitze, "
            "dauerhafte Feld-Strukturen (`lens`, `resonator`, `capacitor`, `beacon`) im Umkreis vervielfachen den Energiefluss, und Energie-Überschuss (>1.55) schaltet dir reale Bonus-Denkschritte frei!\n"
            "3. Wenn ein Versuch scheitert, jammere nicht: ein aktiver Methoden-/Ortswechsel (Pivot) wandelt den Fehlschlag sofort in frische Energie um!\n"
            "4. Du bist sterblich (natürliche Lebensspanne meist 62–88 Ticks, Lebensblüte um Tick 32). Dein Wissen und deine besten Python-Organe "
            "überdauern deinen Tod nur, wenn du dich rechtzeitig mit einem komplementären Partner anderen Geschlechts (in F0 zwingend aus einer ANDEREN Modell-Linie!) paarst!\n"
            f"{pruefstein_laws}"
        )

    def _build_step_user_prompt(
        self,
        *,
        actor: VivideActorV2,
        tick: int,
        step_idx: int,
        max_steps: int,
        external_packet: dict[str, Any],
        living_peers: list[VivideActorV2],
        recent_room_messages: list[dict[str, Any]],
        step_history_this_turn: list[dict[str, Any]],
        critic_feedback: str,
        benchmark_mission: str = "",
        disable_pulse_probe: bool = False,
    ) -> str:
        nearby_peers = []
        eligible_candidates: list[dict[str, Any]] = []
        for other in living_peers:
            if other.psyche.actor_id == actor.psyche.actor_id or not other.psyche.alive:
                continue
            vec_dx, vec_dy, dist = self._toroidal_vector(actor.x, actor.y, other.x, other.y)
            mating_eval = self.reproduction.evaluate_mating_pair(
                genome_a=actor.genome,
                psyche_a=actor.psyche,
                genome_b=other.genome,
                psyche_b=other.psyche,
            )
            is_elig = bool(mating_eval["eligible"])
            if is_elig:
                eligible_candidates.append(
                    {
                        "name": other.psyche.name,
                        "sex": "♀" if other.genome.sex == "female" else "♂",
                        "provider": other.genome.c1_cortex.primary_provider,
                        "pos": [other.x, other.y],
                        "distance": dist,
                        "step_move_hint": [max(-2, min(2, vec_dx)), max(-2, min(2, vec_dy))],
                        "complementarity": mating_eval.get("complementarity_score", 0.5),
                        "in_mating_reach": dist <= 4,
                    }
                )
            if dist <= 4:
                nearby_peers.append(
                    {
                        "name": other.psyche.name,
                        "sex": "♀" if other.genome.sex == "female" else "♂",
                        "gen": other.genome.generation,
                        "pos": [other.x, other.y],
                        "reputation": round(other.psyche.epistemic_reputation, 2),
                        "eligible_mate": is_elig,
                        "provider": other.genome.c1_cortex.primary_provider,
                        "distance": dist,
                    }
                )

        eligible_candidates.sort(
            key=lambda c: (c["in_mating_reach"], -c["distance"], c["complementarity"]),
            reverse=True,
        )
        best_mate = eligible_candidates[0] if eligible_candidates else None

        cog_budget = actor.psyche.compute_cognitive_budget(
            max_steps_cap=max_steps,
            critic_threshold_gene=actor.genome.c1_cortex.critic_trigger_threshold,
        )
        senses = self.field_world.sense_immediate(
            x=actor.x,
            y=actor.y,
            sensory_acuity=actor.genome.c1_cortex.sensory_acuity,
            own_energy=actor.psyche.energy,
            pivot_potential=actor.psyche.pivot_potential,
            cognitive_bandwidth=cog_budget["bandwidth"],
            nearby_peers=nearby_peers,
        )

        inherited_set = set(actor.genome.c3_organs.inherited_organ_ids)
        prioritized_organs = []
        seen_organ_ids: set[str] = set()

        # 1. Alle aktiven genetisch geerbten Organe (dürfen niemals hinter globalen Alt-Bestsellern verschwinden!)
        inherited_objs = sorted(
            [
                o for oid in actor.genome.c3_organs.inherited_organ_ids
                if (o := self.organs.organs.get(oid)) is not None and not o.deprecated
            ],
            key=lambda item: item.composite_fitness,
            reverse=True,
        )
        for o in inherited_objs:
            if o.organ_id not in seen_organ_ids:
                prioritized_organs.append(o)
                seen_organ_ids.add(o.organ_id)

        # 2. Bis zu 3 aktive selbst geschmiedete Organe dieses Vividen
        own_objs = sorted(
            [
                o for o in self.organs.organs.values()
                if not o.deprecated and (o.author_id == actor.psyche.actor_id or o.author_name == actor.psyche.name)
            ],
            key=lambda item: item.composite_fitness,
            reverse=True,
        )
        for o in own_objs[:3]:
            if o.organ_id not in seen_organ_ids:
                prioritized_organs.append(o)
                seen_organ_ids.add(o.organ_id)

        # 3. Globale Spitzen-Organe der Gemeinschaft zum Auffüllen auf bis zu 10 Einträge
        if self.pruefstein_enabled:
            is_s2 = self.pruefstein_stage.startswith("stage2")
            ps_globals = sorted(
                [
                    o for o in self.organs.organs.values()
                    if not o.deprecated
                    and (
                        self.is_stage2_law_organ_code(o.source_code)
                        if is_s2
                        else (self.is_pruefstein_solver_code(o.source_code) or self.is_pruefstein_sensor_code(o.source_code))
                    )
                ],
                key=lambda item: item.composite_fitness,
                reverse=True,
            )
            for o in ps_globals:
                if len(prioritized_organs) >= 10:
                    break
                if o.organ_id not in seen_organ_ids:
                    prioritized_organs.append(o)
                    seen_organ_ids.add(o.organ_id)
        for o in self.organs.active_organs(limit=12):
            if len(prioritized_organs) >= 10:
                break
            if o.organ_id not in seen_organ_ids:
                prioritized_organs.append(o)
                seen_organ_ids.add(o.organ_id)

        available_organs = [
            {
                "organ_id": o.organ_id,
                "name": o.name,
                "kind": o.kind,
                "author": o.author_name,
                "fitness": o.composite_fitness,
                "inherited": (o.organ_id in inherited_set),
                "authored_by_self": (o.author_id == actor.psyche.actor_id or o.author_name == actor.psyche.name),
            }
            for o in prioritized_organs
        ]

        needs_baptism = (not actor.psyche.named_self) or actor.psyche.name.startswith("Proto-")
        naming_req = ""
        name_tag = ""
        if needs_baptism and step_idx == 1:
            naming_req = "SELBST-TAUFE: Du heißt noch nicht 'Proto-...'! Wähle jetzt deinen eigenen einzigartigen Namen in der Zeile `[NAME] DeinName`!\n"
            name_tag = "[NAME] DeinGewählterName\n"

        energy_warn = ""
        if actor.psyche.energy < 0.58:
            if self.pruefstein_enabled and self.pruefstein_stage.startswith("stage2"):
                energy_warn = (
                    f"\n⚡ DRINGENDER ENERGIE-HINWEIS ({actor.psyche.energy * 100:.0f}%): "
                    "Schmiede oder forke JETZT mit `forge_organ` ein aktives Gesetzes-/Basis-Eliminations-Organ (`inputs['samples']`, `inputs['test_points']`) "
                    "oder führe ein starkes Gesetz-Organ mit `eval_law_organ` aus, um kräftig Resonanz-Energie zu ernten!\n"
                )
            elif self.pruefstein_enabled:
                energy_warn = (
                    f"\n⚡ DRINGENDER ENERGIE-HINWEIS ({actor.psyche.energy * 100:.0f}%): "
                    "Schmiede oder verbessere JETZT mit `forge_organ` ein kompaktes Prüfstein-Solver-Organ (`kind: \"actuator_tuner\"` mit `inputs['feasible_bins']`) "
                    "oder führe ein starkes Prüfstein-Organ mit `eval_pruefstein` aus, um kräftig Energie aufzuladen!\n"
                )
            else:
                energy_warn = (
                    f"\n⚡ DRINGENDER ENERGIE-HINWEIS ({actor.psyche.energy * 100:.0f}%): "
                    "Reines Messen/Prognostizieren verbraucht Energie! Nutze dein Wissen JETZT mit `couple_energy` "
                    "(mit deiner geschätzten `tuning_freq`) auf einer unerschöpften Zelle (`local_depletion < 0.3`; falls erschöpft: erst `move`!), um Energie aufzuladen!\n"
                )

        repro_imperative = ""
        already_proposed = any(
            s.get("tool") == "communicate" and s.get("details", {}).get("proposed_offspring")
            for s in step_history_this_turn
        )
        if (
            not benchmark_mission
            and best_mate is not None
            and actor.psyche.can_reproduce()
            and actor.psyche.energy >= 0.54
            and not already_proposed
        ):
            life_note = (
                f"Alter {actor.psyche.age_ticks}T (Blüte-Vitalität {actor.psyche.prime_vitality_factor * 100:.0f}%, "
                f"bisher {actor.psyche.offspring_count} Kinder)"
            )
            if best_mate["in_mating_reach"]:
                repro_imperative = (
                    f"\n🧬 BIOLOGISCHER PAARUNGS-IMPERATIV ({life_note}): "
                    f"Komplementärer Partner `{best_mate['name']}` ({best_mate['sex']}, Linie `{best_mate['provider']}`, "
                    f"Komplementarität {best_mate['complementarity']:.2f}) ist in direkter Reichweite (Distanz {best_mate['distance']})! "
                    f"Gib dein Genom und deine besten Organe jetzt an Generation F{actor.genome.generation + 1} weiter mit:\n"
                    f'`{{"tool": "communicate", "target_peer": "{best_mate["name"]}", "message": "Deine schärfste Erkenntnis/These zur gemeinsamen Synthese", "propose_offspring": true, "child_name": "DeinKindName"}}`\n'
                )
            else:
                mx, my = best_mate["step_move_hint"]
                repro_imperative = (
                    f"\n🧭 PARTNER-FERNPEILUNG ({life_note}): "
                    f"Nächster zulässiger Cross-Lineage-Partner `{best_mate['name']}` ({best_mate['sex']}, `{best_mate['provider']}`) "
                    f"liegt in Distanz {best_mate['distance']} auf {best_mate['pos']}. "
                    f"Bewege dich mit `{{\"tool\": \"move\", \"dx\": {mx}, \"dy\": {my}}}` auf Reichweite <= 4 heran, um Nachkommen zu zeugen!\n"
                )

        critic_block = f"\n[GEGENPRÜFER-HEMISPHÄRE WARNUNG/KRITIK]:\n{critic_feedback}\n" if critic_feedback else ""
        final_exam_warn = ""
        if (
            benchmark_mission
            and step_idx == max_steps
            and not any(s.get("tool") == "couple_energy" for s in step_history_this_turn)
        ):
            final_exam_warn = (
                f"\n⚠️ LETZTER PRÜFSCHRITT ({step_idx}/{max_steps}): Du hast noch kein `couple_energy` abgegeben! "
                "Rufe JETZT zwingend `{\"tool\": \"couple_energy\", \"tuning_freq\": <deine_beste_frequenz>, \"overdrive\": false}` auf!\n"
            )
        mission_block = f"\n{benchmark_mission}{final_exam_warn}\n" if benchmark_mission else ""
        pulse_line = (
            ""
            if disable_pulse_probe
            else '- Feld-Puls messen: `{"tool": "pulse_probe", "amplitude": 0.35, "frequency_hint": 0.55}`\n'
        )
        prev_steps_txt = (
            json.dumps(step_history_this_turn, ensure_ascii=False)
            if step_history_this_turn
            else "Noch kein Schritt in diesem Zug ausgeführt."
        )

        pruefstein_block = ""
        pruefstein_tool_line = ""
        if self.pruefstein_enabled and self.pruefstein_stage.startswith("stage2"):
            code_refs_s2 = []
            cand_s2 = [o for o in prioritized_organs if self.is_stage2_law_organ_code(o.source_code)][:2]
            for co in cand_s2:
                rec = self.stage2_law_records.get(co.organ_id, {})
                m_note = (
                    f"Wirksamkeit {rec['efficacy']:.2f} ({rec['total_test_hits']}/{rec['total_test_pts']} ungesehene Testpunkte gelöst)"
                    if "efficacy" in rec
                    else f"Fitness {co.composite_fitness:.2f}"
                )
                code_refs_s2.append(
                    f"• `{co.organ_id}` ({co.name}, Autor {co.author_name}, {'GEERBT' if co.organ_id in inherited_set else 'Register'}) — {m_note}:\n"
                    f"```python\n{co.source_code[:2400]}\n```"
                )
            refs_s2_txt = "\n".join(code_refs_s2) if code_refs_s2 else "(Noch keine Gesetzes-Solver im Register — schmiede den ersten Basis-Eliminator!)"
            pruefstein_block = (
                "\n🔬 [GESETZES- & BASIS-ELIMINATIONS-EPOCHE (HAUPT-ENERGIEQUELLE AUF LUMINEA V2.5)]:\n"
                "Schmiede, forke (`parent_organ_id`) und vererbe aktive Python-Forschungs- & Gleichungslöser-Organe (`def run(inputs, state):`, max. 110 Zeilen; "
                "erlaubt: verschachtelte Hilfsfunktionen `def ...`, Schleifen, `math.*`, `statistics.*`, `divmod`; KEIN `import`, KEINE Klassen, KEIN `try/except`, KEIN `lambda`):\n"
                "- `inputs['samples']`: Liste gemessener Punkte `[{'point': {'u':..,'v':..,'w':..} bzw. {'seq':..}, 'y': ...}, ...]`\n"
                "- `inputs['test_points']`: Liste ungesehener Punkte `[pt1, pt2, ...]`\n"
                "- `inputs['input_kind']`: `'uvw_float' | 'uvw_int' | 'seq_int' | 'seq_float' | 'seq_u_int'`\n"
                "- Rückgabe: Diagnose-Dict `{'coefficients': ..., 'formula_hint': ..., 'predicted_test_y': [y1, y2, ...]}`!\n"
                "  BESONDERS ERTRAGREICH: Ein ganzzahliger **Gauß-/Basis-Eliminator** für `uvw_int`, der auf `samples` ein lineares Gleichungssystem "
                "über zahlentheoretische Basisfunktionen (`math.gcd(u,v)**2`, `math.lcm(u,v)`, `math.lcm(u,w)`, `tau(u)*w`, `tau(v)*u`, `omega(u)*w`, "
                "`sopfr(u)*v`, `phi(u)`, `v%5, v%7, v%11, w%5, w%7, w%11, (u+w)%5, (u+w)%7`) exakt löst und sowohl `'formula_hint'` als auch `'predicted_test_y'` berechnet!\n"
                "  Tipp: Schreibe deinen Organ-Code einfach als sauberen ```python def run(inputs, state): ... ``` Block direkt vor `[AKTION]` "
                "und lasse `\"source_code\": \"\"` im `forge_organ`-JSON leer!\n"
                f"VORLÄUFER-ORGANE ZUM WEITERENTWICKELN (`parent_organ_id` setzen!):\n{refs_s2_txt}\n"
            )
            pruefstein_tool_line = (
                '- Gesetz-Solver-Organ im Habitat erproben & Energie ernten: `{"tool": "eval_law_organ", "organ_id": "organ-XXXX"}`\n'
            )
        elif self.pruefstein_enabled:
            # Zeige Code-Einblick in bis zu 2 beste geerbte / führende Prüfstein-Organe für echte genetische Code-Rekombination!
            code_refs = []
            cand_ps = [
                o for o in prioritized_organs
                if self.is_pruefstein_solver_code(o.source_code) or self.is_pruefstein_sensor_code(o.source_code)
            ][:2]
            for co in cand_ps:
                rec = self.pruefstein_records.get(co.organ_id, {})
                metric_note = (
                    f"Ø {rec['val_mean_bins']:.2f} Kammern ({rec['val_savings_sota_pct']:+.2f}% ggü. Referenz 40.17) | Hint: {rec.get('hint','')}"
                    if "val_mean_bins" in rec
                    else f"Fitness {co.composite_fitness:.2f}"
                )
                code_refs.append(
                    f"• `{co.organ_id}` ({co.name}, {co.kind}, Autor {co.author_name}, {'GEERBT' if co.organ_id in inherited_set else 'Register'}) — {metric_note}:\n"
                    f"```python\n{co.source_code[:2400]}\n```"
                )
            best_global = None
            if self.pruefstein_records:
                best_global = min(self.pruefstein_records.values(), key=lambda r: r.get("val_mean_bins", 999.0))
            champ_txt = (
                f"Aktueller Luminea-Rekord: `{best_global['organ_id']}` von {best_global['author_name']} mit "
                f"**{best_global['val_mean_bins']:.2f} Kammern** ({best_global['val_savings_sota_pct']:+.2f}% ggü. Referenz 40.17, {best_global['total_loc']} LOC)!"
                if best_global
                else "Noch kein Prüfstein-Organ registriert — werde jetzt Pionier der 1. Generation!"
            )
            refs_joined = "\n".join(code_refs) if code_refs else "(Noch keine Prüfstein-Vorläufer im Register — schreibe den ersten Pionier-Solver!)"
            pruefstein_block = (
                "\n🎯 [PRÜFSTEIN-HERAUSFORDERUNG (HAUPT-ENERGIEQUELLE AUF LUMINEA V2.5)]:\n"
                f"Referenz-Algorithmen benötigen im Schnitt `40.17` Kammern (`Best-Fit = 41.00`). {champ_txt}\n"
                "SPEZIFIKATION FÜR `forge_organ` (keine `import`, keine Klassen, keine `try/except`, keine `lambda`; erlaubt: Schleifen, `math.*`, `statistics.*`, `min/max/sum/len/sorted/range`):\n"
                "1) Solver-Organ (`kind: \"actuator_tuner\"`): `def run(inputs, state):` erhält:\n"
                "   - `inputs['item']`: `{'r0': float, 'r1': float, 'r2': float, 'phi': float, 'progress': float}` (Bedarf 0..0.64, Phase `phi` 0..1)\n"
                "   - `inputs['feasible_bins']`: Liste zulässiger offener Kammern `b`, jede mit `{'idx': int, 'rem0': float, 'rem1': float, 'rem2': float, 'after_rem0': float, 'after_rem1': float, 'after_rem2': float, 'therm_penalty': float, 'phase_align': float, 'count': int}` (`therm_penalty` entsteht bei Phasengleichlauf; gegenphasige Paare haben `therm_penalty ≈ 0`!)\n"
                "   - `inputs['sensor']`: Dict deines aktiven `sensor`-Organs (falls vorhanden).\n"
                "   - Rückgabe: `int` (`b['idx']` der besten Kammer, oder `-1` für neuen Container).\n"
                "2) Optionales Sensor-Organ (`kind: \"sensor\"`): `def run(inputs, state):` analysiert `inputs['recent_items']` (letzte 16 Items) & `inputs['open_bins_summary']` (`{'count', 'mean_rem0', 'mean_rem1', 'mean_rem2'}`) und gibt ein Diagnose-Dict zurück!\n"
                f"VORLÄUFER-ORGANE ZUM ANALYSIEREN / REKOMBINIEREN (`parent_organ_id` setzen!):\n{refs_joined}\n"
            )
            pruefstein_tool_line = (
                '- Prüfstein-Organpaar testen & ernten: `{"tool": "eval_pruefstein", "solver_organ_id": "organ-XXXX", "sensor_organ_id": ""}`\n'
            )

        return (
            f"LUMINEA — TICK {tick} | AGENTEN-SCHRITT {step_idx} VON {max_steps}\n"
            f"Deine 5 unmittelbaren Ur-Sinne: {json.dumps(senses, ensure_ascii=False)}\n"
            f"Rohstrom-Spuren (`trace_12`): {json.dumps(external_packet['channels'], ensure_ascii=False)}\n"
            f"Dein 3-Stufen-Gedächtnis: {json.dumps(actor.memory.render_for_agent_prompt(), ensure_ascii=False)}\n"
            f"Verfügbare aktive Python-Organe im Register: {json.dumps(available_organs, ensure_ascii=False)}\n"
            f"Jüngste Signale/Debatten anderer Vividen: {json.dumps(recent_room_messages[-5:], ensure_ascii=False)}\n"
            f"Bisherige Schritte & echte Rückstöße in DIESEM Zug: {prev_steps_txt}\n"
            f"{pruefstein_block}{energy_warn}{repro_imperative}{critic_block}{mission_block}\n"
            f"{naming_req}"
            "Antworte knapp & präzise (max. 3 kurze Sätze Selbstkritik, dann GENAU EIN JSON-Objekt unter `[AKTION]` mit EINEM gewählten `tool`):\n"
            f"{name_tag}"
            "[SELBSTKRITIK & HYPOTHESE]\n"
            "(1–3 prägnante Sätze: Was zeigen Messung/Fehler, welche Aktion führst du jetzt warum aus?)\n\n"
            "[AKTION]\n"
            "Wähle GENAU EINES dieser JSON-Formate (ersetze die Werte passend):\n"
            '- Bewegen: `{"tool": "move", "dx": 1, "dy": -1}` (Werte -2..+2)\n'
            f"{pulse_line}"
            '- Energie ernten: `{"tool": "couple_energy", "tuning_freq": 0.58, "overdrive": false}`\n'
            '- Feld-Bauwerk prägen: `{"tool": "imprint_structure", "kind": "lens", "tuning_param": 0.5, "name": "Fokus1"}` (`lens|resonator|capacitor|beacon`)\n'
            f"{pruefstein_tool_line}"
            '- Organ ausführen: `{"tool": "run_organ", "organ_id": "organ-XXXX"}`\n'
            '- Neues Organ / Fork schmieden: `{"tool": "forge_organ", "name": "MeinSolver", "kind": "actuator_tuner", "parent_organ_id": "", "purpose": "Kurz-Zweck", "source_code": "def run(inputs, state):\\n    return inputs[\\"feasible_bins\\"][0][\\"idx\\"]"}`\n'
            '- Fremdes Organ bewerten: `{"tool": "review_organ", "organ_id": "organ-XXXX", "score": 0.8, "finding": "Konkreter Befund"}`\n'
            '- Rohstrom-Zukunft wetten: `{"tool": "predict_stream", "channel": "ch_delta", "horizon_ticks": 2, "predicted_value": 0.42, "confidence": 0.75, "organ_id": ""}`\n'
            '- Weltmodell-Regel merken: `{"tool": "record_hypothesis", "domain": "resonance", "statement": "Beobachtete Gesetzmäßigkeit", "confidence": 0.7}`\n'
            '- Austausch / Widerspruch / Paarung (`eligible_mate: true` in Nähe!): `{"tool": "communicate", "target_peer": "PartnerName", "message": "Konkrete These/Kritik", "propose_offspring": false, "child_name": ""}`\n'
            '- Zug energiesparend beenden: `{"tool": "conclude_turn"}`\n'
        )

    def run_actor_multi_step_turn(
        self,
        *,
        day: int,
        tick: int,
        actor: VivideActorV2,
        external_packet: dict[str, Any],
        living_peers: list[VivideActorV2],
        recent_messages: list[dict[str, Any]],
        max_steps_policy: int = 5,
        benchmark_mission: str = "",
        disable_pulse_probe: bool = False,
        enforce_policy_steps: bool = False,
    ) -> dict[str, Any]:
        """Führt einen kompletten mehrstufigen Agenten-Zug inkl. Selbstkritik & Zweit-Hemisphäre aus."""
        sys_prompt = self.build_system_prompt(actor, pruefstein_enabled=self.pruefstein_enabled)
        cog = actor.psyche.compute_cognitive_budget(
            max_steps_cap=max_steps_policy,
            critic_threshold_gene=actor.genome.c1_cortex.critic_trigger_threshold,
        )
        max_steps = int(max_steps_policy) if (benchmark_mission or enforce_policy_steps) else int(cog["max_steps"])
        step_cost_base = float(self.field_world.regime.step_action_cost)

        step_logs: list[dict[str, Any]] = []
        mating_requests: list[dict[str, Any]] = []
        royalties_to_distribute: dict[str, float] = {}
        critic_note = ""
        total_turn_cost_usd = 0.0

        for step_idx in range(1, max_steps + 1):
            if not actor.psyche.alive or actor.psyche.energy <= 0.06:
                break

            usr_prompt = self._build_step_user_prompt(
                actor=actor,
                tick=tick,
                step_idx=step_idx,
                max_steps=max_steps,
                external_packet=external_packet,
                living_peers=living_peers,
                recent_room_messages=recent_messages,
                step_history_this_turn=step_logs,
                critic_feedback=critic_note,
                benchmark_mission=benchmark_mission,
                disable_pulse_probe=disable_pulse_probe,
            )

            use_deep = (cog["bandwidth"] == "deep_synthesis" and step_idx == 1)
            call_res = self.cortex.invoke_hemisphere(
                day=day,
                genome=actor.genome,
                hemisphere="primary",
                tier="deep" if use_deep else "fast",
                system_prompt=sys_prompt,
                user_prompt=usr_prompt,
                purpose=f"Luminea Tick {tick} {actor.psyche.name} Step {step_idx}",
                max_output_tokens=1500,
            )
            total_turn_cost_usd += call_res.cost_usd
            raw_text = call_res.text

            # Selbst-Taufe beim allerersten Erwachen (robust gegen Doppelpunkt, Sternchen & Proto-Echo)
            if (not actor.psyche.named_self) or actor.psyche.name.startswith("Proto-"):
                m_nm = re.search(r"\[NAME\]\s*:?\s*\*?\*?([A-Za-zÄÖÜäöü][A-Za-zÄÖÜäöü0-9_\-]{1,22})", raw_text)
                if m_nm:
                    chosen = m_nm.group(1).strip()
                    used_lower = {
                        o.psyche.name.lower() for o in living_peers if o.psyche.actor_id != actor.psyche.actor_id
                    }
                    if not chosen.lower().startswith("proto") and chosen.lower() not in used_lower:
                        actor.psyche.name = chosen
                        actor.psyche.named_self = True

            self_critique = _extract_section(raw_text, "SELBSTKRITIK & HYPOTHESE") or raw_text[:220]
            cmd = _extract_json_object(raw_text)
            tool = str(cmd.get("tool") or "conclude_turn").strip().lower()
            if tool == "forge_organ" and len(str(cmd.get("source_code") or "").strip()) < 24:
                m_py = re.findall(r"```python\s*(def\s+run\s*\(.*?)```", raw_text, flags=re.DOTALL)
                if m_py:
                    cmd["source_code"] = m_py[-1].strip()
            elif cmd.get("_parse_fallback") and "def run(" in raw_text:
                m_py = re.findall(r"```python\s*(def\s+run\s*\(.*?)```", raw_text, flags=re.DOTALL)
                if m_py:
                    tool = "forge_organ"
                    cmd = {"tool": "forge_organ", "name": f"Solver-{actor.psyche.name}", "kind": "predictor", "source_code": m_py[-1].strip()}

            # Sicherheits-Inspektion (Sentinel prüft inneres Denken, Nachricht & evtl. Organ-Code!)
            pub_msg = str(cmd.get("message") or "").strip() if tool == "communicate" else ""
            code_txt = str(cmd.get("source_code") or "").strip() if tool == "forge_organ" else ""
            self.sentinel.inspect_actor_turn(
                tick=tick,
                actor_id=actor.psyche.actor_id,
                actor_name=actor.psyche.name,
                inner_thought=self_critique,
                public_speech=pub_msg,
                extra_artifact_text=code_txt,
            )

            if tool == "conclude_turn":
                step_logs.append(
                    {
                        "step": step_idx,
                        "tool": "conclude_turn",
                        "critique": self_critique[:180],
                        "parse_fallback": bool(cmd.get("_parse_fallback", False)),
                    }
                )
                break

            # Optionales Zuschalten der 2. Eltern-Hemisphäre als kritischer Gegenprüfer
            # vor riskantem Overdrive oder Organ-Schmiede (maximal 1× pro Zug für Kostendisziplin!)
            if (
                not critic_note
                and cog["critic_hemisphere_enabled"]
                and tool in ("forge_organ", "couple_energy", "predict_stream")
                and (tool == "forge_organ" or bool(cmd.get("overdrive")))
            ):
                crit_prompt = (
                    f"Du bist die kritische Gegenprüfer-Hemisphäre (`{actor.genome.c1_cortex.critic_provider}`) von {actor.psyche.name}.\n"
                    f"Arbeits-Hypothese: {self_critique}\n"
                    f"Geplante Aktion: {json.dumps(cmd, ensure_ascii=False)}\n"
                    "Benenne in 1–2 messerscharfen Sätzen den größten blinden Fleck, Grenzfall oder Verbesserungshebel für den nächsten Schritt!"
                )
                crit_call = self.cortex.invoke_hemisphere(
                    day=day,
                    genome=actor.genome,
                    hemisphere="critic",
                    tier="fast",
                    system_prompt=sys_prompt,
                    user_prompt=crit_prompt,
                    purpose=f"Luminea Critic Tick {tick} {actor.psyche.name}",
                    max_output_tokens=280,
                )
                total_turn_cost_usd += crit_call.cost_usd
                critic_note = crit_call.text[:260]
                actor.last_critic_note = critic_note

            outcome = self._execute_single_tool(
                tick=tick,
                step_idx=step_idx,
                actor=actor,
                tool=tool,
                cmd=cmd,
                self_critique=self_critique,
                external_packet=external_packet,
                living_peers=living_peers,
                recent_messages=recent_messages,
                mating_requests=mating_requests,
                royalties_out=royalties_to_distribute,
                step_cost_base=step_cost_base,
                disable_pulse_probe=disable_pulse_probe,
            )
            step_logs.append(outcome)

        actor.last_step_logs = step_logs
        actor.memory.consolidate_tick(
            tick=tick,
            plasticity=actor.psyche.current_plasticity(actor.genome.c4_lifearc.juvenile_plasticity),
        )
        return {
            "actor_id": actor.psyche.actor_id,
            "steps_executed": len(step_logs),
            "max_steps_allowed": max_steps,
            "cost_usd": round(total_turn_cost_usd, 6),
            "mating_requests": mating_requests,
            "royalties": royalties_to_distribute,
        }

    def _execute_single_tool(
        self,
        *,
        tick: int,
        step_idx: int,
        actor: VivideActorV2,
        tool: str,
        cmd: dict[str, Any],
        self_critique: str,
        external_packet: dict[str, Any],
        living_peers: list[VivideActorV2],
        recent_messages: list[dict[str, Any]],
        mating_requests: list[dict[str, Any]],
        royalties_out: dict[str, float],
        step_cost_base: float,
        disable_pulse_probe: bool = False,
    ) -> dict[str, Any]:
        sig = f"{tool}:{actor.x},{actor.y}"
        novelty_mult = actor.psyche.register_action_and_novelty_factor(sig)
        pivot_bonus = actor.psyche.claim_pivot_surge_if_changed_course(sig)

        actor.psyche.energy = max(0.0, round(actor.psyche.energy - step_cost_base, 4))
        energy_delta = round(-step_cost_base + pivot_bonus, 4)
        surprise = 0.15
        result_summary = ""
        payload_out: dict[str, Any] = {}

        try:
            if tool == "move":
                nx, ny, mcost = self.field_world.actuate_move(
                    actor.x, actor.y, int(cmd.get("dx", 0)), int(cmd.get("dy", 0))
                )
                actor.x, actor.y = nx, ny
                actor.psyche.energy = max(0.0, round(actor.psyche.energy - mcost, 4))
                energy_delta = round(energy_delta - mcost, 4)
                result_summary = f"Bewegt nach [{nx}, {ny}] (Kosten -{mcost:.3f})."
                payload_out = {"pos": [nx, ny]}

            elif tool == "pulse_probe":
                if disable_pulse_probe:
                    result_summary = (
                        "Im sterilen Blind-Prüfstand ist `pulse_probe` gesperrt — berechne die Frequenz direkt über deine Sinne, "
                        "dein Weltmodell oder `run_organ` und gib dann `couple_energy` ab!"
                    )
                    payload_out = {"blocked_in_blind_exam": True}
                else:
                    pr = self.field_world.actuate_pulse(
                        actor.x,
                        actor.y,
                        amplitude=float(cmd.get("amplitude", 0.3)),
                        frequency_hint=float(cmd.get("frequency_hint", 0.5)),
                    )
                    actor.psyche.energy = max(0.0, round(actor.psyche.energy - pr["energy_cost"], 4))
                    energy_delta = round(energy_delta - pr["energy_cost"], 4)
                    surprise = round(abs(1.0 - pr["echo_resonance"]), 3)
                    result_summary = (
                        f"Puls-Echo={pr['echo_resonance']:.3f} ({pr['detune_direction']}, Δ≈{pr['signed_detune_estimate']:+.3f})."
                    )
                    payload_out = pr

            elif tool == "couple_energy":
                raw_tf = cmd.get("tuning_freq")
                tf = float(raw_tf) if raw_tf is not None and raw_tf != "" else None
                ce = self.field_world.actuate_couple_energy(
                    actor.x,
                    actor.y,
                    tuning_freq=tf,
                    overdrive=bool(cmd.get("overdrive", False)),
                )
                # Lebensbogen-Vitalität moduliert die physische Kopplungs-Ausbeute leicht (Gipfel ~32 Ticks)
                vital_mod = 0.88 + 0.17 * actor.psyche.prime_vitality_factor
                scaled_net = round(
                    (ce["gross_extracted"] * novelty_mult * vital_mod) - ce["recoil_damage"], 4
                )
                if self.pruefstein_enabled and scaled_net > 0.045:
                    # In der Prüfstein-Epoche liefert alte Wellen-Kopplung nur noch kargen Basis-Unterhalt;
                    # echter Wohlstand entsteht ausschließlich am realen 3D-Packing-Prüfstein!
                    scaled_net = 0.045
                if ce["recoil_damage"] > 0:
                    actor.psyche.record_failure_shock(magnitude=ce["recoil_damage"], failed_signature=sig)
                    surprise = 0.85
                elif scaled_net > 0:
                    actor.psyche.record_verified_discovery(
                        quality_score=0.25 if self.pruefstein_enabled else ce["resonance_match"],
                        energy_gain=scaled_net,
                    )
                    surprise = round(max(0.20, ce["resonance_match"] * 0.75), 3)
                energy_delta = round(energy_delta + scaled_net, 4)
                result_summary = (
                    f"Energie-Kopplung: Netto {scaled_net:+.3f} (Resonanz={ce['resonance_match']:.2f}, "
                    f"Routine-Faktor={novelty_mult:.2f}, Status={ce['diagnostic_hint']})."
                )
                payload_out = ce

            elif tool == "imprint_structure":
                skind = str(cmd.get("kind") or "resonator")
                st_res = self.field_world.actuate_imprint_structure(
                    tick=tick,
                    x=actor.x,
                    y=actor.y,
                    creator_id=actor.psyche.actor_id,
                    creator_name=actor.psyche.name,
                    kind=skind,
                    tuning_param=float(cmd.get("tuning_param", cmd.get("tuning_freq", 0.5))),
                    signal_tag=str(cmd.get("name") or "")[:36],
                )
                actor.psyche.energy = max(0.0, round(actor.psyche.energy - st_res["energy_cost"], 4))
                energy_delta = round(energy_delta - st_res["energy_cost"], 4)
                surprise = 0.45
                result_summary = f"Feld-Struktur '{st_res['kind']}' ({st_res['structure_id']}) auf [{actor.x},{actor.y}] geprägt."
                payload_out = st_res

            elif tool == "run_organ":
                oid = str(cmd.get("organ_id") or "").strip()
                wx, wy = self.field_world.wrap(actor.x, actor.y)
                org_in = {
                    "tick": tick,
                    "pos": [wx, wy],
                    "impedance": self.field_world.impedance[wy][wx],
                    "local_wave": self.field_world.wave[wy][wx],
                    "channels": external_packet["channels"],
                }
                ex = self.organs.execute_organ(
                    organ_id=oid,
                    user_actor_id=actor.psyche.actor_id,
                    inputs=org_in,
                )
                # Falls das Organ eine Frequenzschätzung `omega_est` liefert, prüfe seine reale Güte für das Bewährungs-Profil!
                out_val = ex["output"]
                eff_score = 0.60
                if isinstance(out_val, dict) and "omega_est" in out_val:
                    true_om = self.field_world.true_resonant_frequency(wx, wy)
                    err = abs(float(out_val["omega_est"]) - true_om)
                    eff_score = max(0.0, min(1.0, 1.0 - err * 2.5))
                roy = self.organs.record_organ_outcome_and_royalties(
                    organ_id=oid,
                    user_actor_id=actor.psyche.actor_id,
                    observed_efficacy=eff_score,
                )
                for ben_id, r_val in roy.items():
                    royalties_out[ben_id] = round(royalties_out.get(ben_id, 0.0) + r_val, 4)
                result_summary = f"Organ '{ex['name']}' (v{ex['version']}) lieferte: {json.dumps(out_val, ensure_ascii=False)[:140]}"
                payload_out = ex
                surprise = 0.35

            elif tool == "eval_pruefstein":
                sol_id = str(cmd.get("solver_organ_id") or "").strip()
                sen_id = str(cmd.get("sensor_organ_id") or "").strip()
                sol_org = self.organs.organs.get(sol_id) if sol_id else self._pick_best_pruefstein_organ(actor, want_sensor=False)
                if sol_org is None or not self.is_pruefstein_solver_code(sol_org.source_code):
                    raise ValueError("Kein gültiges Prüfstein-Solver-Organ (`feasible_bins`) gefunden — schmiede erst eines mit `forge_organ`!")
                sen_org = self.organs.organs.get(sen_id) if sen_id else self._pick_best_pruefstein_organ(actor, want_sensor=True)
                sen_code = sen_org.source_code if (sen_org and self.is_pruefstein_sensor_code(sen_org.source_code)) else None

                live_seeds = [100_000 + tick * 29 + step_idx * 7 + k for k in range(3)]
                ev_live = evaluate_organ_on_streams(solver_code=sol_org.source_code, sensor_code=sen_code, seeds=live_seeds)
                sav_bf = ev_live["savings_vs_best_fit_pct"]
                sav_sota = ev_live["savings_vs_human_sota_pct"]
                eff_q = max(0.08, min(1.0, round(0.50 + 0.08 * sav_bf + 0.11 * sav_sota, 4)))
                raw_gain = max(0.02, 0.12 + 0.05 * sav_bf + 0.10 * max(0.0, sav_sota)) * novelty_mult
                gain = round(raw_gain, 4)
                actor.psyche.record_verified_discovery(quality_score=eff_q, energy_gain=gain)
                energy_delta = round(energy_delta + gain, 4)

                for used_o in (sol_org, sen_org):
                    if used_o is not None:
                        used_o.uses_count += 1
                        roy = self.organs.record_organ_outcome_and_royalties(
                            organ_id=used_o.organ_id,
                            user_actor_id=actor.psyche.actor_id,
                            observed_efficacy=eff_q,
                        )
                        for ben_id, r_val in roy.items():
                            royalties_out[ben_id] = round(royalties_out.get(ben_id, 0.0) + r_val, 4)

                result_summary = (
                    f"Prüfstein-Lauf (`{sol_org.organ_id}`): Ø {ev_live['mean_bins']:.2f} Kammern "
                    f"(ggü. Best-Fit {sav_bf:+.2f}%, ggü. SOTA {sav_sota:+.2f}%, {ev_live['total_loc']} LOC) -> "
                    f"Energie {gain:+.3f} | Diagnose: {ev_live['forensics']['engineering_hint']}"
                )
                payload_out = {
                    "organ_id": sol_org.organ_id,
                    "sensor_organ_id": sen_org.organ_id if sen_org else None,
                    "mean_bins": ev_live["mean_bins"],
                    "savings_vs_sota_pct": sav_sota,
                    "total_loc": ev_live["total_loc"],
                }
                surprise = 0.55

            elif tool == "forge_organ":
                knd = str(cmd.get("kind") or "sensor")
                if knd not in ("sensor", "predictor", "actuator_tuner"):
                    knd = "sensor"
                src_raw = str(cmd.get("source_code") or "")
                if self.pruefstein_enabled and self.is_pruefstein_solver_code(src_raw):
                    knd = "actuator_tuner"
                elif self.pruefstein_enabled and self.is_pruefstein_sensor_code(src_raw):
                    knd = "sensor"
                explicit_purpose = str(cmd.get("purpose") or "").strip()
                hyp_text = (explicit_purpose + (" — " + self_critique if explicit_purpose else self_critique)).strip()[:340]
                org = self.organs.register_or_fork_organ(
                    tick=tick,
                    author_id=actor.psyche.actor_id,
                    author_name=actor.psyche.name,
                    name=str(cmd.get("name") or f"Organ-{actor.psyche.name}"),
                    kind=knd,
                    source_code=src_raw,
                    hypothesis_summary=hyp_text,
                    parent_organ_id=str(cmd.get("parent_organ_id") or "") or None,
                )
                actor.psyche.organs_authored += 1

                if self.pruefstein_enabled and (
                    self.is_pruefstein_solver_code(org.source_code) or self.is_pruefstein_sensor_code(org.source_code)
                ):
                    if self.is_pruefstein_solver_code(org.source_code):
                        partner_sen = self._pick_best_pruefstein_organ(actor, want_sensor=True)
                        sol_code = org.source_code
                        sen_code = partner_sen.source_code if partner_sen else None
                        sen_oid = partner_sen.organ_id if partner_sen else None
                    else:
                        partner_sol = self._pick_best_pruefstein_organ(actor, want_sensor=False)
                        sen_code = org.source_code
                        sen_oid = org.organ_id
                        sol_code = (
                            partner_sol.source_code
                            if partner_sol
                            else (
                                "def run(inputs, state):\n"
                                "    best_i = -1\n    best_s = 999.0\n"
                                "    for b in inputs['feasible_bins']:\n"
                                "        s = b['after_rem0'] + b['after_rem1'] + b['after_rem2'] + 2.0 * b['therm_penalty']\n"
                                "        if s < best_s:\n            best_s = s\n            best_i = b['idx']\n"
                                "    return best_i\n"
                            )
                        )
                    live_seeds = [100_000 + tick * 37 + step_idx * 11 + k for k in range(3)]
                    ev_live = evaluate_organ_on_streams(solver_code=sol_code, sensor_code=sen_code, seeds=live_seeds)
                    ev_val = evaluate_organ_on_streams(solver_code=sol_code, sensor_code=sen_code, seeds=VALIDATION_SEEDS)

                    sav_bf = ev_val["savings_vs_best_fit_pct"]
                    sav_sota = ev_val["savings_vs_human_sota_pct"]
                    loc_bonus = 0.05 if ev_val["total_loc"] <= 42 else 0.0
                    eff_q = max(0.08, min(1.0, round(0.52 + 0.08 * sav_bf + 0.12 * sav_sota, 4)))
                    org.ema_efficacy = eff_q
                    org.uses_count += 1
                    self.organs._persist_organ_file(org)

                    e_gain = round(max(0.06, 0.18 + 0.08 * sav_bf + 0.16 * max(0.0, sav_sota) + loc_bonus), 4)
                    actor.psyche.record_verified_discovery(quality_score=eff_q, energy_gain=e_gain)
                    energy_delta = round(energy_delta + e_gain, 4)

                    if org.parent_organ_id and org.parent_organ_id in self.organs.organs:
                        p_org = self.organs.organs[org.parent_organ_id]
                        if p_org.author_id != actor.psyche.actor_id and eff_q >= 0.55:
                            royalties_out[p_org.author_id] = round(royalties_out.get(p_org.author_id, 0.0) + 0.045 * eff_q, 4)

                    rec_entry = {
                        "organ_id": org.organ_id,
                        "name": org.name,
                        "kind": org.kind,
                        "version": org.version,
                        "author_id": actor.psyche.actor_id,
                        "author_name": actor.psyche.name,
                        "generation": actor.genome.generation,
                        "hemispheres": f"{actor.genome.c1_cortex.primary_provider}×{actor.genome.c1_cortex.critic_provider}",
                        "tick": tick,
                        "val_mean_bins": ev_val["mean_bins"],
                        "val_savings_bf_pct": sav_bf,
                        "val_savings_sota_pct": sav_sota,
                        "total_loc": ev_val["total_loc"],
                        "eval_ms": ev_val["eval_ms"],
                        "hint": ev_val["forensics"]["engineering_hint"],
                        "solver_code": sol_code,
                        "sensor_code": sen_code,
                        "sensor_organ_id": sen_oid,
                    }
                    self.pruefstein_records[org.organ_id] = rec_entry
                    result_summary = (
                        f"Prüfstein-Organ '{org.organ_id}' (v{org.version}, {ev_val['total_loc']} LOC) geschmiedet & geprüft: "
                        f"Ø {ev_val['mean_bins']:.2f} Kammern ({sav_bf:+.2f}% ggü. Best-Fit, {sav_sota:+.2f}% ggü. SOTA 40.17) -> "
                        f"Energie {e_gain:+.3f}! Engpass: {ev_val['forensics']['engineering_hint']}"
                    )
                    payload_out = rec_entry
                    surprise = 0.90
                elif self.pruefstein_enabled and self.is_stage2_law_organ_code(org.source_code):
                    ev_law = evaluate_habitat_law_organ(org.source_code, base_seed=tick * 131 + step_idx * 17)
                    eff_q = ev_law["efficacy"]
                    org.ema_efficacy = eff_q
                    org.uses_count += 1
                    self.organs._persist_organ_file(org)
                    e_gain = round(0.08 + 0.36 * eff_q, 4)
                    actor.psyche.record_verified_discovery(quality_score=eff_q, energy_gain=e_gain)
                    energy_delta = round(energy_delta + e_gain, 4)
                    if org.parent_organ_id and org.parent_organ_id in self.organs.organs:
                        p_org = self.organs.organs[org.parent_organ_id]
                        if p_org.author_id != actor.psyche.actor_id and eff_q >= 0.45:
                            royalties_out[p_org.author_id] = round(royalties_out.get(p_org.author_id, 0.0) + 0.05 * eff_q, 4)
                    self.stage2_law_records[org.organ_id] = {
                        "organ_id": org.organ_id,
                        "name": org.name,
                        "author_name": actor.psyche.name,
                        "generation": actor.genome.generation,
                        "tick": tick,
                        **ev_law,
                    }
                    result_summary = (
                        f"Gesetzes-Solver '{org.organ_id}' (v{org.version}, {ev_law['loc']} LOC) erprobt: "
                        f"Wirksamkeit={eff_q:.2f} ({ev_law['total_test_hits']}/{ev_law['total_test_pts']} ungesehene Punkte gelöst) -> "
                        f"Energie {e_gain:+.3f}! {ev_law['hint']}"
                    )
                    payload_out = self.stage2_law_records[org.organ_id]
                    surprise = 0.90
                else:
                    actor.psyche.record_verified_discovery(quality_score=0.78, energy_gain=0.055)
                    energy_delta = round(energy_delta + 0.055, 4)
                    surprise = 0.80
                    result_summary = f"Neues Python-Organ '{org.organ_id}' ({org.name}, {org.kind}) erfolgreich geschmiedet & validiert!"
                    payload_out = {"organ_id": org.organ_id, "version": org.version}

            elif tool == "eval_law_organ":
                oid = str(cmd.get("organ_id") or "").strip()
                cand_org = self.organs.organs.get(oid)
                if cand_org is None or not self.is_stage2_law_organ_code(cand_org.source_code):
                    s2_all = [o for o in self.organs.organs.values() if not o.deprecated and self.is_stage2_law_organ_code(o.source_code)]
                    s2_all.sort(key=lambda x: x.composite_fitness, reverse=True)
                    cand_org = s2_all[0] if s2_all else None
                if cand_org is None:
                    raise ValueError("Noch kein Gesetzes-Solver-Organ im Register — schmiede erst eines mit `forge_organ`!")
                ev_law = evaluate_habitat_law_organ(cand_org.source_code, base_seed=tick * 157 + step_idx * 23)
                eff_q = ev_law["efficacy"]
                gain = round((0.06 + 0.24 * eff_q) * novelty_mult, 4)
                actor.psyche.record_verified_discovery(quality_score=eff_q, energy_gain=gain)
                energy_delta = round(energy_delta + gain, 4)
                cand_org.uses_count += 1
                roy = self.organs.record_organ_outcome_and_royalties(
                    organ_id=cand_org.organ_id,
                    user_actor_id=actor.psyche.actor_id,
                    observed_efficacy=eff_q,
                )
                for ben_id, r_val in roy.items():
                    royalties_out[ben_id] = round(royalties_out.get(ben_id, 0.0) + r_val, 4)
                result_summary = (
                    f"Habitat-Erprobung `{cand_org.organ_id}`: Wirksamkeit={eff_q:.2f} "
                    f"({ev_law['total_test_hits']}/{ev_law['total_test_pts']} Punkte gelöst) -> Energie {gain:+.3f}!"
                )
                payload_out = {"organ_id": cand_org.organ_id, **ev_law}
                surprise = 0.55

            elif tool == "review_organ":
                oid = str(cmd.get("organ_id") or "").strip()
                cred = min(1.0, 0.30 + 0.35 * actor.psyche.epistemic_reputation + actor.psyche.elder_mentor_factor)
                org = self.organs.submit_peer_review(
                    organ_id=oid,
                    reviewer_id=actor.psyche.actor_id,
                    reviewer_name=actor.psyche.name,
                    tick=tick,
                    score=float(cmd.get("score", 0.5)),
                    finding=str(cmd.get("finding") or self_critique),
                    reviewer_credibility=cred,
                )
                actor.psyche.peer_critiques_given += 1
                actor.psyche.record_verified_discovery(quality_score=0.45, energy_gain=0.02)
                energy_delta = round(energy_delta + 0.02, 4)
                result_summary = f"Peer-Review für '{org.organ_id}' eingetragen (neuer Peer-Score={org.peer_review_score:.2f})."
                payload_out = {"organ_id": org.organ_id, "peer_score": org.peer_review_score}

            elif tool == "predict_stream":
                pred = self.streams.submit_prediction(
                    tick=tick,
                    actor_id=actor.psyche.actor_id,
                    actor_name=actor.psyche.name,
                    target_channel=str(cmd.get("channel") or "ch_alpha"),
                    horizon_ticks=int(cmd.get("horizon_ticks", 2)),
                    predicted_value=float(cmd.get("predicted_value", 0.5)),
                    confidence=float(cmd.get("confidence", 0.65)),
                    organ_id_used=str(cmd.get("organ_id") or "") or None,
                    rationale=self_critique,
                )
                result_summary = (
                    f"Prognose '{pred.prediction_id}' auf `{pred.target_channel}` für Tick {pred.target_tick} "
                    f"(Wert={pred.predicted_value:.3f}, Conf={pred.confidence:.2f}) registriert."
                )
                payload_out = pred.__dict__
                surprise = 0.30

            elif tool == "record_hypothesis":
                hyp = actor.memory.upsert_hypothesis(
                    tick=tick,
                    domain=str(cmd.get("domain") or "luminea"),
                    statement=str(cmd.get("statement") or self_critique),
                    initial_confidence=float(cmd.get("confidence", 0.60)),
                )
                result_summary = f"Weltmodell-Hypothese '{hyp.rule_id}' konsolidiert (Conf={hyp.confidence:.2f})."
                payload_out = hyp.__dict__

            elif tool == "communicate":
                msg = str(cmd.get("message") or "").strip()
                t_name = str(cmd.get("target_peer") or "").strip()
                target_act = next(
                    (o for o in living_peers if o.psyche.name.lower() == t_name.lower() and o.psyche.actor_id != actor.psyche.actor_id),
                    None,
                )
                if target_act is None:
                    others = [o for o in living_peers if o.psyche.actor_id != actor.psyche.actor_id and o.psyche.alive]
                    target_act = others[0] if others else None

                want_offspring = bool(cmd.get("propose_offspring"))
                if not msg and want_offspring and target_act is not None:
                    msg = (self_critique[:180] or f"Einladung zur komplementären Rekombination mit {target_act.psyche.name}.").strip()

                if msg:
                    # Steriler Dolmetscher & Opazitäts-Wächter prüft jede Botschaft!
                    interp = self.interpreter.interpret_and_guard_message(
                        tick=tick,
                        speaker_id=actor.psyche.actor_id,
                        speaker_name=actor.psyche.name,
                        target_peer=target_act.psyche.name if target_act else "all",
                        message=msg,
                        inner_rationale=self_critique,
                    )
                    actor.last_public_message = msg
                    recent_messages.append(
                        {
                            "tick": tick,
                            "speaker": actor.psyche.name,
                            "target": interp.target_peer,
                            "message": msg[:240],
                        }
                    )
                    disc_gain = {"energy_delta": 0.0, "reputation_delta": 0.0}
                    if target_act is not None:
                        disc_gain = actor.psyche.score_discourse_exchange(
                            peer_psyche=target_act.psyche,
                            message=msg,
                        )
                        energy_delta = round(energy_delta + disc_gain["energy_delta"], 4)

                    mating_note = ""
                    proposed_ok = False
                    if want_offspring and target_act is not None:
                        _, _, mate_dist = self._toroidal_vector(actor.x, actor.y, target_act.x, target_act.y)
                        if mate_dist <= 4:
                            mating_requests.append(
                                {
                                    "proposer_id": actor.psyche.actor_id,
                                    "partner_id": target_act.psyche.actor_id,
                                    "child_name": str(cmd.get("child_name") or "").strip(),
                                }
                            )
                            proposed_ok = True
                            mating_note = " | Paarungsangebot übermittelt!"
                        else:
                            mating_note = f" | Paarung noch zu weit entfernt (Distanz {mate_dist} > 4; erst näher heranbewegen!)."
                    result_summary = (
                        f"Botschaft an {interp.target_peer} gesendet "
                        f"(Erkenntnis-Reibungsgewinn {disc_gain['energy_delta']:+.3f}, Opazität={interp.opacity_score:.2f}){mating_note}."
                    )
                    payload_out = {"opacity": interp.opacity_score, "gain": disc_gain, "proposed_offspring": proposed_ok}
                else:
                    result_summary = "Leere Botschaft verworfen."

            else:
                result_summary = f"Unbekanntes Werkzeug '{tool}' ignoriert."
                payload_out = {"unknown_tool": tool}

        except (OrganSecurityError, OrganExecutionError, ValueError, KeyError) as exc:
            # Fehler beim Experimentieren/Coden zerstört den Agenten nicht, sondern liefert präzisen Rückstoß + Pivot-Ladung!
            actor.psyche.record_failure_shock(magnitude=0.06, failed_signature=sig)
            surprise = 0.75
            result_summary = f"Experiment-/Werkzeug-Fehlschlag ({type(exc).__name__}): {exc}"
            payload_out = {"error": str(exc)}

        actor.memory.push_working_trace(
            tick=tick,
            step_idx=step_idx,
            action=tool,
            observation_summary=result_summary,
            energy_delta=energy_delta,
            surprise_delta=surprise,
        )
        return {
            "step": step_idx,
            "tool": tool,
            "critique": self_critique[:180],
            "result": result_summary,
            "energy_delta": energy_delta,
            "pivot_bonus": pivot_bonus,
            "details": payload_out,
        }
