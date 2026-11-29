# Radius-model table: every constant-memory radius model on the same axes,
# structure bytes per point against held-out recall and precision, next to the exponent-law prediction of the false
# positives and the theorem's bit count at the measured false positives.
#   python rankdomain/radius_models.py sift|gist|msmarco_holdout [--n N] [--nq NQ] [--sample 100000] [--groups cols,sisap,ob]
#       [--tag smoke] [--force]      (run from the repo root; output rankdomain/out/radius_models_<ds>[_<tag>].json)
#   python rankdomain/radius_models.py --merge [--tag smoke]              -> rankdomain/out/radius_models[_<tag>].json
# Answer rule of every row: x is returned for q iff d(q,x) <= hi_k(x) (no verification). Truth: d(q,x)^2 <= r_k(x)^2, r_k the
# float64 k-distance table (float64 expansion, the semantics of the rknn_gt files, with the 1e-9 relative tie tolerance on r_k). k in KS, models serve every k in [8, 256].
# --n N: base = N random rows, table recomputed on that subset (smoke); c2m is re-encoded on the subset with codepack's recipe.
import sys, os, json, time, argparse, numpy as np, torch
sys.path.insert(0, "rankdomain"); sys.path.insert(0, "rskip/src"); sys.path.insert(0, "obermeier2020/src"); sys.path.append("baseline")
import numba
from codec import lid_mle, Codec, knot_grid, m_classes
from bound import h_gamma
from codepack import Code, row_bytes, head_encode, j0_of
from rskip.data import load_dataset

KS = [10, 50, 100, 256]; KMIN, K = 8, 256
TOL = 1e-9          # truth: d(q,x) <= r_k(x) (1 + TOL), the tie rule (integer-valued SIFT has exact ties; r_k * r_k is off the integer by an ulp)
DEV = torch.device("cuda" if torch.cuda.is_available() and not os.environ.get("NO_GPU") else "cpu")
STEM = {"sift": "sift-128-euclidean", "gist": "gist-960-euclidean", "msmarco_holdout": "msmarco_holdout"}
TABLE = {"sift": ["sift_knn256_f64.npy"], "gist": ["gist_knn256_f64.npy", "rd_gist_knn400.npy"], "msmarco_holdout": ["rd_msmarco_holdout_knn256.npy"]}
OUT = os.environ.get("RM_OUT", "rankdomain/out")


# ---------------------------------------------------------------- data
def read_fbin(f, nq):
    with open(f, "rb") as fh:
        n, d = np.fromfile(fh, np.int32, 2)
        return np.fromfile(fh, np.float32, int(min(nq, n)) * int(d)).reshape(-1, d)


def load_base(ds):
    X = load_dataset(ds.replace("_holdout", ""))
    if ds.endswith("_holdout"):
        keep = np.ones(len(X), bool); keep[np.random.default_rng(1).choice(len(X), 1000, replace=False)] = False
        X = np.ascontiguousarray(X[keep])
    return X


def load_table(ds):
    for f in TABLE[ds]:
        if os.path.exists(f"data/cache/{f}"):
            return np.load(f"data/cache/{f}", mmap_mode="r")
    raise FileNotFoundError(TABLE[ds])


def knn_table(X, ncol, chunk=1000):
    """Exact kNN radii (self excluded) of every row of X within X, float64 expansion on DEV, ncol columns."""
    Xd = torch.tensor(X, dtype=torch.float64, device=DEV); sq = (Xd * Xd).sum(1); out = np.empty((len(X), ncol))
    for i in range(0, len(X), chunk):
        d2 = (sq[i:i + chunk, None] - 2 * Xd[i:i + chunk] @ Xd.T + sq[None]).clamp_(min=0)
        out[i:i + chunk] = d2.topk(ncol + 1, dim=1, largest=False).values[:, 1:].sqrt().cpu().numpy()
    return out


def check_table(X, T, rows=20):
    """Max relative deviation of the stored table from exact radii on random rows (row order / self exclusion check)."""
    idx = np.sort(np.random.default_rng(5).choice(len(X), rows, replace=False))
    xr = torch.tensor(X[idx], dtype=torch.float64, device=DEV); xn = (xr * xr).sum(1); d2 = torch.empty(len(X), rows, dtype=torch.float64, device=DEV)
    for j in range(0, len(X), 100000):
        c = torch.tensor(X[j:j + 100000], dtype=torch.float64, device=DEV); d2[j:j + 100000] = ((c * c).sum(1)[:, None] - 2 * c @ xr.T + xn[None]).clamp_(min=0)
    d2[torch.tensor(idx, device=DEV), torch.arange(rows, device=DEV)] = float("inf")
    r = d2.topk(K, dim=0, largest=False).values.sqrt().T.cpu().numpy()
    t = np.asarray(T[idx, :K], np.float64); return float(np.nanmax(np.where(t > 0, np.abs(r / np.where(t > 0, t, 1) - 1), 0)))


