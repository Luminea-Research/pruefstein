# Two-Stage Residual Fitting Across Language Models and Reusable Code Tools for Symbolic Law Discovery: An Exploratory Benchmark and Methodological Audit

**Author:** Martin Schweizer  
Independent AI Research (`luminea-research.org`), Munich, Germany  

**Date:** December 3, 2026 · *Exploratory Preprint*

---

## Abstract

Testing whether multi-agent large language model (LLM) pipelines recover genuine mathematical relationships—rather than recalling memorized formulas or overfitting local samples—requires synthetic benchmarks that cannot be solved from training data alone. We introduce *Prüfstein*, a symbolic law discovery benchmark with active sampling. Solvers query synthetic multi-variable and stateful systems inside a small near-field range (`[0, 25]` for floats, `[1, 30]` for integers, length `1..10` for sequences) and submit an executable Python function that is evaluated once on 1,000 unseen far-field points (`[30, 320]`, `[150, 3200]`, or length `13..20`). Using eight frozen commercial LLM endpoints across four providers (Google Gemini, Anthropic Claude, OpenAI GPT, and xAI Grok), we compared three approaches across $N = 52$ blind laws ($k = 1$ run per cell) in three sequential batches under equal nominal per-task API cost limits: (A) a single-model pool with independent restarts, (B) a single-lineage iterative mutation loop (*FunSearch*-style), and (C) a pipeline combining two-stage cross-provider residual fitting, a short critique prompt, and reusable Python diagnostic scripts.

On the primary endpoint—exact law recovery on the far-field test set—Group C solved 17/52 laws (32.7%, 95% Wilson CI `[21.5%, 46.2%]`) compared to 13/52 (25.0%, `[15.2%, 38.2%]`) for Group A (5:1 discordant pairs, two-sided exact McNemar $p = 0.2188$) and 13/52 (25.0% recorded; 14/52 = 26.9% `[16.8%, 40.3%]` after lifting a Wave-1 sandbox `range` limit) for Group B. This difference is not statistically significant. Checking actual costs and secondary metrics reveals three methodological findings for agentic benchmark design:
1. Group B's 18-step turn limit stopped runs before reaching the nominal cost cap. It spent only 0.60× of Group A's direct API cost while matching its solve rate, making Group B the most cost-efficient approach per unit of direct spend.
2. Group C's lower overall query count (62.9 vs. 109.4 queries/law) comes mainly from earlier budget exhaustion on unsolved tasks (72.2 vs. 128.2 queries), because multi-stage LLM calls consume roughly 70% of the per-task budget upfront. On solved laws, Group B needed the fewest queries (23.7 vs. 43.6 for C and 53.1 for A).
3. Including prior compute spent generating diagnostic scripts raises Group C's total expenditure from 0.97× (direct search) to 1.25× of Group A. Because Group C combined several mechanisms at once and underwent changes between batches, individual component effects cannot yet be separated. We report full per-class results, all 20 generator templates, prompt structures, and requirements for pre-registered confirmatory testing.

---

## 1. Introduction

Pairing code-generating language models with automated evaluators makes it possible to search iteratively for algorithms and mathematical functions. Most existing systems refine a single candidate program step by step. A practical engineering question is whether splitting system identification across two different model families—where a first model fits a boundary slice, a second model from another provider fits the remaining numerical residuals, and reusable Python scripts summarize basic data properties—improves exact formula recovery under a fixed per-task compute budget.

This paper reports an exploratory study originally motivated by biological analogies inside a multi-agent sandbox (internally code-named *Luminea*), presented here strictly in terms of its actual algorithms. All language models were commercial black-box APIs with frozen weights, all tasks were deterministic Python simulations without physical sensors, and the tested two-parent procedure is algorithmically a two-stage residual-fitting pipeline (analogous to functional boosting) paired with a small set of pre-generated Python analysis scripts.

