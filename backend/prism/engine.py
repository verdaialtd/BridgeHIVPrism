"""Analytics engine. Dynamic: it uses whatever fields, interventions and sites the data contain, and skips any analysis the data cannot yet support
(see readiness.py). Outputs are indicative decision support, never a diagnosis.
Machine learning (ML): k-means states, logistic regression, gradient boosting, permutation importance, conformal prediction, federated averaging.
Deep learning (DL): feed-forward neural network (64-32-16) for response, autoencoder for the profile embedding."""
import warnings, time
import numpy as np, pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, brier_score_loss, silhouette_score, adjusted_rand_score
from sklearn.model_selection import KFold, train_test_split
from sklearn.neural_network import MLPClassifier, MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from . import fedlearn, readiness, quality
from .catalogue import screen
from .datadict import STD_FEATURES, INTERVENTION_CODES, BY_NAME

warnings.filterwarnings("ignore")
LAB_LOG = ["inducible_log", "ca_rna_log", "total_dna_log", "intact_dna_log"]
STATE_PRIMARY = ["total_dna_log", "intact_dna_log", "ca_rna_log", "inducible_log", "il6", "crp", "scd14", "cd4cd8_ratio", "cd8_act", "pd1_cd4", "cxcr3_tcm", "ncd_count"]
STATE_ROUTINE = ["cd4", "cd4_pct", "cd8_abs", "cd8_pct", "cd4cd8_ratio", "wbc", "hgb", "plt", "neut_abs", "lymph_abs", "mono_abs", "time_suppressed", "years_on_art"]
STATE_CAND = STATE_PRIMARY + [c for c in STATE_ROUTINE if c not in STATE_PRIMARY]
PHRASE = {"total_dna_log": "high total HIV DNA", "intact_dna_log": "high intact provirus", "ca_rna_log": "high active transcription",
          "inducible_log": "high inducible reservoir", "il6": "high IL-6", "crp": "high CRP", "scd14": "high sCD14", "cd4cd8_ratio": "high CD4:CD8",
          "cd8_act": "high CD8 activation", "pd1_cd4": "high PD-1", "cxcr3_tcm": "high CXCR3+ memory cells", "ncd_count": "high NCD burden", "cd4": "high CD4 count",
          "cd4_pct": "high CD4 %", "cd8_abs": "high CD8 count", "cd8_pct": "high CD8 %", "wbc": "high white cells", "hgb": "high haemoglobin", "plt": "high platelets",
          "neut_abs": "high neutrophils", "lymph_abs": "high lymphocytes", "mono_abs": "high monocytes", "time_suppressed": "long viral suppression"}
LAB_FEATS = {"total_dna_log", "intact_dna_log", "ca_rna_log", "inducible_log", "il6", "crp", "scd14", "cd4cd8_ratio", "cd8_act", "pd1_cd4", "cxcr3_tcm"}
MAP_FEATS = {"distance_km", "income_band", "food_insecure", "area_rural", "area_peri", "area_suburban", "area_urban"}
CLIN_ONLY = ["age", "female", "years_on_art", "vl_log", "cd4", "art_adherence", "ncd_count", "bmi"]
ALPHA = 0.2

def pillar(f):
    return "lab" if (f in LAB_FEATS or f.startswith("exvivo")) else "mapping" if f in MAP_FEATS else "custom" if f.startswith("x_") else "routine"

def f4(x):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return round(x, 4) if np.isfinite(x) else None

def phrase(f, up=True):
    p = PHRASE.get(f, ("high " if up else "low ") + f)
    return p if up else (p.replace("high ", "low ").replace("long ", "short "))

