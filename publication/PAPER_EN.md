# Heterogeneous Multi-LLM Residual Decomposition and Reusable Code Tools for Extrapolative Symbolic Law Discovery: An Exploratory Benchmark and Methodological Audit

**Author:** Martin Schweizer  
Independent AI Research (`luminea-research.org`), Munich, Germany  

**Date:** December 3, 2026 · *Exploratory Preprint*

---

## Abstract

Evaluating whether multi-agent large language model (LLM) pipelines discover genuine mathematical relationships rather than recalling memorized formulas or overfitting local samples requires benchmarks immune to pre-training contamination. We introduce *Prüfstein*, an active-probing symbolic law discovery benchmark in which solvers query synthetic multi-variable and stateful systems inside a small near-field domain (`[0, 25]` for floats, `[1, 30]` for integers, length `1..10` for sequences) and submit an executable Python function evaluated once across 1,000 unseen far-field points (`[30, 320]`, `[150, 3200]`, or length `13..20`). Using eight frozen commercial LLM endpoints across four providers (Google Gemini, Anthropic Claude, OpenAI GPT, and xAI Grok), we conducted an exploratory comparison of three pipelines across $N = 52$ blind laws ($k = 1$ run per cell) in three sequential batches under matched nominal per-task API cost ceilings: (A) a multi-restart single-model pool, (B) a single-lineage iterative mutation loop (*FunSearch*-style), and (C) a multi-component pipeline combining two-provider sequential residual decomposition, a brief critique prompt, and reusable Python diagnostic scripts.

On the primary endpoint—exact far-field law recovery—Group C solved 17/52 laws (32.7%, 95% Wilson CI `[21.5%, 46.2%]`) compared to 13/52 (25.0%, `[15.2%, 38.2%]`) for Group A (5:1 discordant pairs, two-sided exact McNemar $p = 0.2188$) and 13/52 (25.0% recorded; 14/52 = 26.9% `[16.8%, 40.3%]` after correcting a Wave-1 sandbox `range` limit) for Group B. This directional difference is not statistically significant. Auditing actual expenditure and secondary metrics exposes three methodological findings relevant to agentic benchmark design: (1) Group B's 18-step turn limit terminated runs before reaching the nominal cost ceiling, spending only 0.60× of Group A's direct API cost while matching its discovery rate—making Group B the most cost-efficient arm per unit of direct spend; (2) Group C's lower overall probe count (62.9 vs. 109.4 queries/law) is primarily a budget-cutoff artifact on failed tasks (72.2 vs. 128.2 queries), because multi-stage LLM calls consume roughly 70% of the per-task cap upfront, whereas on solved laws Group B used the fewest queries (23.7 vs. 43.6 for C and 53.1 for A); and (3) including prior tool-generation compute raises Group C's cumulative expenditure from 0.97× (direct) to 1.25× of Group A. Because Group C bundled multiple mechanisms without isolated ablations and underwent pipeline edits between batches, causal attribution remains open. We report complete per-class results, all 20 generator sub-templates, prompt structures, and pre-registration requirements for confirmatory testing.

---

## 1. Introduction

Recent work on LLM-guided program search demonstrates that pairing code-generating models with automated evaluators can discover effective heuristics and mathematical constructions. Most existing systems mutate a single candidate program iteratively (*asexual* refinement). A natural engineering question is whether decomposing an unknown system across heterogeneous model families—where a first model fits a restricted boundary slice, a second model from a different provider fits the remaining numerical residuals, and reusable Python diagnostic scripts summarize domain properties—improves exact symbolic discovery under a fixed per-problem compute budget.

This paper reports an exploratory empirical study originally motivated by biological analogies (multi-parent recombination and inherited sensory tools inside a sandbox internally code-named *Luminea*), stripped here to its actual algorithmic mechanics. Importantly, all underlying LLMs were commercial black-box APIs with frozen weights, all environments were deterministic Python simulations without physical-world sensors, and what was initially conceived as two-parent recombination is algorithmically a two-stage residual-fitting pipeline (analogous to functional boosting) combined with a small library of pre-generated Python analysis scripts.

Our contributions are twofold:
1. **The *Prüfstein* Extrapolation-Cliff Benchmark:** A contamination-free testbed of 20 parameterized synthetic continuous, number-theoretic, stateful, and compositional law templates where active near-field experimentation (`probe_system`) is separated from single-shot far-field verification across 1,000 points far outside the sampling box.
2. **An Exploratory 52-Law Comparison and Methodological Audit:** Transparent reporting of a non-significant primary discovery difference (32.7% vs. 25.0%, $p = 0.219$), alongside quantitative audits showing how step caps vs. cost caps distort cross-arm efficiency, how fixed per-task budgets create illusory probe-efficiency significance ($p < 10^{-6}$ driven by earlier budget exhaustion on failed runs), and how floor effects on hard law classes reduce statistical power.

---

## 2. Related Work

