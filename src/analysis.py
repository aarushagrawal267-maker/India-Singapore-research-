"""
Step 3: the analysis.

Question: after ChatGPT (Nov 2022), did employment of young workers fall in
occupations more exposed to generative AI, compared with older workers in the
same occupations?

Design (a "triple difference", estimated by Poisson regression, PPML):
  compare  young vs older workers           (difference 1)
  in       more vs less AI-exposed jobs     (difference 2)
  before   vs after ChatGPT                 (difference 3)
Occupation x quarter fixed effects absorb anything that hits a whole
occupation (e.g. an IT slowdown hitting everyone). What is left is whether
young workers specifically lost ground in exposed jobs.

Outputs (in outputs/):
  fig1_trends.png       young vs older employment, most vs least exposed jobs
  fig2_event_study.png  effect quarter by quarter (checks pre-trends)
  results.csv           all estimates, including robustness checks
  summary.md            plain-language summary of the numbers

Usage:
    python src/analysis.py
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


# ----------------------------------------------------------------- panel ---
def make_panel(cells, young=C.YOUNG, older=C.OLDER, graduates_only=False,
               expo_col="z_ilo_score_uw", include_redesigned=False, salaried_only=False,
               white_collar=False, high_def="fifth"):
    d = cells.copy()
    if salaried_only:
        d = d[d["salaried"]]
    if white_collar:                       # ISCO major groups 1-4: managers to clerks
        d = d[d["nco3"].str[0].isin(list("1234"))]
    if not include_redesigned:
        d = d[~d["redesigned"]]
    if graduates_only:
        d = d[d["graduate"]]
    d = d[d[expo_col].notna()]
    d["grp"] = np.select([d["age"].between(*young), d["age"].between(*older)],
                         ["young", "older"], default="")
    d = d[d["grp"] != ""]
    p = d.groupby(["quarter_cal", "nco3", "grp"], as_index=False)["emp"].sum()

    # Balanced panel: every occupation x group x quarter, zero if nobody found.
    full = pd.MultiIndex.from_product(
        [sorted(p["quarter_cal"].unique()), sorted(p["nco3"].unique()), ["young", "older"]],
        names=["quarter_cal", "nco3", "grp"]).to_frame(index=False)
    p = full.merge(p, how="left").fillna({"emp": 0.0})
    p = p.merge(d.drop_duplicates("nco3")[["nco3", expo_col, "isco_label", "ilo_max_gradient"]],
                on="nco3")
    p = p.rename(columns={expo_col: "z"})

    p["young"] = (p["grp"] == "young").astype(int)
    p["post"] = (p["quarter_cal"] > C.CHATGPT_QUARTER).astype(int)
    p["transition"] = (p["quarter_cal"] == C.CHATGPT_QUARTER).astype(int)
    p["occ_grp"] = p["nco3"] + "_" + p["grp"]
    p["occ_q"] = p["nco3"] + "_" + p["quarter_cal"]
    p["grp_q"] = p["grp"] + "_" + p["quarter_cal"]

    # Exposure fifths, weighted by pre-ChatGPT employment.
    pre = p[p["quarter_cal"] <= C.REFERENCE_QUARTER].groupby("nco3")["emp"].sum()
    occ = p.drop_duplicates("nco3")[["nco3", "z"]].set_index("nco3").join(pre).sort_values("z")
    cum = occ["emp"].cumsum() / occ["emp"].sum()
    occ["fifth"] = np.minimum((cum * 5).apply(np.ceil), 5).astype(int)
    p = p.merge(occ[["fifth"]], left_on="nco3", right_index=True)
    if high_def == "ilo_grad34":           # ILO's own highest-exposure categories
        p["high"] = p["ilo_max_gradient"].isin(["Gradient 3", "Gradient 4"]).astype(int)
    else:
        p["high"] = (p["fifth"] == 5).astype(int)
    return p


# ------------------------------------------------------------- estimates ---
def did(p, binary=False):
    d = p[p["transition"] == 0].copy()
    x = d["high"] if binary else d["z"]
    d["treat"] = d["young"] * x * d["post"]
    fit = pf.fepois("emp ~ treat | occ_grp + occ_q + grp_q", data=d, vcov={"CRV1": "nco3"})
    b, se = float(fit.coef()["treat"]), float(fit.se()["treat"])
    return b, se, fit.pvalue()["treat"], d["nco3"].nunique()


def event_study(p):
    d = p.copy()
    qs = sorted(d["quarter_cal"].unique())
    names = []
    for q in qs:
        if q == C.REFERENCE_QUARTER:
            continue
        n = "t_" + q
        d[n] = d["young"] * d["z"] * (d["quarter_cal"] == q)
        names.append(n)
    fit = pf.fepois("emp ~ " + " + ".join(names) + " | occ_grp + occ_q + grp_q",
                    data=d, vcov={"CRV1": "nco3"})
    rows = [{"quarter": C.REFERENCE_QUARTER, "b": 0.0, "se": 0.0}]
    for n in names:
        rows.append({"quarter": n[2:], "b": fit.coef()[n], "se": fit.se()[n]})
    return pd.DataFrame(rows).sort_values("quarter").reset_index(drop=True)


def pct(b):
    return 100 * (np.exp(b) - 1)


# ----------------------------------------------------------------- plots ---
def _stamp(fig):
    if C.PRACTICE:
        fig.text(0.5, 0.5, "PRACTICE DATA - NOT REAL", ha="center", va="center",
                 fontsize=30, color="grey", alpha=0.25, rotation=20)

def plot_trends(p, path):
    g = (p[p["fifth"].isin([1, 5])]
         .groupby(["quarter_cal", "grp", "fifth"], as_index=False)["emp"].sum())
    base = (g[g["quarter_cal"] <= C.REFERENCE_QUARTER]
            .groupby(["grp", "fifth"])["emp"].mean().rename("base"))
    g = g.join(base, on=["grp", "fifth"])
    g["index"] = 100 * g["emp"] / g["base"]

    fig, ax = plt.subplots(figsize=(8, 4.6))
    style = {("young", 5): ("#c0392b", "-", "Young (20-29), most exposed fifth"),
             ("young", 1): ("#c0392b", "--", "Young (20-29), least exposed fifth"),
             ("older", 5): ("#2c3e50", "-", "Older (30-59), most exposed fifth"),
             ("older", 1): ("#2c3e50", "--", "Older (30-59), least exposed fifth")}
    qs = sorted(g["quarter_cal"].unique())
    for (grp, fifth), (col, ls, lab) in style.items():
        s = g[(g["grp"] == grp) & (g["fifth"] == fifth)].set_index("quarter_cal").reindex(qs)
        ax.plot(range(len(qs)), s["index"], color=col, ls=ls, lw=2, marker="o", ms=3, label=lab)
    ax.axvline(qs.index(C.CHATGPT_QUARTER), color="grey", lw=1, ls=":")
    ax.text(qs.index(C.CHATGPT_QUARTER) + 0.1, ax.get_ylim()[1] * 0.99, "ChatGPT", va="top",
            fontsize=9, color="grey")
    ax.axhline(100, color="lightgrey", lw=0.8)
    ax.set_xticks(range(len(qs)), qs, rotation=45, ha="right", fontsize=8)
    ax.set_ylabel("Employment (pre-ChatGPT average = 100)")
    ax.set_title("Employment by age group and AI exposure, India (PLFS)", loc="left")
    ax.legend(fontsize=8, frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    _stamp(fig)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


def plot_event(es, path):
    fig, ax = plt.subplots(figsize=(8, 4.2))
    x = range(len(es))
    y = pct(es["b"])
    lo, hi = pct(es["b"] - 1.96 * es["se"]), pct(es["b"] + 1.96 * es["se"])
    ax.fill_between(x, lo, hi, color="#c0392b", alpha=0.15, lw=0)
    ax.plot(x, y, color="#c0392b", marker="o", lw=2)
    ax.axhline(0, color="black", lw=0.8)
    q = list(es["quarter"])
    ax.axvline(q.index(C.CHATGPT_QUARTER), color="grey", lw=1, ls=":")
    ax.set_xticks(list(x), q, rotation=45, ha="right", fontsize=8)
    ax.set_ylabel("% change in young employment\nper 1 SD more AI exposure")
    ax.set_title(f"Event study (reference quarter {C.REFERENCE_QUARTER}, 95% CI)", loc="left")
    ax.spines[["top", "right"]].set_visible(False)
    _stamp(fig)
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)


# ------------------------------------------------------------------ main ---
def main():
    C.OUTPUTS.mkdir(exist_ok=True)
    cells = pd.read_parquet(C.PROCESSED / C.CELLS_NAME)
    base = make_panel(cells)

    plot_trends(base, C.OUTPUTS / "fig1_trends.png")
    es = event_study(base)
    es.to_csv(C.OUTPUTS / "event_study.csv", index=False)
    plot_event(es, C.OUTPUTS / "fig2_event_study.png")

    specs = [("Main: ages 20-29 vs 30-59, ILO index (per 1 SD)", {}, False),
             ("Main, binary: most exposed fifth vs rest", {}, True)]
    for y, o in C.ALT_AGE_GROUPS:
        specs.append((f"Ages {y[0]}-{y[1]} vs {o[0]}-{o[1]}", {"young": y, "older": o}, False))
    specs += [("Binary: ILO Gradient 3-4 occupations vs rest", {"high_def": "ilo_grad34"}, True),
              ("White-collar jobs only (ISCO 1-4), salaried", {"white_collar": True, "salaried_only": True}, False),
              ("White-collar salaried, binary ILO Gradient 3-4",
               {"white_collar": True, "salaried_only": True, "high_def": "ilo_grad34"}, True),
              ("Salaried employees only (per 1 SD)", {"salaried_only": True}, False),
              ("Salaried employees only, binary top fifth", {"salaried_only": True}, True),
              ("Salaried graduates only", {"salaried_only": True, "graduates_only": True}, False),
              ("Graduates only", {"graduates_only": True}, False),
              ("Exposure: GPT task score (human-rated)", {"expo_col": "z_gpt_beta_human_w"}, False),
              ("Exposure: AIOE (Felten et al.)", {"expo_col": "z_AIOE_w"}, False)]
    if cells["redesigned"].any():
        specs.append(("Including redesigned 2025 round", {"include_redesigned": True}, False))

    rows = []
    for label, kw, binary in specs:
        p = base if not kw else make_panel(cells, **kw)
        b, se, pv, n_occ = did(p, binary=binary)
        rows.append({"specification": label, "coef": b, "se": se, "p_value": pv,
                     "pct_effect": pct(b), "ci_low_pct": pct(b - 1.96 * se),
                     "ci_high_pct": pct(b + 1.96 * se), "occupations": n_occ})
        print(f"{label:52s} {pct(b):+6.1f}%  [{pct(b - 1.96 * se):+6.1f}, "
              f"{pct(b + 1.96 * se):+6.1f}]  p={pv:.3f}")
    res = pd.DataFrame(rows)
    res.to_csv(C.OUTPUTS / "results.csv", index=False)

    pre = es[es["quarter"] < C.REFERENCE_QUARTER]
    pre_sig = (np.abs(pre["b"] / pre["se"]) > 1.96).sum()
    m = res.iloc[0]
    with open(C.OUTPUTS / "summary.md", "w") as f:
        f.write("# Results summary\n\n")
        f.write(f"Quarters: {base['quarter_cal'].min()} to {base['quarter_cal'].max()}, "
                f"{base['nco3'].nunique()} occupations.\n\n")
        f.write(f"**Main estimate:** after ChatGPT, for each 1 SD more AI exposure, employment "
                f"of 20-29-year-olds changed by {m.pct_effect:+.1f}% relative to 30-59-year-olds "
                f"in the same occupations (95% CI {m.ci_low_pct:+.1f}% to {m.ci_high_pct:+.1f}%, "
                f"p = {m.p_value:.3f}).\n\n")
        f.write(f"**Pre-trend check:** {pre_sig} of {len(pre)} pre-ChatGPT quarters differ "
                f"significantly from the reference quarter (ideally 0).\n\n")
        f.write(res.round(4).to_markdown(index=False))
    print(f"\nSaved figures, results.csv and summary.md to {C.OUTPUTS.relative_to(C.ROOT)}/")


if __name__ == "__main__":
    main()
