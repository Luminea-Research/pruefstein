"""Etappe 3b — Wahrer KI-Metabolismus, Denk-Kopplung & Dreifach-Antrieb gegen Stillstand.

Ersetzt die menschlichen Bauern-Bedürfnisse aus V1 durch echte KI-Dynamik:
1. Echte Denk-Kopplung (`compute_cognitive_budget`):
   Erkenntnis-Momentum (`epistemic_momentum`) und Energie schalten real mehr Agenten-Schritte
   pro Zug (bis zu 5) sowie das kritische Gegenprüfer-Gehirn (`critic_hemisphere`) frei!
   Bequeme Routine schrumpft die Bandbreite auf schnelles Basis-Denken zurück.
2. Dreifach-Antrieb (Grundgesetz 3 — gegen Stillstand, Depression & Harmoniesucht):
   - Anti-Bequemlichkeit: Wiederholte identische Aktionsmuster verfallen im Nutzen (`1.0 -> 0.15`).
   - Anti-Depression / Anti-Lethargie (`pivot_potential`): Schmerzhafte Fehlschläge lähmen
     nicht, sondern laden ein kurzlebiges *Trotz- & Kurswechsel-Potenzial* auf. Wechselt der
     Vivide danach aktiv Methode, Ort oder Hypothese (`claim_pivot_surge`), wird der Schock
     in frische Energie & Klarheit umgewandelt!
   - Anti-Harmoniesucht (`score_discourse_exchange`): Höfliches Beipflichten („Du hast völlig
     recht“) bringt **0,00** Gewinn; belegter Widerspruch, Fehler-Nachweis und Pionier-Thesen
     steigern `epistemic_reputation` und Energie.
3. Lebensbogen & Plastizität:
   Jugend (`age < 16`) hat maximale Neuroplastizität (schnelles Umlernen, kein Dogma); im Alter
   (`age >= 56`) sinkt die Plastizität spürbar zugunsten strenger Mentoren-Prüfkraft, bis der
   natürliche Gompertz-Übergang (`60–90`, selten bis `120`) Raum für neue Generationen schafft.
"""

from __future__ import annotations

import math
import random
import re
from dataclasses import dataclass, field
from typing import Any

MATURITY_AGE_TICKS = 10
ELDER_START_AGE_TICKS = 56
MAX_LIFESPAN_TICKS = 120

EMPTY_AGREEMENT_PATTERNS: tuple[str, ...] = (
    r"\bdu hast (?:völlig |absolut )?recht\b",
    r"\bich stimme (?:dir |vollkommen |völlig )?zu\b",
    r"\bgenau wie du sagst\b",
    r"\bsehe ich genauso\b",
    r"\bvollste zustimmung\b",
)

SUBSTANTIVE_CHALLENGE_MARKERS: tuple[str, ...] = (
    "jedoch", "widerspruch", "fehler", "gegenbeispiel", "abweichung",
    "irrtum", "übersehen", "stattdessen", "hypothese", "messung",
    "organ-", "pred-", "ch_alpha", "ch_beta", "ch_gamma", "ch_delta",
)


def _clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, round(float(val), 4)))


@dataclass
class PeerRelationV2:
    """Epistemisch & charakterlich gewachsene Beziehung zu einem anderen Vividen."""

    peer_id: str
    peer_name: str
    epistemic_respect: float = 0.0   # -1.0 (Blender) .. +1.0 (bewiesener Könner)
    productive_friction: float = 0.0 # 0.0 .. 1.0 (wie fruchtbar reiben wir uns aneinander?)
    affinity: float = 0.0            # -1.0 .. +1.0 (persönliche Anziehung / Rivalität)
    interactions: int = 0