def featurize(df, codes=INTERVENTION_CODES, extra=()):
    X = pd.DataFrame(index=df.index)
    g = lambda c: pd.to_numeric(df[c], errors="coerce") if c in df else pd.Series(np.nan, index=df.index)
    sex = df["sex"] if "sex" in df else pd.Series(None, index=df.index, dtype=object)
    X["age"] = g("age"); X["female"] = np.where(sex.isna(), np.nan, (sex == "female").astype(float))
    skip = {"age", "female", "vl_log", "ncd_count", "subtype_A", "subtype_C", "subtype_D", "area_rural", "area_peri", "area_suburban", "area_urban"}
    for c in STD_FEATURES:
        if c not in skip: X[c] = g(c)
    X["vl_log"] = np.log10(g("viral_load") + 1)
    X["ncd_count"] = pd.concat([g(c) for c in ("hypertension", "diabetes", "ckd", "cvd")], axis=1).sum(axis=1, min_count=1)
    st = df["hiv_subtype"] if "hiv_subtype" in df else pd.Series(None, index=df.index, dtype=object)
    for s in "ACD": X["subtype_" + s] = np.where(st.isna(), np.nan, (st == s).astype(float))
    ar = df["area_type"] if "area_type" in df else pd.Series(None, index=df.index, dtype=object)
    for a, nme in (("rural", "area_rural"), ("peri-urban", "area_peri"), ("suburban", "area_suburban"), ("urban", "area_urban")): X[nme] = np.where(ar.isna(), np.nan, (ar == a).astype(float))
    for k in codes: X["exvivo_" + k] = g("exvivo_" + k)
    for c in extra: X[c] = g(c)
    return X[list(STD_FEATURES) + ["exvivo_" + k for k in codes] + list(extra)].astype(float)

def plan_features(X, min_cov=0.4):
    return [c for c in X.columns if X[c].notna().mean() >= min_cov and X[c].nunique(dropna=True) > 1]

def batch_offsets(df, min_n=5):
    """Per-batch median shift of laboratory values (log scale) relative to the global median."""
    if "batch_id" not in df or df["batch_id"].isna().all(): return {}
    out = {}
    for c in LAB_LOG + ["il6"]:
        if c not in df: continue
        v = pd.to_numeric(df[c], errors="coerce")
        if c == "il6": v = np.log(v.clip(lower=0.01))
        gm = v.median()
        out[c] = {b: float(v[df["batch_id"] == b].median() - gm) for b, n in df["batch_id"].value_counts().items() if n >= min_n and v[df["batch_id"] == b].notna().sum() >= min_n}
    return out

def apply_batch(df, offs):
    df = df.copy()
    if not offs or "batch_id" not in df: return df
    for c, m in offs.items():
        if c not in df: continue
        v = pd.to_numeric(df[c], errors="coerce"); sh = df["batch_id"].map(m).fillna(0.0)
        df[c] = np.exp(np.log(v.clip(lower=0.01)) - sh) if c == "il6" else v - sh
    return df

def eta2(df, cols):
    out = {}
    for c in cols:
        if c not in df: continue
        v = pd.to_numeric(df[c], errors="coerce"); ok = v.notna() & df["batch_id"].notna()
        if ok.sum() < 30: continue
        v, b = v[ok], df.loc[ok, "batch_id"]; gm = v.mean()
        ssb = sum(len(v[b == k]) * (v[b == k].mean() - gm) ** 2 for k in b.unique()); sst = ((v - gm) ** 2).sum()
        out[c] = float(ssb / sst) if sst > 0 else 0.0
    return out

def mk_lr(): return make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True), StandardScaler(), LogisticRegression(C=0.3, max_iter=600))
def mk_gb(seed=0): return HistGradientBoostingClassifier(max_iter=60, learning_rate=0.08, max_depth=3, l2_regularization=1.0, min_samples_leaf=10, random_state=seed)
def mk_mlp(seed=0): return make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True), StandardScaler(),
                                          MLPClassifier(hidden_layer_sizes=(64, 32, 16), alpha=0.05, learning_rate_init=0.003, max_iter=250, random_state=seed))

def safe_auc(y, p):
    y = np.asarray(y); p = np.asarray(p, float)
    ok = np.isfinite(p)
    return float(roc_auc_score(y[ok], p[ok])) if ok.sum() > 5 and len(set(y[ok])) > 1 else None

def fit_arm(X, y, seed=0): return {"lr": mk_lr().fit(X, y), "gb": mk_gb(seed).fit(X, y), "dl": mk_mlp(seed).fit(X, y)}

def fit_platt(p, y):
    """Platt scaling: a two parameter logistic map from the raw ensemble score to a calibrated probability."""
    z = np.log(np.clip(p, 1e-4, 1 - 1e-4) / (1 - np.clip(p, 1e-4, 1 - 1e-4))).reshape(-1, 1)
    m = LogisticRegression(C=1e3, max_iter=200).fit(z, y)
    return float(m.coef_[0, 0]), float(m.intercept_[0])

def platt(p, cal):
    if cal is None: return p
    p = np.asarray(p, dtype=float); z = np.log(np.clip(p, 1e-4, 1 - 1e-4) / (1 - np.clip(p, 1e-4, 1 - 1e-4)))
    return 1 / (1 + np.exp(-(cal[0] * z + cal[1])))

