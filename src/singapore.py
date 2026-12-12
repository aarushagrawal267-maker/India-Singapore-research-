"""
Singapore: the same question with Singapore's public data.

Data: Ministry of Manpower, Comprehensive Labour Force Survey, "Employed
Residents Aged 15 Years & Over by Occupation, Age and Sex" (June of each
year, 2010-2025, data.gov.sg dataset d_9392faa714d5e5809b07b10fbff2993e,
Singapore Open Data Licence). Occupations are the 8 SSOC major groups
(mapped by MOM to SSOC 2024), ages in 5-year bands, figures rounded to 100.

Exposure: ILO 2025 index (WP 140), averaged over the 4-digit ISCO-08
occupations in each major group (SSOC major groups follow ISCO-08), and put
on the same scale as the India analysis (per 1 SD of the ILO score across
3-digit occupations), so effects are comparable.

Design: as for India, a triple difference by Poisson regression:
young (20-29) vs older (30-59) x exposure x after ChatGPT (June 2023 on),
years 2015-2025, with occupation x age-band, occupation x year and
age-band x year fixed effects.

Usage:
    python src/singapore.py
"""

import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pyfixest as pf

import config as C

warnings.filterwarnings("ignore")

SG_FILE = C.ROOT / "data" / "singapore" / "employed_residents_by_occupation_age_sex.csv"
OUT = C.ROOT / "outputs" / "singapore"
FIRST_YEAR, REF_YEAR, POST_FROM = 2015, 2022, 2023

MAJOR = {  # SSOC / ISCO-08 major group
    "managers & administrators (including working proprietors)": "1",
    "professionals": "2",
    "associate professionals and technicians": "3",
    "clerical support workers": "4",
    "service and sales workers": "5",
    "craftsmen and related trades workers": "7",
    "plant and machine operators and assemblers": "8",
    "cleaners, labourers and related workers": "9",
}
YOUNG_BANDS = ["20-24", "25-29"]
OLDER_BANDS = ["30-34", "35-39", "40-44", "45-49", "50-54", "55-59"]


def exposure():
    a1 = pd.read_csv(C.ROOT / "data" / "exposure" / "ilo_wp140_tableA1.tsv", sep="\t",
                     dtype={"code4": str})
    a1["major"] = a1["code4"].str[0]
    by = a1.groupby("major")["mean"].mean()
    india = pd.read_csv(C.EXPOSURE_FILE)
    mu, sd = india["ilo_score_uw"].mean(), india["ilo_score_uw"].std()
    return pd.DataFrame({"ilo": by, "z": (by - mu) / sd})


def panel():
    d = pd.read_csv(SG_FILE)
    d = d[d["occupation"].isin(MAJOR) & (d["year"] >= FIRST_YEAR)]
    d = d[d["age"].isin(YOUNG_BANDS + OLDER_BANDS)]
    d = d.groupby(["year", "occupation", "age"], as_index=False)["employed"].sum()
    d["major"] = d["occupation"].map(MAJOR)
    d = d.join(exposure(), on="major")
    d["young"] = d["age"].isin(YOUNG_BANDS).astype(int)
    d["grp"] = np.where(d["young"] == 1, "young", "older")
    d["post"] = (d["year"] >= POST_FROM).astype(int)
    d["occ_age"] = d["major"] + "_" + d["age"]
    d["occ_y"] = d["major"] + "_" + d["year"].astype(str)
    d["age_y"] = d["age"] + "_" + d["year"].astype(str)
    d["clerical"] = (d["major"] == "4").astype(int)
    return d


def pct(b):
    return 100 * (np.exp(b) - 1)


def estimate(d, x="z", trend=False):
    """trend=True adds a pre-existing linear trend for young x exposure, so the
    estimate is the break after ChatGPT beyond the earlier trend."""
    d = d.copy()
    d["treat"] = d["young"] * d[x] * d["post"]
    d["trend"] = d["young"] * d[x] * (d["year"] - REF_YEAR)
    rhs = "treat + trend" if trend else "treat"
    rows = []
    for vc, name in [("hetero", "robust"), ({"CRV1": "major"}, "clustered by occupation (8 clusters)")]:
        f = pf.fepois(f"employed ~ {rhs} | occ_age + occ_y + age_y", data=d, vcov=vc)
        b, se = float(f.coef()["treat"]), float(f.se()["treat"])
        rows.append({"se_type": name, "coef": b, "se": se, "p_value": float(f.pvalue()["treat"]),
                     "pct_effect": pct(b), "ci_low_pct": pct(b - 1.96 * se),
                     "ci_high_pct": pct(b + 1.96 * se)})
    return rows


def event(d):
    d = d.copy()
    names = []
    for y in sorted(d["year"].unique()):
        if y == REF_YEAR:
            continue
        n = f"t_{y}"
        d[n] = d["young"] * d["z"] * (d["year"] == y)
        names.append(n)
    f = pf.fepois("employed ~ " + " + ".join(names) + " | occ_age + occ_y + age_y",
                  data=d, vcov="hetero")
    out = [{"year": REF_YEAR, "b": 0.0, "se": 0.0}]
    out += [{"year": int(n[2:]), "b": float(f.coef()[n]), "se": float(f.se()[n])} for n in names]
    e = pd.DataFrame(out).sort_values("year")
    e["pct"], e["lo"], e["hi"] = pct(e.b), pct(e.b - 1.96 * e.se), pct(e.b + 1.96 * e.se)
    return e


def trends(d):
    g = d.groupby(["year", "major", "occupation", "grp", "ilo"], as_index=False)["employed"].sum()
    base = g[g["year"].between(2019, REF_YEAR)].groupby(["major", "grp"])["employed"].mean()
    g = g.join(base.rename("base"), on=["major", "grp"])
    g["idx"] = 100 * g["employed"] / g["base"]
    return g


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = panel()
    res = []
    for label, x, tr in [("Per 1 SD of AI exposure (same scale as India)", "z", False),
                         ("Break after ChatGPT, allowing for the 2015-2022 trend", "z", True),
                         ("Clerical support workers vs other groups", "clerical", False)]:
        for r in estimate(d, x, trend=tr):
            res.append({"specification": label, **r})
    res = pd.DataFrame(res)
    res.to_csv(OUT / "results.csv", index=False)
    e = event(d)
    e.to_csv(OUT / "event_study.csv", index=False)
    t = trends(d)
    t.to_csv(OUT / "trends.csv", index=False)
    exposure().to_csv(OUT / "exposure_by_major_group.csv")
    for r in res.itertuples():
        print(f"{r.specification:48s} {r.se_type:38s} {r.pct_effect:+6.1f}% "
              f"[{r.ci_low_pct:+6.1f}, {r.ci_high_pct:+6.1f}] p={r.p_value:.3f}")
    print(e[["year", "pct", "lo", "hi"]].round(1).to_string(index=False))

    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.fill_between(e["year"], e["lo"], e["hi"], color="#c0392b", alpha=0.15, lw=0)
    ax.plot(e["year"], e["pct"], color="#c0392b", marker="o", lw=2)
    ax.axhline(0, color="black", lw=0.8)
    ax.axvline(2022.5, color="grey", ls=":", lw=1)
    ax.set_ylabel("% change in young employment\nper 1 SD more AI exposure")
    ax.set_title(f"Singapore event study (reference year {REF_YEAR}, 95% CI)", loc="left")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "fig_sg_event_study.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    main()
