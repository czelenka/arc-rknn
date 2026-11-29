# Local search simulator, part 2: the arc_search
# policies in numba on a graph from sim_graph.py, counting distance computations (ndc, descent included) per phase and macro
# recall against the exact answer. Membership uses the decoded c2m radius (as arc_search's code filter); a returned point
# counts as found if it is in the exact answer (HRNN rknn_gt file, or d <= r_k (1 + 1e-9) by brute force).
# One kernel (run) covers every policy (arc_search query_one / query_bf / query_sl):
#   descent   greedy over the upper levels in lifted distance D = d^2 + ee (ee = the arc's |e|^2 in every arm)
#   beam      ef E in key order kk (0 lifted D, 1 k-key d^2 - r_k^2, 2 plain d^2), every evaluated node tested;
#             fixm > 0: hnswlib's searchBaseLayerST at ef max(m, 16), only the top m tested (fixed-m family); E = 0: no beam (bf)
#   lists     first P entries of the CSR list of the L lowest-key beam nodes
#   cont      best-first over every node evaluated so far in order kk2, a pop expands level-0 neighbours + first P2 entries
#             of the continuation list, stop after `pat` pops without a new member. All patience values of `pats` come from one
#             run (snapshot when the streak first reaches each value, which is where a run with that patience stops).
# Tiers per (arm, M, kref) graph and k: graph (W = 0: fixm, bf, lifted beam + continuation without edges),
# compact (plain beam, kpd in {100, 256}, P = P2 = W in {16, 32, 64, 128}), list (kpd 256, W 512, P in {128, 256, 512},
# P2 = 64); A14 (queue-key ablation): rank-ordered reverse lists truncated to W (a14i without / a14i_cont with continuation), power-distance
# lists without continuation (a14ii, the pat = 0 cells of compact), with continuation (compact).
# a14pk (pop-key ablation): the compact tier's cells with the continuation popped in plain d^2 (family pl)
# next to the power-distance keys D and kk, same graph and lists; best of D / kk vs pl answers whether the key matters.
#   python rankdomain/sim_search.py <ds> <arm> [kref=256] [M=16] [--query f.fbin --gt rknn_gt_k{k}.bin] [--nq N]
#          [--tiers graph,compact,a14,list] [--ks 10,100,256] [--kpds 100,256] [--ws 16,32,64,128] [--out DIR] [--force]  -> <out>/topo_<ds>_<arm>_M<M>_kref<kref>.json
#   python rankdomain/sim_search.py --dp [--out DIR] [--alias DS]   -> <out>/dp0.json + tables (compact vs list tier, raw vs arc arm,
#          GIST M=16 vs M=32, A14 ablation)
#   python rankdomain/sim_search.py --accept               -> MSMARCO mix2 cells on the older graph (acceptance check)
#   python rankdomain/sim_search.py --distcheck <ds> [kref] [M]   -> query distances of raw / plain / arc on 100 pairs
import sys, os, json, time, heapq, numpy as np, numba as nb
sys.path.insert(0, "rankdomain")
from sim_graph import base, knn, radius, gpath, SUB, code_tag, stale

T0 = time.time()
def log(s): print(f"[{time.time() - T0:6.0f}s] {s}", flush=True)
PATS = [0, 4, 8, 16, 32, 64, 96, 128, 192, 256, 384]
GPATS = PATS + [512, 768, 1024, 1536, 2048]
MS = [16, 24, 32, 48, 64, 96, 128, 192, 256, 384, 512, 768, 1024, 1536, 2048, 3072, 4096]
TARGETS = (0.9, 0.95, 0.98, 0.99)
KN = {0: "D", 1: "kk", 2: "pl"}
CAP = 100000                                     # max continuation pops per query (arc_search --bfcap)


@nb.njit(inline="always")
def d2of(X, q, i):
    s = 0.0
    for t in range(q.shape[0]):
        u = np.float64(X[i, t]) - q[t]; s += u * u
    return s


@nb.njit(inline="always")
def descend(X, ee, q, ep, maxlevel, upos, uoff, uids):
    """greedy over the upper levels in lifted distance; returns node, its lifted distance, ndc"""
    cur = ep; curd = d2of(X, q, cur) + ee[cur]; nd = 1
    for lv in range(maxlevel, 0, -1):
        changed = True
        while changed:
            changed = False
            p = upos[lv - 1, cur]
            for j in range(uoff[lv - 1][p], uoff[lv - 1][p + 1]):
                y = uids[lv - 1][j]; dd = d2of(X, q, y) + ee[y]; nd += 1
                if dd < curd: curd = dd; cur = y; changed = True
    return cur, curd, nd


@nb.njit(inline="always")
def keyof(d2, ee, rk2, x, kk):
    if kk == 1: return d2 - rk2[x]
    if kk == 2: return d2
    return d2 + ee[x]