**Evolutionary Program Search and LLM Crossover.** *ELM* (Lehman et al., 2022) and *FunSearch* (Romera-Paredes et al., 2024) established evolutionary mutation of executable programs via LLMs, extended to heuristic co-evolution in *EoH* (Liu et al., 2024), reward design in *Eureka* (Ma et al., 2024), algorithmic discovery in *AlphaEvolve* (Novikov et al., 2025), and self-modifying coding agents in the *Darwin Gödel Machine* (Zhang et al., 2025). Multi-parent variation via language models has been studied in *Language Model Crossover (LMX)* (Meyerson et al., 2023) and *EvoPrompt* (Guo et al., 2024). Unlike *LMX*, which crosses independent parent candidates directly, our Group C pipeline passes explicit residuals $\delta y = y - f_1(x)$ from Model 1 to Model 2, placing it closer to sequential residual fitting and heterogeneous multi-agent debate or *Mixture-of-Agents* architectures (Du et al., 2023; Wang et al., 2024).

**Reusable Code Tool Libraries.** Accumulating LLM-authored Python functions for reuse across tasks builds directly on *Voyager*'s skill library (Wang et al., 2023) and *LLMs as Tool Makers (LATM)* (Cai et al., 2023).

**Symbolic Regression Benchmarks and Contamination Prevention.** Classical evolutionary symbolic regression such as *PySR* (Cranmer, 2023), standardized suites like *SRBench* (La Cava et al., 2021), physics-inspired *AI Feynman* (Udrescu & Tegmark, 2020), and LLM-driven equation discovery (*LLM-SR*, Shojaee et al., 2025a) demonstrate strong symbolic recovery, while *AlphaGeometry* (Trinh et al., 2024) relies on synthetic symbolic verifiers. Because LLMs frequently memorize canonical physics equations, recent benchmarks such as *LLM-SRBench* (Shojaee et al., 2025b) introduce transformed synthetic equations to resist recall. *Prüfstein* complements passive static-dataset benchmarks by requiring **active near-field query selection** (`probe_system`) combined with discrete number-theoretic and hidden-state automaton classes evaluated across a strict 1,000-point extrapolation cliff.

---

## 3. Benchmark Design: Preliminary Packing Test and *Prüfstein* Law Classes

### 3.1 Preliminary Test: Online 3D Vector Bin Packing (Null Result)
Before testing symbolic law discovery, we evaluated heuristics on online 3D coupled vector bin packing across $N = 30$ synthetic streams of 120 sequential items (`engine/pruefstein_v1.py`). Each item carried three resource demands $(r_0, r_1, r_2)$ plus a cyclic load phase $\phi \in [0, 1)$, incurring a non-linear co-phase interference surcharge ($\propto \cos^2(\pi \Delta\phi)$) when co-phased burst items shared a server container. Group C's best 36-line Python heuristic averaged 41.13 containers per stream versus 41.30 for *First-Fit*, 41.33 for *Best-Fit L2*, 41.37 for *Best-Fit L1*, Group A, and Group B, and 42.10 for the *Dot-Product* multi-resource heuristic of Panigrahy et al. (2011) (hindsight lower bound: 40.93). With only 0.4% separation from *First-Fit* and paired Wilcoxon $p = 0.414$, this experiment yielded a clear **null result** due to tight geometric ceiling saturation (< 1% headroom), motivating the shift to exact symbolic law discovery.

### 3.2 The *Prüfstein* Symbolic Law Benchmark: Classes I–IV and Extrapolation Cliff
Each symbolic discovery task is a deterministic Python oracle generated from standard pseudo-random integer seed intervals (`random.Random(seed)`) strictly disjoint across practice tasks (`700,001–700,006`), sandbox auxiliary tasks (`300,000–499,999`), and the three blind test batches (`950,001–950,016` for Batch 1, `960,001–960,020` for Batch 2, and `970,001–970,016` for Batch 3). Variable names are restricted to anonymous keys (`u, v, w` or `seq`). Four classes of laws are generated, each comprising 5 parameterized sub-templates (all 20 exact equations and parameter sets are listed in Appendix B):

1. **Class I — Continuous Nonlinear & Rational Laws (`uvw_float`):** Smooth combinations of radicals, rational denominators, logarithms, and cosine phase terms; near-field lab box $u, v, w \in [0.0, 25.0]$, far-field test box $u \in [45, 320],\; v \in [35, 300],\; w \in [30, 280]$ (e.g., Template `I.1`: $y = a\sqrt{u^2 + bv^2} + \frac{cw^2}{u + d}$).
2. **Class II — Discrete Number-Theoretic Laws (`uvw_int`):** Exact integer combinations of $\gcd$, $\operatorname{lcm}$, divisor count $\tau(n)$, prime factor multiplicity $\Omega(n)$, distinct prime count $\omega(n)$, prime-factor sum $\operatorname{sopfr}(n)$, Euler's $\varphi(n)$, and modulo residues; near-field lab box $\{1, \dots, 30\}^3$, far-field test box $\{150, \dots, 3200\}^3$ (e.g., Template `II.0`: $y = a\gcd(u,v)^2 + b\tau(u)w + c(v \bmod p)$).
3. **Class III — Stateful Sequence Automata (`seq_int` / `seq_float`):** Hidden-state recurrences with threshold branching, polarity flips, damped second-order dynamics, or modular carry updates over input lists `seq`; near-field length $1 \dots 10$, far-field length $13 \dots 20$ with wider amplitude (e.g., Template `III.0`: $s_0 = 0;\; s_t = a s_{t-1} + b(x_t - \theta)^2$ if $x_t > \theta$ else $s_{t-1} + c x_t$).
4. **Class IV — Two-Stage Compositional Laws (`uvw_float` / `uvw_int` / `seq_u_int`):** Hierarchical functions $y = G(I_1, I_2)$ coupling two intermediate invariants (e.g., Template `IV.0`: $z = u^2 + av^2,\; q = v - cw,\; y = \frac{bz}{1 + q^2} + dq$).

