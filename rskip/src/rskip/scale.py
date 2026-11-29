"""Scale path (n up to 1M): GPU ground truth, cached bounds, GPU flat filter.

Mirrors data.precompute / data.collect_pairs semantics so results stay
comparable with the BallTree path in data.py, but replaces the BallTree with
brute-force GPU scans, which is the realistic exact index at d=128, n=1M.
Ground truth (kNN graph to K_MAX, MRkNNCoP coefficients) is cached under
data/cache/.

Tie convention: the k-th neighbour q of x has d(q, x) == kdist(x) exactly and
is a member of RkNN(q). kdist is therefore kept in float64 and membership is
tested as d <= kdist * (1 + 1e-9); every verifier applies the same one-sided
tolerance at its own precision so that no structural tie is lost to rounding.
"""
from __future__ import annotations

import sys
import time

import numpy as np
import torch
from sklearn.neighbors import BallTree, KDTree

from .data import DATA_ROOT, load_dataset  # noqa: F401  (import puts baseline/ on sys.path)
import settings  # noqa: E402
from linear_approx import MRkNNCoPTree  # noqa: E402

CACHE = DATA_ROOT / "cache"
DEV = torch.device("cuda" if torch.cuda.is_available() else "cpu")
_BASELINE_DIR = str(DATA_ROOT.parent / "baseline")
TIE_TOL = 1e-9      # float64 label tolerance
TIE_TOL32 = 1e-6    # float32 verifier tolerance


def _dist64(A, B, Bsq):
    """f64 Euclidean distances via the matmul identity, shape (a, b)."""
    D2 = (A * A).sum(1, keepdim=True) + Bsq[None, :] - 2.0 * (A @ B.T)
    return D2.clamp_(min=0.0).sqrt_()


@torch.no_grad()
def knn_graph_gpu(X, K=settings.K_MAX, chunk=256):
    """Sorted distances to the K nearest neighbours excluding self, (n, K) f64."""
    Xt = torch.from_numpy(np.ascontiguousarray(X)).double().to(DEV)
    Bsq = (Xt * Xt).sum(1)
    out = np.empty((len(X), K), dtype=np.float64)
    for i in range(0, len(X), chunk):
        D = _dist64(Xt[i : i + chunk], Xt, Bsq)
        out[i : i + chunk] = torch.topk(D, K + 1, dim=1, largest=False, sorted=True).values[:, 1:].cpu().numpy()
    return out


def _fit_block(block, baseline_dir):
    if baseline_dir not in sys.path:
        sys.path.insert(0, baseline_dir)
    from linear_approx import MRkNNCoPTree as T
    t = T()
    t.fit(y=block)
    return t.coefficients


def fit_coeffs(skd, n_jobs=8, block=20000):
    """MRkNNCoP log-log envelope coefficients, (n, 2, 2) f32, fitted in parallel blocks
    on float32 k-distances (same input precision as the BallTree path)."""
    skd = skd.astype(np.float32)
    if len(skd) <= block:
        return _fit_block(skd, _BASELINE_DIR)
    from joblib import Parallel, delayed
    blocks = np.array_split(skd, int(np.ceil(len(skd) / block)))
    return np.concatenate(Parallel(n_jobs=n_jobs)(delayed(_fit_block)(b, _BASELINE_DIR) for b in blocks))


def ground_truth(name, force=False, verbose=True):
    """Returns (X f32, skd (n, K_MAX) f64, coeffs (n, 2, 2) f32), cached on disk."""
    CACHE.mkdir(parents=True, exist_ok=True)
    tag = name.replace(".", "_")
    f_knn = CACHE / f"{tag}_knn{settings.K_MAX}_f64.npy"
    f_co = CACHE / f"{tag}_coeffs.npy"
    X = load_dataset(name).astype(np.float32)
    if f_knn.exists() and not force:
        skd = np.load(f_knn)
    else:
        t = time.perf_counter()
        skd = knn_graph_gpu(X)
        np.save(f_knn, skd)
        if verbose:
            print(f"[{name}] kNN graph n={len(X)} K={settings.K_MAX}: {time.perf_counter() - t:.0f}s", flush=True)
    if f_co.exists() and not force:
        coeffs = np.load(f_co)
    else:
        t = time.perf_counter()
        coeffs = fit_coeffs(skd)
        np.save(f_co, coeffs)
        if verbose:
            print(f"[{name}] MRkNNCoP fit: {time.perf_counter() - t:.0f}s", flush=True)
    return X, skd, coeffs


