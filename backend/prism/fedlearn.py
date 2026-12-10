"""Federated averaging (FedAvg) of logistic regression across sites. Simulated here on one machine:
each 'site' keeps its own rows and only sends model weights. Secure aggregation is a design item for production;
optional clipping plus Gaussian noise imitates differential privacy for experiments."""
import numpy as np
from sklearn.metrics import roc_auc_score
from sklearn.linear_model import LogisticRegression

def _sig(z): return 1 / (1 + np.exp(-np.clip(z, -30, 30)))

def _local(w, X, y, epochs, lr, l2):
    w = w.copy()
    Xb = np.hstack([X, np.ones((len(X), 1))])
    for _ in range(epochs):
        g = Xb.T @ (_sig(Xb @ w) - y) / len(y) + l2 * np.r_[w[:-1], 0]
        w -= lr * g
    return w

def predict(w, X):
    return _sig(np.hstack([X, np.ones((len(X), 1))]) @ w)

def fedavg(Xs, ys, Xte, yte, rounds=20, local_epochs=8, lr=0.3, l2=1e-2, clip=None, noise=0.0, seed=0):
    rng = np.random.default_rng(seed)
    d = Xs[0].shape[1] + 1
    w = np.zeros(d); curve = []
    for _ in range(rounds):
        ups, ns = [], []
        for X, y in zip(Xs, ys):
            wl = _local(w, X, y, local_epochs, lr, l2)
            u = wl - w
            if clip:
                nrm = np.linalg.norm(u)
                if nrm > clip: u = u * clip / nrm
            ups.append(u); ns.append(len(y))
        ns = np.array(ns, float); avg = sum(u * n for u, n in zip(ups, ns)) / ns.sum()
        if noise and clip: avg = avg + rng.normal(0, noise * clip / len(Xs), d)
        w = w + avg
        curve.append(float(roc_auc_score(yte, predict(w, Xte))))
    return w, curve

def compare(Xs, ys, Xte, yte, **kw):
    """Federated vs centralised vs each site alone, all tested on the same pooled hold-out set."""
    w, curve = fedavg(Xs, ys, Xte, yte, **kw)
    Xc, yc = np.vstack(Xs), np.concatenate(ys)
    central = LogisticRegression(C=1.0, max_iter=500).fit(Xc, yc)
    local = []
    for X, y in zip(Xs, ys):
        if len(set(y)) < 2: local.append(0.5); continue
        m = LogisticRegression(C=1.0, max_iter=500).fit(X, y)
        local.append(float(roc_auc_score(yte, m.predict_proba(Xte)[:, 1])))
    return {"curve": curve, "federated": curve[-1],
            "central": float(roc_auc_score(yte, central.predict_proba(Xte)[:, 1])), "local": local}
