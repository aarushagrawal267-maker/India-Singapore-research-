"""
Rebuild docs/research/dashboard.html from the latest results (aggregate data only).
Run after analysis.py and singapore.py:  python src/build_dashboard.py
Needs data/processed/cells.parquet (India) on this computer.
"""
import json
import warnings

import numpy as np
import pandas as pd

import analysis as A
import config as C

warnings.filterwarnings("ignore")
SG = C.ROOT / "outputs" / "singapore"


def trend(cells, kw):
    p = A.make_panel(cells, **kw)
    g = p[p.fifth.isin([1, 5])].groupby(["quarter_cal", "grp", "fifth"], as_index=False)["emp"].sum()
    base = g[g.quarter_cal <= C.REFERENCE_QUARTER].groupby(["grp", "fifth"])["emp"].mean().rename("base")
    g = g.join(base, on=["grp", "fifth"])
    g["idx"] = (100 * g.emp / g.base).round(1)
    return g[["quarter_cal", "grp", "fifth", "idx"]].rename(columns={"quarter_cal": "q"}).to_dict("records")


def main():
    cells = pd.read_parquet(C.PROCESSED / "cells.parquet")
    out = {}
    res = pd.read_csv(C.OUTPUTS / "results.csv")
    out["results"] = res[["specification", "pct_effect", "ci_low_pct", "ci_high_pct", "p_value"]].round(2).to_dict("records")
    es = pd.read_csv(C.OUTPUTS / "event_study.csv")
    es["pct"] = 100 * (np.exp(es.b) - 1)
    es["lo"] = 100 * (np.exp(es.b - 1.96 * es.se) - 1)
    es["hi"] = 100 * (np.exp(es.b + 1.96 * es.se) - 1)
    out["event"] = es[["quarter", "pct", "lo", "hi"]].round(2).to_dict("records")
    out["trends"] = {"all": trend(cells, {}), "salaried": trend(cells, {"salaried_only": True}),
                     "whitecollar": trend(cells, {"salaried_only": True, "white_collar": True})}

    # Job explorer: main period only; cells with < 10 survey responses hidden.
    main_cells = cells[~cells.redesigned]
    d = main_cells.copy()
    d["grp"] = np.select([d.age.between(*C.YOUNG), d.age.between(*C.OLDER)], ["young", "older"], "")
    d = d[d.grp != ""]
    o = d.groupby(["nco3", "isco_label", "quarter_cal", "grp"], as_index=False).agg(emp=("emp", "sum"), n=("n", "sum"))
    o.loc[o.n < 10, "emp"] = np.nan
    expo = pd.read_csv(C.EXPOSURE_FILE, dtype={"nco2015_3d": str}).rename(columns={"nco2015_3d": "nco3"})
    occ = []
    for (code, label), g in o.groupby(["nco3", "isco_label"]):
        e = expo[expo.nco3 == code].iloc[0]
        occ.append({"code": code, "label": label,
                    "ilo": None if pd.isna(e.ilo_score_uw) else round(float(e.ilo_score_uw), 3),
                    "grad": "n/a" if pd.isna(e.ilo_max_gradient) else e.ilo_max_gradient,
                    "total": float(g.emp.sum()),
                    "series": {grp: {r.quarter_cal: (None if pd.isna(r.emp) else int(round(r.emp / 1e3)))
                                     for r in gg.itertuples()} for grp, gg in g.groupby("grp")}})
    occ.sort(key=lambda x: -x["total"])
    for x in occ:
        x.pop("total")
    out["occupations"] = occ
    out["quarters"] = sorted(main_cells.quarter_cal.unique().tolist())
    n = sum(len(pd.read_parquet(C.PROCESSED / f"plfs_{r}.parquet", columns=["age"])) for r in C.ROUNDS
            if (C.PROCESSED / f"plfs_{r}.parquet").exists())
    out["meta"] = {"records": int(n), "occupations": len(occ)}

    r = pd.read_csv(SG / "results.csv")
    r = r[r.se_type.str.startswith("clustered")]
    out["sg_results"] = r[["specification", "pct_effect", "ci_low_pct", "ci_high_pct", "p_value"]].round(2).to_dict("records")
    e = pd.read_csv(SG / "event_study.csv")
    out["sg_event"] = e.assign(quarter=e.year.astype(str))[["quarter", "pct", "lo", "hi"]].round(2).to_dict("records")

    data = json.dumps(out, separators=(",", ":")).replace("<", "\\u003c")
    tpl = (C.ROOT / "docs" / "research" / "dashboard_template.html").read_text()
    (C.ROOT / "docs" / "research" / "dashboard.html").write_text(tpl.replace("__DATA__", data))
    print("Wrote docs/research/dashboard.html")


if __name__ == "__main__":
    main()
