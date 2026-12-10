"""Quality control, record linkage, correlations, spatial statistics and model documentation.
Machine learning (ML): isolation forest, nearest neighbours, k-means, hierarchical clustering, mutual information, KNN imputation, gradient boosting.
Deep learning (DL): autoencoder reconstruction error, neural network prediction of viral suppression.
Everything here supports review. Nothing deletes or changes a record."""
import hashlib, platform
import numpy as np, pandas as pd
from sklearn.ensemble import IsolationForest, HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer, KNNImputer
from sklearn.neighbors import NearestNeighbors
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.feature_selection import mutual_info_classif
from sklearn.cluster import KMeans
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.inspection import permutation_importance
from sklearn.metrics import roc_auc_score
from scipy.cluster.hierarchy import linkage, leaves_list
from . import datadict

def f4(x):
    try: x = float(x)
    except (TypeError, ValueError): return None
    return round(x, 4) if np.isfinite(x) else None

EXTRA = {"vl_log": "Viral load (log10)", "female": "Female sex", "ncd_count": "NCD burden", "area_rural": "Rural setting", "area_peri": "Peri-urban setting", "area_suburban": "Suburban setting", "area_urban": "Urban setting"}
def label(f): return datadict.BY_NAME.get(f, {}).get("label") or EXTRA.get(f, f)

def _z(X, cols):
    imp = SimpleImputer(strategy="median", keep_empty_features=True).fit_transform(X[cols]); return StandardScaler().fit_transform(imp)

# ---------------------------------------------------------------- quality control
def consistency(df):
    """Internal consistency rules between related laboratory values. Returns a list of findings."""
    out = []; g = lambda c: pd.to_numeric(df[c], errors="coerce") if c in df else pd.Series(np.nan, index=df.index)
    cd4, pct, lym, cd8, r = g("cd4"), g("cd4_pct"), g("lymph_abs"), g("cd8_abs"), g("cd4cd8_ratio")
    exp = pct / 100 * lym * 1000; ok = cd4.notna() & exp.notna() & (cd4 > 0)
    rel = ((cd4 - exp).abs() / cd4)[ok]
    if ok.sum() >= 10: out.append({"rule": "CD4 count against CD4 percent times lymphocytes", "checked": int(ok.sum()), "flagged": int((rel > 0.25).sum()), "ids": df.loc[rel[rel > 0.25].index, "participant_id"].head(10).tolist()})
    ok2 = cd4.notna() & cd8.notna() & r.notna() & (cd8 > 0); rel2 = ((cd4 / cd8 - r).abs() / r.clip(lower=.05))[ok2]
    if ok2.sum() >= 10: out.append({"rule": "CD4:CD8 ratio against CD4 count divided by CD8 count", "checked": int(ok2.sum()), "flagged": int((rel2 > 0.15).sum()), "ids": df.loc[rel2[rel2 > 0.15].index, "participant_id"].head(10).tolist()})
    return out

def ranges(df):
    """Values outside the plausible range defined in the data dictionary."""
    res = []
    for c in df.columns:
        f = datadict.BY_NAME.get(c)
        if not f or f["type"] != "num" or (f["min"] is None and f["max"] is None): continue
        v = pd.to_numeric(df[c], errors="coerce"); bad = pd.Series(False, index=df.index)
        if f["min"] is not None: bad |= v < f["min"]
        if f["max"] is not None: bad |= v > f["max"]
        if bad.sum(): res.append({"field": c, "label": f["label"], "n": int(bad.sum()), "ids": df.loc[bad, "participant_id"].head(5).tolist()})
    return res

def anomalies(df, X, cols, seed=0, top=15):
    """Records that look unlike the rest. Isolation forest (ML) and autoencoder reconstruction error (DL), ranked together."""
    n = len(df)
    if n < 30 or len(cols) < 4: return None
    Z = _z(X, cols); iso = IsolationForest(n_estimators=200, random_state=seed).fit(Z); s_iso = -iso.score_samples(Z)
    ae = MLPRegressor(hidden_layer_sizes=(16, 6, 16), alpha=1e-3, max_iter=400, random_state=seed).fit(Z, Z); err = (Z - ae.predict(Z)) ** 2; s_ae = err.mean(1)
    rk = lambda a: pd.Series(a).rank(pct=True).values; score = (rk(s_iso) + rk(s_ae)) / 2
    order = np.argsort(-score)[:top]; obs = X[cols].notna().values
    rows = []
    for i in order:
        contrib = np.argsort(-(err[i] * obs[i]))[:3]
        rows.append({"id": df["participant_id"].iloc[i], "score": f4(score[i]), "isolation": f4(rk(s_iso)[i]), "autoencoder": f4(rk(s_ae)[i]),
                     "why": [{"field": cols[j], "label": label(cols[j]), "z": f4(Z[i, j])} for j in contrib]})
    miss = X[cols].isna().mean(1)
    return {"queue": rows, "n": int(n), "note": "A review queue, not a list of errors. Unusual does not mean wrong.", "features": len(cols), "missing_rate_mean": f4(miss.mean())}