def bounds_at_k(coeffs, k):
    """Per-point (lower, upper) kdist bounds at k, f32; same formula as MRkNNCoPTree.predict_bounds."""
    lb = coeffs[:, :, 0].astype(np.float64) + np.log(k) * coeffs[:, :, 1].astype(np.float64)
    b = np.exp(lb)
    return b[:, 0].astype(np.float32), b[:, 1].astype(np.float32)


def kdist_pct_of(true_kdist):
    ranks = np.argsort(np.argsort(true_kdist))
    return (ranks / max(len(true_kdist) - 1, 1)).astype(np.float32)


class GPUFilter:
    """Flat GPU scan producing certain-in counts and candidate sets from the per-point bounds."""

    def __init__(self, X, lower, upper):
        self.X32 = torch.from_numpy(np.ascontiguousarray(X)).to(DEV)
        self.X64 = self.X32.double()
        self.sq64 = (self.X64 * self.X64).sum(1)
        self.lower = torch.from_numpy(lower).to(DEV)
        self.upper = torch.from_numpy(upper).to(DEV)
        self.lower64 = self.lower.double()
        self.upper64 = self.upper.double()

    @torch.no_grad()
    def offline(self, q_idx, Q=None):
        """Exact f64 pass over a batch of queries.
        Returns a list of (n_certain_in, cand_idx, cand_dist f64) per query.
        Q None: the queries are the database points q_idx and each excludes
        itself. Q given as (b, d): external (held-out) query vectors, q_idx is
        then only an identifier per row and nothing is excluded."""
        if Q is None:
            qi = torch.as_tensor(np.asarray(q_idx), device=DEV)
            qv = self.X64[qi]
        else:
            qv = torch.from_numpy(np.ascontiguousarray(Q)).double().to(DEV)
        D = _dist64(qv, self.X64, self.sq64)
        if Q is None:
            D[torch.arange(len(qi), device=DEV), qi] = float("inf")
        certain = (D <= self.lower64).sum(1).cpu().numpy()
        rows, cols = ((D > self.lower64) & (D <= self.upper64)).nonzero(as_tuple=True)
        d = D[rows, cols].cpu().numpy()
        rows = rows.cpu().numpy()
        cols = cols.cpu().numpy()
        cuts = np.searchsorted(rows, np.arange(len(q_idx) + 1))
        return [(int(certain[j]), cols[cuts[j] : cuts[j + 1]], d[cuts[j] : cuts[j + 1]]) for j in range(len(q_idx))]

    @torch.no_grad()
    def timed(self, qi, q=None):
        """f32 single-query pass (the timed filter). Returns (cand_idx, cand_dist f32) as numpy.
        q None: query is the database point qi (excluded from its own result);
        q given as a (d,) vector: external query, nothing excluded."""
        if q is None:
            qv = self.X32[qi : qi + 1]
        else:
            qv = torch.from_numpy(np.ascontiguousarray(q, dtype=np.float32)).to(DEV).reshape(1, -1)
        D = torch.cdist(qv, self.X32, compute_mode="donot_use_mm_for_euclid_dist")[0]
        if q is None:
            D[qi] = float("inf")
        idx = ((D > self.lower) & (D <= self.upper)).nonzero(as_tuple=True)[0]
        return idx.cpu().numpy(), D[idx].cpu().numpy()


class BallTreeVerifier:
    """CPU exact verifier: one k-NN query per candidate (the original baseline verifier)."""

    def __init__(self, X, k):
        self.X = X
        self.k = k
        self.tree = BallTree(X)

    def verify(self, qi, cand_idx, cand_dist):
        if len(cand_idx) == 0:
            return cand_idx
        knn_d, _ = self.tree.query(self.X[cand_idx], k=self.k + 1)
        return cand_idx[cand_dist <= knn_d[:, self.k] * (1.0 + TIE_TOL32)]


class BallTreeCountVerifier:
    """CPU exact verifier by radius count. Membership d(q,x) <= kdist_k(x) * (1 + tol)
    is equivalent to |{y : d(x,y) <= d(q,x) / (1 + tol)}| <= k, the count including x
    itself at distance 0 and nothing else (q sits at d(q,x) > d(q,x) / (1 + tol))."""

    def __init__(self, X, k):
        self.X = X
        self.k = k
        self.tree = BallTree(X)

    def verify(self, qi, cand_idx, cand_dist):
        if len(cand_idx) == 0:
            return cand_idx
        r = np.asarray(cand_dist, dtype=np.float64) / (1.0 + TIE_TOL32)
        c = self.tree.query_radius(self.X[cand_idx], r=r, count_only=True)
        return cand_idx[c <= self.k]