Our contributions are twofold:
1. **The *Prüfstein* Benchmark for Active Symbolic Law Discovery:** A synthetic testbed of 20 parameterized continuous, number-theoretic, stateful, and compositional function templates that separates active near-field sampling (`probe_system`) from a single blind evaluation on 1,000 far-field points well outside the sampling domain.
2. **An Exploratory 52-Law Comparison and Methodological Audit:** Transparent reporting of a non-significant primary difference (32.7% vs. 25.0%, $p = 0.219$), together with quantitative checks showing how step limits versus cost limits distort efficiency comparisons, how fixed per-task budgets create misleading query-count differences ($p < 10^{-6}$ driven by earlier budget exhaustion on failed tasks), and how floor effects on overly hard task classes cut statistical power in half.

---

## 2. Related Work

**Evolutionary Program Search and LLM Crossover.** *ELM* (Lehman et al., 2022) and *FunSearch* (Romera-Paredes et al., 2024) established LLM-guided program mutation, later extended to heuristic design in *EoH* (Liu et al., 2024), reward functions in *Eureka* (Ma et al., 2024), algorithm discovery in *AlphaEvolve* (Novikov et al., 2025), and self-modifying coding agents in the *Darwin Gödel Machine* (Zhang et al., 2025). Combining multiple parent programs via language models has been studied in *Language Model Crossover (LMX)* (Meyerson et al., 2023) and *EvoPrompt* (Guo et al., 2024). Unlike *LMX*, which crosses independent parent candidates directly, our Group C pipeline passes explicit residuals $\delta y = y - f_1(x)$ from Model 1 to Model 2, placing it closer to sequential residual fitting and multi-agent debate or *Mixture-of-Agents* pipelines (Du et al., 2023; Wang et al., 2024).

**Reusable Code Tool Libraries.** Saving LLM-written Python functions for reuse across tasks builds directly on *Voyager*'s skill library (Wang et al., 2023) and *LLMs as Tool Makers (LATM)* (Cai et al., 2023).

**Symbolic Regression Benchmarks and Memorization Control.** Classical symbolic regression such as *PySR* (Cranmer, 2023), standardized suites like *SRBench* (La Cava et al., 2021), physics-guided *AI Feynman* (Udrescu & Tegmark, 2020), and LLM-based equation search (*LLM-SR*, Shojaee et al., 2025a) show strong recovery on known scientific equations, while *AlphaGeometry* (Trinh et al., 2024) pairs neural generation with a symbolic verifier. Because language models often memorize textbook physics formulas, benchmarks such as *LLM-SRBench* (Shojaee et al., 2025b) transform equations to prevent direct recall. *Prüfstein* complements static-dataset benchmarks by requiring **active near-field sample selection** (`probe_system`) across discrete number-theoretic and stateful sequence classes tested far outside the sampling box.

---

## 3. Benchmark Design: Preliminary Packing Test and *Prüfstein* Law Classes

### 3.1 Preliminary Test: Online 3D Vector Bin Packing (Null Result)
Before testing symbolic law discovery, we evaluated heuristics on online 3D vector bin packing across $N = 30$ synthetic streams of 120 items (`engine/pruefstein_v1.py`). Each item carried three resource demands $(r_0, r_1, r_2)$ and a cyclic load phase $\phi \in [0, 1)$, adding a non-linear interference penalty ($\propto \cos^2(\pi \Delta\phi)$) when co-phased items shared a container. Group C's best 36-line Python heuristic averaged 41.13 containers per stream versus 41.30 for *First-Fit*, 41.33 for *Best-Fit L2*, 41.37 for *Best-Fit L1*, Group A, and Group B, and 42.10 for the *Dot-Product* heuristic of Panigrahy et al. (2011) (hindsight lower bound: 40.93). With only a 0.4% gap to *First-Fit* and paired Wilcoxon $p = 0.414$, this preliminary test yielded a **null result** because all heuristics operated within 1% of the geometric lower bound.

### 3.2 The *Prüfstein* Symbolic Law Benchmark: Classes I–IV and Far-Field Evaluation
Each symbolic discovery task is a deterministic Python function generated from non-overlapping integer seed ranges (`random.Random(seed)`): practice tasks (`700,001–700,006`), auxiliary sandbox tasks (`300,000–499,999`), and three blind test batches (`950,001–950,016` for Batch 1, `960,001–960,020` for Batch 2, and `970,001–970,016` for Batch 3). Input variables use neutral names (`u, v, w` or `seq`). Four classes of laws are generated, each containing 5 parameterized sub-templates (all 20 exact equations and parameter sets appear in Appendix B):