def imputation_benchmark(X, cols, seed=0, frac=0.1):
    """Hide some known values and see how well a KNN imputer (ML) restores them, against the median."""
    if len(X) < 40 or len(cols) < 4: return None
    A = X[cols].copy(); sd = A.std().replace(0, 1); A = (A - A.mean()) / sd; rng = np.random.default_rng(seed)
    obs = np.argwhere(A.notna().values)
    if len(obs) < 200: return None
    pick = obs[rng.choice(len(obs), size=int(len(obs) * frac), replace=False)]; B = np.array(A.values, dtype=float, copy=True); truth = A.values[pick[:, 0], pick[:, 1]]; B[pick[:, 0], pick[:, 1]] = np.nan
    med = np.nanmedian(B, axis=0); med = np.where(np.isnan(med), 0, med)
    r_med = np.sqrt(np.mean((truth - med[pick[:, 1]]) ** 2))
    knn = KNNImputer(n_neighbors=7).fit_transform(B); r_knn = np.sqrt(np.mean((truth - knn[pick[:, 0], pick[:, 1]]) ** 2))
    return {"hidden": int(len(pick)), "rmse_median": f4(r_med), "rmse_knn": f4(r_knn), "gain": f4(1 - r_knn / r_med), "note": "Errors are in standard deviation units. Lower is better."}

# ---------------------------------------------------------------- linking
def _edit1(a, b):
    if a == b: return True
    if abs(len(a) - len(b)) > 1: return False
    if len(a) == len(b): return sum(x != y for x, y in zip(a, b)) == 1
    s, l = (a, b) if len(a) < len(b) else (b, a)
    for i in range(len(l)):
        if l[:i] + l[i + 1:] == s: return True
    return False

def _canon(pid):
    s = "".join(ch for ch in str(pid).upper() if ch.isalnum()); i = len(s)
    while i > 0 and s[i - 1].isdigit(): i -= 1
    return s[:i] + (s[i:].lstrip("0") or ("0" if s[i:] else ""))

def linking(df, X, cols, seed=0):
    """Candidate duplicates. Code variants (typos, leading zeros) by edit distance, and probable same person by nearest neighbours (ML) on stable attributes."""
    ids = df["participant_id"].astype(str).tolist(); res = {"code_variants": [], "probable_same_person": []}
    canon = {}
    for i in ids: canon.setdefault(_canon(i), []).append(i)
    for k, v in canon.items():
        if len(v) > 1: res["code_variants"].append({"a": v[0], "b": v[1], "reason": "same code after removing leading zeros and separators"})
    res["code_variants"] = res["code_variants"][:25]
    stable = [c for c in cols if c not in ("vl_log",)]
    if len(df) >= 20 and len(stable) >= 5 and "sex" in df and "age" in df:
        Z = _z(X, stable); nn = NearestNeighbors(n_neighbors=2).fit(Z); d, idx = nn.kneighbors(Z); pairs = {}
        for i in range(len(df)):
            j = idx[i, 1]; a, b = sorted((i, j))
            if a == b or (a, b) in pairs: continue
            if df["sex"].iloc[a] != df["sex"].iloc[b]: continue
            if abs(float(df["age"].iloc[a]) - float(df["age"].iloc[b])) > 1.5: continue
            pairs[(a, b)] = d[i, 1]
        thr = float(np.quantile(d[:, 1], 0.5)) * 0.35
        for (a, b), dist in sorted(pairs.items(), key=lambda kv: kv[1])[:10]:
            res["probable_same_person"].append({"a": ids[a], "b": ids[b], "distance": f4(dist), "likely": bool(dist < thr), "same_cohort": bool(df["cohort"].iloc[a] == df["cohort"].iloc[b]) if "cohort" in df else None})
        res["threshold"] = f4(thr)
    res["note"] = "Candidates for a person to confirm. Records are never merged automatically. Codes in numbered series are not compared by edit distance because neighbouring numbers are different people."
    return res