# ---------------------------------------------------------------- line fits (MRkNNCoP model class)
@numba.njit(cache=True)
def _hull_line(x, y, k0, k1, upper, l1):
    """Best line above (upper) or below the points (x[j], y[j]), j in [k0, k1): over the edges of the hull the one with
    the smallest sum of squared residuals (l1=False, MRkNNCoP / SISAP'19 get_optimal_parameters) or of absolute residuals
    (l1=True, the L1-optimal one-sided line, an LP whose optimum is a hull edge). Returns (offset, slope)."""
    s = 1.0 if upper else -1.0
    hull = np.empty(k1 - k0, np.int64); h = 0
    for j in range(k0, k1):
        while h >= 2:
            a, b = hull[h - 2], hull[h - 1]
            if (x[b] - x[a]) * (s * y[j] - s * y[a]) - (s * y[b] - s * y[a]) * (x[j] - x[a]) >= 0:   # b on or below chord a-j (upper hull of s*y)
                h -= 1
            else:
                break
        hull[h] = j; h += 1
    n = k1 - k0; sx = 0.0; sy = 0.0
    for j in range(k0, k1):
        sx += x[j]; sy += y[j]
    best = np.inf; ba = 0.0; bb = 0.0
    for e in range(h - 1):
        i, j = hull[e], hull[e + 1]
        b = (y[j] - y[i]) / (x[j] - x[i]); a = y[i] - b * x[i]
        if l1:
            c = abs(n * a + b * sx - sy)
        else:
            c = 0.0
            for t in range(k0, k1):
                r = a + b * x[t] - y[t]; c += r * r
        if c < best:
            best = c; ba = a; bb = b
    return ba, bb


@numba.njit(parallel=True, cache=True)
def fit_lines(L, x, k0, k1, upper, l1):
    out = np.empty((L.shape[0], 2))
    for i in numba.prange(L.shape[0]):
        a, b = _hull_line(x, L[i], k0, k1, upper, l1)
        out[i, 0] = a; out[i, 1] = b
    return out


def ls_line(L, x, k0, k1):
    xs = x[k0:k1]; xc = xs - xs.mean(); b = (L[:, k0:k1] - L[:, k0:k1].mean(1, keepdims=True)) @ xc / (xc @ xc)
    return np.stack([L[:, k0:k1].mean(1) - b * xs.mean(), b], 1)


def line_hi(co, k, safety=1.0):
    c = co.astype(np.float32).astype(np.float64)
    return np.exp(c[:, 0] + c[:, 1] * np.log(k)) * safety


# ---------------------------------------------------------------- theorem
def thm_abs_bits(v, Kmax=K):
    return float(Kmax * max(0.0, np.log2(np.e / max(v, 1e-3))))


def thm_chain_bits(ks, mu):
    """thm:onesided with the chain S = ks: h(Gamma_k1) + sum h(Gamma_{k_{i+1}-k_i}) - sum log2(e mu_k)."""
    ks = np.asarray(ks, float); mu = np.maximum(np.asarray(mu, float), 1e-3)
    return float(max(0.0, h_gamma(ks[0]) + sum(h_gamma(d) for d in np.diff(ks)) - np.log2(np.e * mu).sum()))