class KDTreeCountVerifier(BallTreeCountVerifier):
    """Same test on a KD-tree; only competitive at low d (skip at d = 128)."""

    def __init__(self, X, k):
        self.X = X
        self.k = k
        self.tree = KDTree(X)


def cpu_verifier(X, k):
    """Fastest exact CPU verifier for this dataset (measured: the KD-tree count test is 7x the BallTree k-NN verifier at d=8, n=1M; at
    d=128 the KD-tree degenerates and the ball-tree count test is 1.15x)."""
    return KDTreeCountVerifier(X, k) if X.shape[1] <= 16 else BallTreeCountVerifier(X, k)


class HNSWVerifier:
    """Approximate verifier on an hnswlib index. kdist(x) is the k-th smallest
    distance among the neighbours the index returns for x, which can only
    over-estimate the true kdist (order statistic over a subset). Accept iff
    d(q,x) <= kdist_ann(x) * (1 + eps), eps covering float32 rounding at the
    structural ties. Recall-safe by construction; all of its error is
    precision-side. The index is cached under data/cache/ when a dataset
    name is given."""

    def __init__(self, X, k, name=None, M=32, ef_construction=400, ef=16, seed=42, eps=TIE_TOL32):
        import hnswlib

        self.X = np.ascontiguousarray(X, dtype=np.float32)
        self.k = int(k)
        self.eps = float(eps)
        n, d = self.X.shape
        self.index = hnswlib.Index(space="l2", dim=d)
        f = CACHE / f"{name.replace('.', '_')}_hnsw_M{M}_efc{ef_construction}.bin" if name else None
        if f is not None and f.exists():
            self.index.load_index(str(f), max_elements=n)
        else:
            self.index.init_index(max_elements=n, ef_construction=ef_construction, M=M, random_seed=seed)
            self.index.add_items(self.X, np.arange(n))
            if f is not None:
                CACHE.mkdir(parents=True, exist_ok=True)
                self.index.save_index(str(f))
        self.index.set_ef(max(ef, self.k + 1))

    def kdist(self, idx):
        _, sq = self.index.knn_query(self.X[idx], k=self.k + 1)
        return np.sqrt(sq[:, self.k]).astype(np.float32)

    def verify(self, qi, cand_idx, cand_dist):
        if len(cand_idx) == 0:
            return cand_idx
        return cand_idx[cand_dist <= self.kdist(cand_idx) * (1.0 + self.eps)]


ANN_META = {}


def _ann_knn(index, X, ef, K=settings.K_MAX, chunk=100000):
    """Sorted distances to the K nearest neighbours of every point as the index
    returns them, (n, K) f64; they can only over-estimate the exact ones (order
    statistics over a subset). The self match is dropped when the index returned
    it; when it is missing the returned neighbours are already the other points."""
    index.set_ef(max(ef, K + 1))
    out = np.empty((len(X), K), dtype=np.float64)
    self_missing = 0
    t = time.perf_counter()
    for i in range(0, len(X), chunk):
        j = min(i + chunk, len(X))
        lab, sq = index.knn_query(X[i:j], k=K + 1)
        d = np.sqrt(sq.astype(np.float64))
        has_self = (lab == np.arange(i, j)[:, None]).any(axis=1)
        self_missing += int((~has_self).sum())
        out[i:j] = np.where(has_self[:, None], d[:, 1:], d[:, :K])
    return out, time.perf_counter() - t, self_missing


