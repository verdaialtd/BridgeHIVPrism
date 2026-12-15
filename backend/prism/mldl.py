"""Server side machine learning and deep learning for the Data library and Analytics pages.
Same honesty rules as the browser engine: feature selection and scaling are done inside every training fold,
cross validation is repeated, and the same pipeline is run on shuffled labels as a baseline."""
import numpy as np
from scipy import stats
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier, MLPRegressor
from sklearn.decomposition import PCA
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler

MODELS = ("random forest", "penalised logistic regression", "nearest neighbours", "neural network")


def clean_matrix(rows, min_obs=0.6):
    """rows: list of lists with None for missing. Returns (X, keep) with median imputation and unusable columns dropped."""
    X = np.array([[np.nan if v is None else float(v) for v in r] for r in rows], dtype=float)
    ok = (np.isfinite(X).mean(axis=0) >= min_obs) & (np.nanstd(np.where(np.isfinite(X), X, np.nan), axis=0) > 0)
    X = X[:, ok]
    med = np.nanmedian(X, axis=0)
    idx = np.where(~np.isfinite(X)); X[idx] = np.take(med, idx[1])
    return X, ok


def _select(Xtr, ytr, k):
    a, b = Xtr[ytr == 0], Xtr[ytr == 1]
    t = np.abs((a.mean(0) - b.mean(0)) / np.sqrt(a.var(0, ddof=1) / max(len(a), 1) + b.var(0, ddof=1) / max(len(b), 1) + 1e-12))
    return np.argsort(-t)[:min(k, Xtr.shape[1])]


def _build(name, seed):
    if name == "random forest": return RandomForestClassifier(n_estimators=200, min_samples_leaf=2, random_state=seed, n_jobs=1)
    if name == "penalised logistic regression":
        kw = dict(solver="saga", l1_ratio=0.5, C=0.3, max_iter=3000, random_state=seed)
        try: return LogisticRegression(penalty="elasticnet", **kw)
        except TypeError: return LogisticRegression(**kw)  # newer scikit-learn: l1_ratio alone sets elastic net
    if name == "nearest neighbours": return KNeighborsClassifier(n_neighbors=7, weights="distance")
    return MLPClassifier(hidden_layer_sizes=(16,), alpha=1e-2, max_iter=600, early_stopping=False, random_state=seed)


def _cv_auc(X, y, name, repeats, seed, k_feat):
    aucs = []
    for r in range(repeats):
        skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=seed + r)
        pred = np.zeros(len(y))
        for tr, te in skf.split(X, y):
            sel = _select(X[tr], y[tr], k_feat)
            sc = StandardScaler().fit(X[tr][:, sel])
            m = _build(name, seed + r).fit(sc.transform(X[tr][:, sel]), y[tr])
            pred[te] = m.predict_proba(sc.transform(X[te][:, sel]))[:, 1]
        aucs.append(roc_auc_score(y, pred))
    return float(np.mean(aucs)), float(np.std(aucs))


def compare(rows, y, names=None, repeats=3, seed=0, k_feat=40, permutations=10):
    """Compare four models on a two group outcome. Returns cross validated AUC with a shuffled label baseline."""
    y = np.asarray(y, dtype=int)
    if sorted(set(y.tolist())) != [0, 1] or min(np.bincount(y)) < 5:
        raise ValueError("Two outcome groups with at least 5 participants each are needed")
    X, ok = clean_matrix(rows)
    if X.shape[1] < 2: raise ValueError("Fewer than two usable features")
    rng = np.random.default_rng(seed); out = []
    for nm in MODELS:
        auc, sd = _cv_auc(X, y, nm, repeats, seed, k_feat if nm != "neural network" else min(k_feat, 20))
        base = [_cv_auc(X, rng.permutation(y), nm, 1, seed + 100 + i, k_feat if nm != "neural network" else min(k_feat, 20))[0] for i in range(permutations)]
        p = float((1 + sum(b >= auc for b in base)) / (1 + len(base)))
        out.append({"model": nm, "auc": round(auc, 3), "sd": round(sd, 3), "shuffled_mean": round(float(np.mean(base)), 3), "p_vs_shuffled": round(p, 3)})
    best = max(out, key=lambda r: r["auc"])
    return {"n": int(len(y)), "features_usable": int(X.shape[1]), "results": out, "best": best["model"],
            "exploratory": bool(len(y) < 100),
            "note": "Cross validated with selection and scaling inside each fold. Compare each AUC with its shuffled label baseline before reading anything into it. Not validated in an independent cohort."}


def embed(rows, labels=None, n_feat=100, seed=0):
    """Autoencoder (2 number bottleneck) against 2 principal components. The network is scored on the data it learned from."""
    X, ok = clean_matrix(rows)
    if X.shape[0] < 10 or X.shape[1] < 3: raise ValueError("Need at least 10 participants and 3 usable features")
    v = np.argsort(-X.var(0))[:n_feat]; Z = StandardScaler().fit_transform(X[:, v])
    pca = PCA(2, random_state=seed).fit(Z); pc = pca.transform(Z); pca_r2 = float(pca.explained_variance_ratio_.sum())
    ae = MLPRegressor(hidden_layer_sizes=(32, 2, 32), activation="tanh", alpha=1e-3, max_iter=800, random_state=seed).fit(Z, Z)
    h = np.tanh(Z @ ae.coefs_[0] + ae.intercepts_[0]); h = np.tanh(h @ ae.coefs_[1] + ae.intercepts_[1])
    rec = ae.predict(Z); ae_r2 = float(1 - ((Z - rec) ** 2).sum() / ((Z - Z.mean(0)) ** 2).sum())
    return {"embedding": np.round(h, 4).tolist(), "pca": np.round(pc, 4).tolist(), "ae_variance_rebuilt": round(ae_r2, 3), "pca_variance_rebuilt": round(pca_r2, 3),
            "warning": "The network is measured on the same participants it was trained on, so with few participants a higher score can be memorisation."}


def fdr(p):
    p = np.asarray(p, float); n = len(p); o = np.argsort(p); q = np.empty(n); prev = 1.0
    for rank_i in range(n - 1, -1, -1):
        i = o[rank_i]; prev = min(prev, p[i] * n / (rank_i + 1)); q[i] = prev
    return q


def groups(rows, names, y):
    """Per feature two group comparison: Mann Whitney, Welch t, difference of means, FDR."""
    y = np.asarray(y, dtype=int); X, ok = clean_matrix(rows, min_obs=0.4)
    names = [n for n, k in zip(names, ok) if k]; res = []
    for j, n in enumerate(names):
        a, b = X[y == 0, j], X[y == 1, j]
        res.append({"feature": n, "mean_diff": float(b.mean() - a.mean()), "p_mwu": float(stats.mannwhitneyu(a, b).pvalue), "p_welch": float(stats.ttest_ind(a, b, equal_var=False).pvalue)})
    q = fdr([r["p_mwu"] for r in res])
    for r, qq in zip(res, q): r["fdr"] = float(qq)
    res.sort(key=lambda r: r["p_mwu"])
    return {"n0": int((y == 0).sum()), "n1": int((y == 1).sum()), "features": len(res), "nominal_p05": int(sum(r["p_mwu"] < 0.05 for r in res)),
            "fdr_05": int(sum(r["fdr"] < 0.05 for r in res)), "top": res[:50]}
