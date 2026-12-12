"""
Settings for the project. Change things here, not inside the other scripts.

Every setting marked VERIFY must be checked against the PLFS README and
instruction manual that come with each data download before the final run.
"""

from pathlib import Path

import os

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"            # put each PLFS round in its own subfolder here
PROCESSED = ROOT / "data" / "processed"
OUTPUTS = ROOT / "outputs" / "india"

# Practice mode (fake data) writes to separate folders so it never mixes
# with the real results. Turned on by: PRACTICE=1 python src/...
PRACTICE = os.environ.get("PRACTICE") == "1"
if PRACTICE:
    RAW = ROOT / "data" / "practice_raw"
    PROCESSED = ROOT / "data" / "practice"
    OUTPUTS = ROOT / "outputs_practice"
EXPOSURE_FILE = ROOT / "data" / "exposure" / "nco2015_ai_exposure_3digit.csv"

# ---------------------------------------------------------------------------
# PLFS rounds. Folder name under data/raw/ -> first calendar month of the round.
# Annual rounds run July-June. Quarter 1 = Jul-Sep, Q2 = Oct-Dec, Q3 = Jan-Mar,
# Q4 = Apr-Jun. NCO-2015 occupation codes start with the 2021-22 round.
# The 2025 round uses a new survey design, so it is kept as a separate check.
# ---------------------------------------------------------------------------
ROUNDS = {
    "2021-22": {"start_year": 2021, "start_month": 7, "redesigned": False},
    "2022-23": {"start_year": 2022, "start_month": 7, "redesigned": False},
    "2023-24": {"start_year": 2023, "start_month": 7, "redesigned": False},
    "2025":    {"start_year": 2025, "start_month": 1, "redesigned": True},
}

# Person-level first-visit file in each round (rural + urban). Matched by name.
PERSON_FILE_PATTERNS = ["PERV1", "PER_FV", "PER"]

# ChatGPT was released on 30 November 2022. Oct-Dec 2022 is a transition
# quarter and is left out of the before/after comparison.
CHATGPT_QUARTER = "2022Q4"
REFERENCE_QUARTER = "2022Q3"     # last full quarter before ChatGPT

# ---------------------------------------------------------------------------
# Who counts as young. Main definition, plus alternatives for robustness.
# ---------------------------------------------------------------------------
YOUNG = (20, 29)
OLDER = (30, 59)
ALT_AGE_GROUPS = [((21, 25), (30, 59)), ((20, 24), (35, 59)), ((22, 29), (30, 49))]

# Usual principal status codes that count as employed (PLFS codes 11-51). VERIFY
EMPLOYED_CODES = {11, 12, 21, 31, 41, 42, 51}

# General education codes for graduate and above. VERIFY in instruction manual.
GRADUATE_EDU_CODES = {12, 13}

# ---------------------------------------------------------------------------
# How to find each variable in a round's layout spreadsheet.
# The reader searches the description (and name) of every field for these
# patterns. If a round's layout uses different wording, add an exact field
# name in FIELD_OVERRIDES, e.g. FIELD_OVERRIDES["2023-24"]["age"] = "b4q6_perv1".
# ---------------------------------------------------------------------------
FIELD_PATTERNS = {
    "quarter":   [r"^quarter$", r"\bqtr\b"],
    "visit":     [r"^visit$"],
    "sector":    [r"^sector$"],
    "state":     [r"state.*code", r"^state"],
    "month":     [r"month of survey"],
    "age":       [r"^age$"],
    "sex":       [r"^gender$", r"^sex$"],
    "edu":       [r"general educa"],
    "ups_status":[r"usual principal.*status", r"principal activity.*status", r"ps.*status code"],
    "ups_nco":   [r"usual principal.*(?:nco|occupation)", r"principal activity.*(?:nco|occupation)", r"ps.*nco"],
    "nss":       [r"^nss$", r"ns count.*sub-?sample", r"^ns count"],
    "nsc":       [r"^nsc$", r"ns count.*combined", r"ns count.*sector x stratum x substratum$"],
    "mult":      [r"multiplier", r"^mult", r"\bmlt\b"],
}

FIELD_OVERRIDES = {r: {} for r in ROUNDS}
# The redesigned 2025 round uses new variable names (file cperv12025.dta).
FIELD_OVERRIDES["2025"] = {
    "quarter": "qtr", "visit": "visit", "sector": "sec", "state": "st", "fsu": "mfsu",
    "age": "age", "sex": "sex", "edu": "gedu_lvl", "ups_status": "pas",
    "ups_nco": "ocu_pas", "cws_status": "acws", "cws_nco": "ocu_cws",
    "nsc": "nsc", "mult": "mult",
}

# Stata (.dta) files from microdata.gov.in. Each variable is found by its
# variable name first, then by its label. (name pattern, label pattern)
DTA_FIELDS = {
    "quarter":    (r"^qtr", r"^quarter$"),
    "visit":      (r"^visit", r"^visit$"),
    "sector":     (r"^b1q3_", r"^sector$"),
    "state":      (r"^state_", r"^state"),
    "fsu":        (r"^b1q1_", r"^fsu$"),
    "age":        (r"^b4q6_", r"^age$"),
    "sex":        (r"^b4q5_", r"^(sex|gender)$"),
    "edu":        (r"^b4q8_", r"general educa"),
    "ups_status": (r"^b5pt1q3_", r"^status code$"),
    "ups_nco":    (r"^b5pt1q6_", r"^occupation code \(nco\)$"),
    "cws_status": (r"^b6q5_perv1$", r"current weekly status \(cws\)"),
    "cws_nco":    (r"^b6q7_perv1$", r"occupation code \(cws\)"),
    "nss":        (r"^nss_(?!region)", r"x sub-?sample$"),
    "nsc":        (r"^nsc_", r"x substratum$"),
    "mult":       (r"^mult", r"multiplier"),
    "no_qtr":     (r"^no_qtr", r"^occur"),
}

# Records whose weight is more than this many times the median weight of the
# same round x quarter x state x sector are treated as data errors and
# dropped (one Assam village in Jul-Sep 2022 has a weight ~200x its
# neighbours). analysis.py also reports results with them kept.
WEIGHT_OUTLIER_FACTOR = 50
KEEP_WEIGHT_OUTLIERS = os.environ.get("KEEP_OUTLIERS") == "1"   # robustness run
CELLS_NAME = "cells_keep_outliers.parquet" if KEEP_WEIGHT_OUTLIERS else "cells.parquet"
if KEEP_WEIGHT_OUTLIERS:
    OUTPUTS = OUTPUTS.parent / (OUTPUTS.name + "_keep_outliers")

# Survey weight. PLFS README rule for combined sub-samples (VERIFY per round):
# weight = MULT/100 if NSS == NSC, else MULT/200.
def person_weight(mult, nss, nsc):
    import numpy as np
    return np.where(nss == nsc, mult / 100.0, mult / 200.0)