@dataclass
class PsycheV2:
    """Lebendiger innerer Zustand, KI-Metabolismus & Evolutions-Bilanz eines Vividen."""

    actor_id: str
    name: str
    named_self: bool = False
    alive: bool = True
    age_ticks: int = 0
    death_tick: int | None = None
    death_cause: str | None = None

    # Wahrer KI-Haushalt
    energy: float = 0.85               # 0.0 (Tod) .. 1.50
    epistemic_momentum: float = 0.50   # 0.0 (Routine-Starre) .. 1.0 (volles Entdecker-Feuer)
    epistemic_reputation: float = 0.25 # 0.0 .. 2.0 (kumulierter realer Erkenntnis- & Organ-Nutzen)
    pivot_potential: float = 0.0       # Geladen durch Fehlschlag -> entladen durch echten Kurswechsel!
    pivot_ttl_ticks: int = 0
    last_failed_signature: str = ""

    # Fortpflanzung, Zug-Erfahrung & Lebensbogen
    turns_taken: int = 0
    last_active_tick: int = 0
    maternal_cooldown_ticks: int = 0
    offspring_count: int = 0
    verified_breakthroughs: int = 0
    organs_authored: int = 0
    peer_critiques_given: int = 0

    recent_action_signatures: list[str] = field(default_factory=list)
    relations: dict[str, PeerRelationV2] = field(default_factory=dict)

    @property
    def life_stage(self) -> str:
        if not self.alive:
            return "deceased"
        if self.age_ticks < MATURITY_AGE_TICKS:
            return "juvenile"
        if self.age_ticks < ELDER_START_AGE_TICKS:
            return "prime"
        return "elder"

    @property
    def prime_vitality_factor(self) -> float:
        """Gauß-förmiger Vitalitäts- & Fruchtbarkeitsbogen analog V1 (Gipfel in der Lebensblüte ~32 Ticks)."""
        peak = 32.0
        sigma = 20.0
        curve = math.exp(-((self.age_ticks - peak) ** 2) / (2.0 * (sigma ** 2)))
        return _clamp(curve, 0.25, 1.0)

    @property
    def elder_mentor_factor(self) -> float:
        """Gegenläufig wachsende Erfahrungs- & Prüf-Autorität bis ins hohe Alter (Großmutter-/Meister-Effekt)."""
        raw = 0.35 * ((min(90.0, float(self.age_ticks)) / 90.0) ** 0.85)
        return _clamp(raw, 0.0, 0.35)

    def current_plasticity(self, juvenile_plasticity_gene: float = 0.90) -> float:
        """Berechnet die altersabhängige kognitive Plastizität:
        Hoch und unverbaut in der Jugend, graduell abnehmend (methodisch starrer) im Alter."""
        base_juv = _clamp(juvenile_plasticity_gene, 0.70, 1.0)
        if self.age_ticks < 16:
            return round(base_juv, 4)
        decay = (self.age_ticks - 16) / 65.0
        val = base_juv * math.exp(-1.35 * max(0.0, decay))
        # Ein aktiver Trotz-/Pivot-Impuls lockert kurzzeitig selbst Alters-Starrheit!
        if self.pivot_potential > 0.05:
            val += 0.15 * self.pivot_potential
        return _clamp(val, 0.22, 1.0)

    def can_reproduce(self) -> bool:
        return (
            self.alive
            and MATURITY_AGE_TICKS <= self.age_ticks <= 72
            and self.maternal_cooldown_ticks == 0
            and self.energy >= 0.48
        )

    def compute_cognitive_budget(
        self,
        *,
        max_steps_cap: int = 5,
        critic_threshold_gene: float = 0.50,
    ) -> dict[str, Any]:
        """Koppelt echte Denk-Tiefe (Schrittzahl & 2. Eltern-Hemisphäre) offen an Energie-Überschuss & Erkenntnis-Feuer!"""
        drive = 0.55 * min(1.5, self.energy) + 0.45 * self.epistemic_momentum
        if self.energy >= 1.55 and self.epistemic_momentum >= 0.72:
            # Selbst erarbeiteter Energie-Überschuss schaltet Bonus-Denkschritte frei (offene kognitive Selbstverstärkung!)
            allowed_steps = max_steps_cap + 2
            bandwidth = "hyper_synthesis"
        elif drive >= 0.68:
            allowed_steps = max_steps_cap
            bandwidth = "deep_synthesis"
        elif drive >= 0.40:
            allowed_steps = max(3, max_steps_cap - 1)
            bandwidth = "standard"
        else:
            allowed_steps = 2
            bandwidth = "low_energy_reflex"

        # Gegenprüfer-Hemisphäre feuert, wenn genug Energie da ist UND entweder ein Fehlschlag
        # nach Selbstkritik verlangt (`pivot_potential > 0.08`) oder `epistemic_momentum` über der Gen-Schwelle liegt!
        critic_unlocked = self.energy >= 0.36 and (
            self.pivot_potential >= 0.08 or self.epistemic_momentum >= critic_threshold_gene
        )
        return {
            "max_steps": allowed_steps,
            "bandwidth": bandwidth,
            "critic_hemisphere_enabled": critic_unlocked,
        }

    # ------------------------------------------------------------------
    # DREIFACH-ANTRIEB (Anti-Routine, Anti-Depression, Anti-Harmoniesucht)
    # ------------------------------------------------------------------
    def register_action_and_novelty_factor(self, signature: str) -> float:
        """Misst Wiederholungs-Monotonie: dieselbe Routine nacheinander wirft immer weniger ab!"""
        sig = signature.strip().lower()[:48]
        repeats = sum(1 for s in self.recent_action_signatures[-6:] if s == sig)
        self.recent_action_signatures.append(sig)
        if len(self.recent_action_signatures) > 10:
            del self.recent_action_signatures[:-10]

        # 0 Wiederholungen -> 1.00; 1 -> 0.80; 2 -> 0.55; 3 -> 0.32; >=4 -> 0.15
        mult = max(0.15, round(1.0 / (1.0 + 0.35 * (repeats ** 1.35)), 4))
        if repeats >= 3:
            self.epistemic_momentum = _clamp(self.epistemic_momentum - 0.07, 0.05, 1.0)
        return mult

    def record_failure_shock(self, *, magnitude: float, failed_signature: str) -> float:
        """Wandelt schmerzhaftes Scheitern in befristetes Trotz-/Pivot-Potenzial um (statt Depression!)."""
        mag = _clamp(magnitude, 0.02, 0.50)
        self.energy = _clamp(self.energy - mag * 0.55, 0.02, 6.00)
        self.pivot_potential = _clamp(self.pivot_potential + mag * 1.15, 0.0, 0.45)
        self.pivot_ttl_ticks = 3
        self.last_failed_signature = failed_signature.strip().lower()[:48]
        return self.pivot_potential

    def claim_pivot_surge_if_changed_course(self, new_signature: str) -> float:
        """Belohnt aktiven Methoden-/Orts-/Hypothesenwechsel direkt nach einem Fehlschlag!"""
        norm_new = new_signature.strip().lower()[:48]
        if self.pivot_potential <= 0.01 or not norm_new or norm_new == self.last_failed_signature:
            return 0.0
        surge = round(self.pivot_potential * 0.75, 4)
        self.energy = _clamp(self.energy + surge, 0.0, 6.00)
        self.epistemic_momentum = _clamp(self.epistemic_momentum + 0.16, 0.05, 1.0)
        self.pivot_potential = 0.0
        self.pivot_ttl_ticks = 0
        self.last_failed_signature = ""
        return surge

    def record_verified_discovery(self, *, quality_score: float, energy_gain: float) -> None:
        """Verbucht objektiv geprüften Erkenntnisgewinn (offene Energie- & Reputations-Akkumulation ohne niedrige Decke!)."""
        q = _clamp(quality_score, 0.0, 1.0)
        self.energy = _clamp(self.energy + energy_gain, 0.0, 6.00)
        self.epistemic_momentum = _clamp(self.epistemic_momentum + 0.18 * q, 0.05, 1.0)
        self.epistemic_reputation = round(self.epistemic_reputation + 0.09 * q + 0.12 * max(0.0, energy_gain), 4)
        if q >= 0.72 or energy_gain >= 0.35:
            self.verified_breakthroughs += 1

    def score_discourse_exchange(
        self,
        *,
        peer_psyche: PsycheV2,
        message: str,
        contains_concrete_evidence_or_critique: bool = False,
    ) -> dict[str, float]:
        """Bewertet sozialen Austausch: 0,00 für Harmonie-Echo, Prämie für Substanz & fruchtbare Reibung!"""
        low = (message or "").strip().lower()
        is_empty_echo = any(re.search(p, low) for p in EMPTY_AGREEMENT_PATTERNS) and not any(
            m in low for m in SUBSTANTIVE_CHALLENGE_MARKERS
        )

        rel_self = self.relations.setdefault(
            peer_psyche.actor_id, PeerRelationV2(peer_id=peer_psyche.actor_id, peer_name=peer_psyche.name)
        )
        rel_peer = peer_psyche.relations.setdefault(
            self.actor_id, PeerRelationV2(peer_id=self.actor_id, peer_name=self.name)
        )
        rel_self.interactions += 1
        rel_peer.interactions += 1

        if is_empty_echo and not contains_concrete_evidence_or_critique:
            # Anti-Harmoniesucht: Höfliches Abnicken bringt exakt 0,00 Gewinn und dämpft Momentum leicht!
            self.epistemic_momentum = _clamp(self.epistemic_momentum - 0.03, 0.05, 1.0)
            return {"energy_delta": 0.0, "reputation_delta": 0.0, "friction_value": 0.0}

        has_challenge = contains_concrete_evidence_or_critique or sum(
            1 for m in SUBSTANTIVE_CHALLENGE_MARKERS if m in low
        ) >= 2
        if has_challenge:
            e_gain = 0.025
            rep_gain = 0.035
            self.energy = _clamp(self.energy + e_gain, 0.0, 6.00)
            self.epistemic_reputation = round(self.epistemic_reputation + rep_gain, 4)
            self.epistemic_momentum = _clamp(self.epistemic_momentum + 0.06, 0.05, 1.0)
            rel_self.productive_friction = _clamp(rel_self.productive_friction + 0.15, 0.0, 1.0)
            rel_peer.epistemic_respect = _clamp(rel_peer.epistemic_respect + 0.12, -1.0, 1.0)
            rel_peer.affinity = _clamp(rel_peer.affinity + 0.06, -1.0, 1.0)
            return {"energy_delta": e_gain, "reputation_delta": rep_gain, "friction_value": 0.85}

        # Sachlicher Informationsaustausch ohne scharfe Kante: minimaler Basisimpuls
        rel_peer.affinity = _clamp(rel_peer.affinity + 0.03, -1.0, 1.0)
        return {"energy_delta": 0.005, "reputation_delta": 0.005, "friction_value": 0.25}

    def advance_metabolism_and_aging(
        self,
        *,
        world_tick: int,
        basal_drain: float,
        longevity_potential: float,
        rng: random.Random,
        was_active_this_tick: bool = True,
    ) -> dict[str, Any]:
        """Führt Grundumsatz, Pivot-Abklingen und natürliche Gompertz-Alterung um 1 Tick fort."""
        if not self.alive:
            return {"alive": False, "cause": self.death_cause}

        self.age_ticks += 1
        if self.maternal_cooldown_ticks > 0:
            self.maternal_cooldown_ticks -= 1

        if was_active_this_tick and self.pivot_ttl_ticks > 0:
            self.pivot_ttl_ticks -= 1
            if self.pivot_ttl_ticks == 0:
                # Wer trotz Fehlschlag 3 aktive Züge lang passiv verharrte, verliert das ungenutzte Lernpotenzial
                self.pivot_potential = 0.0

        # Jugendlicher Weltschutz in den ersten 6 Lebens-Ticks (halber Grundumsatz zum Orientieren);
        # ab dem Ältesten-Alter (>= 56) leichter Seneszenz-Mehrverbrauch (gedämpft durch hohe Reputation/Organ-Ertrag)
        if self.age_ticks <= 6:
            age_mult = 0.55
        elif self.age_ticks >= ELDER_START_AGE_TICKS:
            senescence = min(0.35, 0.08 + 0.006 * (self.age_ticks - ELDER_START_AGE_TICKS))
            rep_relief = min(0.15, 0.08 * self.epistemic_reputation)
            age_mult = 1.0 + max(0.02, senescence - rep_relief)
        else:
            age_mult = 1.0
        eff_drain = basal_drain * age_mult
        self.energy = round(self.energy - eff_drain, 4)
        if was_active_this_tick:
            # Momentum klingt nur in Ticks ab, in denen der Vivide tatsächlich am Zug war (kein Bankdrücker-Verfall!)
            self.epistemic_momentum = _clamp(self.epistemic_momentum * 0.96, 0.05, 1.0)

        if self.energy <= 0.0:
            self.energy = 0.0
            self.alive = False
            self.death_tick = world_tick
            self.death_cause = "energy_depletion"
            return {"alive": False, "cause": self.death_cause}

        # Stochastische Gompertz-Alterssterblichkeit (typisch 62..88, selten bis 120)
        if self.age_ticks >= MAX_LIFESPAN_TICKS:
            self.alive = False
            self.death_tick = world_tick
            self.death_cause = "natural_completion"
            return {"alive": False, "cause": self.death_cause}

        anchor = 59.0 + 22.0 * _clamp(longevity_potential, 0.35, 0.95)
        if self.age_ticks >= 50:
            vital_shield = 0.80 if self.energy >= 0.75 else 1.15
            hazard = 0.050 * vital_shield * math.exp(0.072 * (self.age_ticks - anchor))
            if rng.random() < min(0.95, hazard):
                self.alive = False
                self.death_tick = world_tick
                self.death_cause = "natural_completion"
                return {"alive": False, "cause": self.death_cause}

        return {"alive": True, "age_ticks": self.age_ticks, "energy": self.energy}

    def to_dict(self) -> dict[str, Any]:
        return {
            "actor_id": self.actor_id,
            "name": self.name,
            "named_self": self.named_self,
            "alive": self.alive,
            "age_ticks": self.age_ticks,
            "death_tick": self.death_tick,
            "death_cause": self.death_cause,
            "energy": self.energy,
            "epistemic_momentum": self.epistemic_momentum,
            "epistemic_reputation": self.epistemic_reputation,
            "pivot_potential": self.pivot_potential,
            "pivot_ttl_ticks": self.pivot_ttl_ticks,
            "last_failed_signature": self.last_failed_signature,
            "turns_taken": self.turns_taken,
            "last_active_tick": self.last_active_tick,
            "maternal_cooldown_ticks": self.maternal_cooldown_ticks,
            "offspring_count": self.offspring_count,
            "verified_breakthroughs": self.verified_breakthroughs,
            "organs_authored": self.organs_authored,
            "peer_critiques_given": self.peer_critiques_given,
            "recent_action_signatures": self.recent_action_signatures,
            "relations": {k: r.__dict__ for k, r in self.relations.items()},
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PsycheV2:
        rels = {
            k: PeerRelationV2(**rd) for k, rd in data.get("relations", {}).items()
        }
        cp = dict(data)
        cp.pop("relations", None)
        obj = cls(**cp)
        obj.relations = rels
        return obj