def ground_truth_ann(name, M=32, efc=400, ef=64, force=False, verbose=True):
    """ANN-built counterpart of ground_truth: every k-distance comes from an
    hnswlib graph, the MRkNNCoP coefficients are fitted on those. Same shapes as
    ground_truth: (X f32, skd_ann (n, K_MAX) f64, coeffs_ann (n, 2, 2) f32).
    The index cache is the HNSWVerifier one (built if missing); the graph query
    runs at ef >= K_MAX + 1 because hnswlib cannot return K_MAX + 1 neighbours
    with a smaller beam. Timing / self_missing land in ANN_META."""
    CACHE.mkdir(parents=True, exist_ok=True)
    tag = name.replace(".", "_")
    f_knn = CACHE / f"{tag}_knn{settings.K_MAX}_ann_M{M}_efc{efc}_ef{ef}.npy"
    f_co = CACHE / f"{tag}_coeffs_ann_M{M}_efc{efc}_ef{ef}.npy"
    X = load_dataset(name).astype(np.float32)
    meta = {"M": M, "efc": efc, "ef": ef, "ef_graph": max(ef, settings.K_MAX + 1),
            "index_s": None, "query_s": None, "self_missing": None}
    if f_knn.exists() and not force:
        skd = np.load(f_knn)
    else:
        t = time.perf_counter()
        hv = HNSWVerifier(X, settings.K_MAX, name=name, M=M, ef_construction=efc, ef=ef)
        meta["index_s"] = time.perf_counter() - t
        skd, meta["query_s"], meta["self_missing"] = _ann_knn(hv.index, X, ef)
        np.save(f_knn, skd)
        del hv
        if verbose:
            print(f"[{name}] ANN kNN graph M={M} efC={efc} ef={meta['ef_graph']}: index {meta['index_s']:.0f}s, "
                  f"query {meta['query_s']:.0f}s, self_missing {meta['self_missing']}", flush=True)
    if f_co.exists() and not force:
        coeffs = np.load(f_co)
    else:
        t = time.perf_counter()
        coeffs = fit_coeffs(skd)
        np.save(f_co, coeffs)
        if verbose:
            print(f"[{name}] MRkNNCoP fit (ANN): {time.perf_counter() - t:.0f}s", flush=True)
    ANN_META[(name, M, efc, ef)] = meta
    return X, skd, coeffs


def collect_pairs_scale(filt, lower, upper, true_kdist, kdist_pct, query_idx, k, batch=256, Q=None):
    """Like data.collect_pairs plus the candidate indices:
    (features (N,7) f32, labels, slacks, qids, rkn_size, cand_idx). true_kdist is f64.
    With Q given, the queries are the held-out vectors Q (aligned row-wise with
    query_idx, which is then only a per-query identifier)."""
    feats, labels, slacks, qids, cidx = [], [], [], [], []
    rkn_size = {}
    for i in range(0, len(query_idx), batch):
        qb = query_idx[i : i + batch]
        for qi, (n_cert, ci, cd) in zip(qb, filt.offline(qb, None if Q is None else Q[i : i + batch])):
            if len(ci) == 0:
                rkn_size[int(qi)] = n_cert
                continue
            lo, up = lower[ci], upper[ci]
            f = np.stack([cd, lo, up, cd - lo, up - cd, kdist_pct[ci], np.full_like(cd, float(k))], axis=1).astype(np.float32)
            y = (cd <= true_kdist[ci] * (1.0 + TIE_TOL)).astype(np.float32)
            feats.append(f)
            labels.append(y)
            slacks.append(up - lo)
            qids.append(np.full(len(ci), qi, dtype=np.int64))
            cidx.append(ci.astype(np.int64))
            rkn_size[int(qi)] = n_cert + int(y.sum())
    if not feats:
        z = np.zeros(0, np.float32)
        return np.zeros((0, 7), np.float32), z, z, np.zeros(0, np.int64), rkn_size, np.zeros(0, np.int64)
    return np.concatenate(feats), np.concatenate(labels), np.concatenate(slacks), np.concatenate(qids), rkn_size, np.concatenate(cidx)


def _sync():
    if DEV.type == "cuda":
        torch.cuda.synchronize()


