# Results summary

Quarters: 2021Q3 to 2024Q2, 127 occupations.

**Main estimate:** after ChatGPT, for each 1 SD more AI exposure, employment of 20-29-year-olds changed by -2.5% relative to 30-59-year-olds in the same occupations (95% CI -5.4% to +0.4%, p = 0.090).

**Pre-trend check:** 0 of 4 pre-ChatGPT quarters differ significantly from the reference quarter (ideally 0).

| specification                                   |    coef |     se |   p_value |   pct_effect |   ci_low_pct |   ci_high_pct |   occupations |
|:------------------------------------------------|--------:|-------:|----------:|-------------:|-------------:|--------------:|--------------:|
| Main: ages 20-29 vs 30-59, ILO index (per 1 SD) | -0.0255 | 0.015  |    0.0896 |      -2.5199 |      -5.3509 |        0.3956 |           127 |
| Main, binary: most exposed fifth vs rest        | -0.0734 | 0.0274 |    0.0073 |      -7.0814 |     -11.9363 |       -1.9587 |           127 |
| Ages 21-25 vs 30-59                             | -0.0263 | 0.0202 |    0.1912 |      -2.6005 |      -6.3744 |        1.3255 |           127 |
| Ages 20-24 vs 35-59                             | -0.0694 | 0.0239 |    0.0037 |      -6.708  |     -10.9779 |       -2.2333 |           127 |
| Ages 22-29 vs 30-49                             | -0.02   | 0.0133 |    0.1329 |      -1.9815 |      -4.5072 |        0.611  |           127 |
| Binary: ILO Gradient 3-4 occupations vs rest    | -0.0462 | 0.0358 |    0.1965 |      -4.5163 |     -10.9828 |        2.42   |           127 |
| White-collar jobs only (ISCO 1-4), salaried     |  0.0369 | 0.0305 |    0.2253 |       3.7617 |      -2.251  |       10.1442 |            66 |
| White-collar salaried, binary ILO Gradient 3-4  |  0.0621 | 0.0569 |    0.2744 |       6.4114 |      -4.8094 |       18.9548 |            66 |
| Salaried employees only (per 1 SD)              | -0.0266 | 0.0158 |    0.0931 |      -2.6245 |      -5.6008 |        0.4457 |           126 |
| Salaried employees only, binary top fifth       | -0.0674 | 0.0356 |    0.0585 |      -6.5147 |     -12.8157 |        0.2417 |           126 |
| Salaried graduates only                         |  0.0237 | 0.0359 |    0.5091 |       2.3994 |      -4.5605 |        9.8668 |           123 |
| Graduates only                                  | -0.041  | 0.0335 |    0.2206 |      -4.0163 |     -10.11   |        2.4904 |           127 |
| Exposure: GPT task score (human-rated)          | -0.0298 | 0.0177 |    0.0929 |      -2.9331 |      -6.2454 |        0.4963 |           127 |
| Exposure: AIOE (Felten et al.)                  | -0.027  | 0.0172 |    0.1169 |      -2.6675 |      -5.9019 |        0.6781 |           126 |
| Including redesigned 2025 round                 | -0.0224 | 0.014  |    0.1103 |      -2.2165 |      -4.87   |        0.511  |           127 |