def prob(models, X, cal=None):
    lr = models["lr"].predict_proba(X)[:, 1]; gb = models["gb"].predict_proba(X)[:, 1]; dl = models["dl"].predict_proba(X)[:, 1]
    ml = (lr + gb) / 2
    return {"lr": lr, "gb": gb, "ml": ml, "dl": dl, "ens": platt((ml + dl) / 2, cal)}

def conformal_q(p, y, alpha=ALPHA):
    """Split conformal prediction on out-of-fold probabilities: score = 1 - probability of the true class."""
    sc = np.where(np.asarray(y) == 1, 1 - np.asarray(p), np.asarray(p)); n = len(sc)
    return float(np.quantile(sc, min(1.0, np.ceil((n + 1) * (1 - alpha)) / n)))

def conformal_label(p, q):
    if p is None: return None
    yes, no = (1 - p) <= q, p <= q
    return "uncertain" if (yes and no) else "likely responds" if yes else "unlikely to respond" if no else "outside experience"

def explain(models, X, k, top=4):
    """Local explanation from the logistic model: coefficient times standardised value."""
    pipe = models["final"][k]["lr"]; imp, sc, lr = pipe.steps[0][1], pipe.steps[1][1], pipe.steps[2][1]
    z = sc.transform(imp.transform(X))[0]; c = z * lr.coef_[0]
    return [{"feature": models["features"][i], "label": BY_NAME.get(models["features"][i], {}).get("label", models["features"][i]),
             "value": f4(X.iloc[0, i]), "push": f4(c[i])} for i in np.argsort(-np.abs(c))[:top]]

def combos(ens, interventions, top=3):
    """Hypotheses only: chance that at least one of two different-mechanism options works, assuming independence."""
    iv = {i["code"]: i for i in interventions if i.get("available")}; res = []
    ks = [k for k in ens if k in iv and ens[k] is not None]
    for a in range(len(ks)):
        for b in range(a + 1, len(ks)):
            x, y = ks[a], ks[b]
            if iv[x].get("category") == iv[y].get("category"): continue
            res.append({"pair": [x, y], "p_any": f4(1 - (1 - ens[x]) * (1 - ens[y])), "note": "hypothesis, independence assumed"})
    return sorted(res, key=lambda r: -r["p_any"])[:top]

def state_name(z, feats):
    idx = np.argsort(-np.abs(z))[:2]
    return ", ".join(phrase(feats[i], z[i] > 0) for i in idx)