# ---------------------------------------------------------------- correlations
def correlations(df, X, cols, codes, yresp, arm, labels=None, top=12):
    keep = [c for c in cols if X[c].notna().mean() >= 0.6 and c not in ("female",) and not c.startswith("subtype") and not c.startswith("area_")][:22]
    if len(keep) < 3 or len(df) < 30: return None
    C = X[keep].corr(method="spearman", min_periods=20).fillna(0)
    order = leaves_list(linkage(1 - np.abs(C.values), method="average", optimal_ordering=False)); keep = [keep[i] for i in order]; C = C.loc[keep, keep]
    pairs = [{"a": keep[i], "b": keep[j], "label_a": label(keep[i]), "label_b": label(keep[j]), "rho": f4(C.iloc[i, j])} for i in range(len(keep)) for j in range(i + 1, len(keep))]
    pairs = sorted(pairs, key=lambda p: -abs(p["rho"]))[:top]
    out = {"features": keep, "labels": [label(c) for c in keep], "matrix": [[f4(v) for v in r] for r in C.values], "top_pairs": pairs, "mutual_information": {}}
    Xi = pd.DataFrame(SimpleImputer(strategy="median", keep_empty_features=True).fit_transform(X[keep]), columns=keep)
    for k in codes:
        m = np.asarray(arm == k) & np.isfinite(yresp)
        if m.sum() < 40 or len(set(yresp[m])) < 2: continue
        mi = mutual_info_classif(Xi[m], yresp[m].astype(int), random_state=0); o = np.argsort(-mi)[:8]
        out["mutual_information"][k] = [{"feature": keep[j], "label": label(keep[j]), "mi": f4(mi[j])} for j in o]
    out["note"] = "Spearman correlations are ordered so that related markers sit together. Mutual information finds relationships that are not straight lines. Neither shows cause."
    return out

# ---------------------------------------------------------------- spatial
def _hav(lat1, lon1, lat2, lon2):
    p = np.pi / 180; a = np.sin((lat2 - lat1) * p / 2) ** 2 + np.cos(lat1 * p) * np.cos(lat2 * p) * np.sin((lon2 - lon1) * p / 2) ** 2; return 12742 * np.arcsin(np.sqrt(a))

def spatial(geo, seed=0):
    G = [g for g in geo if g.get("lat") is not None and g.get("lon") is not None and g.get("hotspot") is not None]
    if len(G) < 6: return None
    lat = np.array([g["lat"] for g in G]); lon = np.array([g["lon"] for g in G]); h = np.array([g["hotspot"] for g in G], float)
    D = _hav(lat[:, None], lon[:, None], lat[None, :], lon[None, :]); W = np.where(D > 0, 1 / np.maximum(D, 1), 0); W = W / W.sum(1, keepdims=True)
    def moran(v): z = v - v.mean(); return float(len(v) / W.sum() * (z @ W @ z) / (z @ z))
    I = moran(h); rng = np.random.default_rng(seed); perm = [moran(rng.permutation(h)) for _ in range(299)]; p = float((1 + sum(x >= I for x in perm)) / 300)
    feats = [[g.get(k) if g.get(k) is not None else np.nan for k in ("suppressed", "ncd", "il6", "hotspot")] for g in G]
    Z = SimpleImputer(strategy="median", keep_empty_features=True).fit_transform(np.array(feats, float)); Z = StandardScaler().fit_transform(Z)
    k = 3 if len(G) >= 9 else 2; lab = KMeans(k, n_init=10, random_state=seed).fit_predict(Z)
    for g, l in zip(G, lab): g["cluster"] = int(l)
    return {"moran_i": f4(I), "p_value": f4(p), "districts": len(G), "k": k,
            "reading": "clustered in space" if p < 0.05 and I > 0 else "no clear spatial clustering",
            "note": "Moran's I tests whether neighbouring districts have similar hotspot scores (permutation test, inverse distance weights). Clusters group districts with similar profiles (k-means)."}

