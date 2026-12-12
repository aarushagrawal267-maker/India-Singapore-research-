"""
Step 1: read the raw PLFS person files and keep only the variables we need.

PLFS person files are fixed-width text: each variable sits at fixed character
positions, which are listed in the round's Data_Layout*.xlsx spreadsheet.
This script reads that spreadsheet, finds our variables, and saves a small
file per round in data/processed/.

Usage:
    python src/read_plfs.py --inspect     # show what it found, read nothing
    python src/read_plfs.py               # read all rounds
"""

import argparse
import re
import sys

import numpy as np
import pandas as pd

import config as C


# ---------------------------------------------------------------- layout ---
def _find_header_row(raw: pd.DataFrame):
    for i in range(min(len(raw), 30)):
        cells = [str(x).strip().lower() for x in raw.iloc[i].tolist()]
        if any("length" in c or "width" in c for c in cells) and \
           any(re.search(r"byte|position|start|from", c) for c in cells):
            return i
    return None


def parse_layout_sheet(raw: pd.DataFrame) -> pd.DataFrame | None:
    """Turn one layout sheet into a table: name, description, start, length."""
    h = _find_header_row(raw)
    if h is None:
        return None
    header = [str(x).strip().lower() for x in raw.iloc[h].tolist()]
    body = raw.iloc[h + 1:].reset_index(drop=True)
    # Byte position is sometimes split over two header rows ("From" / "To").
    sub = [str(x).strip().lower() for x in raw.iloc[h + 1].tolist()] if h + 1 < len(raw) else []
    if sub and any(s in ("from", "start") for s in sub):
        header = [f"{a} {b}".strip() if b not in ("nan", "") else a for a, b in zip(header, sub)]
        body = raw.iloc[h + 2:].reset_index(drop=True)

    def col(*pats):
        for j, name in enumerate(header):
            if any(re.search(p, name) for p in pats):
                return j
        return None

    j_len = col(r"length", r"width")
    j_from = col(r"\bfrom\b", r"start", r"byte position")
    j_name = col(r"field name", r"variable", r"^name", r"abbreviat")
    j_desc = col(r"description", r"full name", r"^item", r"particular")
    if j_len is None or (j_name is None and j_desc is None):
        return None

    out = pd.DataFrame({
        "name": body.iloc[:, j_name].astype(str).str.strip() if j_name is not None else "",
        "description": body.iloc[:, j_desc].astype(str).str.strip() if j_desc is not None else "",
        "length": pd.to_numeric(body.iloc[:, j_len], errors="coerce"),
    })
    if j_from is not None:
        out["start"] = pd.to_numeric(body.iloc[:, j_from], errors="coerce")
    out = out[out["length"].notna() & (out["length"] > 0)].copy()
    if "start" not in out or out["start"].isna().all():
        out["start"] = out["length"].cumsum().shift(fill_value=0) + 1
    out["start"] = out["start"].astype(int)
    out["length"] = out["length"].astype(int)
    if out["description"].eq("").all():
        out["description"] = out["name"]
    return out.reset_index(drop=True)


def load_layout(round_dir):
    files = sorted(round_dir.glob("*ayout*.xls*"))
    if not files:
        sys.exit(f"No layout spreadsheet (Data_Layout*.xlsx) in {round_dir}")
    sheets = pd.read_excel(files[0], sheet_name=None, header=None)
    return files[0], sheets


def pick_person_sheet(sheets: dict):
    """Choose the layout sheet for the first-visit person file."""
    parsed = {n: parse_layout_sheet(s) for n, s in sheets.items()}
    parsed = {n: t for n, t in parsed.items() if t is not None and len(t) > 10}
    for pat in C.PERSON_FILE_PATTERNS:
        for n, t in parsed.items():
            if pat.lower() in n.lower().replace(" ", "") and "rv" not in n.lower().replace("v1", ""):
                return n, t
    # Fall back to the sheet that mentions age and an occupation code.
    for n, t in parsed.items():
        text = " ".join(t["description"].str.lower())
        if " age" in f" {text}" and ("nco" in text or "occupation" in text):
            return n, t
    sys.exit("Could not find the person (first visit) sheet in the layout file.")


def match_fields(table: pd.DataFrame, round_name: str) -> dict:
    found, problems = {}, []
    overrides = C.FIELD_OVERRIDES.get(round_name, {})
    for var, pats in C.FIELD_PATTERNS.items():
        if var in overrides:
            hit = table[table["name"] == overrides[var]]
        else:
            hit = pd.DataFrame()
            for p in pats:
                m = table["description"].str.lower().str.strip().str.contains(p, regex=True, na=False) | \
                    table["name"].str.lower().str.strip().str.contains(p, regex=True, na=False)
                if m.any():
                    hit = table[m]
                    break
        if len(hit) == 0:
            problems.append(f"  - '{var}': no field found")
            continue
        if len(hit) > 1:
            problems.append(f"  - '{var}': {len(hit)} candidates, using first: "
                            + "; ".join(f"{r.name} ({r.description})" for r in hit.itertuples()))
        r = hit.iloc[0]
        found[var] = (r["name"], int(r["start"]), int(r["length"]), r["description"])
    return found, problems