@nb.njit(parallel=True)
def run(X, ee, Q, ep, maxlevel, upos, uoff, uids, adj, loff, lids, rk2, goff, gids, E, L, P, kk, coff, cids, P2, pats, kk2, fixm,
        stamp, gmark):
    nq = Q.shape[0]; npat = len(pats)
    ndc = np.zeros((nq, npat), np.int64); fnd = np.zeros((nq, npat), np.int64); ret = np.zeros((nq, npat), np.int64)
    nbeam = np.zeros(nq, np.int64); nlist = np.zeros(nq, np.int64)
    for qi in nb.prange(nq):
        tid = nb.get_thread_id(); st = stamp[tid]; gm = gmark[tid]; tag = st[-1] + 1; st[-1] = tag
        for j in range(goff[qi], goff[qi + 1]): gm[gids[j]] = tag
        q = Q[qi]
        e0, D0, nd = descend(X, ee, q, ep, maxlevel, upos, uoff, uids)
        nr = 0; nf = 0
        st[e0] = tag; d2 = D0 - ee[e0]
        if fixm == 0 and d2 <= rk2[e0]:
            nr += 1; nf += gm[e0] == tag
        hk = [(keyof(d2, ee, rk2, e0, kk2), np.int64(e0))]
        if E > 0:
            if fixm > 0: nd += 1                      # searchBaseLayerST recomputes the entry's distance
            s0 = keyof(d2, ee, rk2, e0, kk)
            cand = [(s0, np.int64(e0))]; beam = [(-s0, np.int64(e0))]      # beam: max-heap by negated key
            while len(cand) > 0:
                sc, c = cand[0]
                if sc > -beam[0][0] and len(beam) >= E: break
                heapq.heappop(cand)
                for j in range(adj.shape[1]):
                    y = adj[c, j]
                    if y < 0 or st[y] == tag: continue
                    st[y] = tag; d2 = d2of(X, q, y); nd += 1; s = keyof(d2, ee, rk2, y, kk)
                    if fixm == 0:
                        hk.append((keyof(d2, ee, rk2, y, kk2), np.int64(y)))
                        if d2 <= rk2[y]:
                            nr += 1; nf += gm[y] == tag
                    if len(beam) < E or s < -beam[0][0]:
                        heapq.heappush(cand, (s, np.int64(y))); heapq.heappush(beam, (-s, np.int64(y)))
                        if len(beam) > E: heapq.heappop(beam)
            sd = sorted([(-b[0], b[1]) for b in beam])
            if fixm > 0:                              # top m by key, then the filter
                for t in range(min(fixm, len(sd))):
                    y = sd[t][1]; d2 = d2of(X, q, y)  # the distance is known from the beam: not counted again
                    if d2 <= rk2[y]:
                        nr += 1; nf += gm[y] == tag
            nbeam[qi] = nd
            for t in range(min(L, len(sd))):
                yv = sd[t][1]
                for j in range(loff[yv], min(loff[yv + 1], loff[yv] + P)):
                    x = lids[j]
                    if st[x] == tag: continue
                    st[x] = tag; d2 = d2of(X, q, x); nd += 1
                    hk.append((keyof(d2, ee, rk2, x, kk2), np.int64(x)))
                    if d2 <= rk2[x]:
                        nr += 1; nf += gm[x] == tag
        else:
            nbeam[qi] = nd
        nlist[qi] = nd - nbeam[qi]
        jp = 0
        while jp < npat and pats[jp] == 0:
            ndc[qi, jp] = nd; fnd[qi, jp] = nf; ret[qi, jp] = nr; jp += 1
        if jp < npat:                                 # continuation
            heapq.heapify(hk); since = 0; pops = 0
            while len(hk) > 0 and jp < npat and pops < CAP:
                c = heapq.heappop(hk)[1]; new = False; pops += 1
                na = adj.shape[1]; ne = min(P2, coff[c + 1] - coff[c])
                for j in range(na + ne):
                    y = adj[c, j] if j < na else cids[coff[c] + j - na]
                    if y < 0 or st[y] == tag: continue
                    st[y] = tag; d2 = d2of(X, q, y); nd += 1
                    heapq.heappush(hk, (keyof(d2, ee, rk2, y, kk2), np.int64(y)))
                    if d2 <= rk2[y]:
                        new = True; nr += 1; nf += gm[y] == tag
                since = 0 if new else since + 1
                while jp < npat and since >= pats[jp]:
                    ndc[qi, jp] = nd; fnd[qi, jp] = nf; ret[qi, jp] = nr; jp += 1
            while jp < npat:
                ndc[qi, jp] = nd; fnd[qi, jp] = nf; ret[qi, jp] = nr; jp += 1
    return ndc, fnd, ret, nbeam, nlist


@nb.njit(parallel=True)
def truth_count(X, Q, rx2):
    nq = Q.shape[0]; nk = rx2.shape[0]; cnt = np.zeros((nq, nk), np.int64)
    for qi in nb.prange(nq):
        q = Q[qi]
        for x in range(X.shape[0]):
            d2 = d2of(X, q, x)
            for t in range(nk):
                if d2 <= rx2[t, x]: cnt[qi, t] += 1
    return cnt


@nb.njit(parallel=True)
def truth_fill(X, Q, rx2, offs):
    nq = Q.shape[0]; nk = rx2.shape[0]; ids = np.empty(offs[-1, -1], np.int32)
    for qi in nb.prange(nq):
        q = Q[qi]; pos = offs[qi].copy()
        for x in range(X.shape[0]):
            d2 = d2of(X, q, x)
            for t in range(nk):
                if d2 <= rx2[t, x]: ids[pos[t]] = x; pos[t] += 1
    return ids


def read_gt(path):
    raw = np.fromfile(path, np.uint32); nq = int(raw[0]); off = raw[1:2 + nq].astype(np.int64)
    return off, raw[2 + nq:2 + nq + off[-1]].astype(np.int32)