1. **Class I — Continuous Nonlinear & Rational Functions (`uvw_float`):** Combinations of square roots, rational denominators, logarithms, and cosine terms; near-field sampling box $u, v, w \in [0.0, 25.0]$, far-field test box $u \in [45, 320],\; v \in [35, 300],\; w \in [30, 280]$ (e.g., Template `I.1`: $y = a\sqrt{u^2 + bv^2} + \frac{cw^2}{u + d}$).
2. **Class II — Discrete Number-Theory Functions (`uvw_int`):** Exact integer combinations of $\gcd$, $\operatorname{lcm}$, divisor count $\tau(n)$, prime factor multiplicity $\Omega(n)$, distinct prime count $\omega(n)$, sum of prime factors $\operatorname{sopfr}(n)$, Euler's totient $\varphi(n)$, and modulo residues; near-field box $\{1, \dots, 30\}^3$, far-field box $\{150, \dots, 3200\}^3$ (e.g., Template `II.0`: $y = a\gcd(u,v)^2 + b\tau(u)w + c(v \bmod p)$).
3. **Class III — Stateful Sequence Automata (`seq_int` / `seq_float`):** Hidden-state recurrences with threshold branches, sign flips, damped second-order dynamics, or modular carry rules over input lists `seq`; near-field length $1 \dots 10$, far-field length $13 \dots 20$ with wider value ranges (e.g., Template `III.0`: $s_0 = 0;\; s_t = a s_{t-1} + b(x_t - \theta)^2$ if $x_t > \theta$ else $s_{t-1} + c x_t$).
4. **Class IV — Two-Stage Compositional Functions (`uvw_float` / `uvw_int` / `seq_u_int`):** Nested functions $y = G(I_1, I_2)$ coupling two intermediate expressions (e.g., Template `IV.0`: $z = u^2 + av^2,\; q = v - cw,\; y = \frac{bz}{1 + q^2} + dq$).

**Interaction Protocol, Pass Criterion, and Polynomial Baseline Check.** Each run starts with 14 near-field points. Solvers may query batches of up to 16 chosen near-field points per `probe_system` call and test candidate Python functions (`def run(inputs, state):`) against a fixed 40-point near-field validation set, which returns the exact-hit count and up to 3 counterexamples. Candidate code executes inside an AST-restricted wrapper (`validate_and_compile_organ_ast`, blocking `import`, I/O, and `_dunder` names, and capping loops at 20,000 steps to prevent accidental infinite loops during benchmarking; this is not a security sandbox against adversarial escapes). Once a run finishes, its best near-field candidate is evaluated **once** on 1,000 unseen far-field points: integer laws require 1,000/1,000 exact integer matches; continuous laws require maximum normalized relative error $\max_i |\hat{y}_i - y_i| / \max(1, |y_i|) < 10^{-4}$ across all 1,000 points. To check that local curve-fitting fails this far-field test, fitting 20-term multivariate cubic polynomials by ordinary least squares to all 54 near-field points (`14` initial + `40` validation) across all 21 continuous `uvw_float` holdout laws solved **0/21 laws (0.0%)**, with a minimum far-field max-relative error of $20.9\times$ (median $610.4\times$).

---

## 4. Compared Solver Pipelines and Experimental Protocol

![Figure 1: Experimental Setup and Far-Field Evaluation](figures/fig1_setup_and_cliff_en.svg)

All three groups used the same eight frozen LLM endpoints across four providers, divided into higher-cost reasoning ("deep") and lower-cost ("fast") models: Google (`gemini-3.1-pro-preview` / `gemini-3-flash-preview`), Anthropic (`claude-sonnet-4-6` / `claude-haiku-4-5-20251001`), OpenAI (`gpt-5.2` / `gpt-5-mini`), and xAI (`grok-4.20-0309-reasoning` / `grok-4.20-0309-non-reasoning`). Each law ran in an isolated OS subprocess ($k = 1$ single run per `(law, group)` cell; temperatures $0.25\text{–}0.48$).

