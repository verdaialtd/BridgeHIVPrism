"""Data readiness: which analyses the data in hand can support, and what is missing for the rest.
The platform is dynamic: modules switch on as data arrive. Nothing here changes the data."""
import numpy as np, pandas as pd

PROFILES = {
    "Routine diagnostics": ["participant_id", "cohort", "age", "sex", "viral_load", "cd4"],
    "Stratification": ["cd4cd8_ratio", "intact_dna_log", "inducible_log", "ca_rna_log", "il6", "cd8_act"],
    "Response modelling": ["intervention_assigned", "outcome_response", "outcome_week"],
    "Geography and livelihood": ["country", "province", "district", "area_type", "livelihood", "income_band"],
}
MARKERS = ["total_dna_log", "intact_dna_log", "ca_rna_log", "inducible_log", "il6", "crp", "scd14", "cd4cd8_ratio", "cd8_act", "pd1_cd4", "cxcr3_tcm",
           "cd4", "cd4_pct", "cd8_abs", "cd8_pct", "wbc", "hgb", "plt", "neut_abs", "lymph_abs", "mono_abs", "time_suppressed", "ncd_count"]

def cov(df, c):
    return float(pd.to_numeric(df[c], errors="coerce").notna().mean()) if c in df and len(df) else 0.0

def assess(df, interventions=None, min_cov=0.4):
    n = len(df); out = {"n": n, "profiles": [], "modules": [], "arms": []}
    for name, cols in PROFILES.items():
        have = {c: round(float(df[c].notna().mean()), 2) if c in df and n else 0.0 for c in cols}
        out["profiles"].append({"profile": name, "fields": have, "complete": round(float(np.mean(list(have.values()))), 2)})
    mk = [m for m in MARKERS if m in df and pd.to_numeric(df[m], errors="coerce").notna().mean() >= 0.5 and pd.to_numeric(df[m], errors="coerce").nunique() > 1]
    codes = [i["code"] for i in (interventions or [])]
    arm = df["intervention_assigned"] if "intervention_assigned" in df else pd.Series([None] * n)
    resp = pd.to_numeric(df["outcome_response"], errors="coerce") if "outcome_response" in df else pd.Series([np.nan] * n)
    ok = arm.notna() & resp.notna()
    modelled = []
    for k in sorted(set(codes) | set(arm.dropna().unique())):
        m = ok & (arm == k); pos = int((resp[m] == 1).sum()); neg = int((resp[m] == 0).sum())
        good = m.sum() >= 40 and min(pos, neg) >= 8
        if good: modelled.append(k)
        out["arms"].append({"code": k, "n": int(m.sum()), "positives": pos, "negatives": neg, "ready": bool(good),
                            "need": "" if good else "at least 40 outcomes with 8 responders and 8 non-responders (have %d, %d, %d)" % (m.sum(), pos, neg)})
    sitecol = "cohort" if "cohort" in df and df["cohort"].nunique() > 1 else "country"
    sites = df[sitecol].dropna().value_counts() if sitecol in df else pd.Series(dtype=int)
    nbatch = df["batch_id"].nunique() if "batch_id" in df else 0
    ngeo = int((df["district"].notna()).sum()) if "district" in df else 0
    def mod(i, name, status, have, need=""): out["modules"].append({"id": i, "name": name, "status": status, "have": have, "need": need})
    mod("overview", "Overview and data completeness", "ready" if n >= 1 else "not ready", "%d participants" % n, "" if n else "Add or import participants")
    mod("states", "Persistence state clustering (ML) and embedding (DL)", "ready" if (n >= 30 and len(mk) >= 3) else "not ready",
        "%d participants, %d usable markers" % (n, len(mk)), "" if (n >= 30 and len(mk) >= 3) else "at least 30 participants and 3 markers with 50 percent or more values")
    r = len(modelled) >= 1
    mod("response", "Intervention response models and scorecard (ML and DL)", "ready" if r else "not ready",
        "%d interventions with enough outcomes" % len(modelled), "" if r else "log randomised outcomes: 40 or more per intervention with both responders and non-responders")
    for i, nm in (("efficiency", "Efficiency ranking"), ("monitoring", "Anticipated against actual response"), ("fairness", "Fairness by sex, subtype and area"), ("suggestions", "Lab in the loop suggestions")):
        mod(i, nm, "ready" if r else "not ready", "needs response models", "" if r else "ready once response models are")
    nf = int((sites >= 40).sum())
    mod("federated", "Federated learning across sites", "ready" if (r and nf >= 2) else "not ready", "%d sites with 40 or more rows" % nf, "" if (r and nf >= 2) else "two or more sites with outcome data")
    mod("transfer", "Transfer to an unseen cohort", "ready" if (r and nf >= 2) else "not ready", "%d sites" % len(sites), "" if (r and nf >= 2) else "two or more sites with outcome data")
    mod("geo", "Geospatial maps", "ready" if ngeo >= 10 else "not ready", "%d participants with a district" % ngeo, "" if ngeo >= 10 else "district or coordinates for at least 10 participants")
    mod("batch", "Batch effect check", "ready" if nbatch >= 2 else "not ready", "%d batches" % nbatch, "" if nbatch >= 2 else "a processing batch column with two or more batches")
    mod("qc", "Quality control and linking (ML and DL)", "ready" if n >= 20 else "not ready", "%d participants" % n, "" if n >= 20 else "at least 20 participants")
    layers = [c for c in ("omics_genomics", "omics_transcriptomics", "omics_proteomics", "omics_microbiome") if c in df and pd.to_numeric(df[c], errors="coerce").fillna(0).sum() >= 10]
    mod("omics", "Multi-omics layers linked (atlas)", "ready" if len(layers) >= 2 else "not ready", "%d layers with 10 or more people" % len(layers), "" if len(layers) >= 2 else "two or more omics layers flagged for 10 or more people, with a sample code")
    out["modelled"] = modelled; out["markers"] = mk
    return out