def read_fbin(path):
    h = np.fromfile(path, np.uint32, 2); return np.fromfile(path, np.float32, offset=8).reshape(int(h[0]), int(h[1]))


def default_queries(DS, XQ=None):
    if XQ is not None: return XQ[1]
    if DS in SUB:
        sys.path.insert(0, "rskip/src"); from rskip.data import load_queries
        return load_queries(SUB[DS][0])[:1000]
    if DS in ("sift", "gist"):
        sys.path.insert(0, "rskip/src"); from rskip.data import load_queries
        return load_queries(DS)
    from arcdata import load
    return load(DS)[1]


def exact_radius(DS, n, ks):
    """exact r_k (float64) for brute-force truth: the holdout radius columns, else the kNN cache (float32 distances)."""
    f = f"data/cache/rd_{DS}_cols.npz"
    if os.path.exists(f):
        z = np.load(f); c = dict(zip(z["ks"].tolist(), z["cols"].T)); return {k: np.asarray(c[k], np.float64) for k in ks}
    D2 = knn(DS)[1]; return {k: np.sqrt(D2[:, k - 1].astype(np.float64)) for k in ks}


def setup(DS, arm, kref, M, ks, query=None, gt=None, nq=None, X=None):
    g = np.load(gpath(DS, arm, kref, M))
    XQ = None
    if X is None and query is None and DS not in SUB and DS not in ("sift", "gist"):
        from arcdata import load
        XQ = load(DS)[:2]; X = XQ[0]                  # held-out sets: base and default queries from one load
    X = base(DS) if X is None else X; n, d = X.shape
    Q = read_fbin(query) if query else default_queries(DS, XQ)
    Q = np.ascontiguousarray(Q[:nq] if nq else Q, np.float64)
    maxlevel = int(g["maxlevel"]); upos = np.full((maxlevel, n), -1, np.int32); uoff, uids = nb.typed.List(), nb.typed.List()
    for lv in range(1, maxlevel + 1):
        nodes = g[f"up{lv}_nodes"]; upos[lv - 1, nodes] = np.arange(len(nodes)); uoff.append(g[f"up{lv}_off"]); uids.append(g[f"up{lv}_ids"].astype(np.int64))
    rk = radius(DS, n, sorted(set(ks) | {kref})); rk2 = {k: rk[k] ** 2 for k in ks}
    why = stale(gpath(DS, arm, kref, M), DS, kref)                                 # graph built on this code?
    assert why is None, f"{gpath(DS, arm, kref, M)} {why}: rebuild with sim_graph.py (SIM_CODE as for the search)"
    log(f"code {code_tag(DS)}")
    truth = {}
    if gt:
        for k in ks:
            off, ids = read_gt(gt.format(k=k)); assert len(off) - 1 >= len(Q); truth[k] = (off[:len(Q) + 1].copy(), ids)
    else:
        rx = exact_radius(DS, n, ks); rx2 = np.stack([(rx[k] * (1 + 1e-9)) ** 2 for k in ks])
        t = time.time(); cnt = truth_count(X, Q, rx2)
        offs = np.zeros((len(Q), len(ks)), np.int64); tot = np.zeros(len(ks), np.int64)
        base_off = np.concatenate([[0], np.cumsum(cnt.sum(0))])[:-1]           # one ids block per k
        for i, k in enumerate(ks): offs[:, i] = base_off[i] + np.concatenate([[0], np.cumsum(cnt[:-1, i])])
        offs2 = np.concatenate([offs, [[cnt.sum()] * len(ks)]])                 # last row: total (ids length)
        ids = truth_fill(X, Q, rx2, offs2)
        for i, k in enumerate(ks):
            o = np.concatenate([offs[:, i], [offs[-1, i] + cnt[-1, i]]]) - base_off[i]
            truth[k] = (o.astype(np.int64), ids[base_off[i]:base_off[i] + cnt[:, i].sum()].copy())
        log(f"brute-force truth in {time.time() - t:.0f}s: mean |RkNN| " + ", ".join(f"k={k} {cnt[:, i].mean():.1f}" for i, k in enumerate(ks)))
    ceil = {}                                        # recall ceiling of the code filter: truth members with d <= decoded r_k
    for k in ks:
        off, ids = truth[k]; qi = np.repeat(np.arange(len(Q)), np.diff(off)); x = ids[:off[-1]]; ok = np.empty(len(x), bool)
        for s in range(0, len(x), 1 << 20):
            d2 = ((X[x[s:s + (1 << 20)]].astype(np.float64) - Q[qi[s:s + (1 << 20)]]) ** 2).sum(1); ok[s:s + (1 << 20)] = d2 <= rk2[k][x[s:s + (1 << 20)]]
        sz = np.diff(off); m = sz > 0; fr = np.add.reduceat(ok.astype(np.int64), off[:-1][m]) / sz[m] if len(x) else np.ones(1); ceil[k] = float(fr.mean())
    log("recall ceiling of the code filter: " + ", ".join(f"k={k} {v:.4f}" for k, v in ceil.items()))
    T = nb.config.NUMBA_NUM_THREADS
    S = dict(X=X, ee=g["ee"].astype(np.float64), Q=Q, ep=int(g["ep"]), maxlevel=maxlevel, upos=upos, uoff=uoff, uids=uids,
             adj=g["adj0"].astype(np.int32), rk2=rk2, truth=truth, n=n, stamp=np.zeros((T, n + 1), np.int64), gmark=np.zeros((T, n), np.int64),
             meta=dict({k: (g[k].item() if g[k].ndim == 0 else None) for k in ("theta", "R", "kref", "M", "efc", "build_s") if k in g.files}, ceiling={str(k): v for k, v in ceil.items()}))
    return S