- **Group A (`Multi-Restart Solo Pool`):** Runs independent 3-step sessions (2 `fast` `probe_system` calls + 1 `deep` `submit_law` call), rotating across all four providers until reaching 40/40 near-field hits or exhausting the nominal per-law cost cap. No code or history is carried between restarts.
- **Group B (`Single-Lineage Iterative Mutation`):** A budget-scaled, single-lineage adaptation of *FunSearch* (not full multi-island *FunSearch* over thousands of calls). One assigned provider per law (`law_index mod 4`) alternates up to 18 steps between `probe_system` and `submit_law` using its best prior candidate and counterexamples. Because `submit_law` switched from `deep` to `fast` calls after Step 8, Group B regularly hit its 18-step limit before exhausting the nominal cost cap—spending only **0.60× of Group A's direct API cost**.
- **Group C (`Two-Stage Cross-Provider Residual Pipeline + Tool Library`):** Combines four components: (1) **Pre-generated Python Diagnostic Scripts** run automatically on observed samples (3 scripts in Batch 1; 4 domain scripts in Batch 2; plus up to 3 polynomial Gauss–Jordan elimination scripts in Batch 3); (2) **Stage-1 Slice Fit** by Provider $p_1$ (`fast` probe + `deep` candidate $f_1$); (3) **Stage-2 Residual Fit** by Provider $p_2 \neq p_1$ on the residual table $\delta y_i = y_i - f_1(x_i)$ ($f_2$); and (4) **Stage-3 Critique & Synthesis** (`fast` critique prompt + alternating `deep`/`fast` synthesis loop, with optional `# WORKBENCH` script execution in Batch 3).

**Total Cost Accounting and Changes Across Batches.** Group C drew its diagnostic scripts from an earlier sandbox session (initial script generation on the 6 practice laws plus 12 sandbox steps on disjoint auxiliary seeds `300,000–499,999` before Batch 3). Normalized to Group A's direct search spend (`1.00×`), Group C spent **0.97× in direct per-law search**, but **1.25× in total expenditure once upfront script-generation compute is included**—prior compute not available to Groups A or B. In addition, the three batches ran sequentially—**Batch 1 (`1.00×` base cap, $N=16$) $\to$ Batch 2 (`1.67×` base cap, $N=20$) $\to$ Batch 3 (`1.33×` base cap, $N=16$)**—with pipeline adjustments between batches (expanding Group A from 2 to 3 steps before Batch 2, adding components to Group C, and raising `_safe_range` from 1,024 to 10,000 across all groups after Wave 1 of Batch 3) and without external pre-registration.

---

## 5. Empirical Results and Metric Checks

### 5.1 Batch-Level and Per-Class Exact Discovery Rates ($N = 52$)

Table 1 lists all three batches in chronological order with 95% Wilson binomial confidence intervals; Table 2 breaks results down across Law Classes I–IV.

| Batch (Chronological Order) | Laws ($N$) | Nominal Cap | Group A (Solo Pool)<br>Solved [95% Wilson CI] | Group B (Mutation)<br>Solved [95% Wilson CI] | Group C (Pipeline)<br>Solved [95% Wilson CI] | Spend vs. Group A<br>A : B : C [Total Incl.] |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Batch 1 (3 tools, 1-turn stages) | 16 | 1.00× | 3/16 (18.8%)<br>`[6.6%, 43.0%]` | 3/16 (18.8%)<br>`[6.6%, 43.0%]` | 4/16 (25.0%)<br>`[10.2%, 49.5%]` | 1.00 : 0.61 : 1.04 `[1.09]` |
| Batch 2 (4 tools, 2-turn stages) | 20 | 1.67× | 5/20 (25.0%)<br>`[11.2%, 46.9%]` | 6/20 (30.0%)<br>`[14.5%, 51.9%]` | 8/20 (40.0%)<br>`[21.9%, 61.3%]` | 1.00 : 0.54 : 0.95 `[0.98]` |
| Batch 3 (+solvers, `# WORKBENCH`) | 16 | 1.33× | 5/16 (31.2%)<br>`[14.2%, 55.6%]` | 4/16 (25.0% / 31.2%*)<br>`[10.2%, 49.5%]` | 5/16 (31.2%)<br>`[14.2%, 55.6%]` | 1.00 : 0.68 : 0.94 `[1.81]` |
| **Pooled Total** | **52** | — | **13/52 (25.0%)**<br>`[15.2%, 38.2%]` | **13/52 (25.0% / 26.9%*)**<br>`[15.2%, 38.2%]` / `[16.8%, 40.3%]*` | **17/52 (32.7%)**<br>`[21.5%, 46.2%]` | **1.00 : 0.60 : 0.97 `[1.25]`** |

