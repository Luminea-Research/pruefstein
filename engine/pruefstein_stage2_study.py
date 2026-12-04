"""Luminea V2.5 — Symmetrische 1:1:1-Vergleichsstudie für Etappe 2:
„Exakte Gesetzes-, Invarianten- & Beweis-Kompression“ (`N = 16` ungesehene Gesetze aus 4 Klassen).

Wissenschaftliches Design (0 % Deckeneffekt, 100 % Budget-Symmetrie):
- **Phase 0 (Instrumenten-Schmiede auf Luminea):** Unsere lebenden `F2`–`F5`-Vividen schmieden an 6 strikt
  getrennten Übungs-Systemen (`PRACTICE_LAW_SPECS`) 4 wiederverwendbare **Mathematische Mikroskop-Organe**
  (`sensor`), die Symmetrien, Differenzenquotienten, Teiler-/ggT-Strukturen und Zustands-Schwellen erkennen.
- **Hauptstudie auf `N = 16` gesperrten Blind-Gesetzen (`HOLDOUT_LAW_SPECS`, je 4 pro Klasse I–IV)** mit
  **identischem API-Dollar-Deckel pro Gesetz (`per_law_budget_usd`)** für alle drei Gruppen:
  1. **Gruppe A (`F0 Solo`):** Unabhängige Einzel-Forscher der 4 Basismodelle (`google`, `anthropic`, `openai`, `xai`)
     mit aktivem `probe_system`-Laborzugriff & `deep`-Reasoning-Modellen, ohne Evolution/Paarung/Mikroskope.
  2. **Gruppe B (`Asexuelle Sprossung / FunSearch`):** Kontinuierliche iterative Code-Evolution (`v1 -> v2 -> ...`)
     mit `probe_system` & Gegenbeispielen innerhalb isolierter Einzel-Linien (ausgewogen je 4 Gesetze pro Linie),
     ohne `XX×XY`-Kreuzung, ohne 2. Kritiker-Hemisphäre und ohne vererbte Mikroskope.
  3. **Gruppe C (`Luminea Voll-Evolution Fn`):** Koevolutionäre `XX×XY`-Elternpaare unserer `F2`–`F5`-Vividen +
     vererbte Mathematische Mikroskop-Organe + 2. Kritiker-Hemisphäre + geschlechtliche Baustein-Synthese!
- **Einmalige Wahrheits-Prüfung:** Jedes abgelieferte Gesetz wird auf **1.000 ungesehenen Fern-Extrapolationspunkten**
  geprüft (`exact_solved = True/False`), ausgewertet per **exaktem McNemar-Binomialtest** und **Wilcoxon-Test**.
"""

from __future__ import annotations

import concurrent.futures
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .agent_loop import VivideActorV2, _extract_json_object
from .cortex_v2 import CortexExecutionError, DualHemisphereCortex
from .genome_v2 import CONSCIENCE_AND_BOUNDARY_KERNEL, GenomeV2, create_octad_founders
from .organ_sandbox import OrganExecutionError, OrganSecurityError, validate_and_compile_organ_ast
from .raw_streams import FORBIDDEN_HABITAT_LEAK_TERMS
from .pruefstein_stage2 import (
    HOLDOUT_LAW_SPECS,
    HOLDOUT_STAGE21_SPECS,
    HOLDOUT_STAGE22_SPECS,
    PRACTICE_LAW_SPECS,
    MysteryLabSession,
    MysteryLaw,
    build_mystery_law,
    evaluate_law_on_far_extrapolation,
    run_microscope_sensors,
)
from .pruefstein_study import extract_python_code, paired_wilcoxon_and_ttest
from .treasury import BudgetFreezeError

CLASS_LABELS: dict[str, str] = {
    "class1_physics": "Klasse I · Verborgene Natur- & Erhaltungsgesetze",
    "class2_numtheory": "Klasse II · Diskrete Zahlentheorie- & Prim-Invarianten",
    "class3_stateful": "Klasse III · Verborgene Kausal- & Gedächtnis-Automaten",
    "class4_compositional": "Klasse IV · Zweistufige Baustein-Gesetze (Sexualitäts-Prüfstein)",
}

LAB_RULES_BLOCK = (
    "REGELN FÜR DEN EXAKTEN PYTHON-BEWEIS (`def run(inputs, state):`):\n"
    "- KEINE `import`-Befehle (`math` und `statistics` inkl. `math.gcd`, `math.lcm`, `math.isqrt`, `math.sqrt`, "
    "`math.log`, `math.cos`, `math.pi`, `divmod` stehen bereits direkt global bereit!).\n"
    "- KEINE Klassen, KEINE `try/except`, KEINE `lambda`, KEINE `_dunder`-Namen.\n"
    "- Gib den berechneten Zahlenwert (`int` bzw. `float`) direkt per `return ...` zurück!\n"
    "- WICHTIG (Extrapolations-Klippe!): Dein Gesetz wird am Ende weit außerhalb des Laborfensters auf 1.000 großen "
    "Fern-Punkten geprüft! Bloßes Raten scheitert zu 100 % — isoliere Variablen gezielt per `probe_system` "
    "(z. B. `v=0, w=0` für `u=0,1,2,3,4,5,6`, dann `u=v` um `(u-v)`-Terme auszublenden, Primzahlen vs. zusammengesetzte Zahlen, "
    "Einheits-Impulse `[1,0,0,0]`) und achte auf exakte Brüche (z. B. `.33333333` = `/3`, `.25` = `/4`)!\n"
    "ANTWORT-FORMAT (wähle GENAU EINE der beiden Möglichkeiten):\n"
    "Möglichkeit A — Gezielte Labor-Messungen anfordern (bis zu 16 Punkte auf einmal als JSON):\n"
    "```json\n"
    '{"tool": "probe_system", "points": [{"u": 0, "v": 0, "w": 0}, {"u": 1, "v": 0, "w": 0}, {"u": 2, "v": 0, "w": 0}]}\n'
    "```\n"
    "Möglichkeit B — Deinen Gesetzes-Code direkt als reinen ```python ... ``` Codeblock einreichen (OHNE JSON drumherum!):\n"
    "```python\n"
    "def run(inputs, state):\n"
    "    ...\n"
    "```\n"
)


LAB_WORKBENCH_ADDON = (
    "Möglichkeit C (LUMINEA DENK-WERKBANK — eigenes Gleichungslöser-Organ live über allen Messpunkten ausführen!):\n"
    "Wenn ein 3-Term-System (z. B. Zahlentheorie über `math.gcd(u,v)**2`, `math.lcm(u,v)`, Teileranzahl `tau(u)`, Primfaktoren `omega(u)`/`sopfr(u)`, `v%p`, "
    "oder 2-stufige Baustein-Invarianten `z = u*u + a*v*v`, oder Zustands-Faktoren `s = a*s + ...`) im Kopf mehrdeutig ist, "
    "schreibe ein kurzes Solver-Skript mit `# WORKBENCH` in Zeile 1, das Kandidaten-Basen numerisch prüft/eliminiert und NUR die Treffer-Koeffizienten (KEINE Roh-Samples!) zurückgibt:\n"
    "```python\n"
    "# WORKBENCH\n"
    "def run(inputs, state):\n"
    "    # `inputs['samples']` enthält `[{'point': ..., 'y': ...}, ...]`; gib ein kompaktes Ergebnis-Dict zurück!\n"
    "    return {'best_fit_coeffs': ...}\n"
    "```\n"
)


def exact_mcnemar_two_sided_p(wins_a: int, wins_b: int) -> float:
    """Exakter zweiseitiger Binomial-/McNemar-Test auf diskordanten Paaren `(wins_a, wins_b)`."""
    n = wins_a + wins_b
    if n == 0:
        return 1.0
    k = min(wins_a, wins_b)
    tail = sum(math.comb(n, i) for i in range(0, k + 1)) / (2.0 ** n)
    return round(min(1.0, 2.0 * tail), 6)


def _parse_lab_response(raw_text: str) -> tuple[str, Any]:
    """Extrahiert einen `# WORKBENCH`-Analyseblock, einen `submit_law`-Codeblock oder ein `probe_system`-JSON."""
    m_wb = re.findall(r"```python\s*(#\s*WORKBENCH\s*\n\s*def\s+run\s*\(.*?)```", raw_text, flags=re.DOTALL | re.IGNORECASE)
    if m_wb:
        return "workbench_organ", m_wb[-1].strip()
    m_py = re.findall(r"```python\s*(def\s+run\s*\(.*?)```", raw_text, flags=re.DOTALL)
    if m_py:
        return "submit_law", m_py[-1].strip()
    cmd = _extract_json_object(raw_text)
    tl = str(cmd.get("tool") or "").strip().lower()
    if tl == "probe_system" and isinstance(cmd.get("points"), list):
        return "probe_system", cmd["points"]
    if tl == "workbench_organ" and cmd.get("source_code"):
        return "workbench_organ", str(cmd["source_code"])
    if tl == "submit_law" and cmd.get("source_code"):
        return "submit_law", str(cmd["source_code"])
    if "def run(" in raw_text:
        code_ext = extract_python_code(raw_text)
        if raw_text.lstrip().startswith("# WORKBENCH") or "# WORKBENCH" in raw_text[:120]:
            return "workbench_organ", code_ext
        return "submit_law", code_ext
    return "none", None


