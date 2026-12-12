# Paper outline (the student writes the text)

Working title: **Has Generative AI Hit Young Workers in India and Singapore? Evidence from Labour Force Surveys**
Target: 10-12 pages. Write Results first, then Introduction, then the rest. Abstract last (150-200 words).

1. **Introduction** (1 page)
   - Question and why it matters: US young workers in AI-exposed jobs 19% behind after ChatGPT. Same in Asia?
   - What was done: young (20-29) vs older (30-59), more vs less AI-exposed jobs, before vs after ChatGPT.
   - Answer: India -2.5% (not significant); Singapore -0.5% after allowing for its earlier trend; US -19%.
   - Contribution: first India-Singapore comparison on this question; warning that ignoring earlier trends can wrongly blame AI.

2. **Background** (1.5 pages)
   - US and global: Stanford "Canaries in the Coal Mine"; Chandar & Klein Teeselink (41 countries).
   - India: ICRIER survey of 651 IT firms (slower entry-level hiring) vs Naukri JobSpeak (fresher hiring up); Ashoka ICPP PLFS study; arXiv:2606.13314.
   - Singapore: graduate full-time permanent employment 87.5% (2022) to 74.4% (2025); officials say AI's role unclear; MTI study on AI adoption and employment.

3. **Data** (2 pages)
   - India PLFS: rounds, first-visit person files, weights, 2.41 million records, 127 occupations, the broken-weights fix.
   - Singapore MOM table: 8 groups, June 2015-2025.
   - ILO 2025 exposure index and how it is linked.
   - Fact worth showing: India's most exposed fifth of jobs is mostly shop salespersons and small proprietors.
   - Table 1: summary statistics.

4. **Method** (1 page)
   - Equation: E[emp_{o,a,t}] = exp( beta * Young_a * Exposure_o * Post_t + FE_{o,a} + FE_{o,t} + FE_{a,t} )
   - PPML, clustering, event study, Singapore trend-adjusted version.

5. **Results** (3 pages)
   - Figure 1: India employment index (dashboard trend chart). Figure 2: India event study.
   - Table 2: India robustness (outputs/india/results.csv).
   - Figure 3: Singapore yearly event study. Table 3: Singapore estimates (outputs/singapore/results.csv).
   - Comparison with the US.

6. **Discussion** (1 page): slower AI adoption; different job mix; too early; Singapore pre-trend lesson.

7. **Limitations and conclusion** (1 page)

8. **End matter:** references; data availability (PLFS via microdata.gov.in, Singapore data and code in the repo); AI-use statement; acknowledgement of MoSPI and MOM data.