def wall_clock_scale(filt, lower, upper, kdist_pct, q_te, scorer_np, mu, sd, arms, k, verifier, Q=None):
    """Per-query baseline-vs-gate timing with a stage breakdown (filter / score / verify).

    With ``Q`` given, the timed queries are the held-out vectors ``Q`` (aligned
    row-wise with ``q_te``). ``arms`` maps an arm name to (tau_lo, tau_hi). Candidates with score < tau_lo
    are rejected; with tau_hi given, candidates with score >= tau_hi are emitted
    without verification and only the band in between is verified (two-sided);
    tau_hi None is the one-sided reject step. The filter is the GPU flat scan.
    """
    warm = np.zeros((4, 7), dtype=np.float32)
    _ = scorer_np((warm - mu) / sd)
    ci0, cd0 = filt.timed(int(q_te[0]), None if Q is None else Q[0])
    _ = verifier.verify(int(q_te[0]), ci0, cd0)
    _sync()

    t_base = t_filter = t_verify_base = t_score = 0.0
    t_arm = {a: 0.0 for a in arms}
    nv_arm = {a: 0 for a in arms}
    nv_base = 0
    n_cand = 0
    for j, qi in enumerate(q_te):
        qi = int(qi)
        _sync()
        t0 = time.perf_counter()
        cand_idx, cand_dist = filt.timed(qi, None if Q is None else Q[j])
        t1 = time.perf_counter()
        if len(cand_idx) > 0:
            verifier.verify(qi, cand_idx, cand_dist)
            _sync()
            nv_base += len(cand_idx)
        t2 = time.perf_counter()
        t_base += t2 - t0
        t_filter += t1 - t0
        t_verify_base += t2 - t1
        n_cand += len(cand_idx)
        if len(cand_idx) == 0:
            continue
        lo = lower[cand_idx]
        up = upper[cand_idx]
        feat = np.stack([cand_dist, lo, up, cand_dist - lo, up - cand_dist, kdist_pct[cand_idx], np.full_like(cand_dist, float(k))], axis=1).astype(np.float32)
        ta = time.perf_counter()
        probs = scorer_np((feat - mu) / sd)
        score_dt = time.perf_counter() - ta
        t_score += score_dt
        for name, (tau_lo, tau_hi) in arms.items():
            ta = time.perf_counter()
            kept = probs >= tau_lo
            if tau_hi is not None:
                kept &= probs < max(tau_hi, tau_lo)
            if kept.any():
                verifier.verify(qi, cand_idx[kept], cand_dist[kept])
                _sync()
                nv_arm[name] += int(kept.sum())
            tb = time.perf_counter()
            t_arm[name] += (t1 - t0) + score_dt + (tb - ta)

    n_q = len(q_te)
    out = {
        "n_queries": int(n_q),
        "baseline_ms": 1000.0 * t_base / n_q,
        "filter_ms": 1000.0 * t_filter / n_q,
        "verify_ms": 1000.0 * t_verify_base / n_q,
        "score_ms": 1000.0 * t_score / n_q,
        "verify_share": float(t_verify_base / t_base) if t_base > 0 else 0.0,
        "cands_per_q": n_cand / n_q,
        "baseline_verify": int(nv_base),
        "arms": {},
    }
    for name in arms:
        out["arms"][name] = {
            "ms": 1000.0 * t_arm[name] / n_q,
            "verify": int(nv_arm[name]),
            "verify_pct": 100.0 * nv_arm[name] / max(nv_base, 1),
            "speedup": float(t_base / t_arm[name]) if t_arm[name] > 0 else float("inf"),
        }
    return out


@torch.no_grad()
def _filter_block(filt, q_block, Q=None):
    """One f32 flat-filter pass for a whole block of queries: a single torch.cdist
    of the (b, d) block against X, annulus test vectorised over the block.
    Returns the block's concatenated (cand_idx int64, cand_dist f32) as numpy.
    Same semantics as GPUFilter.timed, one query per row. A block of one database
    query takes the slice path of GPUFilter.timed so that batch=1 measures the
    single-query pipeline and not the block-indexing overhead."""
    single = Q is None and len(q_block) == 1
    if single:
        q0 = int(q_block[0])
        qv = filt.X32[q0 : q0 + 1]
    elif Q is None:
        qi = torch.as_tensor(np.asarray(q_block), device=DEV)
        qv = filt.X32[qi]
    else:
        qv = torch.from_numpy(np.ascontiguousarray(Q, dtype=np.float32)).to(DEV)
    D = torch.cdist(qv, filt.X32, compute_mode="donot_use_mm_for_euclid_dist")
    if single:
        D[0, q0] = float("inf")
    elif Q is None:
        D[torch.arange(len(qi), device=DEV), qi] = float("inf")
    rows, cols = ((D > filt.lower) & (D <= filt.upper)).nonzero(as_tuple=True)
    return cols.cpu().numpy(), D[rows, cols].cpu().numpy()


