"""
Build docs/data/explore_data.js for the interactive explorer (docs/index.html).

Uses only aggregate numbers that are already public:
  - the data embedded in docs/research/dashboard.html (made by build_dashboard.py;
    cells with fewer than 10 survey responses are already hidden there),
  - outputs/india/*.csv and outputs/singapore/*.csv,
  - data/exposure/nco2015_ai_exposure_3digit.csv.
No PLFS microdata is needed, so anyone can rerun it:  python src/build_explore.py
Run it again after build_dashboard.py whenever the results change.
"""
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
US_BENCHMARK = -19  # Stanford Digital Economy Lab, "Canaries in the Coal Mine" (Aug 2026 update)
PRE_QUARTERS_END = "2022Q3"
POST_QUARTERS_START = "2023Q1"

SG_NAMES = {1: "Managers and administrators", 2: "Professionals",
            3: "Associate professionals and technicians", 4: "Clerical support workers",
            5: "Service and sales workers", 7: "Craft and related trades workers",
            8: "Plant and machine operators", 9: "Cleaners, labourers and related workers"}


def dashboard_data():
    html = (DOCS / "research" / "dashboard.html").read_text()
    m = re.search(r"const D = (\{.*?\});\n", html, re.S)
    return json.loads(m.group(1))


def main():
    D = dashboard_data()
    quarters = D["quarters"]

    # India occupations: exposure, size, young/older series (thousands of workers).
    occ = []
    for x in D["occupations"]:
        y = [x["series"].get("young", {}).get(q) for q in quarters]
        o = [x["series"].get("older", {}).get(q) for q in quarters]
        both = [a + b for a, b in zip(y, o) if a is not None and b is not None]
        occ.append({"code": x["code"], "label": x["label"], "ilo": x["ilo"], "grad": x["grad"],
                    "major": int(x["code"][0]), "size": round(float(np.mean(both))) if both else 0,
                    "young": y, "older": o})

    # Share of workers (20-59, by average quarterly employment) in less exposed jobs.
    df = pd.DataFrame(occ).sort_values("ilo")
    total = df["size"].sum()
    below = {}
    for s in df["ilo"].unique():
        below[s] = 100 * df.loc[df.ilo < s, "size"].sum() / total
    for x in occ:
        x["pct_workers_less_exposed"] = round(below[x["ilo"]])

    # Singapore: employed residents by major group and age group, June 2015-2025.
    t = pd.read_csv(ROOT / "outputs" / "singapore" / "trends.csv")
    expo = pd.read_csv(ROOT / "outputs" / "singapore" / "exposure_by_major_group.csv")
    sg = []
    for major, g in t.groupby("major"):
        g = g.sort_values("year")
        sg.append({"major": int(major), "name": SG_NAMES.get(int(major), g.occupation.iloc[0]),
                   "ilo": round(float(expo.loc[expo.major == major, "ilo"].iloc[0]), 3),
                   "years": sorted(g.year.unique().tolist()),
                   "young": g[g.grp == "young"].sort_values("year").employed.astype(int).tolist(),
                   "older": g[g.grp == "older"].sort_values("year").employed.astype(int).tolist()})

    trends = {}
    for r in D["trends"]["all"]:
        trends.setdefault(f'{r["grp"]}_{r["fifth"]}', {})[r["q"]] = r["idx"]

    out = {
        "quarters": quarters, "pre_end": PRE_QUARTERS_END, "post_start": POST_QUARTERS_START,
        "occupations": occ, "singapore": sg,
        "india_trends": {k: [v.get(q) for q in quarters] for k, v in trends.items()},
        "india_event": D["event"], "sg_event": D["sg_event"],
        "headline": {
            "india": D["results"][0], "india_whitecollar": D["results"][6],
            "sg_simple": next(r for r in D["sg_results"] if r["specification"].startswith("Per 1 SD")),
            "sg_trend": next(r for r in D["sg_results"] if r["specification"].startswith("Break")),
            "us": US_BENCHMARK},
        "meta": D["meta"],
    }
    js = "window.EXPLORE = " + json.dumps(out, separators=(",", ":"), ensure_ascii=False).replace("<", "\\u003c") + ";\n"
    (DOCS / "data").mkdir(exist_ok=True)
    (DOCS / "data" / "explore_data.js").write_text(js)
    print(f"Wrote docs/data/explore_data.js ({len(js) // 1024} KB, {len(occ)} occupations)")


if __name__ == "__main__":
    main()
