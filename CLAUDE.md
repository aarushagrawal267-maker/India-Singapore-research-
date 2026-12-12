# Handoff for Claude Code

Project: student research paper + website, "Has generative AI hit young workers in India and Singapore?"
Author: Aarush Agrawal (student, India). Goal: working paper on SSRN + public website/dashboard + open code, fast, for a university-application CV.

## Status (13 Dec 2026)

Done:
- India analysis on PLFS unit-level data (2021-22, 2022-23, 2023-24 + calendar 2025 as a check). Code in `src/`, results in `outputs/india/`.
- Singapore analysis on MOM open data (2015-2025). `src/singapore.py`, results in `outputs/singapore/`.
- Website in `docs/` (GitHub Pages, live at https://aarushagrawal267-maker.github.io/India-Singapore-research-/):
  - `index.html`: interactive explorer home (job checker, draw-it game, job map, Singapore trend trap, quiz). Data in `docs/data/explore_data.js`, built by `src/build_explore.py` from the published dashboard data + outputs (no microdata).
  - `research/index.html` (research overview) and `research/dashboard.html` (research dashboard). `docs/research/dashboard_template.html` + `src/build_dashboard.py` regenerate the dashboard.
  - `docs/dashboard.html` is only a redirect to `research/dashboard.html` (old address).
  - All pages are dark for every visitor (`color-scheme:dark` + `<meta name="color-scheme" content="dark">`; the student preferred black). The light palette is still in the `light-dark()` values: switch `color-scheme` back to `light dark` to follow the visitor's device again.
  - Design was polished with the unslop skill (github.com/heydamir/unslop, CC BY 4.0) in polish mode: no emoji, no exclamation marks, no all-caps labels, headings weight 600, 4px spacing grid, one easing curve. Keep to that when editing.
- A private copy of the dashboard also exists as a claude.ai artifact: https://claude.ai/artifact/3uYBPZtnZfJHSJNCvyiRAQ

Not done (next steps, in order):
1. DONE (12 Dec 2026): public repo github.com/aarushagrawal267-maker/India-Singapore-research-, GitHub Pages from `main` /docs, links checked.
2. Student creates ORCID and SSRN accounts (the student must do this themselves).
3. Paper: the STUDENT writes it in their own words (it goes on a university application, and they must be able to explain it in interviews). Help with outline (`PAPER_OUTLINE.md`), equations, tables, figures, checking numbers and reviewer-style feedback; do not ghost-write the prose. The paper must include an AI-use statement.
4. When the paper is posted: update the "Working paper (coming soon)" button and citation in `docs/research/index.html` and the "Working paper" card in `docs/index.html` with the SSRN link; email a copy to nssunit.dsdd@mospi.gov.in (required by the MoSPI Data Access Agreement the student accepted).
5. Email the author of the arXiv:2606.13314 crosswalk repo (github.com/Kpmishra1998/nco2015-ai-exposure; it has no licence file) to ask permission to reuse it, and cite it.

## Data rules (important)

- India's PLFS unit-level data is under MoSPI's Data Access Agreement: research use only, no sharing, no attempt to identify anyone, cite the source. NEVER commit `data/raw/` or `data/processed/` (both are in `.gitignore`). Publish only aggregate estimates. The dashboard hides cells with fewer than 10 survey responses.
- The student's PLFS downloads are in their Downloads folder:
  `PLFS_Data_2021-22_STATA.zip` (2021-22), `STATA_data_PLFS_2023_2024.zip` (2023-24), `Data_in_STATA.zip` (this is the 2025 file).
  The 2022-23 file was overwritten by the 2025 one (same name), so re-download it: https://microdata.gov.in/nada/index.php/catalog/210/get-microdata (STATA row; the student is already approved). Unzip each into `data/raw/2021-22/`, `data/raw/2022-23/`, `data/raw/2023-24/`, `data/raw/2025/`.
- Singapore data (`data/singapore/`) is open (Singapore Open Data Licence) and can be shared.

## Rerun everything

```
pip install -r requirements.txt
python src/read_plfs.py && python src/build_panel.py && python src/analysis.py
python src/singapore.py
python src/build_dashboard.py
python src/build_explore.py
```
Optional check: `KEEP_OUTLIERS=1 python src/build_panel.py && KEEP_OUTLIERS=1 python src/analysis.py` (results with the broken weights kept).

## Decisions and known issues

- Design: triple difference, young 20-29 vs older 30-59 x AI exposure (ILO 2025 index, per 1 SD across 3-digit occupations) x after ChatGPT; PPML with occupation x period, occupation x age group, age group x period fixed effects; SEs clustered by occupation. India: pre 2021Q3-2022Q3, 2022Q4 transition (left out), post 2023Q1-2024Q2. Singapore: June data, pre 2015-2022, post 2023-2025, plus a trend-adjusted version.
- PLFS NCO-2015 occupation codes only start in 2021-22, so only 5 pre-ChatGPT quarters.
- Weights: README rule final weight = MULT/100 if NSS = NSC else MULT/200 (per quarter). The 2025 file has no NSS; MULT/100 is used. VERIFY against the 2025 README (scale does not affect within-quarter comparisons, but check).
- The 2022-23 file numbers quarters Q5-Q8; code maps them to Q1-Q4.
- 2025 file uses different variable names; mapping is in `FIELD_OVERRIDES["2025"]` in `src/config.py`.
- Broken weights: one rural FSU in Assam (10386) in Jul-Sep 2022 has a weight about 200x its neighbours (~240 million phantom people). Rule: drop records with weight > 50x the state-sector-quarter median (60 records in 2021-24). Keeping them changes the main estimate from -2.5% to +2.4%. Must be reported in the paper.
- Singapore: only 8 SSOC major groups ("others" excluded), yearly, rounded to 100; exposure = mean of 4-digit ILO scores per major group, standardised on India's scale. Few clusters (8), so intervals are wide.
- US figure (-19%, earlier regression -13%) is quoted from Stanford Digital Economy Lab "Canaries" (Aug 2026 update), not re-estimated.

## Main results

India: -2.5% [95% CI -5.3, +0.4], p = 0.09. Salaried office/professional jobs: +3.8% (p = 0.23). 15 robustness versions mostly -2% to -3%; two significant versions (most-exposed fifth -7.1%, ages 20-24 -6.7%) are not supported by event studies. No break after ChatGPT in the event study.
Singapore: simple before/after -12.2% [-22.8, -0.2], but a steady decline since 2015 (about -2.2%/year relative); trend-adjusted break after ChatGPT -0.5% [-11.0, +11.3], p = 0.94.
Headline: no ChatGPT shock to young workers' jobs in India or Singapore yet, unlike the US.