*Footnote on `S22-II-01`: In Wave 1 of Batch 3, Group B (`google`) found the exact Class-II formula $2\tau(u)w + (v \bmod 5) + 3\gcd(u,v)^2$ (40/40 near-field hits), but wrote `for i in range(1, u + 1):`, hitting an initial sandbox limit `_safe_range(1024)` on far-field points $u > 1024$ (266/1,000 hits). Raising `_safe_range` to 10,000 from Wave 2 onward fixed this; checking all 156 submissions confirmed `S22-II-01` (Group B) was the only affected run.*

| Law Class (Pooled $N = 52$, $n = 13$ per Class) | Batch 1 ($n=4$)<br>A / B / C | Batch 2 ($n=5$)<br>A / B / C | Batch 3 ($n=4$)<br>A / B / C | Pooled ($n=13$)<br>Group A | Pooled ($n=13$)<br>Group B | Pooled ($n=13$)<br>Group C |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Class I · Continuous Nonlinear | 2 / 1 / 3 | 2 / 3 / 4 | 3 / 2 / 3 | 7/13 (53.8%) | 6/13 (46.2%) | 10/13 (76.9%) |
| Class II · Discrete Number Theory | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0* / 0 | 0/13 (0.0%) | 0/13 (1/13*) | 0/13 (0.0%) |
| Class III · Stateful Automata | 1 / 2 / 1 | 3 / 3 / 3 | 2 / 2 / 2 | 6/13 (46.2%) | 7/13 (53.8%) | 6/13 (46.2%) |
| Class IV · Two-Stage Compositional | 0 / 0 / 0 | 0 / 0 / 1 | 0 / 0 / 0 | 0/13 (0.0%) | 0/13 (0.0%) | 1/13 (7.7%) |

**Primary Endpoint Statistical Test.** Pooled across all 52 laws, Group C solved 4 more laws than Group A (5 solved only by C: `LAW-I-02`, `S21-I-03`, `S21-I-05`, `S21-IV-01`, `S22-I-01`; 1 solved only by A: `S22-I-03`; 12 solved by both). Exact two-sided McNemar testing gives $p = 0.2188$ vs. Group A, and $p = 0.2891$ recorded ($p = 0.5078$ adjusted, 6:3 discordant) vs. Group B. **Thus, the overall solve-rate difference is not statistically significant.** Almost all of Group C's numerical margin came from Class I (10/13 vs. 7/13) plus a single Class-IV law (`S21-IV-01`, $y = \frac{4(u^2 + 4v^2)}{1 + (v - 2w)^2} + 2(v - 2w)$), whereas Class III was tied (6, 7, 6) and Classes II and IV showed near-zero floor effects across all groups.

### 5.2 Secondary Metrics: Why Lower Mean Query Count Reflects Earlier Budget Exhaustion

![Figure 2: Pooled Results by Class and Query Counts on Solved vs. Unsolved Laws](figures/fig2_results_and_artifact_en.svg)

**Separating Solved from Unsolved Tasks.** Averaged across all 52 laws, Group C issued 62.9 `probe_system` queries per law compared to 80.4 for Group B and 109.4 for Group A (paired Wilcoxon $p < 10^{-6}$). Splitting solved from unsolved laws (Table 3) shows that this overall gap does not indicate higher sampling efficiency:

