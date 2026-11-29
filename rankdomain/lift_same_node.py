# Lift on a stock HNSW against HRNN on one node.
# All held-out queries, HRNN's own rknn_gt_k{k}.bin as truth and HRNN's macro recall (mean over queries with a
# non-empty answer). Indexes (METHODS): sft (plain HNSW on X), lift / arc built at each k, lift_kref / arc_kref built
# at KREF and reused for every k (Proposition 4), arc_kref_dec (arc from the radius decoded from code DEC, default c2a, so the
# index holds one radius representation). Filters (FILTERS) on the m candidates, time included: col (exact r_k
# column, 4 B per served k), c2a / c2b (two-sided code, no verification), c1a / c1b (one-sided code: accept below the
# lower envelope, reject above the upper, verify in the band by a k-NN query of the candidate on the sft index at
# ef VEF, as HAMG / HRNN verify). Codes from codepack.py in data/cache/code_<ds>.npz; code filters run on the
# arc_kref* indexes only, col on every index. Queries one at a time on one thread; mean over queries, min of 3 rounds.
# Filter: the search returns the lifted distance D = d^2 + |e|^2 (e = the lift's extra coordinates), so
# d^2 = D - |e|^2 is tested against the radius as a scalar; d(q,x) is recomputed only within float32 error of the
# threshold (`rechecked`). Data loading and the arc (angle rule) in arcdata.py, shared with the C++ driver arc_search.
# SMOKE=<n>: first n base rows, 50 queries, truth by brute force from the (full-set) radius columns, no HRNN file.
import sys, os, time, json, struct, platform, numpy as np, hnswlib
try:
    import resource
except ImportError:   # Windows smoke runs
    resource = None