**Interaction Protocol, Pass Criterion, and Curve-Fitting Check.** Each run starts with 14 near-field samples. Solvers may query batches of up to 16 custom near-field points per `probe_system` call and test candidate Python functions (`def run(inputs, state):`) against a fixed 40-point near-field validation set (returning hit count and up to 3 counterexamples). Candidates execute inside an AST-restricted wrapper (`validate_and_compile_organ_ast`, blocking `import`, I/O, and `_dunder` names, and bounding loop steps to 20,000; note that Python AST filters prevent accidental infinite loops or imports during benchmarking, not adversarial sandbox escapes). After termination, the best near-field candidate is evaluated **once** on 1,000 unseen far-field points: integer laws require 1,000/1,000 exact integer matches; continuous laws require maximum normalized relative error $\max_i |\hat{y}_i - y_i| / \max(1, |y_i|) < 10^{-4}$ across all 1,000 points. To verify empirically that local polynomial curve-fitting fails this cliff, fitting 20-term multivariate cubic polynomials via ordinary least squares to all 54 near-field points (`14` initial + `40` validation) across all 21 continuous `uvw_float` holdout laws solved **0/21 laws (0.0%)**, diverging on the 1,000-point far-field set with a minimum max-relative error of $20.9\times$ (median $610.4\times$).

---

## 4. Compared Solver Pipelines and Experimental Protocol

![Figure 1: Experimental Setup and Extrapolation Cliff](figures/fig1_setup_and_cliff_en.svg)

All three arms shared the same eight frozen LLM endpoints across four providers, split into higher-cost reasoning ("deep") and lower-cost ("fast") tiers: Google (`gemini-3.1-pro-preview` / `gemini-3-flash-preview`), Anthropic (`claude-sonnet-4-6` / `claude-haiku-4-5-20251001`), OpenAI (`gpt-5.2` / `gpt-5-mini`), and xAI (`grok-4.20-0309-reasoning` / `grok-4.20-0309-non-reasoning`). Each law ran in an isolated OS subprocess (`k = 1` single run per `(law, arm)` cell; sampling temperatures $0.25\text{–}0.48$).

- **Group A (`Solo Multi-Restart Pool`):** Runs repeated independent 3-step sessions (2 `fast` `probe_system` calls + 1 `deep` `submit_law` call), rotating across all four providers until achieving 40/40 near-field hits or exhausting the nominal per-law cost cap. No code or state is carried across restarts.
- **Group B (`Single-Lineage Iterative Mutation`):** A budget-scaled, single-lineage adaptation of *FunSearch* (not full multi-island *FunSearch* over thousands of evaluations). One assigned provider per law (`law_index mod 4`) alternates up to 18 steps between `probe_system` and `submit_law` using its best prior code and counterexamples. Because `submit_law` switched from `deep` to `fast` calls after Step 8, Group B frequently reached its 18-step limit before exhausting the nominal cost ceiling—spending only **0.60× of Group A's direct API cost** overall.
- **Group C (`Heterogeneous Multi-LLM Residual Pipeline + Tool Library`):** Combines four elements: (1) **Pre-built Python Diagnostic Scripts** run automatically on observed samples (3 scripts in Batch 1; 4 domain scripts in Batch 2; plus up to 3 polynomial Gauss–Jordan elimination scripts in Batch 3); (2) **Stage-1 Slice Fitting** by Provider $p_1$ (`fast` probe + `deep` candidate $f_1$); (3) **Stage-2 Residual Fitting** by Provider $p_2 \neq p_1$ on the exact residual table $\delta y_i = y_i - f_1(x_i)$ ($f_2$); and (4) **Stage-3 Critique & Synthesis** (`fast` critique prompt + alternating `deep`/`fast` synthesis loop, with optional `# WORKBENCH` script execution in Batch 3).

**Total Expenditure Accounting and Sequential Modifications.** Group C drew its agent parameter pairings and (in Batch 3) polynomial solver scripts from a persistent multi-agent sandbox (*Luminea*, which previously ran 98 ticks on an unrelated 2D wave task, initial script generation on the 6 practice laws, and 12 ticks `Ticks 99–110` on disjoint auxiliary seeds `300,000–499,999` before Batch 3). Normalized to Group A's direct search expenditure (`1.00×`), Group C spent **0.97× in direct per-law search**, but **1.25× in total expenditure once initial and `Ticks 99–110` tool-generation compute are included**—an unamortized prior investment not granted to Groups A or B. Furthermore, batches ran chronologically in the order **Batch 1 (`1.00×` base cap, $N=16$) $\to$ Batch 2 (`1.67×` base cap, $N=20$) $\to$ Batch 3 (`1.33×` base cap, $N=16$)**, with pipeline updates between batches (expanding Group A from 2 to 3 steps before Batch 2, progressively adding components to Group C, and raising `_safe_range` from 1,024 to 10,000 across all arms after Wave 1 of Batch 3) and without external pre-registration.

