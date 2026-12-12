"""
Step 2: turn the person files into an employment table.

For every calendar quarter, occupation (NCO-2015, 3 digits), single year of
age and graduate/non-graduate, it adds up the survey weights of employed
people. That estimates how many people in India held that kind of job.
The AI-exposure scores are then attached to each occupation.

Usage:
    python src/build_panel.py
"""

import re

import numpy as np
import pandas as pd

import config as C


def quarter_label(round_name: str, q) -> str | None:
    """Turn the round's quarter number (1-4) into a calendar quarter like 2022Q3."""
    m = re.search(r"\d+", str(q))
    if not m:
        return None
    qn = (int(m.group()) - 1) % 4 + 1      # PLFS panels number quarters Q1-Q8
    info = C.ROUNDS[round_name]
    month0 = info["start_month"] + 3 * (qn - 1)          # first month of that quarter
    year = info["start_year"] + (month0 - 1) // 12
    month = (month0 - 1) % 12 + 1
    return f"{year}Q{(month - 1) // 3 + 1}"


def load_round(round_name: str) -> pd.DataFrame | None:
    f = C.PROCESSED / f"plfs_{round_name}.parquet"
    if not f.exists():
        print(f"[{round_name}] no processed file, skipping (run read_plfs.py first).")
        return None
    df = pd.read_parquet(f)
    n0 = len(df)

    if "visit" in df:                                     # first visits only
        v = df["visit"].astype(str).str.extract(r"(\d)")[0]
        df = df[v.isna() | (v == "1")]
    df["quarter_cal"] = [quarter_label(round_name, q) for q in df["quarter"]]

    if {"nss", "nsc"} <= set(df.columns):
        df["w"] = C.person_weight(df["mult"], df["nss"], df["nsc"])
    else:
        print(f"[{round_name}] NSS/NSC not found: using MULT/100 as weight. VERIFY.")
        df["w"] = df["mult"] / 100.0

    # Drop records with broken weights (see WEIGHT_OUTLIER_FACTOR in config).
    med = df.groupby(["quarter", "state", "sector"])["w"].transform("median")
    bad = df["w"] > C.WEIGHT_OUTLIER_FACTOR * med
    if bad.any():
        print(f"[{round_name}] dropped {int(bad.sum())} records with weights >"
              f"{C.WEIGHT_OUTLIER_FACTOR}x their state-sector median "
              f"({df.loc[bad, 'w'].sum() / 1e6:,.0f} million weighted people)")
    df["weight_outlier"] = bad
    df = df[~bad] if not C.KEEP_WEIGHT_OUTLIERS else df

    df = df[df["age"].between(15, 64)]
    df["employed"] = df["ups_status"].isin(C.EMPLOYED_CODES)
    df["graduate"] = df["edu"].isin(C.GRADUATE_EDU_CODES)
    df["salaried"] = df["ups_status"] == 31          # regular wage/salaried employee
    df["nco3"] = (df["ups_nco"].astype(str).str.replace(r"\D", "", regex=True)
                  .str.zfill(3).str[:3])
    df.loc[~df["employed"], "nco3"] = None
    df["redesigned"] = C.ROUNDS[round_name]["redesigned"]

    print(f"[{round_name}] {n0:,} records -> {len(df):,} aged 15-64, "
          f"{int(df['employed'].sum()):,} employed; quarters: "
          f"{sorted(df['quarter_cal'].dropna().unique())}")
    return df


def main():
    frames = [d for r in C.ROUNDS if (d := load_round(r)) is not None]
    if not frames:
        raise SystemExit("No data found.")
    people = pd.concat(frames, ignore_index=True)

    # Population by quarter x age x graduate (for employment rates later).
    pop = (people.groupby(["quarter_cal", "redesigned", "age", "graduate"], as_index=False)
                 .agg(pop=("w", "sum")))

    emp = people[people["employed"]]
    cells = (emp.groupby(["quarter_cal", "redesigned", "nco3", "age", "graduate", "salaried"],
                         as_index=False)
                .agg(emp=("w", "sum"), n=("w", "size")))

    expo = pd.read_csv(C.EXPOSURE_FILE, dtype={"nco2015_3d": str})
    expo = expo.rename(columns={"nco2015_3d": "nco3"})
    keep = ["nco3", "isco_label", "ilo_score_uw", "z_ilo_score_uw", "ilo_max_gradient",
            "z_gpt_beta_human_w", "z_gpt_beta_model_w", "z_AIOE_w"]
    cells = cells.merge(expo[keep], on="nco3", how="left")

    unmatched = cells.loc[cells["ilo_score_uw"].isna()]
    share = unmatched["emp"].sum() / cells["emp"].sum()
    print(f"\nEmployment with no ILO exposure score: {share:.1%} "
          f"(codes: {sorted(unmatched['nco3'].unique())[:15]})")

    cells.to_parquet(C.PROCESSED / C.CELLS_NAME, index=False)
    pop.to_parquet(C.PROCESSED / "population.parquet", index=False)
    print(f"Saved {len(cells):,} cells -> {(C.PROCESSED / C.CELLS_NAME).relative_to(C.ROOT)}")


if __name__ == "__main__":
    main()