def csr_derive(I, D2, kp, Wcap, order):
    """for each y the x with y in kNN_kp(x), ordered by d(y,x)^2 - r_kp(x)^2 ("pd", as pd_lists.py) or by the rank of y in x's
    list ("rank", HRNN's reverse lists; ties by x), first Wcap kept."""
    n = len(I); y = np.ascontiguousarray(I[:, :kp]).ravel()
    key = (np.asarray(D2[:, :kp]) - np.asarray(D2[:, kp - 1:kp])).ravel() if order == "pd" else np.tile(np.arange(kp, dtype=np.int16), n)
    o = np.lexsort((key, y)); del key
    ys = y[o]; xs = (o // kp).astype(np.int32); del o, y
    c = np.bincount(ys, minlength=n); st = np.concatenate([[0], np.cumsum(c)])
    pos = np.arange(len(ys)) - st[ys]; ok = pos < Wcap
    return np.concatenate([[0], np.cumsum(np.minimum(c, Wcap))]).astype(np.int64), xs[ok].copy()


def csr_file(DS, kp, W):
    f = f"data/cache/rd_{DS}_pdc{kp}_W{W}"
    if os.path.exists(f + ".off"): return np.fromfile(f + ".off", np.int64), np.fromfile(f + ".i32", np.int32)


def lists(DS, need):
    """{(order, kpd): CSR}; power-distance lists from the shipped files where present (pdc256_W512, pdc100_W128), else from the kNN cache."""
    out, I = {}, None
    for order, kp, W in need:
        c = csr_file(DS, kp, W) if order == "pd" else None
        if c is None:
            if I is None: I, D2 = knn(DS)
            c = csr_derive(I, D2, kp, W, order); src = "kNN"
        else: src = "file"
        out[(order, kp)] = c; log(f"list {order} kpd={kp} W<={W} from {src}: {len(c[1])} entries, {4 * len(c[1]) / (len(c[0]) - 1) + 8:.0f} B/pt")
    return out


def stats(S, k, r):
    ndc, fnd, ret, nbeam, nlist = r; off = S["truth"][k][0]; sz = np.diff(off); ok = sz > 0
    out = []
    for j in range(ndc.shape[1]):
        okr = ret[:, j] > 0
        out.append(dict(recall=float((fnd[ok, j] / sz[ok]).mean()), prec=float((fnd[okr, j] / ret[okr, j]).mean()) if okr.any() else 1.0,
                        ndc=float(ndc[:, j].mean()), ret=float(ret[:, j].mean()), beam=float(nbeam.mean()), lists=float(nlist.mean()),
                        cont=float((ndc[:, j] - nbeam - nlist).mean())))
    return out


def go(S, k, lst=None, P=0, E=0, L=0, kk=2, cl=None, P2=0, pats=(0,), kk2=0, fixm=0):
    lo, li = lst if lst is not None else (np.zeros(S["n"] + 1, np.int64), np.zeros(0, np.int32))
    co, ci = cl if cl is not None else (np.zeros(S["n"] + 1, np.int64), np.zeros(0, np.int32))
    off, ids = S["truth"][k]
    r = run(S["X"], S["ee"], S["Q"], S["ep"], S["maxlevel"], S["upos"], S["uoff"], S["uids"], S["adj"], lo, li, S["rk2"][k], off, ids,
            E, L, P, kk, co, ci, P2, np.asarray(pats, np.int64), kk2, fixm, S["stamp"], S["gmark"])
    return stats(S, k, r)


def summarize(entries, nq):
    """entries: (family, cfg, stats) -> best per target overall and per family, plus the grid."""
    def best(es):
        out = {}
        for t in TARGETS:
            ok = [(s["ndc"], c, s) for f, c, s in es if s["recall"] >= t]
            if ok:
                v, c, s = min(ok, key=lambda z: z[0]); out[str(t)] = dict(ndc=round(v, 1), cfg=c, **{a: round(s[a], 4) for a in ("recall", "prec", "ret", "beam", "lists", "cont")})
            else: out[str(t)] = None
        return out
    fams = sorted({f for f, _, _ in entries})
    return dict(nq=nq, ncfg=len(entries), best=best(entries), fam={f: best([e for e in entries if e[0] == f]) for f in fams},
                grid=[[f, c, round(s["recall"], 4), round(s["ndc"], 1), round(s["prec"], 4)] for f, c, s in entries])


def topo(DS, arm, kref, M, ks, tiers, query, gt, nq, outdir, force, KPDS=(100, 256), WS=(16, 32, 64, 128), ES=(8, 12, 16, 24), LS=(2, 3, 5)):
    os.makedirs(outdir, exist_ok=True); fo = f"{outdir}/topo_{DS}_{arm}_M{M}_kref{kref}.json"
    J = json.load(open(fo)) if os.path.exists(fo) else dict(units={})
    U = J["units"]
    tag = code_tag(DS)                                   # units of another code (SIM_CODE) are redone; untagged units: c2m / exact
    def todo(key): return force or key not in U or U[key].get("code", "exact" if tag == "exact" else "c2m") != tag
    plan = []
    for k in ks:
        if "graph" in tiers: plan.append(f"graph|kpd0|W0|k{k}")
        for kp in KPDS:
            for W in WS:
                if "compact" in tiers: plan += [f"compact|kpd{kp}|W{W}|k{k}", f"a14ii|kpd{kp}|W{W}|k{k}"]
                if "a14" in tiers: plan += [f"a14i|kpd{kp}|W{W}|k{k}", f"a14i_cont|kpd{kp}|W{W}|k{k}"]
                if "a14pk" in tiers: plan.append(f"a14pk|kpd{kp}|W{W}|k{k}")
        if "list" in tiers: plan.append(f"list|kpd256|W512|k{k}")
    if not any(todo(u) for u in plan): log(f"{fo}: all {len(plan)} units present"); return fo
    S = setup(DS, arm, kref, M, ks, query, gt, nq); J["meta"] = dict(S["meta"], ds=DS, arm=arm, kref=kref, M=M, nq=len(S["Q"]), query=query, gt=gt, code=tag)
    need = []
    if "compact" in tiers or "a14pk" in tiers: need += [("pd", kp, 512 if kp == 256 else max(WS)) for kp in KPDS]
    if "list" in tiers: need.append(("pd", 256, 512))
    if "a14" in tiers: need += [("rank", kp, max(WS)) for kp in KPDS]
    Ls = lists(DS, sorted(set(need)))
    def flush(): json.dump(J, open(fo + ".tmp", "w")); os.replace(fo + ".tmp", fo)
    nqq = len(S["Q"])
    for k in ks:
        u = f"graph|kpd0|W0|k{k}"
        if "graph" in tiers and todo(u):
            t = time.time(); es = []
            for m in MS:
                es.append(("fixm", f"m{m}", go(S, k, E=max(m, 16), kk=0, fixm=m)[0]))
                if es[-1][2]["recall"] >= 0.995: break
            for kk2 in (0, 1):
                for p, s in zip(GPATS, go(S, k, E=0, pats=GPATS, kk2=kk2)): es.append((f"bf_{KN[kk2]}", f"pat{p}", s))
                for E in (8, 12, 16, 24, 32, 48, 64):
                    for p, s in zip(GPATS, go(S, k, E=E, kk=0, pats=GPATS, kk2=kk2)): es.append((f"sl0_{KN[kk2]}", f"E{E}|pat{p}", s))
            U[u] = dict(summarize(es, nqq), code=tag); flush(); log(f"{u}: {len(es)} cells in {time.time() - t:.0f}s, best " + cells(U[u]))
        for kp in KPDS:
            for W in WS:
                for tier, order, uu, KK2 in (("compact", "pd", (f"compact|kpd{kp}|W{W}|k{k}", f"a14ii|kpd{kp}|W{W}|k{k}"), (0, 1)),
                                             ("a14", "rank", (f"a14i_cont|kpd{kp}|W{W}|k{k}", f"a14i|kpd{kp}|W{W}|k{k}"), (0, 1)),
                                             ("a14pk", "pd", (f"a14pk|kpd{kp}|W{W}|k{k}",), (0, 1, 2))):
                    if tier not in tiers or not any(todo(x) for x in uu): continue
                    t = time.time(); es = []; lst = Ls[(order, kp)]
                    for E in ES:
                        for L in LS:
                            for kk2 in KK2:
                                for p, s in zip(PATS, go(S, k, lst, W, E, L, 2, lst, W, PATS, kk2)):
                                    if p == 0 and kk2 > 0: continue          # identical to kk2 = 0 without continuation
                                    es.append((KN[kk2] if p else "nocont", f"E{E}|L{L}|P{W}|P2{W}|{KN[kk2]}|pat{p}", s))
                    for kk2 in KK2:                                  # bf_pd: no beam, best-first with the W edges from the entry
                        for p, s in zip(PATS[1:], go(S, k, None, 0, 0, 0, 2, lst, W, PATS[1:], kk2)): es.append((f"bf_{KN[kk2]}", f"E0|P2{W}|{KN[kk2]}|pat{p}", s))
                    U[uu[0]] = dict(summarize(es, nqq), code=tag)
                    if len(uu) > 1: U[uu[1]] = dict(summarize([e for e in es if e[0] == "nocont"], nqq), code=tag)
                    flush()
                    log(f"{uu[0]}: {len(es)} cells in {time.time() - t:.0f}s, best " + cells(U[uu[0]]) + (" | no cont " + cells(U[uu[1]]) if len(uu) > 1 else
                        "".join(f" | {f} " + cells(dict(best=b)) for f, b in U[uu[0]]["fam"].items())))
        u = f"list|kpd256|W512|k{k}"
        if "list" in tiers and todo(u):
            t = time.time(); es = []; lst = Ls[("pd", 256)]
            for P in (128, 256, 512):
                for E in ES:
                    for L in LS:
                        for kk2 in (0, 1):
                            for p, s in zip(PATS, go(S, k, lst, P, E, L, 2, lst, 64, PATS, kk2)):
                                if p == 0 and kk2 == 1: continue
                                es.append((KN[kk2] if p else "nocont", f"E{E}|L{L}|P{P}|P2_64|{KN[kk2]}|pat{p}", s))
            U[u] = dict(summarize(es, nqq), code=tag); flush(); log(f"{u}: {len(es)} cells in {time.time() - t:.0f}s, best " + cells(U[u]))
    flush(); log(f"-> {fo}")
    return fo


def cells(u): return " / ".join(f"{v['ndc']:.0f}" if v else "-" for v in u["best"].values())


# ---------- acceptance checks ----------

def accept():
    """re-run winning mix2 cells (k = 10/50/100, targets 0.95 / 0.99) with the new kernel on the older MSMARCO graph."""
    DS = "msmarco_holdout"; ref = json.load(open(f"rankdomain/out/sim_{DS}_mix2.json")); ks = (10, 50, 100)
    S = setup(DS, "arc", 32, 16, ks)
    old = np.load(f"data/cache/sim_{DS}_truth.npz")
    for k in ks:
        sz = np.diff(S["truth"][k][0]); log(f"truth k={k}: sizes equal to the 2026-10-06 truth for {(sz == old[f'k{k}']).mean():.4f} of queries, mean {sz.mean():.2f} vs {old[f'k{k}'].mean():.2f}")
    f = lambda kp, W: (np.fromfile(f"data/cache/rd_{DS}_pdc{kp}_W{W}.off", np.int64), np.fromfile(f"data/cache/rd_{DS}_pdc{kp}_W{W}.i32", np.int32))
    Ls = {"c100": f(100, 256), "c256": f(256, 512)}
    p32 = np.fromfile(f"data/cache/rd_{DS}_pd100_P32.i32", np.int32).reshape(-1, 32); ln = (p32 >= 0).sum(1)
    assert ((p32 >= 0) == (np.arange(32)[None] < ln[:, None])).all()
    pd100 = (np.concatenate([[0], np.cumsum(ln)]).astype(np.int64), p32[p32 >= 0].astype(np.int32))
    rows = []
    for k in ks:
        for t in (0.95, 0.99):
            ok = [(v["ndc"], key) for key, v in ref.items() if key.endswith(f"|{k}") and v["recall"] >= t]
            for v0, key in sorted(ok)[:2]:             # winner and runner-up
                _, o, lsrc, E, L, P, P2, pat, _ = key.split("|")
                kp, src = lsrc[:-1], lsrc[-1]; kk2 = {"D": 0, "kk": 1}[o.split(">")[1]]
                s = go(S, k, Ls[kp], int(P[1:]), int(E[1:]), int(L[1:]), 2, pd100 if src == "p" else Ls["c256"], int(P2[2:]), (int(pat[3:]),), kk2)[0]
                r0 = ref[key]["recall"]; rows.append((k, t, key, v0, s["ndc"], r0, s["recall"]))
                log(f"k={k} t={t} {key}: ndc {v0:.1f} -> {s['ndc']:.1f} ({s['ndc'] / v0 - 1:+.2%}), recall {r0:.4f} -> {s['recall']:.4f}; "
                    f"phases beam {s['beam']:.0f} lists {s['lists']:.0f} cont {s['cont']:.0f}")
    dev = max(abs(r[4] / r[3] - 1) for r in rows); log(f"max ndc deviation {dev:.2%} over {len(rows)} cells (rule: within 3 %)")
    return rows


def distcheck(DS, kref=256, M=16):
    """query distance D = d^2 + ee in the raw / plain / arc arms against the lifted distance to the arc coordinates (float64)."""
    from arcdata import arc_extra
    X = base(DS); n, d = X.shape; Q = np.asarray(default_queries(DS), np.float64)
    r = radius(DS, n, [kref])[kref]; E, th = arc_extra(r); z = np.sqrt(np.maximum(r.max() ** 2 - r ** 2, 0)).astype(np.float32)
    ee = {a: np.load(gpath(DS, a, kref, M))["ee"] for a in ("raw", "plain", "arc")}
    rng = np.random.default_rng(0); qi = rng.integers(0, len(Q), 100); xi = rng.integers(0, n, 100)
    d2 = ((X[xi].astype(np.float64) - Q[qi]) ** 2).sum(1)
    Darc = d2 + (E[xi].astype(np.float64) ** 2).sum(1); Dpl = d2 + z[xi].astype(np.float64) ** 2
    out = {}
    for a in ee:
        Da = d2 + ee[a][xi]; out[a] = float(np.abs(Da / Darc - 1).max())
        log(f"{DS} kref={kref} M={M} {a}: max rel diff to the arc lifted distance {out[a]:.2e}, identical to arc arm: {bool((ee[a][xi] == ee['arc'][xi]).all())}")
    log(f"plain build coordinates (z, 0) give the same lifted distance up to float32: max rel diff {np.abs(Dpl / Darc - 1).max():.2e}")
    return out


# ---------- readout over the topo files ----------

def dp(outdir, alias=None):
    def U(ds, arm, M, kref):
        f = f"{outdir}/topo_{alias or ds}_{arm}_M{M}_kref{kref}.json"            # alias: smoke, one set stands in for all
        if not os.path.exists(f): return None
        J = json.load(open(f)); J["units"]["_ceil"] = J.get("meta", {}).get("ceiling", {})
        seen[os.path.basename(f)] = {u.get("code", "untagged") for key, u in J["units"].items() if not key.startswith("_")}
        return J["units"]
    seen = {}                                        # file -> codes of its units; every DP below combines files, so they must agree
    def v(u, t): return u["best"].get(str(t)) if u else None
    def bestof(units, keys, t):
        c = [(v(units.get(k), t)["ndc"], k, v(units.get(k), t)) for k in keys if units.get(k) and v(units[k], t)]
        return min(c, key=lambda z: z[0]) if c else None
    def pat(cell): return int(cell["cfg"].split("pat")[-1]) if cell else None
    res = dict(dp0={}, dp2={}, dp10={}, a14={})
    lines = ["DP-0 (k=256, arc, kref=256): best compact ndc (W<=64 | W=128) vs list tier; ratio; patience of the cell"]
    p64, p128 = {}, {}                               # (ds, M) -> rule met at both targets with W <= 64 / with W <= 128
    for ds, M in (("sift", 16), ("gist", 16), ("gist", 32)):
        u = U(ds, "arc", M, 256)
        if u is None:
            lines.append(f"  {ds} M={M}: missing")
            p64[(ds, M)] = p128[(ds, M)] = None
            continue
        for t in (0.95, 0.99):
            c64 = bestof(u, [f"compact|kpd{kp}|W{W}|k256" for kp in (100, 256) for W in (16, 32, 64)], t)
            c128 = bestof(u, [f"compact|kpd{kp}|W128|k256" for kp in (100, 256)], t)
            li = v(u.get("list|kpd256|W512|k256"), t)
            cd = ",".join(sorted({u[x].get("code", "untagged") for x in ([c64[1]] if c64 else []) + ["list|kpd256|W512|k256"] if x in u}))
            r64 = c64[0] / li["ndc"] if c64 and li else None; r128 = c128[0] / li["ndc"] if c128 and li else None
            res["dp0"][f"{ds}|M{M}|{t}"] = dict(w64=c64[0] if c64 else None, w64_unit=c64[1] if c64 else None, w64_cfg=c64[2]["cfg"] if c64 else None,
                                                w128=c128[0] if c128 else None, w128_cfg=c128[2]["cfg"] if c128 else None, list=li["ndc"] if li else None,
                                                list_cfg=li["cfg"] if li else None, ratio64=r64, ratio128=r128, pat64=pat(c64[2] if c64 else None),
                                                pat128=pat(c128[2] if c128 else None), ceiling256=u["_ceil"].get("256"), code=cd)
            a = r64 is not None and r64 <= 1.5; p64[(ds, M)] = p64.get((ds, M), True) and a
            p128[(ds, M)] = p128.get((ds, M), True) and (a or (r128 is not None and r128 <= 1.5))
            f = lambda x: f"{x:.0f}" if x is not None else "-"; g = lambda x: f"{x:.2f}" if x is not None else "-"
            lines.append(f"  {ds} M={M} t={t}: W<=64 {f(c64 and c64[0])} [{c64[1] if c64 else '-'} pat {pat(c64[2]) if c64 else '-'}]  W=128 {f(c128 and c128[0])} "
                         f"[pat {pat(c128[2]) if c128 else '-'}]  list {f(li and li['ndc'])}  ratio {g(r64)} / {g(r128)}  (code {cd}, recall ceiling {u['_ceil'].get('256', float('nan')):.4f})")
    vd = lambda Mg: "incomplete" if None in (p64[("sift", 16)], p64[("gist", Mg)]) else "pass" if p64[("sift", 16)] and p64[("gist", Mg)] else ("pass at W=128" if p128[("sift", 16)] and p128[("gist", Mg)] else "fail")
    res["dp0"]["verdict"] = vd(16); res["dp0"]["verdict_gist_M32"] = vd(32) if U("gist", "arc", 32, 256) else None   # the latter applies if GIST uses M=32
    lines.append(f"  verdict (M=16 cells, ratio <= 1.5 at both targets on both sets, 0.99 reached with patience <= 384): {res['dp0']['verdict']} (GIST at M=32: {res['dp0']['verdict_gist_M32']})")
    lines.append("DP-2 raw/arc ndc ratio, median over k in {10,100,256} x {0.95,0.99} (compact: best over W<=64 and kpd)")
    for ds in ("sift", "gist", "msmarco_holdout"):
        kref = 256 if U(ds, "arc", 16, 256) else 32
        ua, ur = U(ds, "arc", 16, kref), U(ds, "raw", 16, kref)
        if not (ua and ur): lines.append(f"  {ds}: missing"); continue
        for tier, keys in (("graph", lambda k: [f"graph|kpd0|W0|k{k}"]), ("compact", lambda k: [f"compact|kpd{kp}|W{W}|k{k}" for kp in (100, 256) for W in (16, 32, 64)]),
                           ("list", lambda k: [f"list|kpd256|W512|k{k}"])):
            rs = []
            for k in (10, 100, 256):
                for t in (0.95, 0.99):
                    a, r = bestof(ua, keys(k), t), bestof(ur, keys(k), t)
                    rs.append(r[0] / a[0] if a and r else (np.inf if a and not r else (0.0 if r and not a else np.nan)))
            med = float(np.nanmedian(rs)) if not all(np.isnan(rs)) else None
            res["dp2"][f"{ds}|{tier}"] = dict(median=med, cells=[None if np.isnan(x) else x for x in rs], kref=kref)
            lines.append(f"  {ds} (kref {kref}) {tier}: median {med if med is None else round(med, 3)}  cells " + " ".join("-" if np.isnan(x) else f"{x:.2f}" for x in rs))
    m = lambda ds, tier: (res["dp2"].get(f"{ds}|{tier}") or {}).get("median")
    sets = ("sift", "gist", "msmarco_holdout")
    if all(m(ds, t) is not None for ds in sets for t in ("graph", "compact")):
        within = lambda x: x <= 1.1                                          # raw ahead by > 10 % in the compact tier counts as within
        if m("gist", "compact") >= 1.15: br = "A"
        elif all(within(m(ds, "compact")) for ds in sets) and m("gist", "graph") >= 1.15: br = "B"
        elif all(within(m(ds, "compact")) for ds in sets) and all(0.9 <= m(ds, "graph") <= 1.1 for ds in sets): br = "C"
        else: br = "A (otherwise rule, both arms reported)"
        res["dp2"]["branch"] = br; lines.append(f"  DP-2 branch: {br}")
    ug16, ug32 = U("gist", "arc", 16, 256), U("gist", "arc", 32, 256)
    if ug16 and ug32:
        lines.append("DP-10 GIST compact tier at 0.99, M=16 / M=32 ndc (best over W<=64)")
        for k in (10, 100, 256):
            keys = [f"compact|kpd{kp}|W{W}|k{k}" for kp in (100, 256) for W in (16, 32, 64)]
            a, b = bestof(ug16, keys, 0.99), bestof(ug32, keys, 0.99)
            res["dp10"][f"k{k}"] = dict(m16=a and a[0], m32=b and b[0], ratio=a[0] / b[0] if a and b else None)
            lines.append(f"  k={k}: {a and round(a[0])} / {b and round(b[0])} = {round(a[0] / b[0], 3) if a and b else '-'}")
    if res["dp10"]:
        rr = [x["ratio"] for x in res["dp10"].values()]
        res["dp10"]["verdict"] = "M=16" if all(x is not None and x <= 1.15 for x in rr) else "M=32"
        lines.append(f"  DP-10 (M=16 within 15 % of M=32 at every k): {res['dp10']['verdict']}")
    lines.append("A14 (arc kref 256 M=16): best ndc at 0.95 / 0.99 per W (kpd best of 100/256): rank no-cont | rank+cont | pd no-cont | pd+cont")
    for ds in ("sift", "gist", "msmarco_holdout"):
        kref = 256 if U(ds, "arc", 16, 256) else 32; u = U(ds, "arc", 16, kref)
        if not u: continue
        for k in (10, 100, 256):
            for W in (16, 32, 64, 128):
                row = []
                for t in (0.95, 0.99):
                    for arm in ("a14i", "a14i_cont", "a14ii", "compact"):
                        c = bestof(u, [f"{arm}|kpd{kp}|W{W}|k{k}" for kp in (100, 256)], t); row.append(c[0] if c else None)
                res["a14"][f"{ds}|k{k}|W{W}"] = row
                lines.append(f"  {ds} k={k} W={W}: " + "  ".join(" / ".join("-" if x is None else f"{x:.0f}" for x in row[i:i + 4]) for i in (0, 4)))
    codes = sorted(set().union(*seen.values())) if seen else []; res["codes"] = {f: sorted(c) for f, c in seen.items()}
    if len(codes) > 1:                               # a cut run or files from two machines can mix codes; the verdicts above then compare different radii
        res["code_warning"] = f"units of several codes mixed: {codes}"; lines.append(f"WARNING {res['code_warning']}: " + ", ".join(f"{f} {sorted(c)}" for f, c in seen.items()))
    else: lines.append(f"codes: {codes} in {len(seen)} files")
    json.dump(res, open(f"{outdir}/dp0.json", "w"), indent=1); print("\n".join(lines)); log(f"-> {outdir}/dp0.json")
    return res


if __name__ == "__main__":
    av = sys.argv[1:]
    def opt(name, default=None):
        if name in av: i = av.index(name); v = av[i + 1]; del av[i:i + 2]; return v
        return default
    outdir = opt("--out", (os.environ["RC_RUN_DIR"] + "/out") if os.environ.get("RC_RUN_DIR") else "rankdomain/out")
    query, gt, nq = opt("--query"), opt("--gt"), opt("--nq"); tiers = opt("--tiers", "graph,compact,a14,list").split(",")
    ks = [int(x) for x in opt("--ks", "10,100,256").split(",")]
    kpds, ws = (tuple(int(x) for x in opt(o, d).split(",")) for o, d in (("--kpds", "100,256"), ("--ws", "16,32,64,128"))); force = "--force" in av; av = [x for x in av if x != "--force"]
    if av[0] == "--dp": dp(outdir, opt("--alias"))
    elif av[0] == "--accept": accept()
    elif av[0] == "--distcheck": distcheck(av[1], *[int(x) for x in av[2:4]])
    else:
        DS, arm = av[0], av[1]; kref = int(av[2]) if len(av) > 2 else 256; M = int(av[3]) if len(av) > 3 else 16
        topo(DS, arm, kref, M, ks, tiers, query, gt, int(nq) if nq else None, outdir, force, kpds, ws)
    log("done")