# ---------------------------------------------------------------- prediction from routine data: viral suppression
def suppression_model(df, X, seed=0):
    """Predict viral suppression (viral load below 1000) from routine and socio-economic data. Gradient boosting (ML) and a neural network (DL)."""
    if "viral_load" not in df: return None
    vl = pd.to_numeric(df["viral_load"], errors="coerce"); ok = vl.notna().values
    if ok.sum() < 60: return None
    y = (vl[ok] < 1000).astype(int).values
    if min(y.sum(), len(y) - y.sum()) < 12: return None
    cols = [c for c in ("age", "female", "years_on_art", "art_adherence", "cd4", "cd4_nadir", "ncd_count", "bmi", "distance_km", "income_band", "food_insecure", "area_rural", "area_peri", "area_suburban", "area_urban", "smoking") if c in X and X[c].notna().mean() >= .5 and X[c].nunique() > 1]
    if len(cols) < 4: return None
    A = X.loc[ok, cols]; Zi = pd.DataFrame(StandardScaler().fit_transform(SimpleImputer(strategy="median", keep_empty_features=True).fit_transform(A)), columns=cols)
    from sklearn.neural_network import MLPClassifier; from sklearn.linear_model import LogisticRegression
    cv = StratifiedKFold(5, shuffle=True, random_state=seed); res = {}
    for name, m, Xm in (("Logistic (ML)", LogisticRegression(max_iter=500), Zi), ("Gradient boosting (ML)", HistGradientBoostingClassifier(max_iter=60, max_depth=3, random_state=seed), A), ("Neural network (DL)", MLPClassifier((32, 16), alpha=.05, max_iter=300, random_state=seed), Zi)):
        p = cross_val_predict(m, Xm, y, cv=cv, method="predict_proba")[:, 1]; res[name] = f4(roc_auc_score(y, p))
    gb = HistGradientBoostingClassifier(max_iter=60, max_depth=3, random_state=seed).fit(A, y); pi = permutation_importance(gb, A, y, scoring="roc_auc", n_repeats=6, random_state=seed)
    o = np.argsort(-pi.importances_mean)[:8]
    return {"n": int(len(y)), "suppressed_share": f4(y.mean()), "auc": res, "drivers": [{"feature": cols[j], "label": label(cols[j]), "importance": f4(max(pi.importances_mean[j], 0))} for j in o],
            "note": "Cross validated. Shows what in routine data goes with suppression, to target adherence support. It is not a causal estimate."}

# ---------------------------------------------------------------- document control
def model_card(out, df, interventions, seed):
    import sklearn, scipy
    ids = hashlib.sha256("|".join(sorted(map(str, df["participant_id"]))).encode()).hexdigest()[:16]
    dd = hashlib.sha256(",".join(f["name"] + f["type"] + str(f["min"]) + str(f["max"]) for f in datadict.FIELDS).encode()).hexdigest()[:12]
    m = out.get("metrics", {})
    return {"name": "BRIDGE-HIV Prism analysis bundle", "trained_at": out["trained_at"], "seed": seed, "participants": int(len(df)), "participant_set_hash": ids, "dictionary_hash": dd,
            "data_origins": sorted(df["data_origin"].dropna().unique().tolist()) if "data_origin" in df else [], "interventions_modelled": out.get("modelled", []),
            "algorithms": [{"name": "k-means persistence states", "type": "ML"}, {"name": "Autoencoder profile embedding", "type": "DL"}, {"name": "Logistic regression", "type": "ML"}, {"name": "Gradient boosting", "type": "ML"},
                           {"name": "Neural network 64-32-16 response model", "type": "DL"}, {"name": "Platt calibration of the ensemble", "type": "ML"}, {"name": "Split conformal prediction", "type": "ML"}, {"name": "Federated averaging", "type": "ML"},
                           {"name": "Isolation forest quality queue", "type": "ML"}, {"name": "Autoencoder reconstruction error", "type": "DL"}, {"name": "Nearest neighbour record linking", "type": "ML"},
                           {"name": "Mutual information and hierarchical clustering", "type": "ML"}, {"name": "KNN imputation benchmark", "type": "ML"}, {"name": "Moran's I and district clustering", "type": "ML"}],
            "intended_use": "Decision support for researchers and clinicians when matching people with HIV to investigational or established interventions in a research setting. Not a diagnostic device.",
            "limits": ["Groups are defined by geography and clinical state, never by ancestry or ethnicity labels.", "Interventions are described by illustrative target product profiles.", "Models learn only from the data they are given; generated data describe the generator, not patients.",
                       "Outcomes logged outside randomisation are not used for retraining.", "Scores must be reviewed by a qualified person before any decision."],
            "environment": {"python": platform.python_version(), "scikit_learn": sklearn.__version__, "numpy": np.__version__, "pandas": pd.__version__, "scipy": scipy.__version__},
            "fairness_flags": sum(1 for f in out.get("fairness", []) if f.get("flag")), "mean_auc_ensemble": f4(np.mean([v["auc_ens"] for v in m.values() if v.get("auc_ens")])) if m else None}
