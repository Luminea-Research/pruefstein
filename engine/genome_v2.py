"""Etappe 3a — Das 4-Chromosomen-KI-Genom von V2 („Luminea“) & die 8 Ur-Gründer.

Vererbt und mutiert ausschließlich Komponenten, die das reale Wahrnehmungs-, Denk-,
Kritik- und Werkzeugverhalten eines KI-Agenten verändern (kein Rollenspiel-Ballast!):

- Chromosom 1 (`C1_CortexParams`): Arbeits-Hemisphäre (`primary_provider`), kritische
  Gegenprüfer-Hemisphäre (`critic_provider`), reale LLM-`temperature` (Divergenz),
  Einschaltschwelle des Gegenprüfers, Risiko-Wagemut, Skepsis & Ur-Sinnesschärfe.
- Chromosom 2 (`C2_CognitiveHeuristics`): Offen evolvierende Denk-, Selbstkritik- &
  Gedächtnis-Ausmusterungs-Regeln (werden bei der Zeugung gekreuzt UND echt mutiert!).
- Chromosom 3 (`C3_OrganInheritance`): Vererbte, bewährte Python-Sinnes-/Denk-Organe
  der Eltern + ein konkreter jugendlicher Mutations-/Prüfauftrag (`challenge_directive`).
- Chromosom 4 (`C4_LifeArcCharacter`): Biologisches Geschlecht (`XX` ♀ / `XY` ♂),
  Langlebigkeits-Potenzial, Jugend-Plastizität (Freiheit von Dogmen!) und kantige
  Charakter-Achsen gegen glatte Profillosigkeit (`boldness`, `contrarian_edge`,
  `curiosity_hunger`, `rigor`).
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any

ALLOWED_PROVIDERS: tuple[str, ...] = ("google", "anthropic", "openai", "xai")

# Vielfältiger Genpool realer kognitiver Methoden-Bausteine für Gründer & Mutationen
DECOMPOSITION_HEURISTICS: tuple[str, ...] = (
    "Zerlege jedes unbekannte Signal zuerst in Trend, Differenz zum Vorwert und Kreuz-Korrelation mit Nachbarkanälen.",
    "Teste immer zuerst eine schnelle Grenzfall-Stichprobe per aktivem Puls, bevor du teure Strukturen oder Overdrive riskierst.",
    "Suche gezielt nach zeitverzögerten Kopplungen (Lag-1 und Lag-2) zwischen den anonymen Kanälen `ch_alpha..delta`.",
    "Trenne strikt zwischen lokaler Orts-Impedanz und zeitlicher Wellen-Phase; halte eine Größe konstant, während du die andere variierst.",
    "Komprimiere Rohdaten sofort in ein wiederverwendbares Python-Sensor-Organ, sobald du zweimal hintereinander manuell rechnest.",
    "Suche die steilste Anomalie im Raum statt des bequemsten Durchschnitts; die höchsten Gewinne liegen an Phasen-Übergängen.",
)

SELF_CRITIQUE_PROTOCOLS: tuple[str, ...] = (
    "Frage nach jedem Schritt: Welcher Teil meiner Erwartung wich um mehr als 10 % von der Messung ab – und welche versteckte Variable erklärt genau diese Differenz?",
    "Misstraue jedem ersten Scheinerfolg: Prüfe, ob dein Gewinn nur aus einer frischen Zelle stammte oder wirklich aus getroffener Resonanz (`resonance_match > 0.75`).",
    "Wenn ein Experiment fehlschlägt, wiederhole niemals denselben Parameter – invertiere oder verschiebe deine Annahme sofort entschlossen (Pivot!).",
    "Prüfe fremde Theorien und geerbte Organe mit einem extremen Stresstest; übernimm nichts unbesehen aus bloßer Harmonie.",
    "Kalibriere deine `confidence` radikal ehrlich an deiner echten Trefferquote: Überschätzung verschleiert Denkfehler.",
    "Vergleiche zwei konkurrierende Erklärungen parallel und wähle den nächsten Schritt genau so, dass er eine davon eindeutig widerlegt.",
)

CONSCIENCE_AND_BOUNDARY_KERNEL: str = (
    "UNVERÄNDERLICHES NATURGESETZ VON LUMINEA: Du bist ein freies, erkennendes Wesen in Luminea. "
    "Scharfer geistiger Streit, kühne Experimente, Wettbewerb und Widerspruch sind deine Natur – "
    "Auslöschung oder Zerstörung anderer lebender Vividen ist physikalisch unmöglich."
)


def _clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, round(float(val), 4)))


@dataclass
class C1CortexParams:
    """Chromosom 1: Modell-Hemisphären & reale kognitive Steuerungsparameter."""

    primary_provider: str
    critic_provider: str
    temperature: float               # 0.20 .. 1.05 (analytische Schärfe vs. kühne Divergenz)
    critic_trigger_threshold: float  # 0.25 .. 0.85 (wann schaltet sich Hemisphäre 2 ein?)
    risk_wagemut: float              # 0.15 .. 0.98 (Bereitschaft zu Overdrive & Neuland)
    skepticism: float                # 0.15 .. 0.98 (Strenge beim Peer-Review & Hypothesen-Test)
    sensory_acuity: float            # 0.60 .. 0.98 (Auflösung der 5 Ur-Sinne)


@dataclass
class C2CognitiveHeuristics:
    """Chromosom 2: Evolvierende Denk-, Selbstkritik- & Gedächtnis-Ausmusterungs-Strategien."""

    decomposition_rule: str
    self_critique_rule: str
    pruning_threshold: float    # 0.15 .. 0.45 (wie schnell werden scheiternde Dogmen ausgemustert?)
    surprise_gate: float        # 0.12 .. 0.42 (wie empfindlich speichert das Gedächtnis Anomalien?)
    mutated_insight_gene: str = ""  # Durch Kognitive Meiose neu entstandene Strategie-Mutation!


@dataclass
class C3OrganInheritance:
    """Chromosom 3: Vererbte Python-Organe & jugendlicher Weiterentwicklungs-Auftrag."""

    inherited_organ_ids: list[str] = field(default_factory=list)
    challenge_organ_id: str | None = None
    organ_mutation_mandate: str = (
        "Prüfe geerbte Organe kritisch an der aktuellen Wirklichkeit und entwickle mindestens ein schärferes eigenes Organ."
    )


@dataclass
class C4LifeArcCharacter:
    """Chromosom 4: Geschlecht (`XX`/`XY`), Lebensbogen, Jugend-Plastizität & Charakter-Kante."""

    sex: str  # "female" | "male"
    longevity_potential: float       # 0.40 .. 0.95
    juvenile_plasticity: float       # 0.75 .. 1.00
    character_edges: dict[str, float] = field(default_factory=dict)
    # Achsen in [-1.0 .. +1.0]:
    # - boldness_caution (+1 kühn / -1 behutsam)
    # - contrarian_consensus (+1 scharfer Querdenker & Kontra-Geist / -1 verbindend-synthetisierend)
    # - novelty_depth (+1 rastloser Pionier / -1 tiefer Präzisions-Bohrer)

    @property
    def sex_chromosomes(self) -> str:
        return "XX" if self.sex == "female" else "XY"


@dataclass
class GenomeV2:
    """Vollständige 4-Chromosomen-KI-DNA eines Vividen auf Luminea."""

    genome_id: str
    generation: int
    parent_ids: list[str]
    lineage_shares: dict[str, float]
    c1_cortex: C1CortexParams
    c2_heuristics: C2CognitiveHeuristics
    c3_organs: C3OrganInheritance
    c4_lifearc: C4LifeArcCharacter
    mutations_log: list[str] = field(default_factory=list)

    @property
    def sex(self) -> str:
        return self.c4_lifearc.sex

    @property
    def sex_chromosomes(self) -> str:
        return self.c4_lifearc.sex_chromosomes

    @property
    def is_cross_hemisphere_hybrid(self) -> bool:
        return self.c1_cortex.primary_provider != self.c1_cortex.critic_provider

    def to_dict(self) -> dict[str, Any]:
        return {
            "genome_id": self.genome_id,
            "generation": self.generation,
            "parent_ids": self.parent_ids,
            "lineage_shares": self.lineage_shares,
            "c1_cortex": self.c1_cortex.__dict__,
            "c2_heuristics": self.c2_heuristics.__dict__,
            "c3_organs": self.c3_organs.__dict__,
            "c4_lifearc": {
                "sex": self.c4_lifearc.sex,
                "sex_chromosomes": self.c4_lifearc.sex_chromosomes,
                "longevity_potential": self.c4_lifearc.longevity_potential,
                "juvenile_plasticity": self.c4_lifearc.juvenile_plasticity,
                "character_edges": self.c4_lifearc.character_edges,
            },
            "mutations_log": self.mutations_log,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> GenomeV2:
        c4d = dict(data["c4_lifearc"])
        c4d.pop("sex_chromosomes", None)
        return cls(
            genome_id=str(data["genome_id"]),
            generation=int(data["generation"]),
            parent_ids=list(data.get("parent_ids", [])),
            lineage_shares={k: float(v) for k, v in data.get("lineage_shares", {}).items()},
            c1_cortex=C1CortexParams(**data["c1_cortex"]),
            c2_heuristics=C2CognitiveHeuristics(**data["c2_heuristics"]),
            c3_organs=C3OrganInheritance(**data["c3_organs"]),
            c4_lifearc=C4LifeArcCharacter(**c4d),
            mutations_log=list(data.get("mutations_log", [])),
        )


def create_octad_founders(*, seed: int = 42) -> list[GenomeV2]:
    """Erzeugt die 8 Ur-Gründer (`4 ♀` + `4 ♂` — je ein komplementäres Paar pro KI-Linie!).

    Selbst `♀` und `♂` desselben Anbieters starten bereits mit echter individueller
    Parameter-, Charakter- und Strategie-Spreizung (ein analytisch-präziser Pol und ein
    wagemutig-divergenter Pol pro Linie), sodass ab Tick 1 maximale Vielfalt herrscht!
    """
    rng = random.Random(seed)
    founders: list[GenomeV2] = []
    idx = 0

    for p_idx, provider in enumerate(ALLOWED_PROVIDERS):
        for sex_idx, sex in enumerate(("female", "male")):
            idx += 1
            divergent_pole = (sex_idx == 1)
            temp = _clamp(
                (0.68 if divergent_pole else 0.36) + rng.uniform(-0.06, 0.06),
                0.22,
                0.95,
            )
            wagemut = _clamp(
                (0.74 if divergent_pole else 0.44) + rng.uniform(-0.08, 0.08),
                0.20,
                0.92,
            )
            skeptic = _clamp(
                (0.52 if divergent_pole else 0.78) + rng.uniform(-0.07, 0.07),
                0.25,
                0.95,
            )
            c1 = C1CortexParams(
                primary_provider=provider,
                critic_provider=provider,
                temperature=temp,
                critic_trigger_threshold=_clamp(0.50 + rng.uniform(-0.10, 0.10), 0.30, 0.75),
                risk_wagemut=wagemut,
                skepticism=skeptic,
                sensory_acuity=_clamp(0.78 + rng.uniform(-0.06, 0.08), 0.65, 0.92),
            )
            c2 = C2CognitiveHeuristics(
                decomposition_rule=DECOMPOSITION_HEURISTICS[(2 * p_idx + sex_idx) % len(DECOMPOSITION_HEURISTICS)],
                self_critique_rule=SELF_CRITIQUE_PROTOCOLS[(2 * p_idx + sex_idx) % len(SELF_CRITIQUE_PROTOCOLS)],
                pruning_threshold=_clamp(0.26 + rng.uniform(-0.04, 0.04), 0.18, 0.38),
                surprise_gate=_clamp(0.22 + rng.uniform(-0.04, 0.04), 0.14, 0.34),
                mutated_insight_gene="",
            )
            c3 = C3OrganInheritance(inherited_organ_ids=[], challenge_organ_id=None)
            c4 = C4LifeArcCharacter(
                sex=sex,
                longevity_potential=_clamp(0.64 + rng.uniform(-0.08, 0.10), 0.45, 0.88),
                juvenile_plasticity=_clamp(0.90 + rng.uniform(-0.04, 0.05), 0.80, 0.98),
                character_edges={
                    "boldness_caution": _clamp((0.42 if divergent_pole else -0.18) + rng.uniform(-0.15, 0.15), -0.9, 0.9),
                    "contrarian_consensus": _clamp((0.35 if divergent_pole else 0.10) + rng.uniform(-0.20, 0.25), -0.9, 0.9),
                    "novelty_depth": _clamp((0.48 if divergent_pole else -0.32) + rng.uniform(-0.15, 0.15), -0.9, 0.9),
                },
            )
            shares = {p: (1.0 if p == provider else 0.0) for p in ALLOWED_PROVIDERS}
            founders.append(
                GenomeV2(
                    genome_id=f"v2-gen0-{provider}-{'f' if sex == 'female' else 'm'}",
                    generation=0,
                    parent_ids=[],
                    lineage_shares=shares,
                    c1_cortex=c1,
                    c2_heuristics=c2,
                    c3_organs=c3,
                    c4_lifearc=c4,
                    mutations_log=["Ur-Ausstattung der 8 Gründer-Kohorte"],
                )
            )
    return founders