sys.path.insert(0, "rskip/src"); sys.path.insert(0, "rankdomain")
from codepack import Code
from arcdata import load, arc_extra, STEMS
OUT = os.path.join(os.environ.get("RC_RUN_DIR", "rankdomain"), "out"); os.makedirs(OUT, exist_ok=True)
DS = sys.argv[1] if len(sys.argv) > 1 else "sift"
KS = [int(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [10, 50, 100]
KREF, M, EFC = 32, int(os.environ.get("M", "16")), int(os.environ.get("EFC", "200"))
METHODS = os.environ.get("METHODS", "sft,lift,lift_kref").split(",")
FILTERS = os.environ.get("FILTERS", "col").split(",")
VEF = int(os.environ.get("VEF", "200")); ROUNDS = int(os.environ.get("ROUNDS", "3")); SMOKE = int(os.environ.get("SMOKE", "0"))
STEM = STEMS.get(DS, DS)   # t2i, <base>_holdout: HRNN dir named as the runner set
BT = int(os.environ.get("BUILD_THREADS", "32"))
MGRID = [int(a) for a in os.environ.get("MGRID", "10,20,50,100,200,500,1000").split(",")]
GT = f"data/hrnn/{STEM}/rknn_gt_k{{}}.bin"
X, Q, rk = load(DS, int(os.environ.get("NQ", "1000")))
DEC = os.environ.get("DEC", "c2a")
codes = {}
if any(f != "col" for f in FILTERS) or "arc_kref_dec" in METHODS:
    _cz = np.load(f"data/cache/code_{DS}.npz"); codes = {f: Code(_cz, f) for f in set(FILTERS) - {"col"} | ({DEC} if "arc_kref_dec" in METHODS else set())}
if SMOKE:
    X = np.ascontiguousarray(X[:SMOKE]); Q = Q[:50]
    _rk0 = rk; rk = lambda k: _rk0(k)[:SMOKE]
    for cd in codes.values():
        cd.A = cd.A[:SMOKE]; cd.mq = cd.mq[:SMOKE]; cd.Al = None if cd.Al is None else cd.Al[:SMOKE]
NQ = len(Q)
print(f"node {platform.node()}  {DS} n={len(X)} nq={NQ}  filters {FILTERS}" + "".join(f"  {f}: {c.bits / 8:.2f} B/pt" for f, c in codes.items()), flush=True)

def read_gt(path):
    with open(path, "rb") as f:
        nq = struct.unpack("I", f.read(4))[0]
        off = np.frombuffer(f.read(4 * (nq + 1)), np.uint32)
        ids = np.frombuffer(f.read(4 * int(off[-1])), np.uint32)
    return [ids[off[i]:off[i + 1]] for i in range(nq)]

def smoke_gt(r):
    return [np.flatnonzero(np.sqrt(((X - Q[i]) ** 2).sum(1)) <= r * (1 + 1e-9)) for i in range(NQ)]

def build(V, name):
    t = time.perf_counter()
    ix = hnswlib.Index("l2", V.shape[1]); ix.init_index(len(V), M=M, ef_construction=EFC, random_seed=1)
    ix.add_items(V, np.arange(len(V)), num_threads=BT); bs = time.perf_counter() - t
    tmp = os.path.join(os.environ.get("RC_RUN_DIR", "/tmp"), f"{name}.idx"); ix.save_index(tmp)
    nb = os.path.getsize(tmp); os.remove(tmp); ix.set_num_threads(1)
    print(f"built {name}: {bs:.0f}s on {BT} threads, {nb / len(V):.0f} B/pt on disk", flush=True)
    ZZ[name] = (V[:, X.shape[1]:].astype(np.float64) ** 2).sum(1)   # |e|^2 of the stored float32 extra coordinates
    return ix, dict(build_s=bs, index_B_pt=nb / len(V))

def lifted(r):
    R = r.max(); return np.hstack([X, np.sqrt(np.maximum(R ** 2 - r ** 2, 0))[:, None].astype(np.float32)])

def build_arc(r, name):
    E, th = arc_extra(r); ix, mt = build(np.hstack([X, E]), name); mt["theta_max_pi"] = th / np.pi
    print(f"  {name}: theta_max {th / np.pi:.5f} pi", flush=True)
    return ix, mt

def run(ix, Qv, zz, filt, k, r, gt, m):
    ix.set_ef(max(m, 16)); tq = np.empty(NQ); rec = []; ret = 0; nver = 0; nre = 0
    cd = codes.get(filt); sft = idx.get("sft")
    if cd is not None and cd.Al is not None: sft.set_ef(max(VEF, k + 1))
    for i in range(NQ):
        t = time.perf_counter_ns()
        lab, dl = ix.knn_query(Qv[i:i + 1], k=m); c = lab[0]
        if cd is None or cd.Al is None:
            D = dl[0].astype(np.float64); d2 = D - zz[c]
            t2 = (r[c] * (1 + 1e-6)) ** 2 if cd is None else cd.hi(c, k) ** 2
            dl2 = 2e-6 * D   # float32 error of D, far above its rounding
            keep = d2 <= t2 - dl2; near = np.flatnonzero(np.abs(d2 - t2) <= dl2)
            if len(near):
                keep[near] = ((X[c[near]] - Q[i]) ** 2).sum(1) <= t2[near]; nre += len(near)
            keep = c[keep]
        else:   # one-sided codes (c1*, no longer used): exact distances as before
            d = np.sqrt(((X[c] - Q[i]) ** 2).sum(1))
            hi = cd.hi(c, k); acc = d <= cd.lo(c, k); band = (d <= hi) & ~acc; keep = c[acc]
            if band.any():
                b = c[band]; lb, dd = sft.knn_query(X[b], k=k + 1)    # squared L2; drop self (in the base) else the last
                own = lb == b[:, None]; own[~own.any(1), -1] = True
                rhat2 = dd[~own].reshape(len(b), k)[:, k - 1]
                keep = np.concatenate([keep, b[d[band] ** 2 <= rhat2 * (1 + 1e-6)]]); nver += len(b)
        tq[i] = time.perf_counter_ns() - t
        ret += len(keep)
        if len(gt[i]): rec.append(len(np.intersect1d(keep, gt[i])) / len(gt[i]))
    tq /= 1e6
    return dict(macro_recall=float(np.mean(rec)), ms_mean=float(tq.mean()), ms_p50=float(np.percentile(tq, 50)),
                ms_p95=float(np.percentile(tq, 95)), ms_p99=float(np.percentile(tq, 99)), returned=ret / NQ, verified=nver / NQ,
                rechecked=nre / NQ)

idx, meta, ZZ = {}, {}, {}
Q0 = Q; Q1 = np.hstack([Q, np.zeros((NQ, 1), np.float32)]); Q2 = np.hstack([Q, np.zeros((NQ, 2), np.float32)])
QV = {}
if "sft" in METHODS or any(c.Al is not None for c in codes.values()): idx["sft"], meta["sft"] = build(X, "sft"); QV["sft"] = Q0
if "lift_kref" in METHODS: idx[f"lift_kref{KREF}"], meta[f"lift_kref{KREF}"] = build(lifted(rk(KREF)), f"lift_kref{KREF}"); QV[f"lift_kref{KREF}"] = Q1
if "arc_kref" in METHODS: idx[f"arc_kref{KREF}"], meta[f"arc_kref{KREF}"] = build_arc(rk(KREF), f"arc_kref{KREF}"); QV[f"arc_kref{KREF}"] = Q2
if "arc_kref_dec" in METHODS:
    rdec = codes[DEC].hi(np.arange(len(X)), KREF)
    print(f"decoded r_{KREF} from {DEC}: median ratio to exact {np.median(rdec / rk(KREF)):.4f}", flush=True)
    idx[f"arc_kref{KREF}_dec"], meta[f"arc_kref{KREF}_dec"] = build_arc(rdec, f"arc_kref{KREF}_dec"); QV[f"arc_kref{KREF}_dec"] = Q2
for k in KS:
    if "lift" in METHODS: idx[f"lift_k{k}"], meta[f"lift_k{k}"] = build(lifted(rk(k)), f"lift_k{k}"); QV[f"lift_k{k}"] = Q1
    if "arc" in METHODS: idx[f"arc_k{k}"], meta[f"arc_k{k}"] = build_arc(rk(k), f"arc_k{k}"); QV[f"arc_k{k}"] = Q2
meta["rss_after_build_kb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss if resource else None; meta["M"] = M; meta["efC"] = EFC
meta["theta_rule"] = dict(THETA_MAX=os.environ.get("THETA_MAX", "0.25"), THETA_C=os.environ.get("THETA_C", "3.5"))
meta["codes_B_pt"] = {f: c.bits / 8 for f, c in codes.items()}; meta["VEF"] = VEF; meta["DEC"] = DEC
res = {"meta": meta, "runs": {}}
for k in KS:
    r = rk(k); gt = smoke_gt(r) if SMOKE else read_gt(GT.format(k))
    sizes = np.array([len(g) for g in gt])
    print(f"k={k}: mean |RkNN| {sizes.mean():.2f}, empty {np.mean(sizes == 0):.3f}", flush=True)
    names = [n for n in idx if (n.startswith(("sft", "lift_kref", "arc_kref")) and (n != "sft" or "sft" in METHODS)) or n.endswith(f"_k{k}")]
    runs = [(n, f) for n in names for f in FILTERS if f == "col" or n.startswith("arc_kref")]
    best = {(n, f): {m: None for m in MGRID} for n, f in runs}
    for rnd in range(ROUNDS):
        for n, f in runs:
            for m in MGRID:
                o = run(idx[n], QV[n], ZZ[n], f, k, r, gt, m)
                if best[(n, f)][m] is None or o["ms_mean"] < best[(n, f)][m]["ms_mean"]: best[(n, f)][m] = o
        print(f"  round {rnd} done", flush=True)
    for n, f in runs:
        print(f"k={k} {n}:{f}")
        for m in MGRID:
            o = best[(n, f)][m]
            print(f"   m={m:5d} macro recall {o['macro_recall']:.4f}  {o['ms_mean']:.3f} ms/q mean  p50 {o['ms_p50']:.3f}  p95 {o['ms_p95']:.3f}  returned {o['returned']:.1f}  verified {o['verified']:.2f}  rechecked {o['rechecked']:.2f}", flush=True)
    res["runs"][str(k)] = {(n if f == "col" else f"{n}:{f}"): {str(m): best[(n, f)][m] for m in MGRID} for n, f in runs}
    json.dump(res, open(os.path.join(OUT, f"lift_same_node_{DS}{os.environ.get('TAG', '')}.json"), "w"), indent=1)
print("done", flush=True)