---

## 5. Empirical Results and Methodological Artifact Audits

### 5.1 Batch-Level and Per-Class Exact Discovery Results ($N = 52$)

Table 1 reports all three batches in chronological order with 95% Wilson binomial confidence intervals; Table 2 provides the complete breakdown across Law Classes I–IV.

| Batch (Chronological Order) | Laws ($N$) | Nominal Cap | Group A (Solo Pool)<br>Solved [95% Wilson CI] | Group B (Mutation)<br>Solved [95% Wilson CI] | Group C (Pipeline)<br>Solved [95% Wilson CI] | Spend vs. Group A<br>A : B : C [Total Incl.] |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Batch 1 (3 tools, 1-turn stages) | 16 | 1.00× | 3/16 (18.8%)<br>`[6.6%, 43.0%]` | 3/16 (18.8%)<br>`[6.6%, 43.0%]` | 4/16 (25.0%)<br>`[10.2%, 49.5%]` | 1.00 : 0.61 : 1.04 `[1.09]` |
| Batch 2 (4 tools, 2-turn stages) | 20 | 1.67× | 5/20 (25.0%)<br>`[11.2%, 46.9%]` | 6/20 (30.0%)<br>`[14.5%, 51.9%]` | 8/20 (40.0%)<br>`[21.9%, 61.3%]` | 1.00 : 0.54 : 0.95 `[0.98]` |
| Batch 3 (+solvers, `# WORKBENCH`) | 16 | 1.33× | 5/16 (31.2%)<br>`[14.2%, 55.6%]` | 4/16 (25.0% / 31.2%*)<br>`[10.2%, 49.5%]` | 5/16 (31.2%)<br>`[14.2%, 55.6%]` | 1.00 : 0.68 : 0.94 `[1.81]` |
| **Pooled Total** | **52** | — | **13/52 (25.0%)**<br>`[15.2%, 38.2%]` | **13/52 (25.0% / 26.9%*)**<br>`[15.2%, 38.2%]` / `[16.8%, 40.3%]*` | **17/52 (32.7%)**<br>`[21.5%, 46.2%]` | **1.00 : 0.60 : 0.97 `[1.25]`** |

*Footnote on `S22-II-01`: In Wave 1 of Batch 3, Group B (`google`) found the exact Class-II formula $2\tau(u)w + (v \bmod 5) + 3\gcd(u,v)^2$ (40/40 near-field hits), but wrote `for i in range(1, u + 1):`, hitting an initial sandbox guard `_safe_range(1024)` on far-field points $u > 1024$ (266/1,000 hits). Raising `_safe_range` to 10,000 from Wave 2 onward fixed this; auditing all 156 submissions confirmed `S22-II-01` (Group B) was the sole affected run.*

| Law Class (Pooled $N = 52$, $n = 13$ per Class) | Batch 1 ($n=4$)<br>A / B / C | Batch 2 ($n=5$)<br>A / B / C | Batch 3 ($n=4$)<br>A / B / C | Pooled ($n=13$)<br>Group A | Pooled ($n=13$)<br>Group B | Pooled ($n=13$)<br>Group C |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Class I · Continuous Nonlinear | 2 / 1 / 3 | 2 / 3 / 4 | 3 / 2 / 3 | 7/13 (53.8%) | 6/13 (46.2%) | 10/13 (76.9%) |
| Class II · Discrete Number Theory | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0* / 0 | 0/13 (0.0%) | 0/13 (1/13*) | 0/13 (0.0%) |
| Class III · Stateful Automata | 1 / 2 / 1 | 3 / 3 / 3 | 2 / 2 / 2 | 6/13 (46.2%) | 7/13 (53.8%) | 6/13 (46.2%) |
| Class IV · Two-Stage Compositional | 0 / 0 / 0 | 0 / 0 / 1 | 0 / 0 / 0 | 0/13 (0.0%) | 0/13 (0.0%) | 1/13 (7.7%) |

**Primary Endpoint Statistical Evaluation.** Pooled across all 52 laws, Group C solved 4 more laws than Group A (5 solved exclusively by C: `LAW-I-02`, `S21-I-03`, `S21-I-05`, `S21-IV-01`, `S22-I-01`; 1 solved exclusively by A: `S22-I-03`; 12 solved by both). Exact two-sided McNemar testing yields $p = 0.2188$ vs. Group A, and $p = 0.2891$ recorded ($p = 0.5078$ adjusted, 6:3 discordant) vs. Group B. **Thus, the study shows no statistically significant improvement in overall discovery rate.** Virtually all of Group C's numerical margin came from Class I (10/13 vs. 7/13) plus one Class-IV law (`S21-IV-01`, $y = \frac{4(u^2 + 4v^2)}{1 + (v - 2w)^2} + 2(v - 2w)$), whereas Class III showed parity (6, 7, 6) and Classes II and IV exhibited severe floor effects across all arms.

