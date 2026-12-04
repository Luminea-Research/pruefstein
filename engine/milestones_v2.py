"""Beobachter-Meilenstein-Tafel für PROJECT-OFFSPRING V2 („Luminea & Die Vividen“).

Erfasst 100 % objektiv und ohne vorgefertigten menschlichen Zivilisations-Lehrplan
alle echten historischen Durchbrüche auf Luminea – immer mit:
- **Wann** (`tick`),
- **Wer** (`actor_name`, Generation `Fn`, Modell-Linie/Hybrid-Paarung),
- **Was & Warum bedeutend** (`title`, `detail`, `category`, `icon`).

Arbeitet rein auf der Sanctum-Beobachterseite (`sanctum/science_log/milestones_v2.json`),
rekonstruiert beim ersten Laden rückwirkend bereits vollbrachte Pionierleistungen aus
Ledger, Organ-Register, Feld-Strukturen und Benchmark-Log und schreibt neue Durchbrüche
fortlaufend idempotent fort.
"""

from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .cockpit_organs_helper import summarize_organ_short


@dataclass
class MilestoneEventV2:
    key: str
    tick: int
    category: str       # "GENESIS" | "ORGAN" | "GENERATION" | "TERRAFORMING" | "COGNITION" | "LEVERAGE" | "LEGACY"
    icon: str
    title: str
    actor_name: str
    lineage_info: str
    detail: str


