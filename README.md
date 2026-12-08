# Prüfstein — Symbolic Law Discovery Benchmark with Active Sampling & Multi-LLM Audit

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24832775.svg)](https://doi.org/10.5281/zenodo.24832775)

**Author:** Martin Schweizer · Independent AI Research ([luminea-research.org](https://luminea-research.org)), Munich, Germany  
**Repository:** [github.com/Luminea-Research/pruefstein](https://github.com/Luminea-Research/pruefstein) · **DOI (all versions):** [10.5281/zenodo.24832775](https://doi.org/10.5281/zenodo.24832775) · **Release:** `1.0.1` · **License:** Apache-2.0 (Code) · CC-BY-4.0 (Data & Manuscripts)

This repository contains the complete benchmark generators, solver pipelines, normalized empirical logs ($N = 52$ symbolic laws and $N = 30$ online 3D packing streams), unit tests, and trilingual preprint manuscripts for:

> **Two-Stage Residual Fitting Across Language Models and Reusable Code Tools for Symbolic Law Discovery: An Exploratory Benchmark and Methodological Audit** (December 2026).

## Repository Structure

- `publication/` — Trilingual manuscript (`PAPER_EN.md/.html/.tex`, `PAPER_DE.md/.html`, `PAPER_ZH.md/.html`) and zero-overlap vector figures (`publication/figures/`).
- `engine/pruefstein_stage2.py` — Deterministic 20-sub-template symbolic law generator (`Classes I–IV`), active near-field laboratory (`probe_system`), and single-shot 1,000-point far-field extrapolation oracle.
- `engine/pruefstein_stage2_study.py` — Solver pipelines for Group A (multi-restart solo pool), Group B (single-lineage iterative mutation), and Group C (two-stage cross-provider residual decomposition + Python diagnostic scripts), including verbatim prompt templates.
- `engine/pruefstein_v1.py` — Preliminary online 3D coupled vector bin packing benchmark ($N = 30$ streams).
- `data/` — Normalized per-law empirical JSON logs (`pruefstein_stage2_all52_normalized.json`, `pruefstein_stage1_n30_normalized.json`) containing all 156 submitted Python functions, probe counts, far-field scores, diagnostic scripts, and normalized expenditure units (`1.00` = Batch 1 nominal per-law ceiling).
- `scripts/verify_paper_results.py` — Zero-API deterministic verification script reproducing every table entry, 95% Wilson CI, exact McNemar p-value, unbiased `LOC` intersection, probe-count cutoff decomposition, and the cubic polynomial OLS baseline check (`0/21` continuous laws solved).
- `tests/` — Automated unit test suite.

## Quick Verification (Zero API Keys Required)

```bash
# 1. Reproduce all paper tables, confidence intervals, p-values, and polynomial baseline check
python scripts/verify_paper_results.py

# 2. Run the unit test suite
python -m unittest discover -s tests -v

# 3. Regenerate localized SVG figures and standalone HTML papers
python scripts/generate_publication_figures.py
python scripts/build_publication_html.py
```

## Optional Live LLM Execution

To run new live evaluations against commercial APIs, copy `.env.example` to `.env` and populate API keys for Google Gemini, Anthropic Claude, OpenAI, and xAI Grok.