### 5.2 Audit of Secondary Metrics: Probe-Count Artifact and Code Length

![Figure 2: Pooled Results by Class and Probe-Count Artifact Decomposition](figures/fig2_results_and_artifact_en.svg)

**Why Lower Mean Probe Count Is a Budget-Allocation Artifact.** Averaged across all 52 laws, Group C issued 62.9 `probe_system` queries per law compared to 80.4 for Group B and 109.4 for Group A (paired Wilcoxon $p < 10^{-6}$). Disaggregating solved versus unsolved laws (Table 3) shows that this is a structural artifact of fixed per-task cost caps rather than superior experimental efficiency:

| Arm | Mean Probes<br>(All $N=52$) | Mean Probes<br>(Solved Laws Only) | Mean Probes<br>(Failed Laws Only) | Mean Probes on Mutually<br>Solved A∩C ($n=12$) | Mean LOC<br>(All Solved Laws) | Mean LOC on Mutually<br>Solved A∩B∩C ($n=9$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Group A (Solo Pool) | 109.4 | 53.1 ($n=13$) | 128.2 ($n=39$) | 52.2 | 10.31 (`134/13`) | 10.67 LOC |
| Group B (Mutation) | 80.4 | 23.7 ($n=13$) | 99.3 ($n=39$) | — | 9.15 (`119/13`) | 9.89 LOC |
| Group C (Pipeline) | 62.9 | 43.6 ($n=17$) | 72.2 ($n=35$) | 40.0 | 7.29 (`124/17`) | 8.44 LOC |

When a law is solved, Group B actually uses the fewest probes (23.7), and on the $n = 12$ laws solved by both A and C, the gap narrows to 52.2 vs. 40.0 probes. The large overall gap arises on **failed** tasks: when Group A fails to reach 40/40 near-field hits, its loop keeps launching inexpensive `fast` probe restarts until hitting the cost cap (128.2 probes), whereas Group C spends roughly 70% of the cap on multi-stage `deep` synthesis and critique calls, exhausting its budget after 72.2 probes.

**Code Length (`LOC`) Without Selection Bias.** Across all solved submissions, unrounded mean code lengths were 10.31, 9.15, and 7.29 LOC (Table 3). Restricting comparison to identical solved subsets to eliminate selection bias yields 10.58 vs. 7.92 LOC on $A \cap C$ ($n = 12$, paired Wilcoxon $p = 0.218$, not significant) and 10.67, 9.89, and 8.44 LOC on $A \cap B \cap C$ ($n = 9$).

### 5.3 Audit of the Cross-Batch Budget-Threshold Hypothesis
Across batches, Group C's discovery rate varied from 25.0% (`1.00×` cap) to 31.2% (`1.33×` cap) to 40.0% (`1.67×` cap). In Batch 3, adding interactive `# WORKBENCH` script calls consumed extra synthesis budget, causing four runs (`S22-I-03`, `S22-II-02`, `S22-IV-03`, `S22-IV-04`) to hit the cost cap immediately before submitting a final formula. While this suggests an **exploratory hypothesis** that multi-stage pipelines require sufficient budget headroom to amortize upfront call overhead, **these data do not establish a threshold law**: (i) each batch used a different law set (Group A scored higher at `1.33×` [31.2%] than at `1.67×` [25.0%]); (ii) Group C's pipeline changed across batches; and (iii) the 95% Wilson confidence intervals in Table 1 overlap widely.

---

## 6. Discussion: Structural Limitations and Requirements for Confirmatory Testing

This exploratory study highlights six concrete requirements for confirmatory evaluation and benchmark design:

1. **Isolating Confounded Components via Ablations:** Determining what drives Class-I gains requires a factorial ablation separating (a) single provider vs. rotating solo pool, (b) sequential residual fitting (same provider vs. cross-provider), (c) **true independent crossover** (two models proposing candidates independently *without* seeing each other's residuals, followed by synthesis), and (d) presence vs. absence of the Python diagnostic tool library and critic prompt.
2. **True Iso-Expenditure Parity Across Arms:** Two budget asymmetries affected this study: Group C incurred prior tool-generation compute raising its total spend to `1.25×` of Group A, whereas Group B's 18-step cap truncated its spend at `0.60×` of Group A (giving Group B the highest direct cost efficiency per solved law, `25.0%` / `26.9%*` at `0.60×` spend). Confirmatory studies must remove premature step caps on mutation baselines and amortize any tool-building compute equally across all arms.
3. **Difficulty Calibration and Classical Non-LLM Baselines:** Near-zero recovery on Class II (`0/13` for A/C; `1/13*` for B) and Class IV (`1/39` across all arm-law runs) meant that **only 26 of the 52 laws (Classes I and III) effectively discriminated between pipelines**, substantially reducing statistical power. Future *Prüfstein* releases should introduce intermediate-difficulty discrete/compositional tiers (e.g., two-term modular invariants) and include classical evolutionary symbolic regression baselines without LLMs, notably *PySR* (Cranmer, 2023), on continuous classes.
4. **Sample-Size Planning and Multi-Seed Replication:** Detecting an 8–10 percentage-point difference with 80% power at two-sided $\alpha = 0.05$ requires $N \ge 120\text{–}200$ discriminating laws **under the assumption of an ~12% discordant-pair rate** (matching the $6/52 = 11.5\%$ rate observed between Groups A and C; higher discordance or multi-seed averaging $k \ge 3\text{–}5$ per cell alters required $N$).
5. **Testing Cost Curves on a Frozen Codebase:** Budget-scaling curves (`1×, 2×, 3×`) must be evaluated with a single frozen software version on the identical holdout law set.
6. **External Pre-Registration:** Freezing code, prompts, seed ranges, and primary endpoints on an externally timestamped repository prior to execution is essential to eliminate post-hoc degrees of freedom.

---

## 7. Reproducibility, AI-Assistance & Conflict-of-Interest Disclosure

**Code and Data Availability.** A sanitized, self-contained open-source release package (`v1.0.0`)—containing all benchmark generators (`engine/pruefstein_v1.py`, `engine/pruefstein_stage2.py`), solver pipelines (`engine/pruefstein_stage2_study.py`), unit tests (`tests/`), Group C's generated Python diagnostic scripts, normalized raw per-law JSON logs for all 52 laws (`data/`), and a deterministic reproduction script (`scripts/verify_paper_results.py`)—is released under Apache-2.0 (code) and CC-BY-4.0 (data/text) alongside this preprint at `https://luminea-research.org` (and archived via GitHub/Zenodo). Appendices A and B document the prompt structures and all 20 generator sub-templates directly in this manuscript.

**Author Responsibility and Transparent Disclosure of AI Usage (COPE / ICMJE Compliance).** Martin Schweizer is the sole author of this work and bears full responsibility for its conception, experimental governance, critical interpretation, and scientific validity. In accordance with COPE, ICMJE, and arXiv policies—which stipulate that AI systems cannot fulfill authorship accountability—AI assistance is disclosed transparently here rather than as co-authorship: software engineering of the Python codebase, data verification scripts, and manuscript drafting were assisted by **Antigravity**, Google's agentic development environment powered by Gemini models. Readers should note the resulting **model-family overlap:** Google Gemini (`gemini-3.1-pro-preview` / `gemini-3-flash-preview`) served simultaneously as the underlying model family of the development environment and as one of the four evaluated subject model families alongside Anthropic Claude, OpenAI GPT, and xAI Grok; provider assignment across laws was governed deterministically by index arithmetic (`law_index mod 4`).

---

## Appendix A: Summary of Prompt Structures Across Arms

All arms received the identical schema string (`public_hint_schema`), observed sample list `[{'point': ..., 'y': ...}]`, and rule block (`LAB_RULES_BLOCK`: pure function `def run(inputs, state):` without `import`, `lambda`, `try/except`, or `_dunder` attributes; `math`, `statistics`, and `divmod` globally available; explicit notice of the single-shot 1,000-point far-field test; turn action restricted to either JSON `{"tool": "probe_system", "points": [...]}` up to 16 points or a Python code block defining `def run(inputs, state):`).
- **Group A (`Solo Pool`):** Step 1 requests 14–16 1D boundary/prime/impulse `probe_system` points; Step 2 requests 14–16 coupling/modulo/transition points (or early `submit_law`); Step 3 mandates `submit_law`.
- **Group B (`Iterative Mutation`):** Step 1 requests 12–16 variable-isolation points; subsequent even steps (or when spend $\ge 68\%$ of nominal cap or samples $\ge 72$) mandate `submit_law`, providing the best prior Python code, its `near_exact_matches / 40` score, mean relative error, and up to 3 counterexamples.
- **Group C (`Multi-LLM Pipeline`):** Prepends JSON outputs of active Python diagnostic scripts (`run_microscope_sensors`). Stage 1 (Provider $p_1$) runs one `probe_system` turn (`M1`) and one mandatory `submit_law` turn (`M2`) for boundary slices; Stage 2 (Provider $p_2 \neq p_1$) receives Stage 1's code plus exact residuals `delta_y = true_y - pred_1`, running one orthogonal `probe_system` turn (`V1`) and one mandatory `submit_law` turn (`V2`); Stage 3 runs a short `fast` critique prompt (at rounds 1 and 3) followed by alternating `deep`/`fast` synthesis calls (with optional `# WORKBENCH` script execution in Batch 3). Verbatim prompt strings reside in `engine/pruefstein_stage2_study.py`.

---

## Appendix B: Complete Specification of All 20 Generator Sub-Templates (`engine/pruefstein_stage2.py`)

For each law `(law_id, law_class, sub_variant, seed)`, parameters are drawn deterministically via SHA-256-seeded `random.Random`. Below are all 20 sub-templates (`v = sub_variant mod 5`):

| Template | Input Type | Exact Oracle Equation | Parameter Choices |
| :--- | :---: | :--- | :--- |
| `I.0` | `uvw_float` | $y = \frac{au^2 + bvw}{u + c} + d(u - v)^2$ | $a \in \{2,3,4,5\},\; b \in \{2,3,5,6\},\; c \in \{2,3,4,5\},\; d \in \{0.5,1.5,2.0\}$ |
| `I.1` | `uvw_float` | $y = a\sqrt{u^2 + bv^2} + \frac{cw^2}{u + d}$ | $a \in \{2,3,4\},\; b \in \{4,9,16\},\; c \in \{2,3,5\},\; d \in \{1,2,4\}$ |
| `I.2` | `uvw_float` | $y = \frac{a(uv - w^2)}{u + v + b} + cuw + dv$ | $a \in \{3,4,6\},\; b \in \{2,3,5\},\; c \in \{0.5,1.5,2.0\},\; d \in \{2,3,4\}$ |
| `I.3` | `uvw_float` | $y = au\ln(1 + bv) + c(w - u)^2 + dv\cos(\pi(u - w)/p)$ | $a \in \{2,3,4\},\; b \in \{1,2,3\},\; c \in \{0.5,1.0,1.5\},\; d \in \{2,4,6\},\; p \in \{2,4\}$ |
| `I.4` | `uvw_float` | $y = \frac{auv}{w + c} + b\sqrt{v^2 + w^2} + du^2$ | $a \in \{2,3,4\},\; b \in \{2,4,5\},\; c \in \{1,2,3\},\; d \in \{0.5,1.5,2.5\}$ |
| `II.0` | `uvw_int` | $y = a\gcd(u,v)^2 + b\tau(u)w + c(v \bmod p)$ | $a \in \{2,3,4\},\; b \in \{2,3,5\},\; c \in \{1,2,3\},\; p \in \{5,7,11\}$ |
| `II.1` | `uvw_int` | $y = a\Omega(u)w + b\operatorname{lcm}(u,v) + c((u + w) \bmod p)$ | $a \in \{2,3,5\},\; b \in \{1,2,3\},\; c \in \{2,4\},\; p \in \{5,7\}$ |
| `II.2` | `uvw_int` | $y = a\operatorname{sopfr}(u)v + b\omega(v)w^2 + c\gcd(u,w)$ | $a \in \{2,3\},\; b \in \{2,4\},\; c \in \{3,5\}$ |
| `II.3` | `uvw_int` | $y = a\varphi(u) + bvw$ (if $\gcd(u,v)=1$) else $a\varphi(u) + c\gcd(u,v) + w$ | $a \in \{2,3,4\},\; b \in \{2,3\},\; c \in \{4,5,7\}$ |
| `II.4` | `uvw_int` | $y = a\operatorname{lcm}(u,w) + b\tau(v)u + c(w \bmod p)$ | $a \in \{2,3,4\},\; b \in \{2,3,5\},\; c \in \{1,2,4\},\; p \in \{5,7,11\}$ |
| `III.0` | `seq_int` | $s_0=0;\; s_t = a s_{t-1} + b(x_t - \theta)^2$ (if $x_t > \theta$) else $s_{t-1} + cx_t$ | $\theta \in \{3,4,5\},\; a \in \{2,3\},\; b \in \{2,3\},\; c \in \{1,2\}$ |
| `III.1` | `seq_int` | $s_0=0, p_0=1;\; \text{flip } p_t = -p_{t-1}\text{ if } x_t \ge \theta;\; s_t = a s_{t-1} + p_t b x_t + c$ | $\theta \in \{4,5,6\},\; a \in \{2,3\},\; b \in \{2,3,4\},\; c \in \{1,2\}$ |
| `III.2` | `seq_float` | $p_0=0, v_0=0;\; v_t = d v_{t-1} + a x_t - b p_{t-1},\; p_t = p_{t-1} + v_t$ | $d \in \{0.5,0.75\},\; a \in \{2.0,3.0\},\; b \in \{0.25,0.5\}$ |
| `III.3` | `seq_int` | $s_0 = c_0;\; q_t = a s_{t-1} + b x_t,\; s_t = (q_t \bmod m) + d\lfloor q_t / m \rfloor$ | $c_0 \in \{1,2\},\; a \in \{3,4\},\; b \in \{2,5\},\; m \in \{11,13,17\},\; d \in \{2,3\}$ |
| `III.4` | `seq_float` | $s_0=0;\; s_t = a s_{t-1} + b x_t^2$ (if $x_t \ge \theta$) else $a s_{t-1} + c x_t$ | $\theta \in \{4,5\},\; a \in \{0.5,0.75\},\; b \in \{2.0,3.0\},\; c \in \{1.5,2.5\}$ |
| `IV.0` | `uvw_float` | $z = u^2 + av^2,\; q = v - cw,\; y = \frac{bz}{1 + q^2} + dq$ | $a \in \{2,3,4\},\; b \in \{3,4,6\},\; c \in \{2,3\},\; d \in \{1.5,2.0,2.5\}$ |
| `IV.1` | `uvw_int` | $g = \gcd(u,v),\; y = ag^2\tau(w) + b(u/g + v/g)(w \bmod p)$ | $a \in \{2,3\},\; b \in \{2,3,4\},\; p \in \{5,7\}$ |
| `IV.2` | `uvw_float` | $z = uv - aw^2;\; y = bz + c(u + v)$ (if $z \ge 0$) else $-dz^2 + c(u + v)$ | $a \in \{2,3\},\; b \in \{2,3,4\},\; c \in \{2,5\},\; d \in \{0.5,1.5\}$ |
| `IV.3` | `seq_u_int` | $e = \sum_{x \in \text{seq}} (ax \text{ if } 2 \mid x \text{ else } bx^2),\; y = e\gcd(e,u) + c\tau(u)$ | $a \in \{2,3\},\; b \in \{1,2\},\; c \in \{3,5\}$ |
| `IV.4` | `uvw_float` | $r = \sqrt{u^2 + av^2},\; q = \frac{u + bw}{v + c},\; y = rq + dw$ | $a \in \{4,9\},\; b \in \{2,3\},\; c \in \{2,4\},\; d \in \{1.5,2.5\}$ |

---

## References

1. Cai, T., Wang, X., Ma, T., Chen, X., & Zhou, D. (2023). Large language models as tool makers (*LATM*). *arXiv:2305.17126* / *ICLR 2024*.
2. Cranmer, M. (2023). Interpretable machine learning for science with PySR and SymbolicRegression.jl. *arXiv:2305.01582*.
3. Du, Y., Li, S., Torralba, A., Tenenbaum, J. B., & Mordatch, I. (2023). Improving factuality and reasoning in language models through multiagent debate. *arXiv:2305.14325* / *ICML 2024*.
4. Guo, Q., Wang, R., Guo, J., Li, B., Song, K., Tan, X., Liu, G., Bian, J., & Yang, Y. (2024). Connecting large language models with evolutionary algorithms yields powerful prompt optimizers (*EvoPrompt*). *Proceedings of ICLR 2024*.
5. La Cava, W., Orzechowski, P., Burlacu, B., de França, F. O., Virgolin, M., Jin, Y., Kommenda, M., & Moore, J. H. (2021). Contemporary symbolic regression methods and their relative performance (*SRBench*). *NeurIPS Datasets and Benchmarks Track*.
6. Lehman, J., Gordon, J., Jain, S., Ndousse, K., Yeh, C., & Stanley, K. O. (2022). Evolution through large models (*ELM*). *arXiv:2206.08896*.
7. Liu, F., Tong, X., Yuan, M., Lin, X., Luo, F., Wang, Z., Lu, Z., & Zhang, Q. (2024). Evolution of Heuristics: Towards efficient automatic algorithm design using large language model (*EoH*). *Proceedings of ICML 2024*.
8. Ma, Y. J., Liang, W., Wang, G., Huang, D.-A., Bastani, O., Jayaraman, D., Zhu, Y., Fan, L., & Anandkumar, A. (2024). Eureka: Human-level reward design via coding large language models. *Proceedings of ICLR 2024*.
9. Meyerson, E., Nelson, M. J., Bradley, H., Gaier, A., Moradi, A., Hoover, A. K., & Lehman, J. (2023). Language model crossover: Variation through few-shot prompting (*LMX*). *arXiv:2302.12170* / *ACM TELO*.
10. Novikov, A. et al. (2025). AlphaEvolve: A coding agent for scientific and algorithmic discovery. *Google DeepMind Technical Report*, *arXiv:2506.13131*.
11. Panigrahy, R., Talwar, K., Uyeda, L., & Wieder, U. (2011). Heuristics for vector bin packing. *Microsoft Research Technical Report*.
12. Romera-Paredes, B. et al. (2024). Mathematical discoveries from program search with large language models (*FunSearch*). *Nature*, 625, 468–475.
13. Shojaee, P., Meidani, K., Gupta, S., Farimani, A. B., & Reddy, C. K. (2025a). LLM-SR: Scientific equation discovery via programming with large language models. *Proceedings of ICLR 2025* (*arXiv:2404.18400*).
14. Shojaee, P., Nguyen, N.-H., Meidani, K., Farimani, A. B., Doan, K. D., & Reddy, C. K. (2025b). LLM-SRBench: A new benchmark for scientific equation discovery with large language models. *arXiv:2504.10415* / *ICML 2025*.
15. Trinh, T. H., Wu, Y., Le, Q. V., He, H., & Luong, T. (2024). Solving olympiad geometry without human demonstrations (*AlphaGeometry*). *Nature*, 625, 476–482.
16. Udrescu, S.-M., & Tegmark, M. (2020). AI Feynman: A physics-inspired method for symbolic regression. *Science Advances*, 6(16), eaay2631.
17. Wang, G. et al. (2023). Voyager: An open-ended embodied agent with large language models. *arXiv:2305.16291* / *TMLR*.
18. Wang, J., Wang, J., Athiwaratkun, B., Zhang, C., & Zou, J. (2024). Mixture-of-Agents enhances large language model capabilities. *arXiv:2406.04692* / *ICLR 2025*.
19. Zhang, J., Hu, S., Lu, C., Lange, R., & Clune, J. (2025). Darwin Gödel Machine: Open-ended evolution of self-improving agents. *arXiv:2505.22954*.
