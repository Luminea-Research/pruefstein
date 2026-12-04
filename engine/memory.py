"""Etappe 2b — Echte 3-Stufen-Gedächtnisarchitektur (Kurzzeit -> Filter -> Langzeit & Ausmusterung).

Mehr als bloßes State-Management:
1. Stufe 1 — Arbeits- & Kurzzeitgedächtnis (`working_buffer`):
   Hält die detaillierten Beobachtungen, Werkzeug-Rückgaben und Fehler-Deltas der letzten
   Schritte/Ticks bereit.
2. Stufe 2 — Konsolidierungs- & Relevanz-Filter (`consolidate_experience`):
   Bewertet neue Erfahrungen nach Überraschung (`surprise`), Energie-Konsequenz und
   Neuheitswert. Belangloses Rauschen wird verworfen; echte Durchbrüche und lehrreiche
   Irrtümer steigen ins Langzeitgedächtnis auf.
3. Stufe 3 — Zweigeteiltes Langzeitgedächtnis + Aktive Ausmusterung (`prune_obsolete`):
   - Episodische Schlüsselerlebnisse (`episodes` mit Salienz-Gewicht)
   - Semantische Weltmodell-Hypothesen (`hypotheses` mit Vertrauensgewicht `0.0..1.0`,
     Bestätigungs- und Widerspruchszähler).
   Scheitert eine Hypothese wiederholt an der sich wandelnden Wirklichkeit, sinkt ihr
   Vertrauen graduell bis unter die Ausmusterungs-Schwelle (`pruning_threshold`) – sie wird
   aktiv in den `refuted_archive`-Friedhof verschoben („Widerlegter Irrtum!“), statt den
   Geist als starres Dogma zu verstopfen!
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any


def _word_tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-zäöüß0-9_]{3,}", (text or "").lower()))


def _jaccard_similarity(a: str, b: str) -> float:
    sa, sb = _word_tokens(a), _word_tokens(b)
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


@dataclass
class WorkingTrace:
    """Ein ungefilterter Kurzzeit-Eindruck aus dem aktuellen oder jüngsten Agenten-Zug."""

    tick: int
    step_idx: int
    action: str
    observation_summary: str
    energy_delta: float
    surprise_delta: float  # 0.0 (erwartet) .. 1.0 (völlig unerwarteter Rückstoß/Durchbruch)


@dataclass
class EpisodicMemoryItem:
    """Prägendes Schlüsselerlebnis im Langzeitgedächtnis."""

    tick: int
    kind: str  # "breakthrough" | "painful_error" | "peer_insight" | "pivot"
    summary: str
    salience: float  # 0.1 .. 1.0


@dataclass
class SemanticHypothesis:
    """Eine explizite, prüf- und ausmusterbare Gesetzmäßigkeits-Annahme im Weltmodell."""

    rule_id: str
    created_tick: int
    domain: str           # z. B. "resonance", "ch_alpha", "structures", "organs"
    statement: str
    confidence: float     # 0.0 .. 1.0 (graduelles Vertrauen!)
    confirmations: int = 0
    contradictions: int = 0
    last_verified_tick: int = 0
    status: str = "active"  # "active" | "contested" | "pruned"


class ThreeTierMemory:
    """Dreistufiges kognitives Gedächtnis eines Vividen inklusive aktiver Dogmen-Ausmusterung."""

    def __init__(
        self,
        *,
        working_capacity: int = 10,
        max_episodes: int = 14,
        max_active_hypotheses: int = 12,
        pruning_threshold: float = 0.25,
        surprise_gate: float = 0.22,
    ) -> None:
        self.working_capacity = max(4, int(working_capacity))
        self.max_episodes = max(6, int(max_episodes))
        self.max_active_hypotheses = max(4, int(max_active_hypotheses))
        self.pruning_threshold = max(0.10, min(0.55, float(pruning_threshold)))
        self.surprise_gate = max(0.08, min(0.60, float(surprise_gate)))

        self._rule_seq: int = 0
        self.working_buffer: list[WorkingTrace] = []
        self.episodes: list[EpisodicMemoryItem] = []
        self.hypotheses: dict[str, SemanticHypothesis] = {}
        self.refuted_archive: list[dict[str, Any]] = []  # Kompakte Warnspur ausgemusterter Irrtümer

    # ------------------------------------------------------------------
    # STUFE 1: Arbeits- & Kurzzeitgedächtnis
    # ------------------------------------------------------------------
    def push_working_trace(
        self,
        *,
        tick: int,
        step_idx: int,
        action: str,
        observation_summary: str,
        energy_delta: float = 0.0,
        surprise_delta: float = 0.0,
    ) -> WorkingTrace:
        tr = WorkingTrace(
            tick=tick,
            step_idx=step_idx,
            action=action[:40],
            observation_summary=observation_summary.strip()[:260],
            energy_delta=round(float(energy_delta), 4),
            surprise_delta=round(max(0.0, min(1.0, float(surprise_delta))), 4),
        )
        self.working_buffer.append(tr)
        if len(self.working_buffer) > self.working_capacity:
            del self.working_buffer[: -self.working_capacity]
        return tr

    # ------------------------------------------------------------------
    # STUFE 2: Konsolidierungs- & Relevanz-Filter
    # ------------------------------------------------------------------
    def consolidate_tick(self, *, tick: int, plasticity: float = 0.75) -> dict[str, int]:
        """Filtert das Kurzzeitgedächtnis: verwirft Rauschen, hebt Überraschungen ins Langzeitgedächtnis
        und lässt verblasste Nebensächlichkeiten abklingen."""
        promoted = 0
        discarded = 0
        eff_gate = self.surprise_gate * (1.15 - 0.30 * max(0.1, min(1.0, plasticity)))

        for tr in self.working_buffer:
            if tr.tick != tick:
                continue
            relevance = max(tr.surprise_delta, min(1.0, abs(tr.energy_delta) * 4.5))
            if relevance >= eff_gate:
                kind = (
                    "breakthrough" if tr.energy_delta >= 0.06
                    else ("painful_error" if tr.energy_delta < -0.02 else "peer_insight")
                )
                # Duplikat-Dämpfung: nicht denselben Satz 5-mal speichern
                if not any(_jaccard_similarity(ep.summary, tr.observation_summary) > 0.68 for ep in self.episodes[-5:]):
                    self.episodes.append(
                        EpisodicMemoryItem(
                            tick=tick,
                            kind=kind,
                            summary=f"[{tr.action}] {tr.observation_summary}",
                            salience=round(min(1.0, 0.35 + 0.65 * relevance), 3),
                        )
                    )
                    promoted += 1
            else:
                discarded += 1

        # Sanftes Abklingen alter Episoden + Begrenzung nach höchster Salienz
        for ep in self.episodes:
            if ep.tick < tick:
                ep.salience = round(max(0.05, ep.salience * 0.965), 4)
        self.episodes.sort(key=lambda e: (e.salience, e.tick), reverse=True)
        if len(self.episodes) > self.max_episodes:
            del self.episodes[self.max_episodes :]
        self.episodes.sort(key=lambda e: e.tick)

        pruned_count = self.prune_obsolete(tick=tick)
        return {"promoted": promoted, "discarded_noise": discarded, "pruned_hypotheses": pruned_count}

    # ------------------------------------------------------------------
    # STUFE 3: Semantisches Weltmodell & Aktive Ausmusterung (Pruning!)
    # ------------------------------------------------------------------
    def upsert_hypothesis(
        self,
        *,
        tick: int,
        domain: str,
        statement: str,
        initial_confidence: float = 0.55,
    ) -> SemanticHypothesis:
        """Fügt eine neue Gesetzmäßigkeits-Hypothese ein oder bestärkt eine sinngleiche bestehende."""
        clean_stmt = statement.strip()[:260]
        if not clean_stmt:
            raise ValueError("Leere Hypothese kann nicht gespeichert werden.")

        # Prüfe vorab, ob diese Annahme bereits im Friedhof widerlegter Irrtümer liegt!
        already_refuted = any(
            _jaccard_similarity(r["statement"], clean_stmt) > 0.65 for r in self.refuted_archive
        )
        start_conf = max(0.15, min(0.92, float(initial_confidence)))
        if already_refuted:
            start_conf *= 0.65  # Gesunde Skepsis gegenüber bereits widerlegten Ideen!

        for existing in self.hypotheses.values():
            if existing.status != "pruned" and _jaccard_similarity(existing.statement, clean_stmt) > 0.62:
                existing.last_verified_tick = tick
                existing.confidence = round(min(0.98, 0.80 * existing.confidence + 0.20 * start_conf + 0.04), 4)
                return existing

        self._rule_seq += 1
        rid = f"hyp-{self._rule_seq:04d}"
        hyp = SemanticHypothesis(
            rule_id=rid,
            created_tick=tick,
            domain=(domain.strip().lower() or "general")[:32],
            statement=clean_stmt,
            confidence=round(start_conf, 4),
            last_verified_tick=tick,
        )
        self.hypotheses[rid] = hyp
        self._enforce_hypothesis_cap(tick=tick)
        return hyp

    def update_hypothesis_with_reality(
        self,
        *,
        rule_id: str,
        tick: int,
        reality_agreement_score: float,
        plasticity: float = 0.75,
        reason: str = "",
    ) -> SemanticHypothesis | None:
        """Graduelles Evidenz-Update einer Hypothese anhand realer Messung (`0.0 .. 1.0`).

        Hohe Plastizität (Jugend) korrigiert Irrtümer schnell und radikal; niedrige Plastizität
        (hohes Alter) klammert sich länger an alte Überzeugungen!
        """
        hyp = self.hypotheses.get(rule_id)
        if hyp is None or hyp.status == "pruned":
            return hyp

        score = max(0.0, min(1.0, float(reality_agreement_score)))
        adapt_rate = 0.20 + 0.30 * max(0.1, min(1.0, plasticity))
        hyp.last_verified_tick = tick

        if score >= 0.60:
            hyp.confirmations += 1
            hyp.confidence = round(min(0.99, hyp.confidence + adapt_rate * (score - hyp.confidence) + 0.04), 4)
            hyp.status = "active"
        elif score <= 0.38:
            hyp.contradictions += 1
            drop = adapt_rate * (hyp.confidence - score + 0.14)
            hyp.confidence = round(max(0.0, hyp.confidence - drop), 4)
            hyp.status = "contested"
        else:
            hyp.confidence = round(0.85 * hyp.confidence + 0.15 * score, 4)

        if hyp.confidence < self.pruning_threshold or (hyp.contradictions >= 3 and hyp.confidence < 0.42):
            self._prune_single(hyp, tick=tick, reason=reason or f"An Realität gescheitert (Score {score:.2f})")

        return hyp

    def _prune_single(self, hyp: SemanticHypothesis, *, tick: int, reason: str) -> None:
        hyp.status = "pruned"
        self.refuted_archive.append(
            {
                "rule_id": hyp.rule_id,
                "pruned_tick": tick,
                "domain": hyp.domain,
                "statement": hyp.statement,
                "reason": reason[:160],
            }
        )
        if len(self.refuted_archive) > 16:
            del self.refuted_archive[:-16]

    def prune_obsolete(self, *, tick: int, staleness_ticks: int = 35) -> int:
        """Mustert widerlegte oder lange unbestätigt veraltete Annahmen aktiv aus."""
        pruned_now = 0
        for hyp in list(self.hypotheses.values()):
            if hyp.status == "pruned":
                continue
            # Ungeprüfte Uralt-Hypothesen verblassen langsam bei Umweltwandel
            if tick - hyp.last_verified_tick > staleness_ticks and hyp.confirmations == 0:
                hyp.confidence = round(max(0.0, hyp.confidence - 0.08), 4)
            if hyp.confidence < self.pruning_threshold:
                self._prune_single(hyp, tick=tick, reason="Vertrauensgewicht unter Ausmusterungs-Schwelle gefallen.")
                pruned_now += 1
        return pruned_now

    def _enforce_hypothesis_cap(self, *, tick: int) -> None:
        active = [h for h in self.hypotheses.values() if h.status != "pruned"]
        if len(active) <= self.max_active_hypotheses:
            return
        active.sort(key=lambda h: (h.confidence, h.confirmations, h.last_verified_tick))
        while len(active) > self.max_active_hypotheses:
            weakest = active.pop(0)
            self._prune_single(weakest, tick=tick, reason="Kapazitäts-Filter: durch stärkere Erkenntnis verdrängt.")

    def active_hypotheses(self) -> list[SemanticHypothesis]:
        act = [h for h in self.hypotheses.values() if h.status != "pruned"]
        act.sort(key=lambda h: h.confidence, reverse=True)
        return act

    def render_for_agent_prompt(self) -> dict[str, Any]:
        """Kompakte, rauschfreie Gedächtnis-Projektion für den mehrstufigen Agenten-Kern."""
        return {
            "working_recent": [t.__dict__ for t in self.working_buffer[-5:]],
            "key_episodes": [
                {"tick": e.tick, "kind": e.kind, "summary": e.summary}
                for e in self.episodes[-5:]
            ],
            "active_world_model": [
                {
                    "rule_id": h.rule_id,
                    "domain": h.domain,
                    "statement": h.statement,
                    "confidence": h.confidence,
                    "status": h.status,
                }
                for h in self.active_hypotheses()[:6]
            ],
            "pruned_errors_do_not_repeat": [
                {"domain": r["domain"], "refuted": r["statement"]}
                for r in self.refuted_archive[-4:]
            ],
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule_seq": self._rule_seq,
            "pruning_threshold": self.pruning_threshold,
            "surprise_gate": self.surprise_gate,
            "working_buffer": [t.__dict__ for t in self.working_buffer],
            "episodes": [e.__dict__ for e in self.episodes],
            "hypotheses": {rid: h.__dict__ for rid, h in self.hypotheses.items()},
            "refuted_archive": self.refuted_archive,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ThreeTierMemory:
        mem = cls(
            pruning_threshold=float(data.get("pruning_threshold", 0.25)),
            surprise_gate=float(data.get("surprise_gate", 0.22)),
        )
        mem._rule_seq = int(data.get("rule_seq", 0))
        mem.working_buffer = [WorkingTrace(**t) for t in data.get("working_buffer", [])]
        mem.episodes = [EpisodicMemoryItem(**e) for e in data.get("episodes", [])]
        mem.hypotheses = {
            rid: SemanticHypothesis(**hd) for rid, hd in data.get("hypotheses", {}).items()
        }
        mem.refuted_archive = list(data.get("refuted_archive", []))
        return mem