# ---------------------------------------------------------------- evaluator
def evaluate(X, Q, T, R, rows_budget=8_000_000):
    """T: k -> (n,) float64 true radii. R: name -> {k: (n,) hi}. Returns truth/q counts and per name,k: tp, predn per query."""
    n, nq = len(X), len(Q); names = list(R)
    Qd = torch.tensor(Q, dtype=torch.float64, device=DEV); qn = (Qd * Qd).sum(1)
    tp = {(a, k): torch.zeros(nq, dtype=torch.int64, device=DEV) for a in names for k in KS}; pn = {c: v.clone() for c, v in tp.items()}
    tn = {k: torch.zeros(nq, dtype=torch.int64, device=DEV) for k in KS}
    ch = max(256, rows_budget // nq); t0 = time.time()
    for i in range(0, n, ch):
        x = torch.tensor(X[i:i + ch], dtype=torch.float64, device=DEV)
        d2 = ((x * x).sum(1)[:, None] - 2 * x @ Qd.T + qn[None]).clamp_(min=0)
        H2 = {(a, k): torch.tensor(R[a][k][i:i + ch], dtype=torch.float64, device=DEV) ** 2 for a in names for k in KS}
        T2 = {k: (torch.tensor(T[k][i:i + ch], dtype=torch.float64, device=DEV) * (1 + TOL)) ** 2 for k in KS}
        hmax = torch.stack(list(H2.values()) + list(T2.values())).max(0).values
        ri, qi = (d2 <= hmax[:, None]).nonzero(as_tuple=True); ds = d2[ri, qi]
        tr = {}
        for k in KS:
            tr[k] = ds <= T2[k][ri]; tn[k] += torch.bincount(qi[tr[k]], minlength=nq)
        for (a, k), h2 in H2.items():
            p = ds <= h2[ri]; pn[(a, k)] += torch.bincount(qi[p], minlength=nq); tp[(a, k)] += torch.bincount(qi[p & tr[k]], minlength=nq)
        if (i // ch) % 200 == 0:
            print(f"    eval {i}/{n} {time.time() - t0:.0f}s nnz {len(ri)}", flush=True)
    f = lambda v: v.cpu().numpy()
    return {k: f(v) for k, v in tn.items()}, {c: f(v) for c, v in tp.items()}, {c: f(v) for c, v in pn.items()}


def rows_from(meta, info, truth, tp, pn, T, m, Lfl):
    rows = []
    for name, inf in info.items():
        for k in KS:
            t, a, p = truth[k].astype(float), tp[(name, k)].astype(float), pn[(name, k)].astype(float)
            fp, fn = p - a, t - a
            hi = inf["hi"][k]; c = np.maximum(hi / np.maximum(T[k], 1e-12), 1e-9); eps = c - 1
            fp_exp = float(np.mean(np.minimum(k * np.maximum(c ** m - 1, 0), meta['n'] - k))); fn_exp = float(np.mean(k * np.maximum(1 - c ** m, 0)))
            fp_lin = float(np.mean(k * m * np.maximum(eps, 0)))
            v = max(fp.mean(), 1e-3)
            rows.append(dict(ds=meta["ds"], model=name, kind=inf["kind"], k=k, bytes_pp=inf["bytes_pp"], bytes_pp_one_k=inf.get("bytes_pp_one_k", inf["bytes_pp"]),
                             formula=inf["formula"], truth_per_q=float(t.mean()), pred_per_q=float(p.mean()), fp_per_q=float(fp.mean()), fn_per_q=float(fn.mean()),
                             recall=float(a.sum() / max(t.sum(), 1)), precision=float(a.sum() / max(p.sum(), 1)),
                             recall_macro=float(np.mean(np.where(t > 0, a / np.maximum(t, 1), 1))), precision_macro=float(np.mean(np.where(p > 0, a / np.maximum(p, 1), 1))),
                             recall_q10=float(np.quantile(np.where(t > 0, a / np.maximum(t, 1), 1), 0.1)), precision_q10=float(np.quantile(np.where(p > 0, a / np.maximum(p, 1), 1), 0.1)),
                             fp_pred_exp=fp_exp, fp_pred_lin=fp_lin, fn_pred_exp=fn_exp,
                             rel_err_median=float(np.median(eps)), rel_err_mean_pos=float(np.mean(np.maximum(eps, 0))), frac_below=float(np.mean(eps < -1e-9)),
                             thm_abs_bits_K256=thm_abs_bits(v), thm_abs_bytes_K256=thm_abs_bits(v) / 8, **{kk: vv for kk, vv in inf.get("extra", {}).items() if not isinstance(vv, dict)}))
    # thm:onesided chain over the four measured k, per model (one-sided: mu_k = FP_k; two-sided: not applicable)
    for name, inf in info.items():
        mu = [next(r["fp_per_q"] for r in rows if r["model"] == name and r["k"] == k) for k in KS]
        v = max(max(mu), 1e-3)
        for r in rows:
            if r["model"] == name:
                r["thm_abs_bits_K256_vmax"] = thm_abs_bits(v); r["thm_chain_bits_S4"] = thm_chain_bits(KS, mu) if inf["kind"] == "upper" else None
    return rows


# ---------------------------------------------------------------- models
def info_of(kind, bytes_pp, formula, hi, **kw):
    return dict(kind=kind, bytes_pp=bytes_pp, formula=formula, hi=hi, **kw)


def group_cols(ctx):
    Tn, L, x, n = ctx["T"], ctx["L"], ctx["x"], ctx["n"]; out = {}
    nks = K - KMIN + 1
    f32 = np.asarray(Tn[:, :K], np.float32); rows = {}
    for k in KS:
        a = Tn[:, k - 1].astype(np.float32); a = np.where(a.astype(np.float64) < Tn[:, k - 1], np.nextafter(a, np.float32(np.inf)), a)
        rows[k] = a.astype(np.float64)
    out["float32"] = info_of("exact", 4.0 * nks, "4 B x 249 radii (k = 8..256); one k: 4 B", rows, bytes_pp_one_k=4.0)
    q8 = {}
    for k in KS:
        l = L[:, k - 1]; lo, hi = l.min(), l.max(); st = (hi - lo) / 255; q8[k] = np.exp(lo + np.ceil((l - lo) / st - 1e-12) * st)
    out["8bit"] = info_of("upper", 1.0 * nks, "1 B x 249 radii, log-uniform 256 levels over the per-k range, rounded up; one k: 1 B", q8, bytes_pp_one_k=1.0)
    t0 = time.time()
    co_up = fit_lines(L, x, 0, K, True, False); co_lo = fit_lines(L, x, 0, K, False, False)
    print(f"  MRkNNCoP lines {time.time() - t0:.1f}s", flush=True)
    ctx["co_up"], ctx["co_lo"] = co_up, co_lo
    if ctx.get("cached_coeffs") is not None:
        cc = ctx["cached_coeffs"]; m = min(len(cc), len(co_up), 5000)
        ctx["coeff_check"] = float(np.abs(cc[:m, 1, :] - co_up[:m]).max())
        print(f"  upper-line fit vs rskip cached coefficients (first {m} rows): max abs diff {ctx['coeff_check']:.2e}", flush=True)
    out["mrknncop_up"] = info_of("upper", 8.0, "2 float32 (offset, slope of the conservative log-log line fit on k = 1..256, MSE-optimal hull edge)", {k: line_hi(co_up, k, 1 + 1e-6) for k in KS})
    out["mrknncop_lo"] = info_of("lower", 8.0, "2 float32 (progressive line); not an answer: its set is the sure-accept part of MRkNNCoP", {k: line_hi(co_lo, k, 1 - 1e-6) for k in KS})
    co_b = fit_lines(L, x, KMIN - 1, K, True, True)
    out["best_line"] = info_of("upper", 8.0, "2 float32 (L1-optimal one-sided log-log line refit on k = 8..256)", {k: line_hi(co_b, k, 1 + 1e-6) for k in KS})
    out["amrknn"] = info_of("center", 8.0, "2 float32 (one least-squares line in log-log space on k = 8..256, no margin, no verification)", {k: line_hi(ls_line(L, x, KMIN - 1, K), k) for k in KS})
    out["amrknn_k1"] = info_of("center", 8.0, "2 float32 (least-squares line on k = 1..256), AMRkNN as published (fit from k = 1)", {k: line_hi(ls_line(L, x, 0, K), k) for k in KS})
    ctx["fit_b"] = co_b
    # c2m
    z = ctx["code"]()
    if z is not None:
        cd = Code(z, "c2m"); idx = np.arange(n)
        cc = Codec(np.asarray(z["c2m_ks"]), float(z["c2m_eta"]), "vol"); mq0 = torch.tensor(np.asarray(z["cen"])[np.asarray(z["cls"])[:2000]], device=DEV)
        dec = torch.exp(cc.decode(torch.tensor(np.asarray(z["c2m_hi"])[:2000].astype(np.int64), device=DEV), mq0)).cpu().numpy()   # codec.py (torch), k = 8..256
        ctx["c2m_decode_check"] = float(max(np.abs(cd.hi(np.arange(2000), k) / dec[:, k - KMIN] - 1).max() for k in KS))
        print(f"  c2m numpy decode (Code) vs torch Codec.decode, 2000 rows, k in KS: max rel diff {ctx['c2m_decode_check']:.2e}", flush=True)
        out["c2m"] = info_of("center", float(z["c2m_bits"]) / 8, "entropy-coded c2m code: c2m_bits / 8 (39 knots, eta 0.005, class byte included); packed formats are 24-43 B (J2 2.1)", {k: cd.hi(idx, k) for k in KS})
        files = list(z.files); nk = len(z["c2m_ks"])
        if "c2m_hic" in files:      # packed variants (codepack.py --pack): P1-feasible tail, exact heads, row sizes of the block layout
            cp = Code(z, "c2m", hic=True)
            out["c2m_P1"] = info_of("center", float(row_bytes(1, nk, 0, None)[2]), "P1 block row without head: format byte + class byte + int32 + 38 uint8 knot deltas = 44 B (AG-1/AG-2 layout)", {k: cp.hi(idx, k) for k in KS})
            for KH in (32, 50):
                if f"c2m_head{KH}" in files and f"c2m_meta_P1_KH{KH}" in files:
                    ch = Code(z, "c2m", head=KH, hic=True)
                    out[f"c2m_head{KH}_P1"] = info_of("center", float(z[f"c2m_meta_P1_KH{KH}"][3]), f"P1 block row with exact head K_H = {KH}: 2 + tail {row_bytes(1, nk, KH, None)[0]} + head {row_bytes(1, nk, KH, None)[1]} B; k <= {KH} from the lattice-rounded-up head, k > {KH} from the tail", {k: ch.hi(idx, k) for k in KS})
                    if KH == 50 and "c2m_meta_P1_KH50_drop" in files:
                        chd = Code(z, "c2m", head=KH, hic="_hic_d50")
                        out["c2m_head50_P1_drop"] = info_of("center", float(z["c2m_meta_P1_KH50_drop"][3]), "as c2m_head50_P1 with the knots below K_H dropped (DP-1c); tail c2m_hic_d50, constrained on the stored knots (F-D4)", {k: chd.hi(idx, k) for k in KS})
                else:
                    out[f"c2m_head{KH}_P1"] = dict(pending=f"c2m_head{KH} / c2m_meta_P1_KH{KH} not in data/cache/code_<ds>.npz yet")
        if "c2m48_hic" in files and "c2m48_head64" in files and "c2m48_meta_P1_KH64" in files:   # 48-knot tail, exact head K_H = 64; the index row
            nk48 = len(z["c2m48_ks"]); c48 = Code(z, "c2m48", head=64, hic=True)
            out["c2m48_head64_P1"] = info_of("center", float(z["c2m48_meta_P1_KH64"][3]), f"P1 block row, 48-knot c2m tail with exact head K_H = 64 (DP-1 fallback): 2 + tail {row_bytes(1, nk48, 64, None)[0]} + head {row_bytes(1, nk48, 64, None)[1]} B", {k: c48.hi(idx, k) for k in KS})
            if "c2m48_meta_P1_KH64_drop" in files:
                c48d = Code(z, "c2m48", head=64, hic="_hic_d64")
                out["c2m48_head64_P1_drop"] = info_of("center", float(z["c2m48_meta_P1_KH64_drop"][3]), "as c2m48_head64_P1 with the knots below K_H dropped (DP-1c, the index row); tail c2m48_hic_d64 (F-D4)", {k: c48d.hi(idx, k) for k in KS})
        elif "c2m_hic" in files:
            out["c2m48_head64_P1"] = dict(pending="AG-1's c2m48 keys (c2m48_hic, c2m48_head64, c2m48_meta_P1_KH64) not in data/cache/code_<ds>.npz yet")
        if "c2m_hic" not in files:
            out["c2m_head50_P1"] = dict(pending="AG-1 keys (c2m_hic, c2m_head*) not in data/cache/code_<ds>.npz yet")
    return out


def sample_idx(ctx, n_s):
    return np.sort(np.random.default_rng(0).choice(ctx["n"], min(n_s, ctx["n"]), replace=False))


def group_sisap(ctx):
    """SISAP'19: a regressor on the raw coordinates predicts the four MRkNNCoP coefficients; the safe upper bound adds the
    per-k maximum training error (baseline/model_selection.py). Sizes by baseline/eval.get_model_size."""
    from sklearn.tree import DecisionTreeRegressor
    from sklearn.ensemble import GradientBoostingRegressor
    from sklearn.multioutput import MultiOutputRegressor
    from sklearn.neural_network import MLPRegressor
    from sklearn.preprocessing import StandardScaler
    import importlib; ev = importlib.import_module("eval");
    X, n, Tn = ctx["X"], ctx["n"], ctx["T"]; x = ctx["x"]; si = sample_idx(ctx, ctx["sample"])
    co = np.stack([ctx["co_lo"], ctx["co_up"]], 1).astype(np.float32)           # (n, 2, 2) as MRkNNCoPTree.coefficients
    Xs, Ys = X[si], co[si].reshape(len(si), 4)
    cfgs = {"dt_d8_l21": lambda: DecisionTreeRegressor(max_depth=8, min_samples_leaf=21, random_state=0),
            "dt_d13_l5": lambda: DecisionTreeRegressor(max_depth=13, min_samples_leaf=5, random_state=0),
            "dt_d21_l1": lambda: DecisionTreeRegressor(max_depth=21, min_samples_leaf=1, random_state=0),
            "gb_50_d3": lambda: MultiOutputRegressor(GradientBoostingRegressor(n_estimators=50, max_depth=3, learning_rate=0.1, random_state=0), n_jobs=4),
            "mlp_64_64": lambda: MLPRegressor(hidden_layer_sizes=(64, 64), max_iter=200, early_stopping=True, random_state=0)}
    skd = np.asarray(Tn[:, :K], np.float64); out = {}
    for nm, mk in cfgs.items():
        t0 = time.time(); mdl = mk(); Xf, Yf = (Xs[:25000], Ys[:25000]) if nm.startswith("gb") else (Xs, Ys)   # gradient boosting on 1000-d inputs: 25K rows (time)
        if nm.startswith("mlp"):
            sx, sy = StandardScaler().fit(Xs), StandardScaler().fit(Ys); mdl.fit(sx.transform(Xs), sy.transform(Ys))
            pred = lambda A: sy.inverse_transform(mdl.predict(sx.transform(A)))
            extra_par = 2 * X.shape[1] + 2 * 4
        else:
            mdl.fit(Xf, Yf); pred = mdl.predict; extra_par = 0
        P = np.concatenate([pred(X[i:i + 100000]) for i in range(0, n, 100000)]).reshape(n, 2, 2).astype(np.float32)
        P[:, :, 1] = np.maximum(P[:, :, 1], 0)
        npar = int(ev.get_model_size(mdl)) + extra_par
        ub = np.exp(P[:, 1, 0:1] + np.log(np.arange(1, K + 1))[None] * P[:, 1, 1:2].astype(np.float64))
        marg = np.maximum(skd - ub, 0).max(0)                                  # per k, over all n base points (build time)
        bytes_pp = (4 * npar + 4 * K) / n
        form = f"{npar} model parameters x 4 B + 256 per-k margins x 4 B, divided by n = {n}; no per-point storage"
        out["sisap_" + nm + "_raw"] = info_of("center", bytes_pp, form + " [predicted upper line, margin not applied]", {k: np.ascontiguousarray(ub[:, k - 1]) for k in KS}, extra=dict(model_params=npar))
        out["sisap_" + nm] = info_of("upper", bytes_pp, form + " [predicted upper line + per-k max training error]", {k: ub[:, k - 1] + marg[k - 1] for k in KS}, extra=dict(model_params=npar))
        print(f"  sisap {nm}: {npar} params, {time.time() - t0:.0f}s, margin median over k {np.median(marg):.3g}", flush=True)
    return out


def group_ob(ctx):
    """Obermeier 2020: multi-output MLP x -> 256 k-distances (nlkda NeuralNetwork, MAE, batch norm), bounds = prediction + per-k
    extreme training error (agg_p), monotone (upstream KAsOutputWrapper + MonotonicityWrapper recipe)."""
    from nlkda.models.nn import NeuralNetwork
    X, n, Tn = ctx["X"], ctx["n"], ctx["T"]; si = sample_idx(ctx, ctx["sample"]); skd = np.asarray(Tn[:, :K], np.float32); out = {}
    for nm, (units, layers) in {"u16_l4": (16, 4), "u64_l3": (64, 3)}.items():
        t0 = time.time(); torch.manual_seed(0); np.random.seed(0)
        net = NeuralNetwork(units=units, loss="mean_absolute_error", dropout=False, dropout_rate=0.0, layers=layers, batch_normalization=True, batch_size=1024,
                            epochs=ctx["ob_epochs"], input_shape=X.shape[1], dense_units=K, is_normalized=True, random_state=0, patience=8, min_delta=1e-4)
        net.fit(X[si].astype(np.float32), skd[si])
        net.model.eval(); dev = net.device; pred = np.empty((n, K), np.float32)
        with torch.no_grad():
            for i in range(0, n, 50000):                 # upstream predict() refits the input scaler on the data it is given; here the fitted scaler is used
                xs = torch.as_tensor(net.x_scaler.transform(X[i:i + 50000]), dtype=torch.float, device=dev)
                pred[i:i + 50000] = net.y_scaler.inverse_transform(net.model(xs).cpu().numpy())
        pred = pred.clip(min=0).astype(np.float64)
        npar = sum(v.numel() for kk, v in net.model.state_dict().items() if "num_batches" not in kk) + 2 * X.shape[1] + 2 * K
        resid = skd - pred
        ub = np.minimum.accumulate((pred + resid.max(0)[None]).clip(min=0)[:, ::-1], axis=1)[:, ::-1]
        bytes_pp = (4 * npar + 4 * K) / n
        form = f"{npar} network parameters (weights, batch-norm, scalers) x 4 B + 256 per-k margins x 4 B, divided by n = {n}"
        out["ob_" + nm + "_raw"] = info_of("center", bytes_pp, form + " [network output, no margin]", {k: np.ascontiguousarray(pred[:, k - 1]) for k in KS}, extra=dict(model_params=int(npar)))
        pt = resid.max(1, keepdims=True)                                        # agg_k: one extreme error per point (upstream mode 'agg_k'), 4 B per point
        ub_pt = np.minimum.accumulate((pred + pt).clip(min=0)[:, ::-1], axis=1)[:, ::-1]
        ub_both = np.minimum(ub, ub_pt)
        out["ob_" + nm + "_pt"] = info_of("upper", bytes_pp + 4, form + " + 4 B per point (per-point max error, intersected with the per-k bound; upstream 'both')", {k: np.ascontiguousarray(ub_both[:, k - 1]) for k in KS}, extra=dict(model_params=int(npar)))
        out["ob_" + nm] = info_of("upper", bytes_pp, form + " [prediction + per-k max training error, monotone]", {k: np.ascontiguousarray(ub[:, k - 1]) for k in KS}, extra=dict(model_params=int(npar)))
        print(f"  obermeier {nm}: {npar} params, {len(net.history)} epochs, {time.time() - t0:.0f}s, MAE {np.abs(resid).mean():.4g}", flush=True)
        del net
    return out


def theorem_rows(ds):
    """Computed rows: the abs bound K log2(e/v) at fixed v, with the precision v implies at truth size k (p = k / (k + v))."""
    rows = []
    for v in (2.0, 0.5, 0.05, 0.025):
        for k in KS:
            rows.append(dict(ds=ds, model=f"theorem_v{v}", kind="bound", k=k, bytes_pp=thm_abs_bits(v) / 8, formula=f"K log2(e/v)/8 at K = 256, v = {v}", fp_per_q=v, precision=k / (k + v), recall=1.0))
    return rows


# ---------------------------------------------------------------- main
def c2m_subset(Tn257, m):
    """codepack's c2m recipe on a subset (smoke): returns the npz-like dict Code() reads."""
    n = len(Tn257); fl = 1e-3 * float(np.median(Tn257[::max(n // 100, 1), 0])); Tn = np.maximum(Tn257[:, :K], fl)
    mm = np.clip(lid_mle(Tn), 2, 100); cls, cen = m_classes(mm)
    L = np.log(Tn); T1 = np.maximum(Tn257[:, K], fl); mid = torch.tensor(0.5 * (L + np.hstack([L[:, 1:], np.log(T1)[:, None]])), device=DEV)
    mq = torch.tensor(cen[cls], device=DEV)
    c = Codec(knot_grid(KMIN, K, 48, 0.5), 0.005, "vol", Q=24, lam=0.00005, two_sided=True)
    for _ in range(3):
        Ih = c.encode(mid, mq); c.fit_rate(Ih)
    S = c.symbols(Ih); bits = sum(float(c._rate(j, S[:, j]).sum()) for j in range(S.shape[1])) / n + 6
    ih = Ih.cpu().numpy(); z = dict(cen=cen, cls=cls.astype(np.uint8), c2m_ks=c.ks, c2m_eta=0.005, c2m_hi=ih, c2m_hic=ih, c2m_bits=bits)   # smoke: tail not P1-constrained
    for KH in (32, 50):
        z[f"c2m_head{KH}"] = head_encode(Tn, cen[cls], KH, 0.005)[0]; z[f"c2m_meta_P1_KH{KH}"] = np.array([1, 0, KH, row_bytes(1, len(c.ks), KH, None)[2]])
    z["c2m_meta_P1_KH50_drop"] = np.array([1, j0_of(c.ks, 50, True), 50, row_bytes(1, len(c.ks) - j0_of(c.ks, 50, True), 50, None)[2]])
    class Z(dict):
        files = list(z)
    return Z(z)


def gt_check(ds, truth):
    """Per-query |RkNN_k(q)| of the own brute force against rknn_gt_test_k{k}.bin (HRNN format: nq, offsets, ids, d2)."""
    import struct; out = {}
    for k in KS:
        f = f"data/hrnn/{STEM[ds]}/rknn_gt_test_k{k}.bin"
        if not os.path.exists(f):
            out[str(k)] = "file absent"; continue
        with open(f, "rb") as fh:
            nq = struct.unpack("I", fh.read(4))[0]; off = np.frombuffer(fh.read(4 * (nq + 1)), np.uint32).astype(np.int64)
        sz = np.diff(off)[:len(truth[k])]; d = truth[k] - sz
        out[str(k)] = dict(queries_differing=int((d != 0).sum()), sum_abs_diff=int(np.abs(d).sum()), own_total=int(truth[k].sum()), ag3_total=int(sz.sum()))
    return out


def ag1_compare(ds, rows, nq):
    """c2m arms of code_heldout_<ds>.json (precision / recall micro, FP per query) next to the rows of this table, same k and queries."""
    f = f"rankdomain/out/code_heldout_{ds}.json"
    if not os.path.exists(f): return "code_heldout json absent"
    r = json.load(open(f)); out = {}
    if r.get("nq_done", r.get("nq")) != nq: return f"query count differs: AG-1 {r.get('nq_done')}, here {nq}"
    f48 = f"rankdomain/out/code_heldout_{ds}_k48.json"
    if os.path.exists(f48):
        r48 = json.load(open(f48))
        if r48.get("nq_done", r48.get("nq")) == nq: r["results"].update({f"k48:{k}": v for k, v in r48["results"].items()})
    for mine, arm in {"c2m": "c2m", "c2m_P1": "c2m_p1", "c2m_head50_P1": "head50", "c2m_head32_P1": "head32", "c2m48_head64_P1": "k48:head64", "c2m48_head64_P1_drop": "k48:head64_drop", "col": None}.items():
        if arm is None or arm not in r["results"]: continue
        for x in rows:
            if x["model"] == mine and str(x["k"]) in r["results"][arm]:
                o = r["results"][arm][str(x["k"])]
                out[f"{mine}@{x['k']}"] = dict(precision=(x["precision"], o["precision_micro"]), recall=(x["recall"], o["recall_micro"]), fp_per_q=(x["fp_per_q"], o["fp_per_query"]))
    return out


def run(a):
    ds = a.ds; tag = f"_{a.tag}" if a.tag else ""; of = f"{OUT}/radius_models_{ds}{tag}.json"
    res = json.load(open(of)) if os.path.exists(of) and not a.force else dict(meta={}, rows=[], pending={}, done=[])
    groups = [g for g in a.groups.split(",") if g not in res["done"]]
    if not groups:
        print(f"{of} complete, skipping"); return
    t0 = time.time(); X = load_base(ds); Tab = load_table(ds)
    assert len(Tab) == len(X), (len(Tab), len(X))
    Q = read_fbin(f"data/hrnn/{STEM[ds]}/query_test.fbin", a.nq)
    if a.n:
        sub = np.sort(np.random.default_rng(0).choice(len(X), a.n, replace=False)); X = np.ascontiguousarray(X[sub]); Tn257 = knn_table(X, K + 1); dev_chk = None
    else:
        dev_chk = check_table(X, Tab); Tn257 = None
    T = np.asarray(Tn257 if a.n else Tab[:, :K], np.float64); n = len(X)
    print(f"{ds}: n={n} d={X.shape[1]} nq={len(Q)} device {DEV}; table check vs exact radii: {dev_chk}; load {time.time() - t0:.0f}s", flush=True)
    fl = 1e-3 * float(np.median(T[::max(n // 100, 1), 0])); Tfl = np.maximum(T, fl); L = np.log(Tfl); m = np.clip(lid_mle(Tfl), 2, 100)
    ctx = dict(X=X, T=T, L=L, x=np.log(np.arange(1, K + 1.0)), n=n, sample=a.sample, ob_epochs=a.ob_epochs,
               code=lambda: (c2m_subset(Tn257, m) if a.n else np.load(f"data/cache/code_{ds}.npz")),
               cached_coeffs=(np.load(f"data/cache/{ds}_coeffs.npy", mmap_mode="r") if (not a.n and os.path.exists(f"data/cache/{ds}_coeffs.npy")) else None))
    Tk = {k: T[:, k - 1] for k in KS}
    res["meta"] = dict(ds=ds, n=n, d=int(X.shape[1]), nq=len(Q), sample=min(a.sample, n), n_subset=a.n, table_check_max_rel_dev=dev_chk, ks=KS, tag=a.tag,
                       queries=f"data/hrnn/{STEM[ds]}/query_test.fbin first {len(Q)}; truth = own brute force (float64 expansion, d2 <= r_k^2, AG-3 semantics)",
                       lid_median=float(np.median(m)), device=str(DEV))
    for g in groups:
        t1 = time.time(); print(f"group {g}", flush=True)
        info = dict(cols=group_cols, sisap=group_sisap, ob=group_ob)[g](ctx)
        for nm in [k for k, v in info.items() if "pending" in v]:
            res["pending"][nm] = info.pop(nm)["pending"]
        info = {k: v for k, v in info.items()}
        lo = info.pop("mrknncop_lo", None)
        if lo is not None:
            info["_mrknncop_lo"] = lo
        R = {nm: v["hi"] for nm, v in info.items()}
        truth, tp, pn = evaluate(X, Q, Tk, R)
        pubinfo = {k: v for k, v in info.items() if not k.startswith("_")}
        rows = rows_from(res["meta"], pubinfo, truth, tp, pn, Tk, m, L)
        if lo is not None:
            for r in rows:
                if r["model"] == "mrknncop_up":
                    r["band_per_q"] = float(pn[("mrknncop_up", r["k"])].mean() - pn[("_mrknncop_lo", r["k"])].mean())
                    r["sure_accept_per_q"] = float(pn[("_mrknncop_lo", r["k"])].mean())
        if not a.n and "ag3_truth_check" not in res["meta"]:
            res["meta"]["ag3_truth_check"] = gt_check(ds, truth)
        res["rows"] += rows; res["done"].append(g)
        if g == "cols" and "c2m_decode_check" in ctx:
            res["meta"]["c2m_decode_check_max_rel_diff"] = ctx["c2m_decode_check"]
        if g == "cols" and "coeff_check" in ctx:
            res["meta"]["upper_line_vs_rskip_cache_max_abs_diff"] = ctx["coeff_check"]
        json.dump(res, open(of, "w"), indent=1)
        print(f"group {g} done in {time.time() - t1:.0f}s -> {of}", flush=True)
    res["theorem_rows"] = theorem_rows(ds)
    if not a.n: res["meta"]["ag1_check"] = ag1_compare(ds, res["rows"], len(Q))
    json.dump(res, open(of, "w"), indent=1)


def merge(tag):
    t = f"_{tag}" if tag else ""; out = dict(datasets={}, rows=[], pending={})
    for ds in STEM:
        f = f"{OUT}/radius_models_{ds}{t}.json"
        if os.path.exists(f):
            r = json.load(open(f)); out["datasets"][ds] = r["meta"]; out["rows"] += r["rows"] + r.get("theorem_rows", []); out["pending"][ds] = r["pending"]
    json.dump(out, open(f"{OUT}/radius_models{t}.json", "w"), indent=1); print(f"merged {list(out['datasets'])} -> {OUT}/radius_models{t}.json, {len(out['rows'])} rows")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("ds", nargs="?"); ap.add_argument("--n", type=int, default=0); ap.add_argument("--nq", type=int, default=100000)
    ap.add_argument("--sample", type=int, default=100000); ap.add_argument("--groups", default="cols,sisap,ob"); ap.add_argument("--tag", default="")
    ap.add_argument("--force", action="store_true"); ap.add_argument("--merge", action="store_true"); ap.add_argument("--ob_epochs", type=int, default=200)
    a = ap.parse_args()
    merge(a.tag) if a.merge else run(a)