| Group | Mean Queries<br>(All $N=52$) | Mean Queries<br>(Solved Laws Only) | Mean Queries<br>(Unsolved Laws Only) | Mean Queries on Mutually<br>Solved A∩C ($n=12$) | Mean LOC<br>(All Solved Laws) | Mean LOC on Mutually<br>Solved A∩B∩C ($n=9$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Group A (Solo Pool) | 109.4 | 53.1 ($n=13$) | 128.2 ($n=39$) | 52.2 | 10.31 (`134/13`) | 10.67 LOC |
| Group B (Mutation) | 80.4 | 23.7 ($n=13$) | 99.3 ($n=39$) | — | 9.15 (`119/13`) | 9.89 LOC |
| Group C (Pipeline) | 62.9 | 43.6 ($n=17$) | 72.2 ($n=35$) | 40.0 | 7.29 (`124/17`) | 8.44 LOC |

When a law is actually solved, Group B uses the fewest queries (23.7), and on the $n = 12$ laws solved by both A and C, the difference shrinks to 52.2 vs. 40.0 queries. The large overall gap arises on **unsolved** tasks: when Group A fails to reach 40/40 near-field hits, it continues launching inexpensive `fast` query restarts until reaching the cost cap (128.2 queries), whereas Group C spends roughly 70% of the cap on multi-stage `deep` synthesis and critique calls, running out of budget after 72.2 queries.

**Code Length (`LOC`) on Shared Solved Tasks.** Across all solved laws, mean code lengths were 10.31, 9.15, and 7.29 lines (Table 3). Comparing identical solved subsets to avoid selection bias gives 10.58 vs. 7.92 LOC on $A \cap C$ ($n = 12$, paired Wilcoxon $p = 0.218$, not significant) and 10.67, 9.89, and 8.44 LOC on $A \cap B \cap C$ ($n = 9$).

### 5.3 Cross-Batch Budget Headroom
Across batches, Group C's solve rate was 25.0% (`1.00×` cap), 31.2% (`1.33×` cap), and 40.0% (`1.67×` cap). In Batch 3, adding interactive `# WORKBENCH` script calls consumed extra synthesis budget, causing four runs (`S22-I-03`, `S22-II-02`, `S22-IV-03`, `S22-IV-04`) to hit the cost limit right before submitting a final candidate. While this suggests that multi-stage pipelines need enough budget headroom to cover their upfront call overhead, **these data do not establish a budget threshold**: (i) each batch tested a different set of laws (Group A scored higher at `1.33×` [31.2%] than at `1.67×` [25.0%]); (ii) Group C changed between batches; and (iii) the 95% confidence intervals in Table 1 overlap widely.

---

## 6. Discussion: Limitations and Requirements for Confirmatory Studies

This exploratory study points to six concrete requirements for confirmatory follow-up work:

1. **Single-Factor Ablations:** Identifying what drives Class-I gains requires testing each factor separately: (a) single provider vs. rotating solo pool, (b) two-stage residual fitting (same provider vs. two providers), (c) **independent two-parent crossover** (two models proposing candidates *without* seeing each other's residuals, followed by synthesis), and (d) presence vs. absence of diagnostic scripts and the critique prompt.
2. **Equal Actual Expenditure Across Groups:** Two cost asymmetries affected this study: Group C used upfront script-generation compute raising its total cost to `1.25×` of Group A, whereas Group B's 18-step limit stopped its runs at `0.60×` of Group A (giving Group B the highest solve efficiency per unit of direct spend, `25.0%` / `26.9%*` at `0.60×` cost). Confirmatory comparisons must remove early step limits on mutation baselines and count any tool-building compute equally across groups.
3. **Difficulty Calibration and Classical Non-LLM Baselines:** Near-zero solve rates on Class II (`0/13` for A/C; `1/13*` for B) and Class IV (`1/39` across all runs) meant that **only 26 of the 52 laws (Classes I and III) effectively separated the pipelines**, cutting statistical power in half. Future benchmark versions should add intermediate-difficulty discrete and compositional tasks and include classical non-LLM symbolic regression baselines such as *PySR* (Cranmer, 2023).
4. **Sample-Size Planning and Multi-Seed Runs:** Detecting an 8–10 percentage-point difference with 80% power at two-sided $\alpha = 0.05$ requires $N \ge 120\text{–}200$ informative laws **assuming an ~12% discordant-pair rate** (matching the $6/52 = 11.5\%$ rate observed between Groups A and C), ideally paired with $k \ge 3\text{–}5$ repeated runs per cell.
5. **Cost Curves on a Frozen Codebase:** Budget scaling (`1×, 2×, 3×`) must be tested with a single frozen codebase on the exact same law set.
6. **External Pre-Registration:** Freezing code, prompts, seed ranges, and primary endpoints in a timestamped public repository before running test laws eliminates post-hoc flexibility.

---

## 7. Reproducibility, AI-Assistance & Conflict-of-Interest Disclosure

**Code and Data Availability.** A self-contained open-source release package (`v1.0.0`)—containing all benchmark generators (`engine/pruefstein_v1.py`, `engine/pruefstein_stage2.py`), solver pipelines (`engine/pruefstein_stage2_study.py`), unit tests (`tests/`), Group C's generated Python diagnostic scripts, normalized per-law JSON logs for all 52 laws (`data/`), and a deterministic verification script (`scripts/verify_paper_results.py`)—is released under Apache-2.0 (code) and CC-BY-4.0 (data/text) at `https://luminea-research.org` (and archived on GitHub and Zenodo). Appendices A and B document the prompt structures and all 20 generator templates directly in this paper.

**Author Responsibility and AI-Use Disclosure (COPE / ICMJE Compliance).** Martin Schweizer is the sole author of this work and bears full responsibility for its design, experimental governance, analysis, and validity. Following COPE, ICMJE, and arXiv policies—under which AI systems cannot assume authorship responsibility—AI assistance is disclosed here: implementation of the Python codebase, verification scripts, and manuscript drafts was assisted by **Antigravity**, Google's agentic development environment powered by Gemini models. Readers should note the resulting **model-family overlap:** Google Gemini (`gemini-3.1-pro-preview` / `gemini-3-flash-preview`) served both as the model family behind the development tool and as one of the four tested model families alongside Anthropic Claude, OpenAI GPT, and xAI Grok; provider assignment across laws was fixed deterministically by index rotation (`law_index mod 4`).

---

## Appendix A: Summary of Prompt Structures Across Groups

All groups received the same input schema (`public_hint_schema`), observed sample list `[{'point': ..., 'y': ...}]`, and rule block (`LAB_RULES_BLOCK`: pure function `def run(inputs, state):` without `import`, `lambda`, `try/except`, or `_dunder` attributes; `math`, `statistics`, and `divmod` available; explicit notice of the single 1,000-point far-field test; each turn restricted to either JSON `{"tool": "probe_system", "points": [...]}` up to 16 points or a Python code block defining `def run(inputs, state):`).
- **Group A (`Solo Pool`):** Step 1 requests 14–16 1D boundary/prime/impulse `probe_system` points; Step 2 requests 14–16 interaction/modulo/transition points (or early `submit_law`); Step 3 requires `submit_law`.
- **Group B (`Iterative Mutation`):** Step 1 requests 12–16 variable-isolation points; subsequent even steps (or when spend $\ge 68\%$ of nominal cap or samples $\ge 72$) require `submit_law`, showing the best prior Python code, its `near_exact_matches / 40` score, mean relative error, and up to 3 counterexamples.
- **Group C (`Two-Stage Residual Pipeline`):** Prepends JSON outputs of active Python diagnostic scripts (`run_microscope_sensors`). Stage 1 (Provider $p_1$) runs one `probe_system` turn (`M1`) and one required `submit_law` turn (`M2`) on boundary slices; Stage 2 (Provider $p_2 \neq p_1$) receives Stage 1's code plus exact residuals `delta_y = true_y - pred_1`, running one complementary `probe_system` turn (`V1`) and one required `submit_law` turn (`V2`); Stage 3 runs a short `fast` critique prompt (at rounds 1 and 3) followed by alternating `deep`/`fast` synthesis calls (with optional `# WORKBENCH` script execution in Batch 3). Exact prompt strings are in `engine/pruefstein_stage2_study.py`.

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
