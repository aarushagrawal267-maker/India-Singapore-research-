"""
Makes FAKE PLFS-style files so the whole pipeline can be tested before the
real data arrives. The fake data has a known effect built in: after ChatGPT,
young workers' employment falls by about 10% per 1 SD of AI exposure.
If the analysis prints roughly -10%, the code works.

NEVER use these files or their results in the paper.

Usage:
    PRACTICE=1 python src/make_practice_data.py
"""

import numpy as np
import pandas as pd

import config as C

assert C.PRACTICE, "Run with PRACTICE=1 so fake data stays separate."

TRUE_EFFECT = -0.10          # log points per 1 SD exposure, young, after ChatGPT
PEOPLE_PER_QUARTER = 30_000
rng = np.random.default_rng(42)

# Layout spreadsheet in the same style as the PLFS Data_Layout files.
FIELDS = [  # (field name, description, length)
    ("FI", "File Identification", 4), ("QTR", "Quarter", 2), ("VISIT", "Visit", 2),
    ("B1Q3", "Sector", 1), ("STATE", "State/Ut Code", 2), ("B1Q9", "Month of Survey", 2),
    ("B4Q5", "Gender", 1), ("B4Q6", "Age", 3), ("B4Q8", "General Educaion Level", 2),
    ("B5PT1Q3", "Usual Principal Activity: Status Code", 2),
    ("B5PT1Q5", "Usual Principal Activity: Occupation Code (NCO 2015)", 3),
    ("NSS", "NSS", 3), ("NSC", "NSC", 3), ("MULT", "Multiplier", 10),
]


def write_round(rname, info, expo):
    out = C.RAW / rname
    out.mkdir(parents=True, exist_ok=True)
    rows, pos = [], 1
    for i, (n, d, length) in enumerate(FIELDS, 1):
        rows.append([i, d, n, length, pos, pos + length - 1])
        pos += length
    layout = pd.DataFrame(rows, columns=["Sl. No.", "Description", "Field Name", "Length",
                                         "Byte Position From", "Byte Position To"])
    with pd.ExcelWriter(out / f"Data_LayoutPLFS_{rname}.xlsx") as xw:
        pd.DataFrame([["Layout of unit level data"], [""]]).to_excel(
            xw, sheet_name="PERV1", header=False, index=False)
        layout.to_excel(xw, sheet_name="PERV1", startrow=2, index=False)
        layout.head(8).to_excel(xw, sheet_name="HHV1", startrow=2, index=False)

    codes = expo["nco2015_3d"].to_numpy()
    z = expo["z_ilo_score_uw"].fillna(0).to_numpy()
    size = rng.lognormal(0, 1.2, len(codes)); size /= size.sum()
    occ_trend = rng.normal(0, 0.03, len(codes))          # occupation-wide shocks

    lines = []
    for qn in range(1, 5):
        month0 = info["start_month"] + 3 * (qn - 1)
        year = info["start_year"] + (month0 - 1) // 12
        q_cal = f"{year}Q{((month0 - 1) % 12) // 3 + 1}"
        t = (year - 2021) * 4 + int(q_cal[-1])
        post = q_cal > C.CHATGPT_QUARTER
        n = PEOPLE_PER_QUARTER
        age = rng.integers(15, 65, n)
        status = np.where(rng.random(n) < 0.6, rng.choice([11, 21, 31, 51], n), 91)
        occ_i = rng.choice(len(codes), n, p=size)
        # occupation-wide shock (should be absorbed by occupation x quarter effects)
        keep_occ = rng.random(n) < np.exp(occ_trend[occ_i] * t - 0.15)
        young = (age >= 20) & (age <= 29)
        keep_ai = rng.random(n) < np.where(young & post, np.exp(TRUE_EFFECT * (z[occ_i] - z.min())), 1)
        status = np.where((status < 90) & ~(keep_occ & keep_ai), 91, status)
        edu = rng.choice([1, 5, 8, 10, 11, 12, 13], n)
        mult = rng.integers(2000, 60000, n)
        for k in range(n):
            emp = status[k] < 90
            lines.append(
                f"{'P001':4}{'Q' + str(qn):2}{'1':>2}{rng.integers(1, 3)}{rng.integers(1, 37):02d}"
                f"{(month0 - 1) % 12 + 1:02d}{rng.integers(1, 3)}{age[k]:3d}{edu[k]:2d}"
                f"{status[k]:2d}{(codes[occ_i[k]] if emp else '   '):3}{2:3d}{2:3d}{mult[k]:10d}")
    (out / "PERV1.TXT").write_text("\n".join(lines) + "\n")
    print(f"[{rname}] wrote {len(lines):,} fake people")


if __name__ == "__main__":
    expo = pd.read_csv(C.EXPOSURE_FILE, dtype={"nco2015_3d": str})
    for r, info in C.ROUNDS.items():
        if not info["redesigned"]:
            write_round(r, info, expo)
    print(f"Built-in effect: {100 * (np.exp(TRUE_EFFECT) - 1):.1f}% per 1 SD of exposure.")