def train(df, interventions=None, seed=0, folds=5, min_cov=0.4, extra=(), log=print):
    t0 = time.time(); df = df.reset_index(drop=True); n = len(df)
    arm_col = df["intervention_assigned"] if "intervention_assigned" in df else pd.Series([None] * n)
    interventions = interventions or [{"code": k, "name": k, "cost_usd": 1000, "available": True, "eligibility": []} for k in INTERVENTION_CODES]
    codes_all = sorted({i["code"] for i in interventions} | set(arm_col.dropna().unique()))
    ready = readiness.assess(df, interventions, min_cov)
    KS = [k for k in codes_all if k in ready["modelled"]]
    out = {"n": int(n), "trained_at": time.strftime("%Y-%m-%d %H:%M"), "seed": seed, "readiness": ready, "codes": codes_all, "modelled": KS, "notes": []}
    if n < 5:
        out["notes"].append("Fewer than 5 participants: only the overview is shown."); out["overview"] = overview(df); return out, None, None
    offs = batch_offsets(df); dfc = apply_batch(df, offs)
    extra = [c for c in extra if c in df]
    Xall = featurize(dfc, codes_all, extra); use = plan_features(Xall, min_cov); X = Xall[use]
    arm = arm_col.values; yresp = (pd.to_numeric(df["outcome_response"], errors="coerce").values if "outcome_response" in df else np.full(n, np.nan))
    trial = pd.notna(arm) & np.isfinite(yresp)
    out["n_trial"] = int(trial.sum()); out["features_used"] = use
    out["features_dropped"] = [c for c in Xall.columns if c not in use and Xall[c].notna().any()]
    # ---- persistence states (ML) and embedding (DL)
    ok_f = lambda f: f in Xall and Xall[f].notna().mean() >= 0.5 and Xall[f].nunique() > 1
    sf = [f for f in STATE_PRIMARY if ok_f(f)]
    state_basis = "reservoir, inflammation and immune markers"
    if len(sf) < 4:
        sf = [f for f in STATE_CAND if ok_f(f)]; state_basis = "routine laboratory markers (no reservoir assays yet)"
    lab = np.zeros(n, int); xy = np.zeros((n, 2)); st = None; sprep = pca = km = None; names = []
    if n >= 30 and len(sf) >= 3:
        sprep = make_pipeline(SimpleImputer(strategy="median"), StandardScaler()).fit(Xall[sf]); Z = sprep.transform(Xall[sf])
        pca = PCA(n_components=min(6, Z.shape[1]), random_state=seed).fit(Z); Zp = pca.transform(Z); best = None
        cands = []
        for k in range(2, max(2, min(6, n // 15)) + 1):
            km_ = KMeans(n_clusters=k, n_init=10, random_state=seed).fit(Zp); cands.append((silhouette_score(Zp, km_.labels_), k, km_))
        top = max(c[0] for c in cands)
        # finest partition whose silhouette is within 0.05 of the best: persistence states are meant to be clinically distinguishable groups, not a single split
        best = [c for c in cands if c[0] >= top - 0.05][-1]
        sil, kst, km = best; lab = km.labels_; cent = np.array([Z[lab == i].mean(0) for i in range(kst)])
        names = [state_name(cent[i], sf) for i in range(kst)]
        ae = MLPRegressor(hidden_layer_sizes=(24, 8, 24), alpha=1e-3, max_iter=500, random_state=seed).fit(Z, Z)
        h = np.maximum(0, Z @ ae.coefs_[0] + ae.intercepts_[0]); emb = np.maximum(0, h @ ae.coefs_[1] + ae.intercepts_[1])
        xy = PCA(2, random_state=seed).fit_transform(emb); recon = ae.predict(Z); r2 = 1 - ((Z - recon) ** 2).sum() / ((Z - Z.mean(0)) ** 2).sum()
        st = {"k": int(kst), "silhouette": f4(sil), "strength": ("weak" if sil < 0.25 else "moderate" if sil < 0.5 else "strong"), "names": names, "counts": [int((lab == i).sum()) for i in range(kst)], "features": sf, "basis": state_basis,
              "feature_labels": [phrase(f).replace("high ", "").replace("long ", "") for f in sf], "centroids": [[f4(v) for v in r] for r in cent], "ae_r2": f4(r2),
              "recovery_ari": f4(adjusted_rand_score(df["_state"], lab)) if "_state" in df else None,
              "response": [{k: ({"rate": f4(yresp[trial & (lab == i) & (arm == k)].mean()) if (trial & (lab == i) & (arm == k)).sum() >= 5 else None,
                                "n": int((trial & (lab == i) & (arm == k)).sum())}) for k in KS} for i in range(kst)]}
        out["states"] = st
    else:
        out["notes"].append("Persistence states need at least 30 participants and 3 markers with 50 percent or more values.")
    out["overview"] = overview(df)
    sitecol = "cohort" if "cohort" in df and df["cohort"].nunique() > 1 else ("country" if "country" in df else None)
    models = {"features": use, "extra": extra, "codes_all": codes_all, "codes": KS, "batch": offs, "trained_at": out["trained_at"], "final": {}, "conformal": {}, "calib": {},
              "state": {"prep": sprep, "pca": pca, "km": km, "names": names, "features": sf}}
    # ---- quality control, linking, correlations (ML and DL)
    qcols = [c for c in use if c not in ("female",) and not c.startswith("subtype") and not c.startswith("area_")]
    def safe(fn, *a, **k):
        try: return fn(*a, **k)
        except Exception as ex: out["notes"].append("A quality step was skipped: " + fn.__name__ + " (" + str(ex)[:80] + ")"); return None
    out["qc"] = {"consistency": safe(quality.consistency, df), "ranges": safe(quality.ranges, df), "anomalies": safe(quality.anomalies, df, Xall, qcols, seed), "imputation": safe(quality.imputation_benchmark, Xall, qcols, seed)}
    out["linking"] = safe(quality.linking, df, Xall, qcols, seed)
    out["suppression"] = safe(quality.suppression_model, df, Xall, seed)
    # ---- batch check
    if "batch_id" in df and df["batch_id"].nunique() > 1:
        out["batch"] = {"eta2_before": {c: f4(v) for c, v in eta2(df, LAB_LOG + ["il6"]).items()}, "eta2_after": {c: f4(v) for c, v in eta2(dfc, LAB_LOG + ["il6"]).items()}}
    # ---- geography
    out["geo"] = geo_agg(df, Xall, np.zeros(n))
    scorecards = [{"id": df["participant_id"].iloc[i], "state": int(lab[i]), "xy": [f4(xy[i, 0]), f4(xy[i, 1])]} for i in range(n)]
    out["scorecards"] = scorecards
    if not KS:
        out["notes"].append("Response models need randomised outcomes: 40 or more per intervention with both responders and non-responders. Stratification and maps are available now.")
        out["correlations"] = safe(quality.correlations, df, Xall, qcols, [], yresp, arm)
        out["spatial"] = safe(quality.spatial, out["geo"]); out["model_card"] = quality.model_card(out, df, interventions, seed)
        return out, models, X
    # ---- cross fitted response predictions
    P = {k: {m: np.full(n, np.nan) for m in ("lr", "gb", "ml", "dl", "ens")} for k in KS}
    for tr, te in KFold(folds, shuffle=True, random_state=seed).split(X):
        for k in KS:
            idx = tr[trial[tr] & (arm[tr] == k)]
            if len(set(yresp[idx])) < 2: continue
            pr = prob(fit_arm(X.iloc[idx], yresp[idx].astype(int), seed), X.iloc[te])
            for m in pr: P[k][m][te] = pr[m]
    arm_rows = {k: np.where(trial & (arm == k))[0] for k in KS}
    raw_brier = {}
    for k in KS:  # calibrate the ensemble on cross fitted predictions, then size the conformal sets on calibrated scores
        r = arm_rows[k]; yk = yresp[r].astype(int)
        if len(set(yk)) < 2: continue
        raw_brier[k] = f4(brier_score_loss(yk, np.clip(P[k]["ens"][r], 0, 1)))
        models["calib"][k] = fit_platt(P[k]["ens"][r], yk)
        ok = np.isfinite(P[k]["ens"]); P[k]["ens"][ok] = platt(P[k]["ens"][ok], models["calib"][k])
    for k in KS: models["conformal"][k] = conformal_q(P[k]["ens"][arm_rows[k]], yresp[arm_rows[k]].astype(int))
    out["conformal"] = {"alpha": ALPHA, "q": {k: f4(v) for k, v in models["conformal"].items()}}
    # ---- metrics against simple baselines
    metrics = {}
    for k in KS:
        r = arm_rows[k]; y = yresp[r].astype(int); d = {"n": int(len(r)), "positives": int(y.sum()), "rate": f4(y.mean())}
        for m in ("lr", "gb", "ml", "dl", "ens"):
            d["auc_" + m] = f4(safe_auc(y, P[k][m][r])); d["brier_" + m] = f4(brier_score_loss(y, np.clip(P[k][m][r], 0, 1)))
        d["brier_ens_uncalibrated"] = raw_brier.get(k)
        sm = np.array([np.mean(yresp[trial & (lab == lab[i]) & (arm == k) & (np.arange(n) != i)]) if (trial & (lab == lab[i]) & (arm == k)).sum() > 3 else y.mean() for i in r])
        d["auc_state_mean"] = f4(safe_auc(y, sm)) if st else None
        cl = np.full(len(r), np.nan); cf = [c for c in CLIN_ONLY if c in Xall and Xall[c].notna().mean() >= min_cov and Xall[c].nunique() > 1]
        if len(cf) >= 2:
            for tr, te in KFold(5, shuffle=True, random_state=seed).split(r):
                cl[te] = mk_lr().fit(Xall.iloc[r[tr]][cf], y[tr]).predict_proba(Xall.iloc[r[te]][cf])[:, 1]
        d["auc_clinical_only"] = f4(safe_auc(y, cl))
        evc = "exvivo_" + k; ev = pd.to_numeric(df[evc], errors="coerce").values[r] if evc in df else np.full(len(r), np.nan); ok = np.isfinite(ev)
        d["auc_exvivo_alone"] = f4(safe_auc(y[ok], ev[ok])) if ok.sum() > 20 else None; d["n_exvivo"] = int(ok.sum()); metrics[k] = d
    out["metrics"] = metrics
    # ---- final models, permutation importance
    imp, direction = {}, {}
    for k in KS:
        r = arm_rows[k]; y = yresp[r].astype(int); models["final"][k] = fit_arm(X.iloc[r], y, seed)
        tr, te = train_test_split(np.arange(len(r)), test_size=0.3, random_state=seed, stratify=y)
        gb = mk_gb(seed).fit(X.iloc[r[tr]], y[tr]); pi = permutation_importance(gb, X.iloc[r[te]], y[te], scoring="roc_auc", n_repeats=8, random_state=seed)
        v = np.maximum(pi.importances_mean, 0); imp[k] = v / v.max() if v.max() > 0 else v
        direction[k] = {f: f4(pd.Series(X[f].values[r]).corr(pd.Series(y), method="spearman")) for f in use}
    out["biomarkers"] = {"features": [{"feature": f, "label": BY_NAME.get(f, {}).get("label", f), "pillar": pillar(f), "importance": {k: f4(imp[k][j]) for k in KS},
                                       "direction": {k: direction[k][f] for k in KS}} for j, f in enumerate(use)],
                         "pillar_share": {k: {p: f4(sum(imp[k][j] for j, f in enumerate(use) if pillar(f) == p) / max(1e-9, imp[k].sum())) for p in ("routine", "lab", "mapping", "custom")} for k in KS}}
    # ---- scorecards with eligibility
    clean = lambda rec: {a: (None if (isinstance(b, float) and b != b) else b) for a, b in rec.items()}
    elig = [{iv["code"]: screen(clean(rec), iv)["status"] for iv in interventions} for rec in df.to_dict("records")]
    for i in range(n):
        for k in KS:
            e = f4(P[k]["ens"][i]); scorecards[i][k] = {"ml": f4(P[k]["ml"][i]), "dl": f4(P[k]["dl"][i]), "ens": e, "elig": elig[i].get(k), "set": conformal_label(e, models["conformal"][k])}
    # ---- efficiency (policy value from randomised arms)
    avail = {iv["code"]: iv for iv in interventions if iv.get("available")}
    ens = np.column_stack([P[k]["ens"] for k in KS]); rec_k = np.full(n, -1)
    for i in range(n):
        cand = [(ens[i, j], j) for j, k in enumerate(KS) if k in avail and elig[i].get(k) != "ineligible" and np.isfinite(ens[i, j])]
        if cand: rec_k[i] = max(cand)[1]
    match = trial & np.array([rec_k[i] >= 0 and arm[i] == KS[rec_k[i]] for i in range(n)]); pol = yresp[match]
    rng = np.random.default_rng(seed); boots = [rng.choice(pol, len(pol)).mean() for _ in range(300)] if len(pol) > 10 else [np.nan]
    eff = {"uniform_rate": f4(yresp[trial].mean()), "policy_rate": f4(pol.mean()) if len(pol) else None, "policy_n": int(len(pol)),
           "policy_ci": [f4(np.percentile(boots, 2.5)), f4(np.percentile(boots, 97.5))], "recommended_share": {k: f4((rec_k == j).mean()) for j, k in enumerate(KS)}, "rows": []}
    for j, k in enumerate(KS):
        iv = next((x for x in interventions if x["code"] == k), {"name": k}); ok = np.array([e.get(k) != "ineligible" for e in elig])
        mp = float(np.nanmean(ens[ok, j])) if ok.any() else None
        eff["rows"].append({"code": k, "name": iv.get("name", k), "available": bool(iv.get("available")), "eligible_share": f4(ok.mean()), "mean_pred": f4(mp),
                            "observed_rate": metrics[k]["rate"], "cost_usd": iv.get("cost_usd"), "cost_per_responder": f4(iv.get("cost_usd", 0) / mp) if mp else None})
    eff["rows"].sort(key=lambda r: -(r["mean_pred"] or 0)); out["efficiency"] = eff
    out["recommend"] = {df["participant_id"].iloc[i]: (KS[rec_k[i]] if rec_k[i] >= 0 else None) for i in range(n)}
    # ---- monitoring
    pa = np.array([P[arm[i]]["ens"][i] if (trial[i] and arm[i] in P) else np.nan for i in range(n)]); ok = trial & np.isfinite(pa); cal = []
    for a, b in zip(np.linspace(0, 1, 6)[:-1], np.linspace(0, 1, 6)[1:]):
        m = ok & (pa >= a) & (pa < b + (1e-9 if b >= 1 else 0))
        cal.append({"lo": f4(a), "hi": f4(b), "n": int(m.sum()), "pred": f4(pa[m].mean()) if m.sum() else None, "obs": f4(yresp[m].mean()) if m.sum() else None})
    out["monitoring"] = {"auc": f4(safe_auc(yresp[ok], pa[ok])), "brier": f4(brier_score_loss(yresp[ok], np.clip(pa[ok], 0, 1))), "n": int(ok.sum()), "calibration": cal}
    # ---- fairness
    fair = []; oa = out["monitoring"]["auc"]
    for col in ("sex", "hiv_subtype", "country", "area_type"):
        if col not in df: continue
        for v in sorted(df[col].dropna().unique()):
            m = ok & (df[col].values == v)
            if m.sum() < 20: continue
            au = safe_auc(yresp[m], pa[m]); gap = float(pa[m].mean() - yresp[m].mean())
            fair.append({"group": col, "value": str(v), "n": int(m.sum()), "observed": f4(yresp[m].mean()), "predicted": f4(pa[m].mean()), "gap": f4(gap), "auc": f4(au),
                         "flag": bool(abs(gap) > 0.07 or (au is not None and oa and abs(au - oa) > 0.08))})
    out["fairness"] = fair
    # ---- transfer to an unseen site and federated learning
    sites = sorted(df[sitecol].dropna().unique()) if sitecol else []
    tr_rows = []
    for c in sites:
        aucs = []
        for k in KS:
            r = arm_rows[k]; te = r[df[sitecol].values[r] == c]; trn = r[df[sitecol].values[r] != c]
            if len(te) < 15 or len(set(yresp[trn])) < 2: continue
            m = prob(fit_arm(X.iloc[trn], yresp[trn].astype(int), seed), X.iloc[te]); a = safe_auc(yresp[te], m["ens"])
            if a is not None: aucs.append(a)
        if aucs: tr_rows.append({"held_out": str(c), "auc_unseen_cohort": f4(np.mean(aucs)), "auc_pooled_crossfit": f4(np.mean([metrics[k]["auc_ens"] for k in KS if metrics[k]["auc_ens"]]))})
    out["transfer"] = tr_rows
    fed = {"sites": [{"site": str(s), "n": int((df[sitecol] == s).sum())} for s in sites], "by_intervention": {}, "site_column": sitecol}
    pre = make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True), StandardScaler()).fit(X.iloc[np.where(trial)[0]]); last = None
    for k in KS:
        r = arm_rows[k]; y = yresp[r].astype(int); tr, te = train_test_split(np.arange(len(r)), test_size=0.3, random_state=seed, stratify=y)
        Xr = pre.transform(X.iloc[r]); Xs, ys = [], []
        for s in sites:
            m = df[sitecol].values[r[tr]] == s
            if m.sum() >= 10 and len(set(y[tr][m])) == 2: Xs.append(Xr[tr][m]); ys.append(y[tr][m])
        if len(Xs) >= 2:
            fed["by_intervention"][k] = fedlearn.compare(Xs, ys, Xr[te], y[te], rounds=20, seed=seed); last = (k, Xs, ys, Xr[te], y[te])
    ks = list(fed["by_intervention"]); fed["mean_curve"] = [f4(np.mean([fed["by_intervention"][k]["curve"][i] for k in ks])) for i in range(20)] if ks else []
    for nm, fn in (("mean_central", lambda b: b["central"]), ("mean_local", lambda b: np.mean(b["local"])), ("mean_federated", lambda b: b["federated"])):
        fed[nm] = f4(np.mean([fn(fed["by_intervention"][k]) for k in ks])) if ks else None
    if last:
        dp = fedlearn.compare(last[1], last[2], last[3], last[4], rounds=20, clip=1.0, noise=0.5, seed=seed); fed["dp_example"] = {"intervention": last[0], "federated_with_noise": f4(dp["federated"])}
    out["federated"] = fed
    # ---- lab in the loop and data gaps
    sugg = []
    for i in range(n):
        if trial[i]: continue
        for j, k in enumerate(KS):
            if k not in avail or elig[i].get(k) == "ineligible" or not np.isfinite(ens[i, j]): continue
            e = ens[i, j]; unc = 1 - abs(2 * e - 1); dis = abs(P[k]["ml"][i] - P[k]["dl"][i]); evc = "exvivo_" + k
            sugg.append({"id": df["participant_id"].iloc[i], "code": k, "ens": f4(e), "uncertainty": f4(unc), "disagreement": f4(dis), "score": f4(0.6 * unc + 0.4 * min(1, dis * 4)),
                         "exvivo_done": bool(evc in df and np.isfinite(pd.to_numeric(df[evc], errors="coerce").values[i]))})
    sugg.sort(key=lambda r: -r["score"]); out["suggestions"] = sugg[:40]
    out["gaps"] = [{"code": a["code"], "n": a["n"], "positives": a["positives"], "negatives": a["negatives"], "ready": a["ready"], "flag": "enough for a first model" if a["ready"] else "needs more outcomes"} for a in ready["arms"]]
    out["geo"] = geo_agg(df, Xall, np.nanmax(ens, axis=1) if ens.size else np.zeros(n))
    out["correlations"] = safe(quality.correlations, df, Xall, qcols, KS, yresp, arm)
    out["spatial"] = safe(quality.spatial, out["geo"]); out["model_card"] = quality.model_card(out, df, interventions, seed)
    out["seconds"] = round(time.time() - t0, 1)
    return out, models, X

def overview(df):
    cnt = lambda c: {str(k): int(v) for k, v in df[c].value_counts().items()} if c in df else {}
    core = [c for c in ("age", "sex", "viral_load", "cd4", "hiv_subtype", "years_on_art", "intact_dna_log", "inducible_log", "area_type", "country") if c in df]
    return {"n": int(len(df)), "n_trial": int((df["intervention_assigned"].notna() & df["outcome_response"].notna()).sum()) if "outcome_response" in df and "intervention_assigned" in df else 0,
            "by_country": cnt("country"), "by_cohort": cnt("cohort"), "by_area": cnt("area_type"), "by_sex": cnt("sex"), "by_subtype": cnt("hiv_subtype"), "by_origin": cnt("data_origin"),
            "by_source": cnt("data_source"), "completeness": {c: f4(df[c].notna().mean()) for c in core}}

def geo_agg(df, Xall, best):
    if "district" not in df or df["district"].notna().sum() < 10: return []
    g = df.assign(_ens=best, _ncd=Xall["ncd_count"].values, _il6=Xall["il6"].values, _supp=(pd.to_numeric(df.get("viral_load"), errors="coerce") < 1000).astype(float) if "viral_load" in df else np.nan)
    geo = []
    for (c, p, d), s in g.groupby([x for x in ("country", "province", "district") if x in df], dropna=True):
        geo.append({"country": c, "province": p, "district": d, "lat": f4(s["lat"].mean()) if "lat" in s else None, "lon": f4(s["lon"].mean()) if "lon" in s else None, "n": int(len(s)),
                    "suppressed": f4(s["_supp"].mean()), "ncd": f4(s["_ncd"].mean()), "il6": f4(s["_il6"].mean()), "best_pred": f4(s["_ens"].mean()) if np.isfinite(s["_ens"]).any() and s["_ens"].abs().sum() > 0 else None,
                    "rural": f4((s["area_type"] == "rural").mean()) if "area_type" in s else None})
    z = lambda a: (np.array(a, float) - np.nanmean(a)) / (np.nanstd(a) + 1e-9)
    if len(geo) >= 3:
        hs = np.nan_to_num(z([r["ncd"] if r["ncd"] is not None else np.nan for r in geo])) + np.nan_to_num(z([r["il6"] if r["il6"] is not None else np.nan for r in geo])) - np.nan_to_num(z([r["suppressed"] if r["suppressed"] is not None else np.nan for r in geo]))
        for r, h_ in zip(geo, hs): r["hotspot"] = f4(h_)
    return geo

def score_record(models, rec, interventions=None):
    """Scorecard for one participant dict using the final models."""
    df = pd.DataFrame([rec]); df = apply_batch(df, models["batch"])
    Xall = featurize(df, models["codes_all"], models["extra"]); X = Xall[models["features"]]; res = {}
    for k, m in models["final"].items():
        p = prob(m, X, models["calib"].get(k)); res[k] = {"ml": f4(p["ml"][0]), "dl": f4(p["dl"][0]), "ens": f4(p["ens"][0]), "lr": f4(p["lr"][0]), "gb": f4(p["gb"][0]),
                                  "set": conformal_label(f4(p["ens"][0]), models["conformal"][k]), "explain": explain(models, X, k)}
    S = models["state"]; state, sname = None, None
    if S["km"] is not None:
        z = S["prep"].transform(Xall[S["features"]]); state = int(S["km"].predict(S["pca"].transform(z))[0]); sname = S["names"][state]
    r = {"scores": res, "state": state, "state_name": sname}
    if interventions: r["combos"] = combos({k: v["ens"] for k, v in res.items()}, interventions)
    return r
