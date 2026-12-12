# Has generative AI hit young workers in India and Singapore?

Independent research by **Aarush Agrawal** (2026). Working paper forthcoming on SSRN.

**Website and interactive dashboard:** see the GitHub Pages link in this repository's About section.

## Question

After ChatGPT (November 2022), young workers in AI-exposed jobs in the United States fell well behind their peers. Has the same happened in India and Singapore?

## Findings (data to 2025)

| | Estimate | 95% CI | Reading |
|---|---|---|---|
| India, young (20–29) vs older (30–59), per 1 SD AI exposure | −2.5% | −5.3% to +0.4% | No clear effect |
| India, salaried office and professional jobs | +3.8% | −2.3% to +10.1% | No decline |
| Singapore, break after ChatGPT allowing for 2015–2022 trend | −0.5% | −11.0% to +11.3% | No clear effect |
| Singapore, simple before/after (ignores the trend) | −12.2% | −22.8% to −0.2% | Misleading: decline began in 2015 |
| United States (Stanford Digital Economy Lab, benchmark) | −19% | | Sharp fall after ChatGPT |

## Data

- **India:** Periodic Labour Force Survey unit-level data, MoSPI, rounds 2021-22, 2022-23, 2023-24 and calendar 2025 (first-visit person files, Stata format). Free from [microdata.gov.in](https://microdata.gov.in) after registration. **Not included here**: MoSPI's terms forbid sharing it.
- **Singapore:** Ministry of Manpower, Employed Residents Aged 15 Years & Over by Occupation, Age and Sex (data.gov.sg dataset `d_9392faa714d5e5809b07b10fbff2993e`, Singapore Open Data Licence). Included in `data/singapore/`.
- **AI exposure:** ILO 2025 refined global index (Gmyrek et al., ILO Working Paper 140), mapped to Indian NCO-2015 codes with the crosswalk released with arXiv:2606.13314. Included in `data/exposure/`; see `SOURCE.md`.

## Method

Triple difference (young vs older × more vs less exposed × before vs after ChatGPT), Poisson regression (PPML) with occupation × period, occupation × age group and age group × period fixed effects, standard errors clustered by occupation. Event studies test for earlier trends; Singapore adds a trend-adjusted test. India drops 60 records with broken survey weights (over 50× their state-sector-quarter median); keeping them changes the main estimate to +2.4%.

## Reproduce

```
pip install -r requirements.txt

# India: put each PLFS round's unzipped Stata files in data/raw/<round>/
#   data/raw/2021-22/, data/raw/2022-23/, data/raw/2023-24/, data/raw/2025/
python src/read_plfs.py
python src/build_panel.py
python src/analysis.py        # -> outputs/india/

# Singapore (data included)
python src/singapore.py       # -> outputs/singapore/

# Website
python src/build_dashboard.py # -> docs/research/dashboard.html (needs processed PLFS data)
python src/build_explore.py   # -> docs/data/explore_data.js (public aggregates only)
```

Test the India pipeline without real data: `PRACTICE=1 python src/make_practice_data.py`, then run the three India steps with `PRACTICE=1`. The fake data has a built-in −9.5% effect that the code should recover.

## Website

`docs/` is served by GitHub Pages and shows aggregate estimates only:

- `index.html`: interactive explorer for a general audience (job AI-exposure checker, "draw the line" game, map of all 127 Indian jobs, Singapore "trend trap", quiz). Its data, `docs/data/explore_data.js`, is rebuilt from published aggregates by `python src/build_explore.py` (no microdata needed).
- `research/index.html` and `research/dashboard.html`: the main research overview and research dashboard (`python src/build_dashboard.py` rebuilds the dashboard; it needs the processed PLFS data).

## Licence and AI use

Code: MIT (see `LICENSE`). Data keep their own terms. Analysis code was written with help from Claude (Anthropic); the research questions, interpretation and paper are the author's.