def _candidate_better(new_chk: dict[str, Any], old_chk: dict[str, Any] | None) -> bool:
    if old_chk is None:
        return True
    if new_chk["near_exact_matches"] != old_chk["near_exact_matches"]:
        return new_chk["near_exact_matches"] > old_chk["near_exact_matches"]
    if abs(new_chk["near_mean_rel_error"] - old_chk["near_mean_rel_error"]) > 1e-7:
        return new_chk["near_mean_rel_error"] < old_chk["near_mean_rel_error"]
    return new_chk["loc"] < old_chk["loc"]


class PruefsteinStage2Study:
    """Orchestriert Phase 0 (Mikroskop-Schmiede) und den symmetrischen 1:1:1-Dreikampf über N=16 Gesetze."""

    def __init__(
        self,
        *,
        cortex: DualHemisphereCortex,
        science_dir: Path,
        file_prefix: str = "pruefstein_stage2",
        report_filename: str = "PRUEFSTEIN_STAGE2_REPORT.md",
        arms_subdir: str = "stage2_arms",
    ) -> None:
        self.cortex = cortex
        self.science_dir = Path(science_dir)
        self.science_dir.mkdir(parents=True, exist_ok=True)
        self.arms_subdir = arms_subdir
        self.progress_path = self.science_dir / f"{file_prefix}_progress.json"
        self.json_path = self.science_dir / f"{file_prefix}_study.json"
        self.md_path = self.science_dir / report_filename

    @staticmethod
    def _scrub_echo_terms(text: str) -> str:
        """Bereinigt von LLMs selbst in Kommentaren/Kritiken erzeugte Echo-Vokabeln (z. B. `temperature`, `unearth`),
        damit der Rohstrom-Wächter (`assert_stream_mystery_clean`) bei Folge-Prompts nicht falsch anschlägt."""
        out = text
        for term in FORBIDDEN_HABITAT_LEAK_TERMS:
            out = re.sub(re.escape(term), "var_x", out, flags=re.IGNORECASE)
        return out

    def _invoke_resilient(
        self,
        *,
        day: int,
        genome: GenomeV2,
        hemisphere: str,
        preferred_tier: str,
        system_prompt: str,
        user_prompt: str,
        purpose: str,
        max_output_tokens: int,
    ):
        """Ruft `preferred_tier` auf und fällt bei API-/Thinking-Timeout sofort auf `fast` zurück (verhindert Endlos-Timeout-Schleifen!)."""
        if CONSCIENCE_AND_BOUNDARY_KERNEL in system_prompt:
            prefix, _, suffix = system_prompt.partition(CONSCIENCE_AND_BOUNDARY_KERNEL)
            clean_sys = self._scrub_echo_terms(prefix) + CONSCIENCE_AND_BOUNDARY_KERNEL + self._scrub_echo_terms(suffix)
        else:
            clean_sys = f"{CONSCIENCE_AND_BOUNDARY_KERNEL}\n\n{self._scrub_echo_terms(system_prompt)}"
        clean_usr = self._scrub_echo_terms(user_prompt)

        tiers = ("deep", "fast") if preferred_tier == "deep" else ("fast",)
        last_exc: Exception | None = None
        for tr in tiers:
            try:
                return self.cortex.invoke_hemisphere(
                    day=day,
                    genome=genome,
                    hemisphere=hemisphere,
                    tier=tr,
                    system_prompt=clean_sys,
                    user_prompt=clean_usr,
                    purpose=purpose,
                    max_output_tokens=max_output_tokens if tr == "deep" else min(2400, max_output_tokens),
                )
            except BudgetFreezeError:
                raise
            except CortexExecutionError as exc:
                last_exc = exc
                continue
        raise last_exc or CortexExecutionError("Alle Tiers fehlgeschlagen.")

    def _founder_genomes_by_provider(self) -> dict[str, GenomeV2]:
        founders = create_octad_founders(seed=202)
        out: dict[str, GenomeV2] = {}
        for g in founders:
            p = g.c1_cortex.primary_provider
            if p not in out:
                g.c1_cortex.temperature = 0.35
                out[p] = g
        return out

    # ------------------------------------------------------------------
    # PHASE 0: Evolution wiederverwendbarer Mathematischer Mikroskop-Organe
    # ------------------------------------------------------------------
    def forge_microscope_organs_phase0(
        self,
        *,
        day: int,
        living_vividen: list[VivideActorV2],
        max_budget_usd: float = 1.20,
        skip_names: set[str] | None = None,
    ) -> tuple[list[tuple[str, str]], float, list[dict[str, Any]]]:
        """Unsere besten erprobten Vividen schmieden an den 6 Übungs-Systemen (`PRACTICE_LAW_SPECS`)
        4 spezialisierte, wiederverwendbare Mathematische Mikroskop-Sensor-Organe (`def run(inputs, state):`)."""
        practiced = sorted(
            [a for a in living_vividen if a.genome.generation >= 1],
            key=lambda a: (a.psyche.epistemic_reputation, a.genome.generation),
            reverse=True,
        )
        if len(practiced) < 4:
            practiced = list(living_vividen)

        practice_samples_bundle = []
        for idx_p, (lid, lcls, lseed) in enumerate(PRACTICE_LAW_SPECS):
            plaw = build_mystery_law(lid, lcls, idx_p % 4, lseed)
            plab = MysteryLabSession(plaw)
            extra_pts: list[dict[str, Any]] = []
            if plaw.input_kind == "uvw_int":
                extra_pts = plab.probe_system(
                    [
                        {"u": 2, "v": 1, "w": 1},
                        {"u": 3, "v": 1, "w": 1},
                        {"u": 4, "v": 1, "w": 1},
                        {"u": 6, "v": 3, "w": 2},
                        {"u": 12, "v": 8, "w": 5},
                    ]
                )
            elif plaw.input_kind == "uvw_float":
                extra_pts = plab.probe_system(
                    [
                        {"u": 1.0, "v": 0.0, "w": 0.0},
                        {"u": 3.0, "v": 0.0, "w": 0.0},
                        {"u": 0.0, "v": 2.0, "w": 0.0},
                        {"u": 2.0, "v": 3.0, "w": 0.0},
                        {"u": 3.0, "v": 2.0, "w": 0.0},
                    ]
                )
            practice_samples_bundle.append(
                {
                    "law_id": lid,
                    "input_kind": plaw.input_kind,
                    "sample_preview": (plab.initial_samples + extra_pts)[:16],
                }
            )

        microscope_missions = [
            (
                "AxisAndSymmetryScanner",
                ("uvw_float",),
                "Analysiere kontinuierliche 3D-Messpunkte (`inputs['samples']`, `inputs['input_kind'] == 'uvw_float'`). "
                "Berechne Achsen-Schnitte (`v==0, w==0` -> `y/u`, `y/(u*u)` sowie `u==0, w==0` -> `y/v`), prüfe `u<->v`-Symmetrie "
                "und gib ein kompaktes nicht-leeres Diagnose-Dict mit erkannten Skalierungs-Ratios zurück!",
            ),
            (
                "NumberTheoryFactorProbe",
                ("uvw_int", "seq_u_int"),
                "Analysiere ganzzahlige Stichproben `for s in inputs.get('samples', []): pt = s['point']; y = s['y']` "
                "(`inputs['input_kind'] in ('uvw_int', 'seq_u_int')`). Berechne pro Stichprobe für `u = pt.get('u', 1)` "
                "(und `v = pt.get('v', 1)`, `w = pt.get('w', 1)`): Teileranzahl `tau(u)`, Primfaktor-Anzahl `omega(u)`, "
                "Primfaktorsumme `sopfr(u)`, `math.gcd(u,v)`, `math.lcm(u,v)` sowie Restklassen `w % p` (`p in [5,7,11]`). "
                "Gib ein kompaktes nicht-leeres Diagnose-Dict mit erkannten Korrelationen/Quotienten zu `y` zurück!",
            ),
            (
                "StatefulSequenceImpulseProbe",
                ("seq_int", "seq_float", "seq_u_int"),
                "Analysiere Sequenz-Messpunkte (`'seq'` in `s['point']`). "
                "Untersuche Startwert bei `len(seq)==0`, Einzelschritt-Antworten (`len(seq)==1` für `x=0..10`), Abkling-/Verstärkungsfaktor `a` bei `[x, 0]`, "
                "Schwellen-Sprünge ab `x >= 3..7` und Vorzeichenwechsel, und gib ein kompaktes nicht-leeres Diagnose-Dict zurück!",
            ),
            (
                "CompositionalInvariantDetector",
                ("uvw_float", "uvw_int"),
                "Analysiere Messpunkte auf versteckte 2-stufige Baustein-Invarianten (`u*u + a*v*v`, `u*v - a*w*w`, `v - c*w == 0`, `u // math.gcd(u,v)`). "
                "Gib ein kurzes nicht-leeres Diagnose-Dict mit den plausibelsten Invarianten-Hinweisen zurück!",
            ),
        ]

        forged: list[tuple[str, str]] = []
        meta: list[dict[str, Any]] = []
        spent = 0.0

        for idx, (m_name, target_kinds, m_goal) in enumerate(microscope_missions):
            if skip_names and m_name in skip_names:
                continue
            if spent >= max_budget_usd:
                break
            matching_pb = next((pb for pb in practice_samples_bundle if pb["input_kind"] in target_kinds), practice_samples_bundle[0])
            last_err = ""
            for attempt_k in range(4):
                if spent >= max_budget_usd:
                    break
                cur_author = practiced[(idx + attempt_k) % len(practiced)]
                tier_try = "deep" if attempt_k in (0, 2) else "fast"
                sys_p = (
                    f"{CONSCIENCE_AND_BOUNDARY_KERNEL}\n\n"
                    f"Du bist {cur_author.psyche.name} (Generation F{cur_author.genome.generation}, "
                    f"`{cur_author.genome.c1_cortex.primary_provider}×{cur_author.genome.c1_cortex.critic_provider}`). "
                    "Schmiede ein kompaktes, 100% fehlerfreies Mathematisches Mikroskop-Sensor-Organ!"
                )
                err_hint = f"\nVORIGER FEHLER (unbedingt vermeiden!): `{last_err}`\n" if last_err else ""
                usr_p = (
                    f"MIKROSKOP-AUFTRAG `{m_name}`:\n{m_goal}\n\n"
                    f"Eingabe-Format: `inputs = {{'samples': [{{'point': ..., 'y': ...}}, ...], 'input_kind': '{matching_pb['input_kind']}'}}`\n"
                    f"Übungs-Vorschau ({len(matching_pb['sample_preview'])} Punkte): {json.dumps(matching_pb['sample_preview'][:8], ensure_ascii=False)}\n"
                    f"{err_hint}"
                    "STRIKTE SANDBOX-REGELN: Schreibe `def run(inputs, state):` (MAXIMAL 65 Zeilen! KEIN `import`, KEINE Klassen, "
                    "KEIN `try/except`, KEIN `lambda`, KEINE `_dunder`-Namen! `math.*`, `statistics.*`, `divmod`, `abs`, `min`, `max`, `sum`, "
                    "`len`, `round`, `sorted`, `range` (<=1024) stehen direkt bereit). Wenn `input_kind` nicht in "
                    f"`{list(target_kinds)}` liegt, gib `{{}}` zurück; andernfalls MUSS das zurückgegebene `dict` mindestens 1 Diagnose-Eintrag enthalten!\n"
                    "Gib NUR einen ```python\ndef run(inputs, state):\n...\n``` Block aus."
                )
                try:
                    res = self._invoke_resilient(
                        day=day,
                        genome=cur_author.genome,
                        hemisphere="primary",
                        preferred_tier=tier_try,
                        system_prompt=sys_p,
                        user_prompt=usr_p,
                        purpose=f"Stage2 Phase0 Microscope {m_name} #{attempt_k + 1}",
                        max_output_tokens=4096 if tier_try == "deep" else 2200,
                    )
                    spent += res.cost_usd
                    code = extract_python_code(res.text)
                    validate_and_compile_organ_ast(code)
                    non_empty_hits = 0
                    for pb in practice_samples_bundle:
                        sig = run_microscope_sensors([(m_name, code)], pb["sample_preview"], pb["input_kind"])
                        if pb["input_kind"] in target_kinds and isinstance(sig.get(m_name), dict) and len(sig[m_name]) > 0:
                            non_empty_hits += 1
                    if non_empty_hits == 0:
                        last_err = f"Organ lieferte leeres Dict auf Ziel-Typ {target_kinds}!"
                        continue
                    forged.append((m_name, code))
                    meta.append(
                        {
                            "name": m_name,
                            "author": cur_author.psyche.name,
                            "generation": cur_author.genome.generation,
                            "hemispheres": f"{cur_author.genome.c1_cortex.primary_provider}×{cur_author.genome.c1_cortex.critic_provider}",
                            "loc": len([l for l in code.splitlines() if l.strip() and not l.strip().startswith("#")]),
                            "code": code,
                        }
                    )
                    break
                except BudgetFreezeError:
                    break
                except Exception as exc:
                    last_err = str(exc)[:160]
                    continue

        return forged, round(spent, 4), meta

    # ------------------------------------------------------------------
    # GRUPPE A: F0 Solo (Unabhängige Einzel-Forscher mit aktivem Labor)
    # ------------------------------------------------------------------
    def solve_law_arm_a_f0_solo(
        self,
        *,
        day: int,
        law: MysteryLaw,
        law_index: int,
        budget_cap_usd: float,
    ) -> dict[str, Any]:
        genomes = self._founder_genomes_by_provider()
        providers = ["google", "anthropic", "openai", "xai"]
        spent = 0.0
        total_probes = 0
        best_code = "def run(inputs, state):\n    return 0\n"
        best_chk: dict[str, Any] | None = None
        attempts = 0

        while spent < budget_cap_usd and attempts < 12:
            prov = providers[(law_index + attempts) % 4]
            gen = genomes[prov]
            gen.c1_cortex.temperature = 0.25 if attempts < 4 else 0.48
            lab = MysteryLabSession(law)
            observed = list(lab.initial_samples)
            attempts += 1

            # Unabhängige 3-Schritt-Labor-Sitzung (2 Sondierungsrunden + 1 Deep-Beweis) ohne Vererbung aus Vorläufern
            for step in (1, 2, 3):
                if spent >= budget_cap_usd:
                    break
                tier = "deep" if step == 3 else "fast"
                if step == 1:
                    mode_hint = (
                        "SCHRITT 1 (Rand- & Einzelvariablen-Isolation): Fordere JETZT mit `probe_system` 14–16 strategische Schnittpunkte an "
                        "(z. B. `v=0, w=0` für `u=1..6`, `v=1, w=1` mit Primzahlen `u in [2,3,5,7,11]` vs. zusammengesetzten `u in [4,6,8,9,12]`, "
                        "oder Sequenz-Start `[]`, `[0]`, `[1]..[8]`, `[1,0]`)!"
                    )
                elif step == 2:
                    mode_hint = (
                        "SCHRITT 2 (Kopplungs- & Schwellen-Sondierung): Fordere mit `probe_system` 14–16 orthogonale Kopplungs-Punkte an "
                        "(z. B. `u=v`, `gcd(u,v) > 1` vs. `== 1`, variierendes `w` für Modulo-Perioden, Mehr-Schritt-Übergänge `[2,6]`, `[6,2]`) "
                        "ODER reiche direkt `submit_law` ein, falls die Formel bereits feststeht!"
                    )
                else:
                    mode_hint = (
                        "SCHRITT 3 (PFLICHT-ABGABE `submit_law`!): Leite aus allen Messdaten die exakte geschlossene Formel ab "
                        "(prüfe Wurzeln `sqrt(u^2 + b*v^2)`, Brüche `/(u+c)`, `gcd/lcm`, Teileranzahl `tau`, Primfaktoren, Zustands-Schwellen!) "
                        "und reiche ZWINGEND einen ```python def run(inputs, state): ... ``` Block ein!"
                    )
                usr_p = (
                    f"UNBEKANNTES SYSTEM `{law.law_id}`:\n{law.public_hint_schema}\n"
                    f"Bisherige Labor-Messungen ({len(observed)} Punkte): {json.dumps(observed[:96], ensure_ascii=False)}\n\n"
                    f"{mode_hint}\n\n{LAB_RULES_BLOCK}"
                )
                try:
                    res = self._invoke_resilient(
                        day=day,
                        genome=gen,
                        hemisphere="primary",
                        preferred_tier=tier,
                        system_prompt=f"{CONSCIENCE_AND_BOUNDARY_KERNEL}\n\nDu bist ein präziser Einzel-Wissenschaftler im Labor.",
                        user_prompt=usr_p,
                        purpose=f"Stage2 ArmA {law.law_id} #{attempts}.{step} ({prov})",
                        max_output_tokens=4096 if tier == "deep" else 2200,
                    )
                except BudgetFreezeError:
                    break
                except CortexExecutionError:
                    continue
                spent += res.cost_usd
                action, payload = _parse_lab_response(res.text)
                if action == "probe_system" and step in (1, 2):
                    new_pts = lab.probe_system(payload)
                    observed.extend(new_pts)
                elif action == "submit_law" and payload:
                    try:
                        chk = lab.check_near_hypothesis(payload)
                        if _candidate_better(chk, best_chk):
                            best_chk = chk
                            best_code = payload
                        if chk["near_perfect"]:
                            total_probes += lab.probes_used
                            far = evaluate_law_on_far_extrapolation(law, best_code)
                            return {
                                "law_id": law.law_id,
                                "law_class": law.law_class,
                                "provider_or_lineage": prov,
                                "budget_spent_usd": round(spent, 4),
                                "probes_used": total_probes,
                                "near_matches": chk["near_exact_matches"],
                                "code": best_code,
                                **far,
                            }
                    except Exception:
                        pass
            total_probes += lab.probes_used

        far = evaluate_law_on_far_extrapolation(law, best_code)
        return {
            "law_id": law.law_id,
            "law_class": law.law_class,
            "provider_or_lineage": "f0_pool",
            "budget_spent_usd": round(spent, 4),
            "probes_used": total_probes,
            "near_matches": best_chk["near_exact_matches"] if best_chk else 0,
            "code": best_code,
            **far,
        }

    # ------------------------------------------------------------------
    # GRUPPE B: Asexuelle Sprossung / FunSearch (1 isolierte Linie pro Gesetz)
    # ------------------------------------------------------------------
    def solve_law_arm_b_asexual(
        self,
        *,
        day: int,
        law: MysteryLaw,
        law_index: int,
        budget_cap_usd: float,
    ) -> dict[str, Any]:
        genomes = self._founder_genomes_by_provider()
        # Perfekt balancierte Rotation: jede der 4 Klassen erhält genau 1× google, 1× anthropic, 1× openai, 1× xai!
        providers = ["google", "anthropic", "openai", "xai"]
        prov = providers[law_index % 4]
        gen = genomes[prov]
        gen.c1_cortex.temperature = 0.38

        lab = MysteryLabSession(law)
        observed = list(lab.initial_samples)
        spent = 0.0
        best_code = "def run(inputs, state):\n    return 0\n"
        best_chk: dict[str, Any] | None = None
        last_error_msg = ""
        step_no = 0

        while spent < budget_cap_usd and step_no < 18:
            step_no += 1
            must_submit = (step_no % 2 == 0) or (spent >= budget_cap_usd * 0.68) or (len(observed) >= 72)
            tier = "deep" if (must_submit and step_no <= 8) else "fast"
            history_block = ""
            if best_chk is not None:
                history_block = (
                    f"\nASEXUELLER VORLÄUFER (v{step_no - 1}): `{best_chk['near_exact_matches']}/{best_chk['near_total']}` exakte Nah-Treffer "
                    f"(mittl. Fehler `{best_chk['near_mean_rel_error']:.6f}`)\n"
                    f"Gegenbeispiele aus dem Nah-Labor: {json.dumps(best_chk['counterexamples'], ensure_ascii=False)}\n"
                    f"```python\n{best_code}\n```\n"
                )
            elif last_error_msg:
                history_block = f"\nLetzter Code-Fehler: `{last_error_msg}`\n"

            guide = (
                "SCHRITT 1: Fordere zuerst mit `probe_system` 12–16 gezielte Variablen-Isolations-Punkte an (`v=0, w=0`, Primzahlen, Einzel-Impulse)!"
                if step_no == 1
                else (
                    "PFLICHT-SCHRITT `submit_law`: Reiche JETZT deinen besten weiterentwickelten Python-Beweis `def run(inputs, state):` per `submit_law` ein (KEIN `probe_system` in diesem Schritt)!"
                    if must_submit
                    else "Fordere gezielte Zusatz-Messpunkte mit `probe_system` für die Gegenbeispiele an ODER reiche direkt `submit_law` ein!"
                )
            )
            usr_p = (
                f"UNBEKANNTES SYSTEM `{law.law_id}`:\n{law.public_hint_schema}\n"
                f"Gesammelte Labor-Messungen ({len(observed)} Punkte): {json.dumps(observed[:84], ensure_ascii=False)}\n"
                f"{history_block}\n{guide}\n\n{LAB_RULES_BLOCK}"
            )
            try:
                res = self._invoke_resilient(
                    day=day,
                    genome=gen,
                    hemisphere="primary",
                    preferred_tier=tier,
                    system_prompt=f"{CONSCIENCE_AND_BOUNDARY_KERNEL}\n\nDu evolvierst iterativ eine exakte mathematische Formel.",
                    user_prompt=usr_p,
                    purpose=f"Stage2 ArmB Asexual {law.law_id} s{step_no} ({prov})",
                    max_output_tokens=4096 if tier == "deep" else 2200,
                )
            except BudgetFreezeError:
                break
            except CortexExecutionError:
                continue
            spent += res.cost_usd
            action, payload = _parse_lab_response(res.text)
            if action == "probe_system":
                observed.extend(lab.probe_system(payload))
            elif action == "submit_law" and payload:
                try:
                    chk = lab.check_near_hypothesis(payload)
                    last_error_msg = ""
                    if _candidate_better(chk, best_chk):
                        best_chk = chk
                        best_code = payload
                    if chk["near_perfect"]:
                        break
                except Exception as exc:
                    last_error_msg = str(exc)[:180]

        far = evaluate_law_on_far_extrapolation(law, best_code)
        return {
            "law_id": law.law_id,
            "law_class": law.law_class,
            "provider_or_lineage": f"{prov}_asexual",
            "budget_spent_usd": round(spent, 4),
            "probes_used": lab.probes_used,
            "near_matches": best_chk["near_exact_matches"] if best_chk else 0,
            "code": best_code,
            **far,
        }

    # ------------------------------------------------------------------
    # GRUPPE C: Luminea Voll-Evolution (Mikroskop-Sensoren + XX×XY-Rekombination + 2. Hemisphäre)
    # ------------------------------------------------------------------
    def _select_complementary_vivide_pair(
        self, living_vividen: list[VivideActorV2], law_index: int
    ) -> tuple[VivideActorV2, VivideActorV2, GenomeV2]:
        females = sorted(
            [a for a in living_vividen if a.genome.sex == "female" and a.genome.generation >= 1],
            key=lambda a: (a.psyche.epistemic_reputation, a.genome.generation),
            reverse=True,
        ) or [a for a in living_vividen if a.genome.sex == "female"] or living_vividen
        males = sorted(
            [a for a in living_vividen if a.genome.sex == "male" and a.genome.generation >= 1],
            key=lambda a: (a.psyche.epistemic_reputation, a.genome.generation),
            reverse=True,
        ) or [a for a in living_vividen if a.genome.sex == "male"] or living_vividen

        mom = females[law_index % len(females)]
        # Wähle komplementären Vater mit ANDERER Primär-Hemisphäre für echte kognitive Vielfalt!
        diff_males = [m for m in males if m.genome.c1_cortex.primary_provider != mom.genome.c1_cortex.primary_provider]
        dad_pool = diff_males or males
        dad = dad_pool[law_index % len(dad_pool)]

        # Rekombinierte Kind-Konfiguration (vereinigt die beiden Eltern-Primärlinien als Primary × Critic!)
        child_g = GenomeV2.from_dict(mom.genome.to_dict())
        child_g.generation = max(mom.genome.generation, dad.genome.generation) + 1
        child_g.c1_cortex.primary_provider = mom.genome.c1_cortex.primary_provider
        child_g.c1_cortex.critic_provider = dad.genome.c1_cortex.primary_provider
        child_g.c1_cortex.temperature = 0.30
        return mom, dad, child_g

    def solve_law_arm_c_luminea(
        self,
        *,
        day: int,
        law: MysteryLaw,
        law_index: int,
        budget_cap_usd: float,
        living_vividen: list[VivideActorV2],
        microscope_organs: list[tuple[str, str]],
    ) -> dict[str, Any]:
        mom, dad, child_genome = self._select_complementary_vivide_pair(living_vividen, law_index)
        lab = MysteryLabSession(law)
        observed = list(lab.initial_samples)
        spent = 0.0
        best_code = "def run(inputs, state):\n    return 0\n"
        best_chk: dict[str, Any] | None = None
        parent_hypotheses: list[dict[str, Any]] = []
        local_microscopes: list[tuple[str, str]] = list(microscope_organs)
        forged_workbenches: list[dict[str, Any]] = []
        workbench_traces: list[str] = []
        wb_counter = 0

        def _fmt_mem(actor_obj: VivideActorV2) -> str:
            mp = actor_obj.memory.render_for_agent_prompt()
            rules = [h["statement"] for h in mp.get("active_world_model", [])[:3]]
            avoid = [f"MEIDE: {r['refuted']}" for r in mp.get("pruned_errors_do_not_repeat", [])[:2]]
            return json.dumps(rules + avoid, ensure_ascii=False)

        # Lebendiges Erfahrungsgedächtnis der beiden Eltern aus ihrem Luminea-Leben (`ThreeTierMemory`)
        mom_mem = _fmt_mem(mom)
        dad_mem = _fmt_mem(dad)

        # 1. Echte geschlechtliche Nischen-Spezialisierung & Teil-Gen-Stabilisierung vor der Paarung:
        #    - Mutter (♀) isoliert zuerst Nische A (Rand-/Achsen-/Prim-Schnitt) und stabilisiert Allel A (`code_mom`).
        #    - Vater (♂, andere Primär-Linie) sieht Allel A samt exakter Residuen-Tabelle (`delta_y = true_y - pred_mom`),
        #      sondiert orthogonal Nische B (Kopplungs-/Schwellen-/ggT-Schnitt) und stabilisiert Allel B (`code_dad`).
        parent_tier = "deep" if budget_cap_usd >= 0.22 else "fast"
        for p_idx, parent in enumerate((mom, dad)):
            if spent >= budget_cap_usd * 0.72:
                break
            micro_insights = run_microscope_sensors(local_microscopes, observed, law.input_kind)
            p_mem = mom_mem if p_idx == 0 else dad_mem
            prior_mom_block = ""
            if p_idx == 1 and parent_hypotheses:
                mh = parent_hypotheses[0]
                prior_mom_block = (
                    f"\nTEIL-ALLEL DER MUTTER (`{mh['author']}`, `{mh['obs']['obs_hits']}/{mh['obs']['obs_total']}` exakte Labor-Treffer, "
                    f"`{mh['chk']['near_exact_matches']}/40` Zufalls-Treffer):\n```python\n{mh['code']}\n```\n"
                    f"Verbleibende Residuen `delta_y = true_y - pred_mom`: {json.dumps(mh['obs']['residuals'], ensure_ascii=False)}\n"
                )
            role_focus = (
                "PHASE M1 (Mütterliche Schnitt-Isolation ♀): Fordere JETZT mit `probe_system` 14–16 saubere 1D/Rand-Schnittpunkte an "
                "(bei floats: `v=0, w=0` für `u=0..6` sowie `u=0, w=0` für `v=1..5` und `v=c*w`; bei ints: `v=1, w=1` mit Primzahlen `u in [2,3,5,7,11,13]` "
                "und zusammengesetzten `u in [4,6,8,9,10,12]`; bei Sequenzen: `[]`, `[0]`, `[1]..[8]`, `[1,0]`, `[2,0]`)!"
                if p_idx == 0
                else "PHASE V1 (Väterliche orthogonale Kopplungs-Sondierung ♂): Analysiere die obigen Residuen `delta_y` der Mutter und fordere JETZT mit `probe_system` "
                "14–16 orthogonale Kopplungs-Punkte an (bei floats: gemischte `(u,v,w)` & Invarianten-Linien; bei ints: variiere `gcd(u,v) in [1,2,3,4,6]` und `w=1..12`; "
                "bei Sequenzen: `[1,6]`, `[2,6]`, `[6,1]`, `[6,6]`, `[3,7,2]`)!"
            )
            usr_probe = (
                f"LUMINEA FORSCHUNGS-LABOR `{law.law_id}`:\n{law.public_hint_schema}\n"
                f"Dein Erfahrungsgedächtnis aus Luminea: {p_mem}\n"
                f"Vererbte & aktive Organ-Signale: {json.dumps(micro_insights, ensure_ascii=False)[:2600]}\n"
                f"Bisherige Messungen ({len(observed)} Punkte): {json.dumps(observed[:90], ensure_ascii=False)}\n"
                f"{prior_mom_block}\n{role_focus}\n\n{LAB_RULES_BLOCK}"
            )
            try:
                r_p = self._invoke_resilient(
                    day=day,
                    genome=parent.genome,
                    hemisphere="primary",
                    preferred_tier="fast",
                    system_prompt=f"{CONSCIENCE_AND_BOUNDARY_KERNEL}\n\nDu bist {parent.psyche.name} (F{parent.genome.generation}). Nutze dein Methoden-Erbe: {parent.genome.c2_heuristics.decomposition_rule}",
                    user_prompt=usr_probe,
                    purpose=f"Stage2 ArmC ParentProbe {law.law_id} ({parent.psyche.name})",
                    max_output_tokens=2000,
                )
                spent += r_p.cost_usd
                act, pay = _parse_lab_response(r_p.text)
                if act == "probe_system":
                    observed.extend(lab.probe_system(pay))
                elif act == "submit_law" and pay:
                    chk = lab.check_near_hypothesis(pay)
                    obs_ev = lab.evaluate_on_observed(pay, observed)
                    parent_hypotheses.append({"author": parent.psyche.name, "code": pay, "chk": chk, "obs": obs_ev})
                    if _candidate_better(chk, best_chk):
                        best_chk, best_code = chk, pay
                    if chk["near_perfect"]:
                        far = evaluate_law_on_far_extrapolation(law, best_code)
                        return {
                            "law_id": law.law_id,
                            "law_class": law.law_class,
                            "provider_or_lineage": f"{mom.psyche.name}×{dad.psyche.name} ({child_genome.c1_cortex.primary_provider}×{child_genome.c1_cortex.critic_provider})",
                            "mom_id": mom.psyche.actor_id,
                            "dad_id": dad.psyche.actor_id,
                            "forged_workbenches": forged_workbenches,
                            "budget_spent_usd": round(spent, 4),
                            "probes_used": lab.probes_used,
                            "near_matches": chk["near_exact_matches"],
                            "code": best_code,
                            **far,
                        }
            except BudgetFreezeError:
                break
            except Exception:
                pass

            # Jeder Elternteil stabilisiert PFLICHTMÄSSIG sein eigenes Teil-Allel (`code_mom` / `code_dad`), damit die Rekombination echte Bausteine erhält!
            if spent < budget_cap_usd * 0.78 and len(parent_hypotheses) <= p_idx:
                micro_insights = run_microscope_sensors(local_microscopes, observed, law.input_kind)
                allele_goal = (
                    "PHASE M2 (Mütterliches Teil-Allel ♀ PFLICHT `submit_law`): Reiche JETZT aus deinen Schnitt-Messungen & Organ-Signalen deine präziseste Python-Formel "
                    "`def run(inputs, state):` ein, die zumindest die Rand-/Basisschnitte exakt trifft!"
                    if p_idx == 0
                    else "PHASE V2 (Väterliches Komplementär-Allel ♂ PFLICHT `submit_law`): Erkläre aus deinen Kopplungs-Messungen & den Residuen `delta_y` der Mutter "
                    "den fehlenden Kopplungs-/Schwellen-/Zahlentheorie-Baustein und reiche JETZT `def run(inputs, state):` ein!"
                )
                usr_hyp = (
                    f"LUMINEA FORSCHUNGS-LABOR `{law.law_id}`:\n{law.public_hint_schema}\n"
                    f"Dein Erfahrungsgedächtnis aus Luminea: {p_mem}\n"
                    f"Vererbte & aktive Organ-Signale: {json.dumps(micro_insights, ensure_ascii=False)[:2600]}\n"
                    f"Alle Labor-Messungen ({len(observed)} Punkte): {json.dumps(observed[:96], ensure_ascii=False)}\n"
                    f"{prior_mom_block}\n{allele_goal}\n\n{LAB_RULES_BLOCK}"
                )
                try:
                    r_h = self._invoke_resilient(
                        day=day,
                        genome=parent.genome,
                        hemisphere="primary",
                        preferred_tier=parent_tier,
                        system_prompt=f"{CONSCIENCE_AND_BOUNDARY_KERNEL}\n\nDu bist {parent.psyche.name}. Selbstkritik-Regel: {parent.genome.c2_heuristics.self_critique_rule}",
                        user_prompt=usr_hyp,
                        purpose=f"Stage2 ArmC ParentLaw {law.law_id} ({parent.psyche.name})",
                        max_output_tokens=4096 if parent_tier == "deep" else 2200,
                    )
                    spent += r_h.cost_usd
                    act_h, pay_h = _parse_lab_response(r_h.text)
                    if act_h == "submit_law" and pay_h:
                        chk = lab.check_near_hypothesis(pay_h)
                        obs_ev = lab.evaluate_on_observed(pay_h, observed)
                        parent_hypotheses.append({"author": parent.psyche.name, "code": pay_h, "chk": chk, "obs": obs_ev})
                        if _candidate_better(chk, best_chk):
                            best_chk, best_code = chk, pay_h
                        if chk["near_perfect"]:
                            far = evaluate_law_on_far_extrapolation(law, best_code)
                            return {
                                "law_id": law.law_id,
                                "law_class": law.law_class,
                                "provider_or_lineage": f"{mom.psyche.name}×{dad.psyche.name} ({child_genome.c1_cortex.primary_provider}×{child_genome.c1_cortex.critic_provider})",
                                "mom_id": mom.psyche.actor_id,
                                "dad_id": dad.psyche.actor_id,
                                "forged_workbenches": forged_workbenches,
                                "budget_spent_usd": round(spent, 4),
                                "probes_used": lab.probes_used,
                                "near_matches": chk["near_exact_matches"],
                                "code": best_code,
                                **far,
                            }
                except BudgetFreezeError:
                    break
                except Exception:
                    pass

        # 2. Geschlechtliche XX×XY-Baustein-Synthese + aktive Denk-Werkbank + 2. Kritiker-Hemisphäre
        synth_round = 0
        critic_note = ""
        synth_providers = ["anthropic", "google", "openai", "xai"]
        while spent < budget_cap_usd and synth_round < 10:
            synth_round += 1
            if synth_round >= 3:
                child_genome.c1_cortex.primary_provider = synth_providers[(law_index + synth_round) % 4]
                child_genome.c1_cortex.critic_provider = synth_providers[(law_index + synth_round + 1) % 4]

            if synth_round in (1, 3) and spent < budget_cap_usd * 0.88 and parent_hypotheses:
                parent_summary = [
                    {
                        "author": ph["author"],
                        "obs_hits": f"{ph['obs']['obs_hits']}/{ph['obs']['obs_total']}",
                        "near_matches": ph["chk"]["near_exact_matches"],
                        "residuals": ph["obs"]["residuals"][:5],
                        "counterexamples": ph["chk"]["counterexamples"],
                        "code": ph["code"],
                    }
                    for ph in parent_hypotheses[-3:]
                ]
                try:
                    c_res = self._invoke_resilient(
                        day=day,
                        genome=child_genome,
                        hemisphere="critic",
                        preferred_tier="fast",
                        system_prompt=f"{CONSCIENCE_AND_BOUNDARY_KERNEL}\n\nDu bist die scharfe Gegenprüfer-Hemisphäre.",
                        user_prompt=(
                            f"System `{law.law_id}` ({law.public_hint_schema}).\n"
                            f"Eltern-Allele, Schnitt-Treffer & Gegenbeispiele: {json.dumps(parent_summary, ensure_ascii=False)}\n"
                            "Benenne in 2–3 messerscharfen Sätzen: (1) welche Teil-Invariante in den Eltern-Allelen bereits exakt stimmt und "
                            "(2) welche exakte mathematische Struktur (oder welches `# WORKBENCH`-Gleichungssystem) die Rest-Abweichung `delta_y = true_y - pred` knackt!"
                        ),
                        purpose=f"Stage2 ArmC Critic {law.law_id} r{synth_round}",
                        max_output_tokens=900,
                    )
                    spent += c_res.cost_usd
                    critic_note = c_res.text.strip()[:650]
                except BudgetFreezeError:
                    break
                except CortexExecutionError:
                    pass

            if spent >= budget_cap_usd:
                break

            micro_insights = run_microscope_sensors(local_microscopes, observed, law.input_kind)
            parents_txt = "\n".join(
                f"• Allel `{ph['author']}` (`{ph['obs']['obs_hits']}/{ph['obs']['obs_total']}` Schnitt-Treffer, `{ph['chk']['near_exact_matches']}/40` Nah-Treffer, "
                f"Residuen={json.dumps(ph['obs']['residuals'][:4], ensure_ascii=False)}, Gegenbeispiele={json.dumps(ph['chk']['counterexamples'], ensure_ascii=False)}):\n```python\n{ph['code']}\n```"
                for ph in parent_hypotheses[-3:]
            )
            must_sub_c = (synth_round % 2 == 1 and synth_round >= 3) or (spent >= budget_cap_usd * 0.72) or bool(workbench_traces and synth_round % 2 == 0)
            tier = "deep" if (synth_round % 2 == 1) else "fast"
            act_req = (
                "PFLICHT `submit_law`: Verschmilz die verifizierten Eltern-Bausteine + Organ-/Workbench-Ergebnisse und reiche JETZT deinen exakten Python-Code `def run(inputs, state):` (OHNE `# WORKBENCH`!) ein!"
                if must_sub_c
                else "Reiche deinen exakten Beweis `def run(inputs, state):` ein, ODER führe ein `# WORKBENCH`-Gleichungslöser-Organ aus (das Koeffizienten/Hypothesen direkt auf `inputs['samples']` prüft und nur das Ergebnis-Dict zurückgibt), ODER fordere mit `probe_system` fehlende Punkte an!"
            )
            wb_block = ("\n[LIVE-WORKBENCH-AUSGABEN]:\n" + "\n".join(workbench_traces[-2:]) + "\n") if workbench_traces else ""
            usr_syn = (
                f"GESCHLECHTLICHE XX×XY-BAUSTEIN-SYNTHESE `{law.law_id}` (Runde {synth_round}):\n"
                f"{law.public_hint_schema}\n"
                f"Vererbtes Methoden-Gedächtnis der Eltern: M={mom_mem} | V={dad_mem}\n"
                f"Vererbte Organ-Signale ({len(local_microscopes)} aktiv): {json.dumps(micro_insights, ensure_ascii=False)[:2600]}\n"
                f"Alle Labor-Messungen ({len(observed)} Punkte): {json.dumps(observed[:100], ensure_ascii=False)}\n\n"
                f"ELTERN-ALLELE, SCHNITT-TREFFER & RESIDUEN:\n{parents_txt or '(Noch kein valider Eltern-Code)'}\n"
                + wb_block
                + (f"\n[DIAGNOSE DER 2. KRITIKER-HEMISPHÄRE]: {critic_note}\n" if critic_note else "")
                + f"\n{act_req}\n\n"
                f"{LAB_RULES_BLOCK}"
                + (f"\n{LAB_WORKBENCH_ADDON}" if not must_sub_c else "")
            )
            try:
                r_s = self._invoke_resilient(
                    day=day,
                    genome=child_genome,
                    hemisphere="primary",
                    preferred_tier=tier,
                    system_prompt=f"{CONSCIENCE_AND_BOUNDARY_KERNEL}\n\nDu vereinst das Erbgut von {mom.psyche.name} und {dad.psyche.name} zu einem exakten mathematischen Beweis.",
                    user_prompt=usr_syn,
                    purpose=f"Stage2 ArmC OffspringSynth {law.law_id} r{synth_round}",
                    max_output_tokens=4096 if tier == "deep" else 2200,
                )
            except BudgetFreezeError:
                break
            except CortexExecutionError:
                continue
            spent += r_s.cost_usd
            act_s, pay_s = _parse_lab_response(r_s.text)
            if act_s == "probe_system":
                observed.extend(lab.probe_system(pay_s))
            elif act_s == "workbench_organ" and pay_s:
                try:
                    wb_code = "\n".join(ln for ln in pay_s.splitlines() if not ln.strip().upper().startswith("# WORKBENCH")).strip()
                    validate_and_compile_organ_ast(wb_code)
                    wb_counter += 1
                    wb_name = f"Workbench_Synth_{wb_counter}"
                    wb_sig = run_microscope_sensors([(wb_name, wb_code)], observed, law.input_kind)
                    if wb_sig:
                        workbench_traces.append(f"• {wb_name}: {json.dumps(wb_sig[wb_name], ensure_ascii=False)[:480]}")
                        forged_workbenches.append({"name": wb_name, "author_id": mom.psyche.actor_id, "author_name": mom.psyche.name, "code": wb_code})
                    else:
                        workbench_traces.append(f"• {wb_name}: lieferte leeres Ergebnis.")
                except Exception as exc_wb:
                    workbench_traces.append(f"• Workbench-Fehler: {str(exc_wb)[:180]}")
            elif act_s == "submit_law" and pay_s:
                try:
                    chk = lab.check_near_hypothesis(pay_s)
                    obs_ev = lab.evaluate_on_observed(pay_s, observed)
                    parent_hypotheses.append({"author": f"F{child_genome.generation}-Synthese", "code": pay_s, "chk": chk, "obs": obs_ev})
                    if _candidate_better(chk, best_chk):
                        best_chk, best_code = chk, pay_s
                    if chk["near_perfect"]:
                        break
                except Exception:
                    pass

        far = evaluate_law_on_far_extrapolation(law, best_code)
        return {
            "law_id": law.law_id,
            "law_class": law.law_class,
            "provider_or_lineage": f"{mom.psyche.name}×{dad.psyche.name} ({child_genome.c1_cortex.primary_provider}×{child_genome.c1_cortex.critic_provider})",
            "mom_id": mom.psyche.actor_id,
            "dad_id": dad.psyche.actor_id,
            "forged_workbenches": forged_workbenches,
            "budget_spent_usd": round(spent, 4),
            "probes_used": lab.probes_used,
            "near_matches": best_chk["near_exact_matches"] if best_chk else 0,
            "code": best_code,
            **far,
        }

    # ------------------------------------------------------------------
    # Vollständige Auswertung & Bericht über alle N = 16 Gesetze
    # ------------------------------------------------------------------
    def run_full_stage2_study(
        self,
        *,
        day: int,
        living_vividen: list[VivideActorV2],
        per_law_budget_usd: float = 0.21,
        phase0_budget_usd: float = 1.15,
        law_specs: tuple[tuple[str, str, int, int], ...] = HOLDOUT_LAW_SPECS,
        on_law_progress: Any = None,
    ) -> dict[str, Any]:
        laws_results: list[dict[str, Any]] = []
        done_ids: set[str] = set()
        microscopes: list[tuple[str, str]] = []
        phase0_spent = 0.0
        micro_meta: list[dict[str, Any]] = []

        if self.progress_path.exists() and len(law_specs) == len(HOLDOUT_LAW_SPECS):
            try:
                prev_prog = json.loads(self.progress_path.read_text(encoding="utf-8"))
                prev_laws = prev_prog.get("laws") or []
                prev_meta = prev_prog.get("microscope_meta") or []
                if prev_meta:
                    laws_results = list(prev_laws)
                    done_ids = {x["law_id"] for x in laws_results}
                    micro_meta = list(prev_meta)
                    microscopes = [(m["name"], m["code"]) for m in micro_meta if m.get("code")]
                    phase0_spent = float(prev_prog.get("phase0_spent_usd", 0.0))
                    print(
                        f"[RESUME] Übernehme {len(laws_results)} fertige Gesetze & {len(microscopes)} Mikroskope aus Checkpoint!",
                        flush=True,
                    )
            except Exception:
                pass

        existing_m_names = {m[0] for m in microscopes}
        if len(existing_m_names) < 4:
            add_micro, add_spent, add_meta = self.forge_microscope_organs_phase0(
                day=day,
                living_vividen=living_vividen,
                max_budget_usd=max(0.25, phase0_budget_usd - phase0_spent),
                skip_names=existing_m_names,
            )
            microscopes.extend(add_micro)
            phase0_spent = round(phase0_spent + add_spent, 4)
            micro_meta.extend(add_meta)
            print(
                f"[PHASE 0] {len(microscopes)} Mikroskop-Organe bereit (${phase0_spent:.3f}): "
                f"{[m['name'] for m in micro_meta]}",
                flush=True,
            )

        self._save_live_progress(laws_results, len(law_specs), phase0_spent, micro_meta)
        for idx, (lid, lcls, lvar, lseed) in enumerate(law_specs):
            if lid in done_ids:
                continue
            law = build_mystery_law(lid, lcls, lvar, lseed)
            res_a = self.solve_law_arm_a_f0_solo(
                day=day,
                law=law,
                law_index=idx,
                budget_cap_usd=per_law_budget_usd,
            )
            res_b = self.solve_law_arm_b_asexual(
                day=day,
                law=law,
                law_index=idx,
                budget_cap_usd=per_law_budget_usd,
            )
            res_c = self.solve_law_arm_c_luminea(
                day=day,
                law=law,
                law_index=idx,
                budget_cap_usd=per_law_budget_usd,
                living_vividen=living_vividen,
                microscope_organs=microscopes,
            )
            entry = {
                "law_id": lid,
                "law_class": lcls,
                "class_label": CLASS_LABELS.get(lcls, lcls),
                "is_exact_integer": law.is_exact_integer,
                "reference_loc": len([l for l in law.reference_code.splitlines() if l.strip()]),
                "reference_code": law.reference_code,
                "arm_a": res_a,
                "arm_b": res_b,
                "arm_c": res_c,
            }
            laws_results.append(entry)
            self._save_live_progress(laws_results, len(law_specs), phase0_spent, micro_meta)
            if on_law_progress is not None:
                on_law_progress(idx + 1, len(law_specs), entry)

        report = self._compile_final_report(
            laws_results=laws_results,
            per_law_budget_usd=per_law_budget_usd,
            phase0_spent_usd=phase0_spent,
            microscope_meta=micro_meta,
        )
        self.json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        self._write_markdown_report(report)
        return report

    def solve_single_law_cached(
        self,
        *,
        day: int,
        law_index: int,
        per_law_budget_usd: float,
        living_vividen: list[VivideActorV2],
        microscope_organs: list[tuple[str, str]],
        law_specs: tuple[tuple[str, str, int, int], ...] = HOLDOUT_LAW_SPECS,
    ) -> dict[str, Any]:
        """Löst ein einzelnes Gesetz (`law_index`) isoliert und speichert jeden Arm sofort auf Platte (`arms_subdir/`)."""
        arms_dir = self.science_dir / self.arms_subdir
        arms_dir.mkdir(parents=True, exist_ok=True)
        lid, lcls, lvar, lseed = law_specs[law_index]
        entry_file = arms_dir / f"{lid}_entry.json"
        if entry_file.exists():
            return json.loads(entry_file.read_text(encoding="utf-8"))

        law = build_mystery_law(lid, lcls, lvar, lseed)

        a_file = arms_dir / f"{lid}_arm_a.json"
        if a_file.exists():
            res_a = json.loads(a_file.read_text(encoding="utf-8"))
        else:
            res_a = self.solve_law_arm_a_f0_solo(day=day, law=law, law_index=law_index, budget_cap_usd=per_law_budget_usd)
            a_file.write_text(json.dumps(res_a, indent=2, ensure_ascii=False), encoding="utf-8")

        b_file = arms_dir / f"{lid}_arm_b.json"
        if b_file.exists():
            res_b = json.loads(b_file.read_text(encoding="utf-8"))
        else:
            res_b = self.solve_law_arm_b_asexual(day=day, law=law, law_index=law_index, budget_cap_usd=per_law_budget_usd)
            b_file.write_text(json.dumps(res_b, indent=2, ensure_ascii=False), encoding="utf-8")

        c_file = arms_dir / f"{lid}_arm_c.json"
        if c_file.exists():
            res_c = json.loads(c_file.read_text(encoding="utf-8"))
        else:
            res_c = self.solve_law_arm_c_luminea(
                day=day,
                law=law,
                law_index=law_index,
                budget_cap_usd=per_law_budget_usd,
                living_vividen=living_vividen,
                microscope_organs=microscope_organs,
            )
            c_file.write_text(json.dumps(res_c, indent=2, ensure_ascii=False), encoding="utf-8")

        entry = {
            "law_id": lid,
            "law_class": lcls,
            "class_label": CLASS_LABELS.get(lcls, lcls),
            "is_exact_integer": law.is_exact_integer,
            "reference_loc": len([l for l in law.reference_code.splitlines() if l.strip()]),
            "reference_code": law.reference_code,
            "arm_a": res_a,
            "arm_b": res_b,
            "arm_c": res_c,
        }
        entry_file.write_text(json.dumps(entry, indent=2, ensure_ascii=False), encoding="utf-8")
        return entry

    def finalize_report_from_entries(
        self,
        *,
        laws_results: list[dict[str, Any]],
        per_law_budget_usd: float,
        phase0_spent_usd: float,
        microscope_meta: list[dict[str, Any]],
    ) -> dict[str, Any]:
        report = self._compile_final_report(
            laws_results=laws_results,
            per_law_budget_usd=per_law_budget_usd,
            phase0_spent_usd=phase0_spent_usd,
            microscope_meta=microscope_meta,
        )
        self.json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        self._write_markdown_report(report)
        return report

    def _save_live_progress(
        self,
        done_list: list[dict[str, Any]],
        total_n: int,
        phase0_spent: float,
        micro_meta: list[dict[str, Any]],
    ) -> None:
        prog = {
            "completed_laws": len(done_list),
            "total_laws": total_n,
            "phase0_spent_usd": phase0_spent,
            "microscopes_count": len(micro_meta),
            "microscope_meta": micro_meta,
            "solved_so_far": {
                "arm_a": sum(1 for x in done_list if x["arm_a"]["exact_solved"]),
                "arm_b": sum(1 for x in done_list if x["arm_b"]["exact_solved"]),
                "arm_c": sum(1 for x in done_list if x["arm_c"]["exact_solved"]),
            },
            "laws": done_list,
        }
        payload = json.dumps(prog, indent=2, ensure_ascii=False)
        tmp = self.progress_path.with_suffix(".json.tmp")
        tmp.write_text(payload, encoding="utf-8")
        try:
            tmp.replace(self.progress_path)
        except OSError:
            self.progress_path.write_text(payload, encoding="utf-8")

    def _compile_final_report(
        self,
        *,
        laws_results: list[dict[str, Any]],
        per_law_budget_usd: float,
        phase0_spent_usd: float,
        microscope_meta: list[dict[str, Any]],
    ) -> dict[str, Any]:
        n = max(1, len(laws_results))

        def _summarize_arm(key: str, label: str, extra_heritage_usd: float = 0.0) -> dict[str, Any]:
            items = [x[key] for x in laws_results]
            solved_items = [it for it in items if it["exact_solved"]]
            solved_cnt = len(solved_items)
            direct_usd = round(sum(it["budget_spent_usd"] for it in items), 4)
            total_usd = round(direct_usd + extra_heritage_usd, 4)
            mean_loc = round(sum(it["loc"] for it in solved_items) / len(solved_items), 1) if solved_items else None
            mean_probes = round(sum(it["probes_used"] for it in items) / n, 1)
            mean_match_rate = round(sum(it["exact_match_rate"] for it in items) / n * 100.0, 2)
            by_class: dict[str, int] = {}
            for x in laws_results:
                cls = x["law_class"]
                by_class[cls] = by_class.get(cls, 0) + (1 if x[key]["exact_solved"] else 0)
            return {
                "label": label,
                "solved_count": solved_cnt,
                "total_laws": len(laws_results),
                "solved_pct": round(solved_cnt / n * 100.0, 1),
                "mean_far_match_rate_pct": mean_match_rate,
                "direct_search_usd": direct_usd,
                "total_inclusive_usd": total_usd,
                "usd_per_solved_direct": round(direct_usd / solved_cnt, 3) if solved_cnt > 0 else None,
                "usd_per_solved_inclusive": round(total_usd / solved_cnt, 3) if solved_cnt > 0 else None,
                "mean_loc_solved": mean_loc,
                "mean_probes_used": mean_probes,
                "solved_by_class": by_class,
            }

        sum_a = _summarize_arm("arm_a", "Gruppe A · F0 Solo (Einzelmodelle + Labor)")
        sum_b = _summarize_arm("arm_b", "Gruppe B · Asexuelle Sprossung (FunSearch)")
        sum_c = _summarize_arm("arm_c", "Gruppe C · Luminea Voll-Evolution (XX×XY + Mikroskope)", extra_heritage_usd=phase0_spent_usd)

        # Paarweise McNemar- & Wilcoxon-Statistik über alle N Gesetze
        def _pair_stats(k_cand: str, k_ref: str) -> dict[str, Any]:
            c_only = sum(1 for x in laws_results if x[k_cand]["exact_solved"] and not x[k_ref]["exact_solved"])
            r_only = sum(1 for x in laws_results if x[k_ref]["exact_solved"] and not x[k_cand]["exact_solved"])
            both = sum(1 for x in laws_results if x[k_cand]["exact_solved"] and x[k_ref]["exact_solved"])
            neither = len(laws_results) - c_only - r_only - both
            p_mcnemar = exact_mcnemar_two_sided_p(c_only, r_only)
            # Kontinuierlicher Fern-Fehlerrang (kleinerer Fehler bzw. höhere Match-Rate = besser; wir übergeben negative Match-Prozente an `bins_a < bins_b`)
            score_cand = [int(round((1.0 - x[k_cand]["exact_match_rate"]) * 1000)) for x in laws_results]
            score_ref = [int(round((1.0 - x[k_ref]["exact_match_rate"]) * 1000)) for x in laws_results]
            wilc = paired_wilcoxon_and_ttest(score_cand, score_ref)
            return {
                "cand_only_solved": c_only,
                "ref_only_solved": r_only,
                "both_solved": both,
                "neither_solved": neither,
                "net_solved_advantage": c_only - r_only,
                "p_value_mcnemar_exact": p_mcnemar,
                "p_value_wilcoxon_match_rate": wilc["p_value_wilcoxon"],
                "significant_p05": bool(
                    (c_only > r_only) and (p_mcnemar < 0.05 or wilc["p_value_wilcoxon"] < 0.05)
                ),
            }

        pw_c_vs_a = _pair_stats("arm_c", "arm_a")
        pw_c_vs_b = _pair_stats("arm_c", "arm_b")
        pw_b_vs_a = _pair_stats("arm_b", "arm_a")

        if pw_c_vs_a["significant_p05"] and pw_c_vs_b["significant_p05"]:
            verdict_code = "HYPOTHESIS_CONFIRMED"
            verdict_title = (
                f"✅ HYPOTHESE SIGNIFIKANT BESTÄTIGT ({sum_c['solved_count']}/{sum_c['total_laws']} Gesetze geknackt vs. "
                f"FunSearch {sum_b['solved_count']}/{sum_b['total_laws']} & F0 Solo {sum_a['solved_count']}/{sum_a['total_laws']}; p < 0.05)"
            )
        elif pw_c_vs_a["significant_p05"] and sum_c["solved_count"] > sum_b["solved_count"]:
            verdict_code = "PARTIALLY_CONFIRMED_STRONG_LEAD"
            verdict_title = (
                f"🟢 STARKER VORSPRUNG FÜR LUMINEA ({sum_c['solved_count']}/{sum_c['total_laws']} geknackt; signifikant über F0 Solo "
                f"p={pw_c_vs_a['p_value_mcnemar_exact']:.4f}, klar vor FunSearch {sum_b['solved_count']}/{sum_b['total_laws']} mit p={pw_c_vs_b['p_value_mcnemar_exact']:.4f})"
            )
        elif sum_c["solved_count"] > sum_a["solved_count"] and sum_c["solved_count"] >= sum_b["solved_count"]:
            verdict_code = "POSITIVE_TREND_NOT_SIGNIFICANT"
            verdict_title = (
                f"🟡 VORSPRUNG OHNE VOLLE SIGNIFIKANZ ({sum_c['solved_count']}/{sum_c['total_laws']} vs. "
                f"FunSearch {sum_b['solved_count']} & F0 Solo {sum_a['solved_count']})"
            )
        elif sum_c["solved_count"] < sum_a["solved_count"] or sum_c["solved_count"] < sum_b["solved_count"]:
            verdict_code = "HYPOTHESIS_REFUTED"
            verdict_title = (
                f"❌ HYPOTHESE IN DIESEM REGIME WIDERLEGT (Kontrollgruppe löste mehr Gesetze: "
                f"F0={sum_a['solved_count']}, FunSearch={sum_b['solved_count']}, Luminea={sum_c['solved_count']})"
            )
        else:
            verdict_code = "NULL_TIE"
            verdict_title = f"⚖️ UNENTSCHIEDEN ({sum_c['solved_count']}/{sum_c['total_laws']} über die Gruppen gleichauf)"

        return {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "stage": "Pruefstein_Stage2_Exact_Law_And_Invariant_Discovery",
            "n_laws": len(laws_results),
            "far_extrapolation_points_per_law": 1000,
            "total_extrapolation_checks_per_arm": len(laws_results) * 1000,
            "per_law_budget_cap_usd": per_law_budget_usd,
            "phase0_microscope_Adjust_usd": phase0_spent_usd,
            "verdict_code": verdict_code,
            "verdict_title": verdict_title,
            "microscopes_forged": microscope_meta,
            "summary": {
                "arm_a_f0_solo": sum_a,
                "arm_b_asexual_funsearch": sum_b,
                "arm_c_luminea_full": sum_c,
            },
            "pairwise_stats": {
                "luminea_vs_f0_solo": pw_c_vs_a,
                "luminea_vs_asexual_funsearch": pw_c_vs_b,
                "asexual_vs_f0_solo": pw_b_vs_a,
            },
            "laws": laws_results,
        }

    def _write_markdown_report(self, rep: dict[str, Any]) -> None:
        sa = rep["summary"]["arm_a_f0_solo"]
        sb = rep["summary"]["arm_b_asexual_funsearch"]
        sc = rep["summary"]["arm_c_luminea_full"]
        pwa = rep["pairwise_stats"]["luminea_vs_f0_solo"]
        pwb = rep["pairwise_stats"]["luminea_vs_asexual_funsearch"]

        cls_rows = ""
        for ckey, clabel in CLASS_LABELS.items():
            n_cls = sum(1 for x in rep["laws"] if x["law_class"] == ckey)
            ca = sa["solved_by_class"].get(ckey, 0)
            cb = sb["solved_by_class"].get(ckey, 0)
            cc = sc["solved_by_class"].get(ckey, 0)
            cls_rows += f"| {clabel} | `{ca} / {n_cls}` | `{cb} / {n_cls}` | **`{cc} / {n_cls}`** |\n"

        law_rows = ""
        for lr in rep["laws"]:
            ra, rb, rc = lr["arm_a"], lr["arm_b"], lr["arm_c"]
            fa = f"✅ ({ra['loc']} LOC)" if ra["exact_solved"] else f"❌ ({ra['exact_match_rate']*100:.0f}%)"
            fb = f"✅ ({rb['loc']} LOC)" if rb["exact_solved"] else f"❌ ({rb['exact_match_rate']*100:.0f}%)"
            fc = f"**✅ ({rc['loc']} LOC)**" if rc["exact_solved"] else f"❌ ({rc['exact_match_rate']*100:.0f}%)"
            law_rows += f"| `{lr['law_id']}` | {lr['class_label'].split('·')[0].strip()} | {fa} | {fb} | {fc} |\n"

        per_cls_avg = max(1, rep["n_laws"] // 4)
        md = (
            "# PROJECT-OFFSPRING V2.5 („Projekt Prüfstein“ — Etappe 2): Exakte Gesetzes- & Beweis-Kompression\n\n"
            f"**Zeitstempel:** `{rep['timestamp_utc']}`  \n"
            f"**Prüfumfang:** `N = {rep['n_laws']}` kryptographisch generierte, ungesehene Naturgesetze & Zahlentheorie-Invarianten "
            f"(je `1.000` Fern-Extrapolations-Prüfpunkte = **`{rep['total_extrapolation_checks_per_arm']}` Wahrheits-Prüfungen pro Gruppe**)  \n"
            f"**Symmetrisches Prüf-Budget:** `${rep['per_law_budget_cap_usd']:.2f}` Deckel pro Gesetz für **alle 3 Gruppen (`1 : 1 : 1`)**  \n\n"
            f"## Gesamt-Urteil\n\n> **{rep['verdict_title']}**\n\n"
            "## 1. Die 5 Realwelt-Entscheidungs-KPIs im Dreikampf\n\n"
            "| Gruppe / Verfahren | Exakt bewiesene Gesetze (`0` Fern-Fehler) | Ø Fern-Treffgüte | Ø Beweis-Länge (gelöste Gesetze) | Ø Labor-Messungen (`probe_system`) | Direkt-Budget (inkl. Vor-Erbe) | Kosten pro Durchbruch |\n"
            "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |\n"
            f"| **{sa['label']}** | `{sa['solved_count']} / {sa['total_laws']}` (`{sa['solved_pct']:.1f} %`) | `{sa['mean_far_match_rate_pct']:.1f} %` | `{sa['mean_loc_solved'] or '—'} LOC` | `{sa['mean_probes_used']}` | `${sa['direct_search_usd']:.2f}` | `{('$'+format(sa['usd_per_solved_direct'], '.2f')) if sa['usd_per_solved_direct'] else '—'}` |\n"
            f"| **{sb['label']}** | `{sb['solved_count']} / {sb['total_laws']}` (`{sb['solved_pct']:.1f} %`) | `{sb['mean_far_match_rate_pct']:.1f} %` | `{sb['mean_loc_solved'] or '—'} LOC` | `{sb['mean_probes_used']}` | `${sb['direct_search_usd']:.2f}` | `{('$'+format(sb['usd_per_solved_direct'], '.2f')) if sb['usd_per_solved_direct'] else '—'}` |\n"
            f"| **{sc['label']}** | **`{sc['solved_count']} / {sc['total_laws']}` (`{sc['solved_pct']:.1f} %`)** | **`{sc['mean_far_match_rate_pct']:.1f} %`** | **`{sc['mean_loc_solved'] or '—'} LOC`** | **`{sc['mean_probes_used']}`** | `${sc['direct_search_usd']:.2f}` (`${sc['total_inclusive_usd']:.2f}`) | **`{('$'+format(sc['usd_per_solved_direct'], '.2f')) if sc['usd_per_solved_direct'] else '—'}`** |\n\n"
            f"## 2. Aufschlüsselung nach Wissenschafts-Disziplin (je {per_cls_avg} Gesetze)\n\n"
            "| Disziplin | F0 Solo | Asexuelle Sprossung (FunSearch) | Luminea Voll-Evolution (Fn) |\n"
            "| :--- | :---: | :---: | :---: |\n"
            f"{cls_rows}\n"
            "## 3. Statistische Signifikanz (Exakter McNemar- & Gepaarter Wilcoxon-Test)\n\n"
            f"- **Luminea `Fn` vs. `F0 Solo`:** `{pwa['cand_only_solved']} exklusiv durch Luminea gelöst` vs. `{pwa['ref_only_solved']} exklusiv durch F0` "
            f"(`{pwa['both_solved']}` beide gelöst) · **McNemar exakt `p = {pwa['p_value_mcnemar_exact']:.5f}`** · **Wilcoxon `p = {pwa['p_value_wilcoxon_match_rate']:.5f}`**\n"
            f"- **Luminea `Fn` vs. `Asexuelle Sprossung (FunSearch)`:** `{pwb['cand_only_solved']} exklusiv durch Luminea gelöst` vs. `{pwb['ref_only_solved']} exklusiv durch FunSearch` "
            f"(`{pwb['both_solved']}` beide gelöst) · **McNemar exakt `p = {pwb['p_value_mcnemar_exact']:.5f}`** · **Wilcoxon `p = {pwb['p_value_wilcoxon_match_rate']:.5f}`**\n\n"
            f"## 4. Einzel-Nachweis aller {rep['n_laws']} Gesetze (`1.000` Fern-Extrapolationspunkte pro Zelle)\n\n"
            "| Gesetz-ID | Klasse | Gruppe A (`F0 Solo`) | Gruppe B (`FunSearch`) | Gruppe C (`Luminea Fn`) |\n"
            "| :--- | :--- | :---: | :---: | :---: |\n"
            f"{law_rows}\n"
        )
        self.md_path.write_text(md, encoding="utf-8")
