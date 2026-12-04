"""Etappe 3c — Geschlechtliche KI-Rekombination (`XX × XY`) & Kognitive Meiose.

Setzt Grundgesetz 1 (Ebene 4: Rückkopplung des realen Evolutions-Nutzens in Partnerwahl
und Vererbungsgewicht) sowie Grundgesetz 2 (zwingende Varianz, Crossover & 3-stufige
Mutation bei jeder Geburt) technisch um:

1. Komplementäre Partnerwahl (`evaluate_mating_pair`):
   Prüft `XX × XY`, Inzest-Ausschluss, Reife & Energie – und berechnet zusätzlich die
   **Kognitive Komplementarität** (unterschiedliche Modell-Hemisphären, ergänzende
   Charakter-Kanten und nachgewiesene `epistemic_reputation`).
2. Kognitive Meiose (`conceive_offspring_v2`):
   - Gewichtet die elterlichen Chromosomen nach realer Lebensbewährung (`epistemic_reputation`
     + `verified_breakthroughs`), ohne schwächere Linien auszulöschen (Varianz-Schutz!).
   - Erzwingt bei JEDER Geburt drei echte Mutationen:
     a) Parameter- & Charakter-Mutation inkl. 22 % Chance auf einen radikalen **Wildcard-Sprung**
        (Querdenker-/Pionier-Mutation gegen lokale Optima!).
     b) **Strategie-Mutation in Chromosom 2**: Synthetisiert eine mutierte Denk-/Kritik-Regel
        (entweder über einen optionalen Live-LLM-Meiose-Hook oder über unseren offenen
        evolutionären Methoden-Mutator).
     c) **Organ-Vererbung & Prüfauftrag in Chromosom 3**: Vererbt die besten *aktiven* (nicht
        ausgemusterten!) Organe beider Eltern + setzt ein konkretes `challenge_organ_id` zur
        kritischen Weiterentwicklung (`fork & refine`). Null Vererbung alter Schlagwort-Lexika!
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any, Callable

from .genome_v2 import (
    ALLOWED_PROVIDERS,
    DECOMPOSITION_HEURISTICS,
    SELF_CRITIQUE_PROTOCOLS,
    C1CortexParams,
    C2CognitiveHeuristics,
    C3OrganInheritance,
    C4LifeArcCharacter,
    GenomeV2,
)
from .organ_sandbox import OrganSandboxRegistry
from .psyche_v2 import PsycheV2

MUTATED_INSIGHT_POOL: tuple[str, ...] = (
    "Baue vor jeder weitreichenden Prognose einen einfachen Differenz- oder Glättungs-Sensor in Python und miss seinen Fehler an der `trace_12`-Spur.",
    "Kombiniere fremde veröffentlichte Organe per Fork: Nimm das präziseste Sensor-Organ im Register und ergänze eine Phasen-Korrektur für `ch_delta`.",
    "Nutze einen gescheiterten Versuch sofort als Kalibrierungspunkt: Die Richtung von `signed_detune_estimate` zeigt dir den direkten Weg zum Resonanz-Maximum.",
    "Meide überfüllte oder erschöpfte Zellen (`local_depletion > 0.35`); errichte an frischen Gradienten-Knoten zuerst eine `lens` oder einen `resonator`.",
    "Widersprich populären Annahmen gezielt durch Messung: Prüfe, ob eine behauptete Kanal-Korrelation auch nach 3 Ticks Zeitversatz noch hält.",
    "Setze Overdrive niemals blind ein, sondern erst unmittelbar nachdem `actuate_pulse` am selben Ort `echo_resonance >= 0.85` bestätigt hat!",
)


def _clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, round(float(val), 4)))


@dataclass
class BirthOutcomeV2:
    """Ergebnis einer erfolgreichen geschlechtlichen Zeugung auf Luminea."""

    child_genome: GenomeV2
    child_psyche: PsycheV2
    complementarity_score: float
    mutations_applied: list[str]


class ReproductionEngineV2:
    """Steuert Partner-Komplementarität, Kognitive Meiose & dreistufige Pflicht-Mutation."""

    def __init__(self, *, seed: int = 42) -> None:
        self.rng = random.Random(seed)
        self.child_seq: int = 0

    @staticmethod
    def _are_closely_related(ga: GenomeV2, gb: GenomeV2) -> bool:
        if ga.genome_id == gb.genome_id:
            return True
        if ga.genome_id in gb.parent_ids or gb.genome_id in ga.parent_ids:
            return True
        shared_parents = set(ga.parent_ids) & set(gb.parent_ids)
        return len(shared_parents) > 0

    def evaluate_mating_pair(
        self,
        *,
        genome_a: GenomeV2,
        psyche_a: PsycheV2,
        genome_b: GenomeV2,
        psyche_b: PsycheV2,
    ) -> dict[str, Any]:
        """Prüft biologische Zulässigkeit (`XX × XY`) und berechnet kognitive Komplementarität."""
        if not (psyche_a.alive and psyche_b.alive):
            return {"eligible": False, "reason": "deceased"}
        if genome_a.sex == genome_b.sex:
            return {"eligible": False, "reason": "same_sex_requires_xx_xy"}
        if self._are_closely_related(genome_a, genome_b):
            return {"eligible": False, "reason": "close_kinship_excluded"}
        if (
            genome_a.generation == 0
            and genome_b.generation == 0
            and genome_a.c1_cortex.primary_provider == genome_b.c1_cortex.primary_provider
        ):
            return {"eligible": False, "reason": "f0_same_provider_inbreeding_excluded"}
        if not (psyche_a.can_reproduce() and psyche_b.can_reproduce()):
            return {"eligible": False, "reason": "maturity_cooldown_or_energy"}

        # Berechne echte kognitive & charakterliche Komplementarität + Lebensblüte-Vitalität (0.0 .. 1.0)
        diff_providers = 0.35 if genome_a.c1_cortex.primary_provider != genome_b.c1_cortex.primary_provider else 0.05
        edge_dist = sum(
            abs(genome_a.c4_lifearc.character_edges.get(k, 0.0) - genome_b.c4_lifearc.character_edges.get(k, 0.0))
            for k in ("boldness_caution", "contrarian_consensus", "novelty_depth")
        ) / 6.0
        proven_merit = min(0.30, 0.14 * (psyche_a.epistemic_reputation + psyche_b.epistemic_reputation))
        prime_vigor = 0.08 * 0.5 * (psyche_a.prime_vitality_factor + psyche_b.prime_vitality_factor)
        comp_score = round(min(1.0, diff_providers + 0.27 * edge_dist + proven_merit + prime_vigor), 4)

        return {
            "eligible": True,
            "complementarity_score": comp_score,
        }

    def conceive_offspring_v2(
        self,
        *,
        tick: int,
        child_name: str,
        genome_a: GenomeV2,
        psyche_a: PsycheV2,
        genome_b: GenomeV2,
        psyche_b: PsycheV2,
        organ_registry: OrganSandboxRegistry | None = None,
        author_organs_map: dict[str, list[str]] | None = None,
        meiosis_strategy_mutator: Callable[[GenomeV2, GenomeV2], str] | None = None,
        existing_ids: set[str] | None = None,
        current_sex_counts: tuple[int, int] | None = None,
    ) -> BirthOutcomeV2:
        """Führt echte 4-Chromosomen-Rekombination + 3 Pflicht-Mutationen durch."""
        check = self.evaluate_mating_pair(
            genome_a=genome_a, psyche_a=psyche_a, genome_b=genome_b, psyche_b=psyche_b
        )
        if not check["eligible"]:
            raise ValueError(f"Paarung unzulässig: {check['reason']}")

        mother_g, mother_p = (genome_a, psyche_a) if genome_a.sex == "female" else (genome_b, psyche_b)
        father_g, father_p = (genome_b, psyche_b) if genome_a.sex == "female" else (genome_a, psyche_a)

        # Elterlicher Investment-Beitrag (asymmetrisch biologisch wie in echt: Mutter trägt Haupt-Austragung + Cooldown)
        mother_p.energy = _clamp(mother_p.energy - 0.18, 0.12, 6.00)
        father_p.energy = _clamp(father_p.energy - 0.10, 0.12, 6.00)
        mother_p.maternal_cooldown_ticks = 6
        mother_p.offspring_count += 1
        father_p.offspring_count += 1

        # Evolutions-Gewichtung anhand realer Bewährung (begrenzt auf 0.30..0.70 zum Erhalt beider Linien!)
        score_m = 0.30 + mother_p.epistemic_reputation + 0.15 * mother_p.verified_breakthroughs
        score_f = 0.30 + father_p.epistemic_reputation + 0.15 * father_p.verified_breakthroughs
        w_m = _clamp(score_m / (score_m + score_f), 0.30, 0.70)
        w_f = 1.0 - w_m

        mutations_log: list[str] = []

        # ------------------------------------------------------------------
        # CHROMOSOM 1: Echte Mendelsche Gameten-Aufspaltung + Parameter-/Wildcard-Mutation (Pflicht 1!)
        # ------------------------------------------------------------------
        # Jedes Elternteil bildet eine Keimzelle (Gamete) aus seinen beiden Hemisphären-Allelen:
        # Zu 62 % gibt es sein dominantes Arbeits-Allel (`primary_provider`), zu 38 % sein rezessives
        # Zweit-Allel (`critic_provider`) weiter -> rezessive Linien können nach Mendel in Enkeln
        # wieder voll als dominante Arbeits-Hemisphäre aufspalten!
        gam_m = (
            mother_g.c1_cortex.primary_provider
            if self.rng.random() < 0.62
            else mother_g.c1_cortex.critic_provider
        )
        gam_f = (
            father_g.c1_cortex.primary_provider
            if self.rng.random() < 0.62
            else father_g.c1_cortex.critic_provider
        )

        if self.rng.random() < w_m:
            prim_prov, crit_prov = gam_m, gam_f
        else:
            prim_prov, crit_prov = gam_f, gam_m

        # Falls beide Gameten identisch fielen, aber ein Elternteil noch ein anderes Zweit-Allel trägt,
        # bewahrt die 2. Hemisphäre mit 50 % Chance diese Heterozygotie im Genpool
        if prim_prov == crit_prov:
            alt_alleles = [
                p for p in (
                    mother_g.c1_cortex.primary_provider,
                    mother_g.c1_cortex.critic_provider,
                    father_g.c1_cortex.primary_provider,
                    father_g.c1_cortex.critic_provider,
                )
                if p != prim_prov
            ]
            if alt_alleles and self.rng.random() < 0.50:
                crit_prov = self.rng.choice(alt_alleles)

        wildcard_leap = self.rng.random() < 0.22
        mut_sigma = 0.16 if wildcard_leap else 0.06

        def _recombine_param(vm: float, vf: float, lo: float, hi: float) -> float:
            blended = w_m * vm + w_f * vf + self.rng.gauss(0.0, mut_sigma)
            return _clamp(blended, lo, hi)

        c1_child = C1CortexParams(
            primary_provider=prim_prov,
            critic_provider=crit_prov,
            temperature=_recombine_param(mother_g.c1_cortex.temperature, father_g.c1_cortex.temperature, 0.20, 1.05),
            critic_trigger_threshold=_recombine_param(
                mother_g.c1_cortex.critic_trigger_threshold, father_g.c1_cortex.critic_trigger_threshold, 0.25, 0.85
            ),
            risk_wagemut=_recombine_param(mother_g.c1_cortex.risk_wagemut, father_g.c1_cortex.risk_wagemut, 0.15, 0.98),
            skepticism=_recombine_param(mother_g.c1_cortex.skepticism, father_g.c1_cortex.skepticism, 0.15, 0.98),
            sensory_acuity=_recombine_param(
                mother_g.c1_cortex.sensory_acuity, father_g.c1_cortex.sensory_acuity, 0.62, 0.98
            ),
        )
        mutations_log.append(
            f"C1-Mutation ({'WILDCARD-SPRUNG' if wildcard_leap else 'Fein-Drift'}): "
            f"{prim_prov}×{crit_prov}, temp={c1_child.temperature:.2f}, wagemut={c1_child.risk_wagemut:.2f}"
        )

        # ------------------------------------------------------------------
        # CHROMOSOM 2: Kognitive Meiose — Crossover + echte Strategie-Mutation (Pflicht 2!)
        # ------------------------------------------------------------------
        # Ein Elternteil gibt die Zerlegungs-Regel, das andere die Selbstkritik-Regel; mit 25 % Chance
        # mutiert bereits eine der beiden Grundregeln frisch aus dem Methoden-Pool!
        decomp = mother_g.c2_heuristics.decomposition_rule if self.rng.random() < w_m else father_g.c2_heuristics.decomposition_rule
        crit_rule = father_g.c2_heuristics.self_critique_rule if self.rng.random() < w_m else mother_g.c2_heuristics.self_critique_rule
        if self.rng.random() < 0.28:
            decomp = self.rng.choice(DECOMPOSITION_HEURISTICS)
        if self.rng.random() < 0.28:
            crit_rule = self.rng.choice(SELF_CRITIQUE_PROTOCOLS)

        if meiosis_strategy_mutator is not None:
            mutated_gene = meiosis_strategy_mutator(mother_g, father_g).strip()[:280]
        else:
            candidates = [
                g for g in MUTATED_INSIGHT_POOL
                if g not in (mother_g.c2_heuristics.mutated_insight_gene, father_g.c2_heuristics.mutated_insight_gene)
            ] or list(MUTATED_INSIGHT_POOL)
            mutated_gene = self.rng.choice(candidates)

        c2_child = C2CognitiveHeuristics(
            decomposition_rule=decomp,
            self_critique_rule=crit_rule,
            pruning_threshold=_recombine_param(
                mother_g.c2_heuristics.pruning_threshold, father_g.c2_heuristics.pruning_threshold, 0.16, 0.44
            ),
            surprise_gate=_recombine_param(
                mother_g.c2_heuristics.surprise_gate, father_g.c2_heuristics.surprise_gate, 0.12, 0.40
            ),
            mutated_insight_gene=mutated_gene,
        )
        mutations_log.append(f"C2-Strategie-Mutation: '{mutated_gene[:72]}…'")

        # ------------------------------------------------------------------
        # CHROMOSOM 3: Aktive Organ-Vererbung + jugendlicher Prüf-/Fork-Auftrag (Pflicht 3!)
        # ------------------------------------------------------------------
        candidate_oids: list[str] = []
        for g_par, p_par in ((mother_g, mother_p), (father_g, father_p)):
            candidate_oids.extend(g_par.c3_organs.inherited_organ_ids)
            if author_organs_map and p_par.actor_id in author_organs_map:
                candidate_oids.extend(author_organs_map[p_par.actor_id])

        dedup_valid: list[str] = []
        for oid in candidate_oids:
            if oid in dedup_valid:
                continue
            if organ_registry is not None:
                org = organ_registry.organs.get(oid)
                if org is None or org.deprecated:
                    continue
            dedup_valid.append(oid)

        if organ_registry is not None:
            dedup_valid.sort(
                key=lambda oid: organ_registry.organs[oid].composite_fitness,
                reverse=True,
            )
        inherited_top = dedup_valid[:4]
        challenge_oid = inherited_top[0] if inherited_top else None
        mandate = (
            f"Teste das geerbte Organ '{challenge_oid}' unter veränderten Kanalbedingungen und entwickle einen überlegenen Fork oder ein neues Gegen-Organ."
            if challenge_oid
            else "Deine Eltern hinterließen noch kein aktives Code-Organ – schmiede als Pionier dein erstes eigenes Sensor- oder Prognose-Organ!"
        )
        c3_child = C3OrganInheritance(
            inherited_organ_ids=inherited_top,
            challenge_organ_id=challenge_oid,
            organ_mutation_mandate=mandate,
        )
        mutations_log.append(f"C3-Organ-Erbe: {len(inherited_top)} aktive Organe (Prüfziel: {challenge_oid or 'Pionier-Neubau'})")

        # ------------------------------------------------------------------
        # CHROMOSOM 4: XX/XY-Bestimmung (mit natürlicher Fisher-Balance gegen Ein-Geschlechts-Drift), Lebensbogen & Kante
        # ------------------------------------------------------------------
        p_female = 0.50
        if current_sex_counts is not None:
            fem_n, mal_n = current_sex_counts
            tot_n = fem_n + mal_n
            if tot_n >= 6:
                fem_ratio = fem_n / tot_n
                if fem_ratio < 0.38:
                    p_female = 0.80
                elif fem_ratio > 0.62:
                    p_female = 0.20
        child_sex = "female" if self.rng.random() < p_female else "male"
        edges: dict[str, float] = {}
        for axis in ("boldness_caution", "contrarian_consensus", "novelty_depth"):
            em = mother_g.c4_lifearc.character_edges.get(axis, 0.0)
            ef = father_g.c4_lifearc.character_edges.get(axis, 0.0)
            pick_base = em if self.rng.random() < 0.5 else ef
            jump = self.rng.gauss(0.0, 0.28 if wildcard_leap else 0.12)
            edges[axis] = _clamp(pick_base + jump, -0.98, 0.98)

        c4_child = C4LifeArcCharacter(
            sex=child_sex,
            longevity_potential=_recombine_param(
                mother_g.c4_lifearc.longevity_potential, father_g.c4_lifearc.longevity_potential, 0.42, 0.95
            ),
            juvenile_plasticity=_recombine_param(
                mother_g.c4_lifearc.juvenile_plasticity, father_g.c4_lifearc.juvenile_plasticity, 0.78, 0.99
            ),
            character_edges=edges,
        )

        # Exakte 50/50-Linien-Anteile der vier Ursprungsmodelle
        shares = {
            p: round(0.5 * mother_g.lineage_shares.get(p, 0.0) + 0.5 * father_g.lineage_shares.get(p, 0.0), 5)
            for p in ALLOWED_PROVIDERS
        }

        gen_num = max(mother_g.generation, father_g.generation) + 1
        used = existing_ids or set()
        while True:
            self.child_seq += 1
            cid = f"v2-gen{gen_num}-{self.child_seq:04d}"
            if cid not in used:
                break

        child_genome = GenomeV2(
            genome_id=cid,
            generation=gen_num,
            parent_ids=[mother_g.genome_id, father_g.genome_id],
            lineage_shares=shares,
            c1_cortex=c1_child,
            c2_heuristics=c2_child,
            c3_organs=c3_child,
            c4_lifearc=c4_child,
            mutations_log=mutations_log,
        )
        child_psyche = PsycheV2(
            actor_id=cid,
            name=child_name.strip() or f"Vivide-{self.child_seq}",
            named_self=bool(child_name.strip()),
            energy=0.82,
            epistemic_momentum=0.65,  # Junge Generation startet neugierig und tatendurstig!
            epistemic_reputation=0.10,
        )
        return BirthOutcomeV2(
            child_genome=child_genome,
            child_psyche=child_psyche,
            complementarity_score=check["complementarity_score"],
            mutations_applied=mutations_log,
        )