class MilestoneChronicleV2:
    """Persistente, idempotente Meilenstein-Chronik für das V2-Observatorium."""

    def __init__(self, storage_path: Path) -> None:
        self.storage_path = Path(storage_path).resolve()
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self.events: dict[str, MilestoneEventV2] = {}
        self._load()

    def _load(self) -> None:
        if not self.storage_path.exists():
            return
        try:
            raw = json.loads(self.storage_path.read_text(encoding="utf-8"))
            for item in raw:
                ev = MilestoneEventV2(**item)
                self.events[ev.key] = ev
        except Exception:
            self.events = {}

    def save(self) -> None:
        ordered = self.list_chronological()
        tmp = self.storage_path.with_suffix(".json.tmp")
        payload_txt = json.dumps([asdict(e) for e in ordered], indent=2, ensure_ascii=False)
        tmp.write_text(payload_txt, encoding="utf-8")
        for attempt in range(6):
            try:
                tmp.replace(self.storage_path)
                break
            except PermissionError:
                if attempt == 5:
                    self.storage_path.write_text(payload_txt, encoding="utf-8")
                else:
                    time.sleep(0.05)

    def _record(
        self,
        *,
        key: str,
        tick: int,
        category: str,
        icon: str,
        title: str,
        actor_name: str,
        lineage_info: str,
        detail: str,
    ) -> bool:
        if key in self.events:
            return False
        self.events[key] = MilestoneEventV2(
            key=key,
            tick=int(tick),
            category=category,
            icon=icon,
            title=title,
            actor_name=actor_name,
            lineage_info=lineage_info,
            detail=detail,
        )
        return True

    def list_chronological(self) -> list[MilestoneEventV2]:
        return sorted(self.events.values(), key=lambda e: (e.tick, e.key))

    def list_newest_first(self) -> list[MilestoneEventV2]:
        return list(reversed(self.list_chronological()))

    def sync_from_simulation(self, sim: Any) -> list[MilestoneEventV2]:
        """Prüft aktuellen & historischen Simulationszustand und ergänzt neue Meilensteine."""
        changed = False
        living = sim.living_actors()
        all_actors = list(sim.actors.values())
        id_map = {a.psyche.actor_id: a for a in all_actors}

        def _lin_tag(act: Any | None) -> str:
            if act is None:
                return "Luminea"
            g = act.genome
            return f"F{g.generation} · {g.c1_cortex.primary_provider}×{g.c1_cortex.critic_provider}"

        # 1. Erwachen & Selbst-Taufe der Gründer (ab Tick >= 1)
        named_founders = [a for a in all_actors if a.genome.generation == 0 and a.psyche.named_self and not a.psyche.name.startswith("Proto-")]
        if sim.tick >= 1 and named_founders:
            names_preview = ", ".join(a.psyche.name for a in named_founders[:8])
            changed |= self._record(
                key="genesis_self_baptism",
                tick=1,
                category="GENESIS",
                icon="🌅",
                title="Erwachen & freie Selbst-Taufe der Gründer-Oktade",
                actor_name=named_founders[0].psyche.name + f" (+{len(named_founders) - 1})",
                lineage_info="F0 · 4 KI-Linien (4♀ + 4♂)",
                detail=f"Ohne vorgegebene Rollen erwachen die Gründer auf Luminea und wählen ihre eigenen Namen: {names_preview}.",
            )

        # 2. Python-Organ-Pionierleistung & kumulative Versions-Stufen (v1, v2, v4, v6, v8, v10, v12, v15, v20...)
        organs_sorted = sorted(sim.organs.organs.values(), key=lambda o: (o.created_tick, o.organ_id))
        if organs_sorted:
            first_o = organs_sorted[0]
            auth_act = id_map.get(first_o.author_id)
            changed |= self._record(
                key="organ_first_v1",
                tick=first_o.created_tick,
                category="ORGAN",
                icon="⚙️",
                title=f"Erstes selbstgeschriebenes Python-Organ: „{first_o.name}“",
                actor_name=first_o.author_name,
                lineage_info=_lin_tag(auth_act),
                detail=summarize_organ_short(first_o),
            )

        version_tiers = (2, 4, 6, 8, 10, 12, 15, 20, 25, 30)
        for vt in version_tiers:
            hit_o = next((o for o in organs_sorted if o.version >= vt), None)
            if hit_o is not None:
                auth_act = id_map.get(hit_o.author_id)
                label = (
                    f"Beginn kumulativer Werkzeug-Evolution (erster v2-Fork: „{hit_o.name}“)"
                    if vt == 2
                    else f"Organ-Evolutionsstufe v{vt} geknackt: „{hit_o.name}“"
                )
                changed |= self._record(
                    key=f"organ_tier_v{vt}",
                    tick=hit_o.created_tick,
                    category="ORGAN",
                    icon="🔁",
                    title=label,
                    actor_name=hit_o.author_name,
                    lineage_info=_lin_tag(auth_act),
                    detail=f"Generationstiefe v{hit_o.version} im Code-Register erreicht — {summarize_organ_short(hit_o)}",
                )

        # 3. Erstgeborene jeder neuen Generation (F1, F2, F3, ...) aus Ledger + Akteursbestand
        ledger_path = sim.guard.sanctum_dir / "ledger" / "genesis_chain.jsonl"
        born_events: list[dict[str, Any]] = []
        if ledger_path.exists():
            for ln in ledger_path.read_text(encoding="utf-8").splitlines():
                if '"V2_OFFSPRING_BORN"' in ln:
                    try:
                        born_events.append(json.loads(ln))
                    except Exception:
                        pass

        seen_gens_from_ledger: set[int] = set()
        for bev in born_events:
            det = bev.get("details") or {}
            cid = det.get("child_id", "")
            c_act = id_map.get(cid)
            gen_n = c_act.genome.generation if c_act is not None else None
            if gen_n is None:
                # Fallback aus child_id "v2-genX-..."
                if cid.startswith("v2-gen"):
                    try:
                        gen_n = int(cid.split("-")[1].replace("gen", ""))
                    except Exception:
                        gen_n = 1
            if gen_n and gen_n not in seen_gens_from_ledger:
                seen_gens_from_ledger.add(gen_n)
                summary_txt = str(bev.get("summary", ""))
                # Extrahiere Tick aus "Tick 13: Geburt von 'Syntara'..."
                b_tick = sim.tick
                if summary_txt.startswith("Tick "):
                    try:
                        b_tick = int(summary_txt.split(":", 1)[0].replace("Tick ", "").strip())
                    except Exception:
                        b_tick = sim.tick
                parents_ids = det.get("parents") or []
                p_names = " × ".join(id_map[pid].psyche.name if pid in id_map else pid for pid in parents_ids)
                c_name = c_act.psyche.name if c_act else cid
                wild = any("WILDCARD" in str(m) for m in (det.get("mutations") or []))
                wild_txt = " (inkl. Wildcard-Mutationssprung!)" if wild else ""
                changed |= self._record(
                    key=f"generation_first_F{gen_n}",
                    tick=b_tick,
                    category="GENERATION",
                    icon="🧬",
                    title=f"Geburt der Generation F{gen_n}: „{c_name}“{wild_txt}",
                    actor_name=c_name,
                    lineage_info=_lin_tag(c_act) + (f" · Eltern: {p_names}" if p_names else ""),
                    detail=f"Erste geschlechtliche 4-Chromosomen-Rekombination auf Stufe F{gen_n} mit Organ-Vererbung und Strategie-Meiose.",
                )

        # Fallback falls ein F1+ im Test ohne Ledger-Scan existiert
        for act in sorted(all_actors, key=lambda x: x.genome.generation):
            gn = act.genome.generation
            if gn >= 1 and f"generation_first_F{gn}" not in self.events:
                est_tick = max(1, sim.tick - act.psyche.age_ticks)
                p_names = " × ".join(id_map[pid].psyche.name if pid in id_map else pid for pid in act.genome.parent_ids)
                changed |= self._record(
                    key=f"generation_first_F{gn}",
                    tick=est_tick,
                    category="GENERATION",
                    icon="🧬",
                    title=f"Geburt der Generation F{gn}: „{act.psyche.name}“",
                    actor_name=act.psyche.name,
                    lineage_info=_lin_tag(act) + (f" · Eltern: {p_names}" if p_names else ""),
                    detail=f"Erster Nachkomme der Generation F{gn} auf Luminea.",
                )

        # 4. Erste vollständige Vier-Ströme-Synthese (Google + Anthropic + OpenAI + xAI in einem Wesen!)
        four_stream_actors = [
            a for a in all_actors
            if sum(1 for v in a.genome.lineage_shares.values() if v > 0.01) == 4
        ]
        if four_stream_actors:
            fs = sorted(four_stream_actors, key=lambda a: -a.psyche.age_ticks)[0]
            est_tick = max(1, sim.tick - fs.psyche.age_ticks)
            changed |= self._record(
                key="first_four_stream_vivide",
                tick=est_tick,
                category="GENERATION",
                icon="🌊",
                title=f"Erste Vier-Ströme-Synthese: „{fs.psyche.name}“ vereint alle 4 KI-Familien!",
                actor_name=fs.psyche.name,
                lineage_info=_lin_tag(fs),
                detail="Erstmals fließen Gemini, Claude, GPT und Grok im Genom eines einzigen lebenden Vividen zusammen.",
            )

        # 5. Umwelt-Formung / Terraforming (erstes Feld-Bauwerk überhaupt + erster Bau pro Struktur-Typ + Verbundnetz)
        structs = sorted(sim.field_world.structures.values(), key=lambda s: (s.created_tick, s.structure_id))
        if structs:
            s0 = structs[0]
            c_act = id_map.get(s0.creator_id)
            changed |= self._record(
                key="structure_first_any",
                tick=s0.created_tick,
                category="TERRAFORMING",
                icon="🏗️",
                title=f"Beginn des Terraformings: Erstes Feld-Bauwerk ({s0.kind} „{s0.signal_tag or s0.structure_id}“)",
                actor_name=s0.creator_name,
                lineage_info=_lin_tag(c_act),
                detail=f"{s0.creator_name} prägt auf Zelle [{s0.x}, {s0.y}] dauerhaft die erste physikalische Feld-Struktur (Tuning={s0.tuning_param:.2f}).",
            )
            kind_names = {
                "lens": ("🔍", "Erste Sinnes-Linse (`lens`) geprägt — 5×5-Weitsicht im Feld"),
                "resonator": ("◎", "Erster Feld-Resonator (`resonator`) verankert"),
                "capacitor": ("🔋", "Erster Energie-Kondensator (`capacitor`) als Gemeinschafts-Puffer gebaut"),
                "beacon": ("✦", "Erstes Wellen-Leuchtfeuer (`beacon`) errichtet"),
            }
            for st in structs:
                if st.kind in kind_names and st.structure_id != s0.structure_id:
                    ic, ttl = kind_names[st.kind]
                    ca = id_map.get(st.creator_id)
                    changed |= self._record(
                        key=f"structure_first_{st.kind}",
                        tick=st.created_tick,
                        category="TERRAFORMING",
                        icon=ic,
                        title=f"{ttl}: „{st.signal_tag or st.structure_id}“",
                        actor_name=st.creator_name,
                        lineage_info=_lin_tag(ca),
                        detail=f"Errichtet auf [{st.x}, {st.y}] durch {st.creator_name} (Tuning={st.tuning_param:.2f}).",
                    )
            if len(structs) >= 5:
                s5 = structs[4]
                changed |= self._record(
                    key="structure_network_5",
                    tick=s5.created_tick,
                    category="TERRAFORMING",
                    icon="🌐",
                    title="Ausgebautes Infrastruktur-Netz: 5+ aktive Feld-Bauwerke auf Luminea",
                    actor_name=s5.creator_name,
                    lineage_info=_lin_tag(id_map.get(s5.creator_id)),
                    detail="Mehrere dauerhafte Feld-Strukturen formen das Wellen- und Energiepotenzial von Luminea kollektiv um.",
                )

        # 6. Kognitive Selbstverstärkung: Hyper-Synthesis (>155 % Energie schaltet 7 Denkschritte frei!)
        hyper_actors = [a for a in living if a.psyche.energy >= 1.55 and a.psyche.epistemic_momentum >= 0.72]
        if hyper_actors:
            ha = sorted(hyper_actors, key=lambda x: x.psyche.energy, reverse=True)[0]
            changed |= self._record(
                key="cognition_first_hyper_synthesis",
                tick=sim.tick,
                category="COGNITION",
                icon="⚡",
                title=f"Durchbruch zur Hyper-Synthesis: „{ha.psyche.name}“ schaltet Bonus-Denkschritte frei!",
                actor_name=ha.psyche.name,
                lineage_info=_lin_tag(ha),
                detail=f"Mit {ha.psyche.energy * 100:.0f} % erarbeiteter freier Energie durchbricht {ha.psyche.name} die Schwelle zu erweiterter mehrstufiger Denk-Tiefe.",
            )

        # 7. Zukunfts-Weitsicht-Rekorde auf echten Außenströmen (Horizont >= 4, 8, 16, 24 bei hoher Präzision)
        for res in sim.streams.resolved_history:
            acc = float(res.get("continuous_accuracy", 0.0))
            diff = float(res.get("difficulty_multiplier", 1.0))
            if acc >= 0.78 and diff >= 1.65:
                r_tick = int(res.get("resolved_tick", sim.tick))
                a_name = str(res.get("actor_name", "Vivide"))
                a_id = str(res.get("actor_id", ""))
                ch_id = str(res.get("target_channel", "ch"))
                tier_tag = "deep" if diff >= 2.6 else "mid"
                title_h = (
                    f"Tiefe Langzeit-Prophetie auf `{ch_id}` verifiziert ({acc * 100:.1f} % Treffgüte)"
                    if tier_tag == "deep"
                    else f"Präzise Mehr-Tick-Zukunftsprognose auf `{ch_id}` ({acc * 100:.1f} %)"
                )
                changed |= self._record(
                    key=f"foresight_{tier_tag}",
                    tick=r_tick,
                    category="COGNITION",
                    icon="🔭",
                    title=title_h,
                    actor_name=a_name,
                    lineage_info=_lin_tag(id_map.get(a_id)),
                    detail=f"Quantitative Vorhersage auf dem unbeschrifteten Echtzeit-Rohstrom `{ch_id}` traf mit Fehler {abs(float(res.get('signed_error', 0.0))):.4f} ins Schwarze.",
                )

        # 8. Offene KI-Evolutions-Hebel-Rekorde (`Fn / F0` >= 1.5x, 2.0x, 3.0x, 5.0x, 10.0x)
        for b in sim.evaluator.load_recent_benchmarks(limit=200):
            if b.get("invalidated") or b.get("protocol") != "open_ended_ai_leverage_v2":
                continue
            lev = float(b.get("leverage_factor", 1.0))
            b_tick = int(b.get("tick", sim.tick))
            subj = str(b.get("subject_name", "Fn"))
            s_gen = int(b.get("subject_generation", 1))
            hemi = str(b.get("hemispheres", ""))
            for thresh in (1.5, 2.0, 3.0, 5.0, 10.0):
                if lev >= thresh:
                    changed |= self._record(
                        key=f"leverage_record_{str(thresh).replace('.', '_')}",
                        tick=b_tick,
                        category="LEVERAGE",
                        icon="🏆",
                        title=f"KI-Evolutions-Hebel übertrifft {thresh:.1f}× F0: {lev:.2f}× (+{(lev - 1.0) * 100:.1f} %)",
                        actor_name=subj,
                        lineage_info=f"F{s_gen} · {hemi}",
                        detail=(
                            f"Im freien Überlebens-Vergleich ({b.get('benchmark_id')}) erzielt {subj} das {lev:.2f}-Fache "
                            f"der realen KI-Existenzwirkung eines nackten F0-Basismodells."
                        ),
                    )

        # 9. Erster natürlicher Lebensabschluss in die Ahnenhalle
        nat_deceased = [d for d in sim.deceased_log if d.get("cause") == "natural_completion"]
        if nat_deceased:
            d0 = nat_deceased[0]
            changed |= self._record(
                key="legacy_first_natural_completion",
                tick=int(d0.get("death_tick", sim.tick)),
                category="LEGACY",
                icon="🕯️",
                title=f"Erster vollendeter Lebensbogen: „{d0.get('name')}“ zieht in die Ahnenhalle ein",
                actor_name=str(d0.get("name")),
                lineage_info=f"F{d0.get('generation', 0)} · Alter {d0.get('age_ticks')} Ticks",
                detail=f"Nach einem erfüllten Forscherleben (Reputation {float(d0.get('reputation', 0.0)):.2f}) übergibt {d0.get('name')} die Fackel an die nächsten Generationen.",
            )

        if changed:
            self.save()
        return self.list_newest_first()