def find_person_file(round_dir, sheet_name):
    txts = [p for p in round_dir.glob("*") if p.suffix.lower() in (".txt", ".dat", "")
            and p.is_file()]
    key = re.sub(r"[^a-z0-9]", "", sheet_name.lower())
    for p in txts:
        if re.sub(r"[^a-z0-9]", "", p.stem.lower()) == key:
            return p
    for pat in C.PERSON_FILE_PATTERNS:
        for p in txts:
            s = p.stem.upper()
            if pat in s and "RV" not in s.replace("V1", ""):
                return p
    return None


# ------------------------------------------------------------ Stata files ---
def find_dta_person_file(rdir):
    files = [p for p in rdir.rglob("*.dta")]
    for p in files:
        stem = re.sub(r"[^a-z0-9]", "", p.stem.lower())
        if stem.startswith(("perv1", "perfv", "cperv1")):
            return p
    return None


def read_round_dta(round_name, path, inspect_only=False):
    reader = pd.io.stata.StataReader(path)
    labels = reader.variable_labels()
    found, missing = {}, []
    overrides = C.FIELD_OVERRIDES.get(round_name, {})
    for var, (name_pat, label_pat) in C.DTA_FIELDS.items():
        if overrides:                     # a round with a full manual mapping
            if var in overrides:
                found[var] = overrides[var]
            else:
                missing.append(var)
            continue
        hit = [n for n in labels if re.search(name_pat, n, re.I)]
        if not hit:
            hit = [n for n, l in labels.items() if re.search(label_pat, str(l).strip(), re.I)]
        if hit:
            found[var] = hit[0]
        else:
            missing.append(var)
    print(f"\n[{round_name}] Stata file: {path.relative_to(C.RAW)}")
    for var, n in found.items():
        print(f"   {var:11s} <- {n:22s} {labels[n]}")
    if missing:
        print("   NOT FOUND (fix with FIELD_OVERRIDES in config.py):", ", ".join(missing))
    if inspect_only:
        return
    df = pd.read_stata(path, columns=list(found.values()), convert_categoricals=False)
    df.columns = list(found.keys())
    for v in df.columns:
        if v in ("quarter", "visit", "ups_nco", "cws_nco", "fsu", "state"):
            df[v] = df[v].astype(str).str.strip().replace({"nan": "", "<NA>": ""})
            if v in ("ups_nco", "cws_nco"):
                df[v] = df[v].str.replace(r"\.0$", "", regex=True)
        else:
            df[v] = pd.to_numeric(df[v], errors="coerce")
    df["round"] = round_name
    out = C.PROCESSED / f"plfs_{round_name}.parquet"
    C.PROCESSED.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out, index=False)
    print(f"   saved {len(df):,} people -> {out.relative_to(C.ROOT)}")


# ---------------------------------------------------------------- reading ---
def read_round(round_name: str, inspect_only=False):
    rdir = C.RAW / round_name
    if not rdir.exists():
        print(f"[{round_name}] folder {rdir} not found, skipping.")
        return
    dta = find_dta_person_file(rdir)
    if dta is not None:
        return read_round_dta(round_name, dta, inspect_only)
    layout_file, sheets = load_layout(rdir)
    sheet, table = pick_person_sheet(sheets)
    fields, problems = match_fields(table, round_name)
    data_file = find_person_file(rdir, sheet)

    print(f"\n[{round_name}] layout: {layout_file.name}, sheet: {sheet}, "
          f"data file: {data_file.name if data_file else 'NOT FOUND'}")
    for var, (name, start, length, desc) in fields.items():
        print(f"   {var:11s} <- {name:18s} bytes {start:>4}-{start + length - 1:<4} {desc}")
    if problems:
        print("  Check these (fix with FIELD_OVERRIDES in config.py):")
        print("\n".join(problems))
    if inspect_only or data_file is None:
        return

    vars_ = list(fields)
    colspecs = [(fields[v][1] - 1, fields[v][1] - 1 + fields[v][2]) for v in vars_]
    df = pd.read_fwf(data_file, colspecs=colspecs, names=vars_, header=None,
                     dtype=str)
    for v in vars_:
        if v in ("ups_nco", "quarter", "visit"):
            df[v] = df[v].str.strip()          # keep codes as text (e.g. "Q1", "011")
        else:
            df[v] = pd.to_numeric(df[v].str.strip(), errors="coerce")
    df["round"] = round_name
    out = C.PROCESSED / f"plfs_{round_name}.parquet"
    C.PROCESSED.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out, index=False)
    print(f"   saved {len(df):,} people -> {out.relative_to(C.ROOT)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--inspect", action="store_true", help="only show matched fields")
    ap.add_argument("--round", help="only this round, e.g. 2023-24")
    a = ap.parse_args()
    for r in ([a.round] if a.round else C.ROUNDS):
        read_round(r, inspect_only=a.inspect)