def throughput_scale(filt, lower, upper, kdist_pct, q_te, scorer_np, mu, sd, arms, k, verifier, batch, Q=None):
    """Batched variant of wall_clock_scale: queries are processed in blocks of
    ``batch``. The flat filter is one cdist per block, the annulus test, the
    feature assembly and the scorer run once over the whole block, and each arm
    calls the verifier once per block on the candidates it selected. The verifier's
    decision is per candidate (cand_dist against kdist of that candidate), so the
    answers are identical to the per-query path; only the launch overhead is
    amortised. Arm ``exact`` is the gate-off baseline (filter + verify every
    candidate, no scorer), batched the same way.

    Accounting follows wall_clock_scale: an arm's time is filter + score +
    (mask + verify); feature assembly is reported separately and not charged.
    Returns {arm: {qps, ms_per_query, filter_ms, score_ms, verify_ms, verify}}.
    """
    q_te = np.asarray(q_te)
    names = ["exact"] + list(arms)

    def run_block(i):
        qb = q_te[i : i + batch]
        Qb = None if Q is None else Q[i : i + batch]
        qi0 = int(qb[0])
        _sync()
        t0 = time.perf_counter()
        cand_idx, cand_dist = _filter_block(filt, qb, Qb)
        _sync()
        t_filt = time.perf_counter() - t0
        t_ver, nv = {}, {}
        t0 = time.perf_counter()
        if len(cand_idx):
            verifier.verify(qi0, cand_idx, cand_dist)
            _sync()
        t_ver["exact"] = time.perf_counter() - t0
        nv["exact"] = len(cand_idx)
        t_feat = t_score = 0.0
        if len(cand_idx) == 0:
            for a in arms:
                t_ver[a], nv[a] = 0.0, 0
            return t_filt, t_feat, t_score, t_ver, nv, len(qb)
        t0 = time.perf_counter()
        lo, up = lower[cand_idx], upper[cand_idx]
        feat = np.stack([cand_dist, lo, up, cand_dist - lo, up - cand_dist, kdist_pct[cand_idx],
                         np.full_like(cand_dist, float(k))], axis=1).astype(np.float32)
        t_feat = time.perf_counter() - t0
        t0 = time.perf_counter()
        probs = scorer_np((feat - mu) / sd)
        t_score = time.perf_counter() - t0
        for name, (tau_lo, tau_hi) in arms.items():
            t0 = time.perf_counter()
            kept = probs >= tau_lo
            if tau_hi is not None:
                kept &= probs < max(tau_hi, tau_lo)
            if kept.any():
                verifier.verify(qi0, cand_idx[kept], cand_dist[kept])
                _sync()
            t_ver[name] = time.perf_counter() - t0
            nv[name] = int(kept.sum())
        return t_filt, t_feat, t_score, t_ver, nv, len(qb)

    _ = scorer_np((np.zeros((4, 7), dtype=np.float32) - mu) / sd)
    run_block(0)  # warm-up, discarded

    t_filter = t_feat = t_score = 0.0
    t_arm = {a: 0.0 for a in names}
    n_ver = {a: 0 for a in names}
    for i in range(0, len(q_te), batch):
        tf, tfe, ts, tv, nv, _ = run_block(i)
        t_filter += tf
        t_feat += tfe
        t_score += ts
        for a in names:
            t_arm[a] += tv[a]
            n_ver[a] += nv[a]

    n_q = len(q_te)
    out = {}
    for a in names:
        tot = t_filter + t_arm[a] + (0.0 if a == "exact" else t_score)
        ms = 1000.0 * tot / n_q
        out[a] = {"qps": n_q / tot if tot > 0 else float("inf"), "ms_per_query": ms,
                  "filter_ms": 1000.0 * t_filter / n_q, "score_ms": 0.0 if a == "exact" else 1000.0 * t_score / n_q,
                  "verify_ms": 1000.0 * t_arm[a] / n_q, "feat_ms": 1000.0 * t_feat / n_q, "verify": n_ver[a]}
    return out


def beam_candidates(index, Q, N_max=2048, exclude=None):
    """Candidate beam: the top-N_max points of every query by distance from the
    HNSW index at ef = N_max. Returns (ids (n_q, N_max) int64, dist (n_q, N_max)
    f32) sorted by distance, so every prefix is the beam at a smaller N.
    `exclude` (n_q,) drops each query's own id (database queries): the index is
    then asked for one extra neighbour and the row is shifted left."""
    N = int(N_max)
    extra = 0 if exclude is None else 1
    index.set_ef(N + extra)
    lab, sq = index.knn_query(np.ascontiguousarray(Q, dtype=np.float32), k=N + extra)
    d = np.sqrt(sq.astype(np.float32))
    if exclude is None:
        return lab.astype(np.int64), d
    exclude = np.asarray(exclude)
    ids = np.empty((len(lab), N), dtype=np.int64)
    dist = np.empty((len(lab), N), dtype=np.float32)
    for i in range(len(lab)):
        m = lab[i] != exclude[i]
        ids[i] = lab[i][m][:N]
        dist[i] = d[i][m][:N]
    return ids, dist
