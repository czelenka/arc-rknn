# Shared by lift_same_node.py (Python runner) and arc_export.py (inputs of the C++ driver arc_search.cpp): base, queries
# and radius columns in HRNN's row order, and the arc lift's two extra coordinates.
# Arc angle: the graph sees the arc only through R theta_max / median r (spread in median radii), so
# theta_max = min(THETA_MAX pi, THETA_C median r / R); default THETA_C = 3.5 (on Msong max/median r_32 = 70.6)
# (max/median r_32 = 70.6).
import os, sys, numpy as np
sys.path.insert(0, "rskip/src")
from rskip.data import load_dataset, load_queries

STEMS = {"sift": "sift-128-euclidean", "gist": "gist-960-euclidean"}
TH_MAX = float(os.environ.get("THETA_MAX", "0.25")) * np.pi
TH_C = float(os.environ.get("THETA_C", "3.5"))


def load(DS, nq=1000):
    """X, Q and rk(k) -> r_k column, rows as in HRNN's base.fbin / query.fbin under data/hrnn/<stem>."""
    if DS.startswith("t2i") or DS.endswith("_holdout"):   # base rows as queries, the rng(1) draw of t2i_hrnn_prep.py; "_holdout": query rows removed from the base
        X = load_dataset(DS.replace("_holdout", "")); QID = np.random.default_rng(1).choice(len(X), nq, replace=False); Q = X[QID]
        if DS.endswith("_holdout"):
            keep = np.ones(len(X), bool); keep[QID] = False; X = np.ascontiguousarray(X[keep])
        z = np.load(f"data/cache/rd_{DS}_cols.npz"); c = dict(zip(z["ks"].tolist(), z["cols"].T))
        return X, Q, lambda k: np.ascontiguousarray(c[k])
    X = load_dataset(DS); Q = load_queries(DS); Tab = np.load(f"data/cache/{DS}_knn256_f64.npy", mmap_mode="r")
    return X, Q, lambda k: Tab[:, k - 1].copy()


def arc_extra(r):
    """(n, 2) float32 extra coordinates z (cos theta, sin theta), z = sqrt(R^2 - r^2), theta = theta_max F(r); and theta_max."""
    R = r.max(); z = np.sqrt(np.maximum(R ** 2 - r ** 2, 0)); th_max = min(TH_MAX, TH_C * float(np.median(r)) / R)
    th = th_max * (np.argsort(np.argsort(r)) + 0.5) / len(r)
    return np.stack([z * np.cos(th), z * np.sin(th)], 1).astype(np.float32), th_max
