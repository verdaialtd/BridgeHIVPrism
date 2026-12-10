"""Importers for routine laboratory exports.
1. Long format laboratory information system export (one row per test result), as used for the Zambia cohort diagnostics workbook.
2. Wide tab separated files (one value per participant, Male and Female columns, decimal commas).
Both produce standard Prism records. Values below the detection limit are set to the limit and flagged (vl_censored = 1)."""
import re, glob, os
import numpy as np, pandas as pd

TEST_MAP = {"CD4A": "cd4", "CD4R": "cd4_pct", "CD8A": "cd8_abs", "CD8R": "cd8_pct", "R4/8": "cd4cd8_ratio", "WBC": "wbc", "HGB": "hgb", "PLT": "plt",
            "NEUA": "neut_abs", "LYMA": "lymph_abs", "MONA": "mono_abs", "VLP4": "viral_load"}
ID_COLS = ["Study ID", "study_id", "participant_id", "ID"]

def num(x):
    """Parse a laboratory number with a decimal comma; returns (value, censored)."""
    if x is None or (isinstance(x, float) and np.isnan(x)): return None, 0
    t = str(x).strip().replace(",", ".")
    if not t or t.lower() in ("nan", "none"): return None, 0
    if re.search(r"not detected|undetect|target not|nrna|^nd$|^0$", t, re.I): return None, 1
    m = re.match(r"^<\s*([\d.]+)", t)
    if m: return float(m.group(1)), 1
    m = re.match(r"^([\d.]+)", t)
    return (float(m.group(1)), 0) if m else (None, 0)

def from_long(path, sheet=0, vl_floor=20.0):
    """Long laboratory export to one record per participant. Uses the latest validated result per test and counts visits."""
    df = pd.read_excel(path, sheet_name=sheet)
    idc = next(c for c in ID_COLS if c in df.columns)
    df = df.rename(columns={idc: "pid"}); df["pid"] = df["pid"].astype(str).str.strip()
    codec = next(c for c in df.columns if c.lower().replace(" ", "") in ("testcode", "code"))
    valid = df[df.get("Status", "Validated").astype(str).str.lower().eq("validated")] if "Status" in df else df
    valid = valid.copy(); valid["_date"] = pd.to_datetime(valid.get("Collection date"), errors="coerce", dayfirst=True)
    recs = {}; rep = {"rows": int(len(df)), "validated": int(len(valid)), "participants": int(df["pid"].nunique()), "unparsed": 0, "censored_vl": 0}
    for pid, g in valid.groupby("pid"):
        r = {"participant_id": pid, "data_source": "lis export"}
        age = pd.to_numeric(g.get("Age (years)"), errors="coerce").dropna()
        if len(age): r["age"] = float(age.iloc[-1])
        sx = g.get("Sex"); 
        if sx is not None and sx.notna().any(): r["sex"] = {"M": "male", "F": "female"}.get(str(sx.dropna().iloc[-1]).strip().upper()[:1], None)
        r["visit_count"] = int(g["_date"].dt.normalize().nunique()) if g["_date"].notna().any() else None
        for code, field in TEST_MAP.items():
            s = g[g[codec].astype(str).str.upper() == code].sort_values("_date")
            if s.empty: continue
            val, cens = num(s["Result"].iloc[-1])
            if field == "viral_load":
                if cens and val is None: val = vl_floor / 2
                if cens: r["vl_censored"] = 1; rep["censored_vl"] += 1
                elif val is not None: r["vl_censored"] = 0
            if val is None: rep["unparsed"] += 1; continue
            r[field] = val
        recs[pid] = r
    return pd.DataFrame(list(recs.values())), rep

def from_wide(folder):
    """Wide tab separated files: Age, CD4 percent, CD4 absolute, CD4:CD8, CD8 percent, CD8 absolute, Time on ART, Time on ART below 1000 copies."""
    FILES = {"Age": "age", "CD4 % of Lymphocytes": "cd4_pct", "CD4 Absolute counts": "cd4", "CD4:CD8": "cd4cd8_ratio", "CD8 % Lymphocytes": "cd8_pct",
             "CD8 Absolute counts": "cd8_abs", "Time on ART": "years_on_art", "Time on ART <1000 copies_mL": "time_suppressed"}
    rows = {}
    for nm, field in FILES.items():
        f = os.path.join(folder, nm + ".txt")
        if not os.path.exists(f): continue
        t = pd.read_csv(f, sep="\t", dtype=str, header=0, index_col=0)
        for pid, row in t.iterrows():
            pid = str(pid).strip()
            if not pid or pid == "nan": continue
            for col, v in row.items():
                x, _ = num(v)
                if x is None: continue
                r = rows.setdefault(pid, {"participant_id": pid, "data_source": "cohort tables"})
                r[field] = x
                if field == "age" and str(col).lower() in ("male", "female"): r["sex"] = str(col).lower()
    return pd.DataFrame(list(rows.values()))

def merge(a, b):
    """Combine two record tables on participant_id; values in a win, gaps are filled from b."""
    if a.empty: return b
    if b.empty: return a
    m = a.set_index("participant_id").combine_first(b.set_index("participant_id")).reset_index()
    return m
