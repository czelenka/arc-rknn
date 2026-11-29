# Insertion prototype, phase 2 (side experiment, not in the paper): the whole index under inserts in
# the simulator. Start: the 90 % set of ins_proto.py (code from its build, power-distance lists pdc100_W64 from the exact table,
# hnswlib arc graph, M = 16, efC = 200). Per batch, for every new point p, with no exact computation:
#   1. self-query: the RkNN search with p as query at k = 256 on the index before the batch (compact tier, sim_search kernel,
#      every evaluated point and its distance kept); members d(x, p) <= r^_256(x) are the rows the insert reaches
#   2. p's curve: its 257 nearest among the evaluated points and the batch (brute force inside the batch); code row encoded
#      with the frozen codec; lift with R, theta_max and F frozen (ee = R^2 - r^2 may go negative)
#   3. rows reached: code updated by MODE (smp: merge and knot resampling, buffer: merged at answer time), ee from the new r^_100
#   4. lists: p's list from the members at k_pd = 100; p put into the lists of its 100 nearest by its power distance
#      (cost counted as a binary search over the stored order); stale entries stay
#   5. hnswlib add_items of the lifted batch; the graph rows of points whose lift moved are not touched
# Exact tables are kept on the side (GPU, as ins_proto.py) only for the truth and for the readout of steps 1-2.
# Readout per checkpoint: recall / precision / ndc of the test queries over the compact grid at k 10 / 100 / 256, against a
# rebuild of the whole index on the same set (frozen codec, fresh lift, graph and lists) at the last checkpoint.
#   python rankdomain/ins_e2e.py [--split uni] [--mode smp] [--bs 10000] [--nq 1000] [--cps 1,2,5,10] [--nb N]
#       -> rankdomain/out/ins/p2_<split>_<mode>.json
import sys, os, time, json, heapq, numpy as np, torch, numba as nb
sys.path.insert(0, "rankdomain")
import ins_proto as ip
from ins_proto import log, DD, OUT, KH, K, KMIN, ETA, d2_gpu, kmerge, served, from_merged, encode_tail, logmid, lidm, classes_of, load_codec, sift, DS
from codepack import head_encode
from sim_search import descend, keyof, d2of, PATS
from sim_graph import parse, graph_arrays

KPD, W, M, EFC = 100, 64, 16, 200
SQ = dict(E=24, L=3, kk2=0, pat=64)            # self-query cell (compact tier, generous patience)
GRID = [(E, L, kk2) for E in (12, 24) for L in (3,) for kk2 in (0, 1)]
EKS = (10, 100, 256)
CAP = 30000


@nb.njit(parallel=True)
def collect(X, ee, Q, ep, maxlevel, upos, uoff, uids, adj, loff, lids, rk2, E, L, P, kk2, pat, stamp, cap):
    """sim_search.run for one cell (plain beam, lists, continuation), keeping every evaluated point and its d^2 per query."""
    nq = Q.shape[0]; ids = np.full((nq, cap), -1, np.int32); dd = np.zeros((nq, cap)); ne = np.zeros(nq, np.int64); ndc = np.zeros(nq, np.int64)
    for qi in nb.prange(nq):
        tid = nb.get_thread_id(); st = stamp[tid]; tag = st[-1] + 1; st[-1] = tag; q = Q[qi]; c_ = 0
        e0, D0, nd = descend(X, ee, q, ep, maxlevel, upos, uoff, uids)
        st[e0] = tag; d2 = D0 - ee[e0]; ids[qi, 0] = e0; dd[qi, 0] = d2; c_ = 1
        hk = [(keyof(d2, ee, rk2, e0, kk2), np.int64(e0))]
        s0 = d2; cand = [(s0, np.int64(e0))]; beam = [(-s0, np.int64(e0))]
        while len(cand) > 0:
            sc, c = cand[0]
            if sc > -beam[0][0] and len(beam) >= E: break
            heapq.heappop(cand)
            for j in range(adj.shape[1]):
                y = adj[c, j]
                if y < 0 or st[y] == tag: continue
                st[y] = tag; d2 = d2of(X, q, y); nd += 1
                if c_ < cap: ids[qi, c_] = y; dd[qi, c_] = d2; c_ += 1
                hk.append((keyof(d2, ee, rk2, y, kk2), np.int64(y)))
                if len(beam) < E or d2 < -beam[0][0]:
                    heapq.heappush(cand, (d2, np.int64(y))); heapq.heappush(beam, (-d2, np.int64(y)))
                    if len(beam) > E: heapq.heappop(beam)
        sd = sorted([(-b[0], b[1]) for b in beam])
        for t in range(min(L, len(sd))):
            yv = sd[t][1]
            for j in range(loff[yv], min(loff[yv + 1], loff[yv] + P)):
                x = lids[j]
                if st[x] == tag: continue
                st[x] = tag; d2 = d2of(X, q, x); nd += 1
                if c_ < cap: ids[qi, c_] = x; dd[qi, c_] = d2; c_ += 1
                hk.append((keyof(d2, ee, rk2, x, kk2), np.int64(x)))
        heapq.heapify(hk); since = 0
        while len(hk) > 0 and since < pat:
            c = heapq.heappop(hk)[1]; new = False
            na = adj.shape[1]; nel = min(P, loff[c + 1] - loff[c])
            for j in range(na + nel):
                y = adj[c, j] if j < na else lids[loff[c] + j - na]
                if y < 0 or st[y] == tag: continue
                st[y] = tag; d2 = d2of(X, q, y); nd += 1
                if c_ < cap: ids[qi, c_] = y; dd[qi, c_] = d2; c_ += 1
                heapq.heappush(hk, (keyof(d2, ee, rk2, y, kk2), np.int64(y)))
                if d2 <= rk2[y]: new = True
            since = 0 if new else since + 1
        ne[qi] = c_; ndc[qi] = nd
    return ids, dd, ne, ndc


@nb.njit
def list_insert(Lst, cnt, keys, y, p, kp):
    """put p with key kp into the list of y (sorted by key, W slots); returns the probes of a binary search."""
    c = cnt[y]; lo = 0; hi = c; pr = 0
    while lo < hi:
        mid = (lo + hi) // 2; pr += 1
        if keys[y, mid] <= kp: lo = mid + 1
        else: hi = mid
    if lo >= Lst.shape[1]: return pr
    e = min(c, Lst.shape[1] - 1)
    for t in range(e, lo, -1): Lst[y, t] = Lst[y, t - 1]; keys[y, t] = keys[y, t - 1]
    Lst[y, lo] = p; keys[y, lo] = kp; cnt[y] = min(c + 1, Lst.shape[1])
    return pr


@nb.njit
def lists_add(Lst, cnt, keys, X, rk2pd, ys, ps, d2s):
    """sequential list inserts of (y, p, d(p, y)^2); key d^2 - r^_100(p)^2; the probed entries' keys are recomputed from the
    current radius (one distance each, counted)."""
    pr = 0
    for t in range(len(ys)):
        y = ys[t]
        for j in range(cnt[y]):                                      # current keys of the list (radii shrink under inserts)
            x = Lst[y, j]; keys[y, j] = d2of(X, X[y].astype(np.float64), x) - rk2pd[x]
        pr += list_insert(Lst, cnt, keys, y, ps[t], d2s[t] - rk2pd[ps[t]])
    return pr


def to_csr(Lst, cnt):
    off = np.concatenate([[0], np.cumsum(cnt)]).astype(np.int64); m = np.arange(Lst.shape[1])[None] < cnt[:, None]
    return off, Lst[m].astype(np.int32)


def graph_sim(ix, n, tmp):
    ix.save_index(tmp); lab, l0, up, ep, maxlevel, _ = parse(tmp); os.remove(tmp)
    cnt = len(lab); full = np.full(n, -1, np.int64); full[lab] = np.arange(cnt)
    A0 = np.full((n, l0.shape[1]), -1, np.int32); A0[lab] = np.where(l0 >= 0, lab[np.maximum(l0, 0)], -1)
    upos = np.full((max(maxlevel, 1), n), -1, np.int32); uoff, uids = nb.typed.List(), nb.typed.List()
    for lv in range(1, maxlevel + 1):
        dct = up[lv]; ids_ = np.array(sorted(dct, key=lambda i: lab[i]), np.int64)
        upos[lv - 1, lab[ids_]] = np.arange(len(ids_))
        uoff.append(np.concatenate([[0], np.cumsum([len(dct[i]) for i in ids_])]).astype(np.int64))
        uids.append(np.concatenate([lab[dct[i]] for i in ids_]).astype(np.int64))
    if maxlevel == 0: uoff.append(np.zeros(1, np.int64)); uids.append(np.zeros(0, np.int64))
    return dict(adj=A0, ep=int(lab[ep]), maxlevel=maxlevel, upos=upos, uoff=uoff, uids=uids)


def lift(r, R, th_max, Fs):
    """arc coordinates and ee for radii r with R, theta_max and the sorted build radii Fs frozen."""
    th = th_max * (np.searchsorted(Fs, r) + 0.5) / len(Fs); z = np.sqrt(np.maximum(R ** 2 - r ** 2, 0))
    return np.stack([z * np.cos(th), z * np.sin(th)], 1).astype(np.float32), R ** 2 - r ** 2


def new_graph(X, rows, E2, threads=16):
    import hnswlib
    ix = hnswlib.Index("l2", X.shape[1] + 2); ix.init_index(max_elements=len(X), M=M, ef_construction=EFC, random_seed=1)
    ix.add_items(np.hstack([X[rows], E2]), rows, num_threads=threads); return ix


def exact_lists(R, I, rows, n):
    """pdc100_W64 from an exact table: for y, the x with y in kNN_100(x), by d(x, y)^2 - r_100(x)^2, first W."""
    y = I[:, :KPD].ravel(); xs = np.repeat(rows, KPD); key = (R[:, :KPD] ** 2 - R[:, KPD - 1:KPD] ** 2).ravel()
    o = np.lexsort((key, y)); y, xs, key = y[o], xs[o], key[o]
    c = np.bincount(y, minlength=n); st = np.concatenate([[0], np.cumsum(c)])[:-1]; pos = np.arange(len(y)) - st[y]; ok = pos < W
    Lst = np.full((n, W), -1, np.int32); keys = np.zeros((n, W)); Lst[y[ok], pos[ok]] = xs[ok]; keys[y[ok], pos[ok]] = key[ok]
    return Lst, np.minimum(c, W).astype(np.int64), keys


def main(split="uni", mode="smp", bs=10000, nq=1000, cps=(1, 2, 5, 10), nbatch=0, sqE=24, rebuild=True, tag=""):
    X, Qall = sift(); n = len(X); Q = np.ascontiguousarray(Qall[:nq], np.float64)
    z = np.load(f"{DD}/{DS}_A_{split}.npz"); A, B = z["A"], z["B"]
    c, cz = load_codec(f"{DD}/{DS}_code_{split}.pt"); fl, cen = cz["fl"], cz["cen"]; zc = np.load(f"{DD}/{DS}_code_A_{split}.npz")
    TR = np.zeros((n, 257)); TR[A] = z["R"]; pres = np.zeros(n, bool); pres[A] = True
    cls = np.zeros(n, np.uint8); cls[A] = zc["cls"]; I = np.zeros((n, len(c.ks)), np.int32); gh = np.zeros((n, KH - KMIN + 1), np.int32)
    I[A] = zc["I"]; gh[A] = zc["gh"]; buf = [[], []]
    def curve(rows):                                                  # served curve under MODE (buffer: merged with the pairs so far)
        V = served(c, I[rows], gh[rows], cen[cls[rows]])
        if mode == "buffer" and buf[0]:
            bx = np.concatenate(buf[0]); be = np.concatenate(buf[1]); inr = np.isin(bx, rows); bx, be = bx[inr], be[inr]
            o = np.argsort(bx, kind="stable"); pos = np.searchsorted(rows, bx[o]); off = np.concatenate([[0], np.cumsum(np.bincount(pos, minlength=len(rows)))])
            V = kmerge(V, off.astype(np.int64), be[o], K)
        return V
    VA = curve(A); rhat = np.zeros((n, K)); rhat[A] = VA                 # served curve of every present row (kept current)
    R = float(VA[:, KPD - 1].max()); r100 = np.sort(VA[:, KPD - 1]); th_max = min(0.25 * np.pi, 3.5 * float(np.median(r100)) / R)
    E2, eeA = lift(VA[:, KPD - 1], R, th_max, r100); ee = np.zeros(n); ee[A] = eeA
    t = time.time(); ix = new_graph(X, A, E2); log(f"graph on the 90 % set in {time.time() - t:.0f}s")
    Lst, lcnt, lkeys = exact_lists(z["R"], z["I"], A, n)
    Xg = torch.from_numpy(X).double().to(DEV); sqg = (Xg * Xg).sum(1); Qg = torch.from_numpy(Q).double().to(DEV)
    res = dict(split=split, mode=mode, low=ip.LOW, bs=bs, nq=nq, sq=SQ, grid=GRID, ks=EKS, cps=[], ins=[])
    nT = nb.config.NUMBA_NUM_THREADS; stamp = np.zeros((nT, n + 1), np.int64)
    SQ["E"] = sqE; fo = f"{OUT}/p2_{split}_{mode}{tag}.json"

    def truth(ids, k):
        thr = torch.tensor((TR[ids, k - 1] * (1 + 1e-9)) ** 2, device=DEV); Xs = Xg[ids]; sq = sqg[ids]; offs = [0]; out = []
        for s in range(0, nq, 64):
            hit = (d2_gpu(Qg[s:s + 64], Xs, sq) <= thr[None]).nonzero().cpu().numpy()
            for qi in range(min(64, nq - s)):
                h = ids[hit[hit[:, 0] == qi, 1]]; out.append(h); offs.append(offs[-1] + len(h))
        return np.array(offs, np.int64), np.concatenate(out).astype(np.int32)

    def eval_index(G, eev, rh, Lc, name):
        from sim_search import run
        ids = np.flatnonzero(pres); row = dict(name=name, n=len(ids), k={})
        gmark = np.zeros((nT, n), np.int64)
        for k in EKS:
            off, tid = truth(ids, k); rk2 = np.where(pres, rh[:, k - 1] ** 2, -1.0); sz = np.diff(off); okq = sz > 0; cells = []
            for E, L, kk2 in GRID:
                ndc, fnd, ret, nbm, nls = run(X, eev, Q, G["ep"], G["maxlevel"], G["upos"], G["uoff"], G["uids"], G["adj"], Lc[0], Lc[1], rk2,
                                              off, tid, E, L, W, 2, Lc[0], Lc[1], W, np.asarray(PATS, np.int64), kk2, 0, stamp, gmark)
                for j, p in enumerate(PATS):
                    okr = ret[:, j] > 0
                    cells.append(dict(cfg=f"E{E}|L{L}|{'D' if kk2 == 0 else 'kk'}|pat{p}", recall=float((fnd[okq, j] / sz[okq]).mean()),
                                      prec=float((fnd[okr, j] / ret[okr, j]).mean()), ndc=float(ndc[:, j].mean())))
            best = {}
            for tg in (0.9, 0.95, 0.98, 0.99):
                ok = [x for x in cells if x["recall"] >= tg]; best[str(tg)] = min(ok, key=lambda x: x["ndc"]) if ok else None
            row["k"][str(k)] = dict(best=best, cells=cells, truth_mean=float(sz.mean()))
            log(f"  {name} k={k}: ndc at 0.9/0.95/0.98/0.99 " + " / ".join(f"{b['ndc']:.0f} (p {b['prec']:.4f})" if b else "-" for b in best.values())
                + f"; max recall {max(x['recall'] for x in cells):.4f}")
        return row

    def checkpoint(step, rebuild=False):
        t = time.time(); G = graph_sim(ix, n, f"{DD}/tmp_{split}_{mode}.hnsw")
        row = dict(step=step, frac=step * bs / n, idx=eval_index(G, ee, rhat, to_csr(Lst, lcnt), "inserted"))
        if rebuild:                                                    # the same set built from scratch (frozen codec)
            ids = np.flatnonzero(pres); mq = cen[cls[ids]]; Ir = encode_tail(c, logmid(TR[ids], fl), mq); ghr = head_encode(np.maximum(TR[ids, :256], fl), mq, KH, ETA)[0]
            Vr = served(c, Ir, ghr, mq); rh2 = np.zeros((n, K)); rh2[ids] = Vr
            Rr = float(Vr[:, KPD - 1].max()); fr = np.sort(Vr[:, KPD - 1]); thr_ = min(0.25 * np.pi, 3.5 * float(np.median(fr)) / Rr)
            E2r, eer = lift(Vr[:, KPD - 1], Rr, thr_, fr); ee2 = np.zeros(n); ee2[ids] = eer; ix2 = new_graph(X, ids, E2r)
            G2 = graph_sim(ix2, n, f"{DD}/tmp_{split}_{mode}_rb.hnsw"); del ix2
            Ir_ = np.empty((len(ids), KPD), np.int64)                   # exact 100-NN ids of the set for the lists (GPU)
            Xs = Xg[ids]; sq = sqg[ids]; Rk = np.empty((len(ids), KPD))
            for s in range(0, len(ids), 256):
                D = d2_gpu(Xs[s:s + 256], Xs, sq); D[torch.arange(D.shape[0]), torch.arange(s, s + D.shape[0])] = float("inf")
                v, i = torch.topk(D, KPD, dim=1, largest=False, sorted=True); Rk[s:s + 256] = v.sqrt().cpu().numpy(); Ir_[s:s + 256] = ids[i.cpu().numpy()]
            L2, c2, _ = exact_lists(Rk, Ir_, ids, n)
            row["rebuild"] = eval_index(G2, ee2, rh2, to_csr(L2, c2), "rebuild")
        res["cps"].append(row); json.dump(res, open(fo, "w")); log(f"checkpoint {step} in {time.time() - t:.0f}s")

    checkpoint(0)
    nb_ = nbatch or len(B) // bs
    for b in range(nb_):
        P = B[b * bs:(b + 1) * bs]; t = time.time(); G = graph_sim(ix, n, f"{DD}/tmp_{split}_{mode}.hnsw"); Lc = to_csr(Lst, lcnt)
        # 1. self-query at k = 256 on the index before the batch
        rk2 = np.where(pres, rhat[:, K - 1] ** 2, -1.0); XP = np.ascontiguousarray(X[P], np.float64)
        sid, sdd, sne, sndc = collect(X, ee, XP, G["ep"], G["maxlevel"], G["upos"], G["uoff"], G["uids"], G["adj"], Lc[0], Lc[1], rk2,
                                      SQ["E"], SQ["L"], W, SQ["kk2"], SQ["pat"], stamp, CAP)
        # exact side: the batch's true pairs (truth tables) and the true members at k = 256 under the served code (readout)
        ids = np.flatnonzero(pres); r257 = torch.tensor(TR[ids, 256] ** 2, device=DEV); thr = torch.tensor(rk2[ids], device=DEV); Xs = Xg[ids]; sq = sqg[ids]
        Pg = Xg[P]; DPP = d2_gpu(Pg, Pg, sqg[P]); DPP[torch.arange(len(P)), torch.arange(len(P))] = float("inf")
        tx, te, tp_ = [], [], []; newT = np.empty((len(P), 257)); nmem = np.zeros(len(P), np.int64)
        for s in range(0, len(P), 256):
            D = d2_gpu(Pg[s:s + 256], Xs, sq); hit = (D < r257[None]).nonzero()
            tx.append(ids[hit[:, 1].cpu().numpy()]); te.append(D[hit[:, 0], hit[:, 1]].sqrt().cpu().numpy()); tp_.append(s + hit[:, 0].cpu().numpy())
            nmem[s:s + 256] = (D <= thr[None]).sum(1).cpu().numpy()
            newT[s:s + 256] = torch.topk(torch.cat([D, DPP[s:s + 256]], 1), 257, dim=1, largest=False, sorted=True).values.sqrt().cpu().numpy()
        tx = np.concatenate(tx); te = np.concatenate(te); tp_ = np.concatenate(tp_); o = np.lexsort((tp_, tx)); tx, te = tx[o], te[o]
        ux, st = np.unique(tx, return_index=True); TR[ux] = kmerge(TR[ux], np.concatenate([st, [len(tx)]]).astype(np.int64), te, 257)
        TR[P] = newT
        # found pairs: evaluated points passing the k = 256 test
        qi = np.repeat(np.arange(len(P)), sne); fx = sid[np.arange(CAP)[None] < sne[:, None]]; fd = sdd[np.arange(CAP)[None] < sne[:, None]]
        mem = fd <= rk2[fx]; px, pe, pp = fx[mem], np.sqrt(fd[mem]), qi[mem]
        # 2. curve of p: 257 nearest among the evaluated points and the batch
        ev = np.full((len(P), CAP), np.inf); ev[np.arange(CAP)[None] < sne[:, None]] = fd
        Tp = np.sqrt(np.sort(np.hstack([np.sort(ev, 1)[:, :257], DPP.cpu().numpy()]), 1)[:, :257])
        kq = dict(knn_r10=float(np.median(Tp[:, 9] / newT[:, 9])), knn_r100=float(np.median(Tp[:, 99] / newT[:, 99])), knn_r256=float(np.median(Tp[:, 255] / newT[:, 255])),
                  knn_exact256_frac=float((np.abs(Tp[:, 255] / newT[:, 255] - 1) < 1e-9).mean()))
        m = lidm(Tp, fl); cls[P] = classes_of(m, cen); mqP = cen[cls[P]]
        I[P] = encode_tail(c, logmid(Tp, fl), mqP); gh[P] = head_encode(np.maximum(Tp[:, :256], fl), mqP, KH, ETA)[0]
        # 3. rows reached
        pe = np.maximum(pe, fl); o = np.lexsort((pp, px)); px, pe, pp = px[o], pe[o], pp[o]
        ux, st = np.unique(px, return_index=True); off = np.concatenate([st, [len(px)]]).astype(np.int64); cnt = np.diff(off)
        if mode == "smp":
            for r in range(int(cnt.max())):
                sel = np.flatnonzero(cnt > r); xs = ux[sel]
                V = kmerge(served(c, I[xs], gh[xs], cen[cls[xs]]), np.arange(len(xs) + 1, dtype=np.int64), pe[off[sel] + r], K)
                I[xs], gh[xs] = from_merged(c, V, cen[cls[xs]], "smp")
        elif mode == "buffer": buf[0].append(px.copy()); buf[1].append(pe.copy())
        pres[P] = True; rows = np.union1d(ux, P); rhat[rows] = curve(rows)
        E2P, eeP = lift(rhat[P, KPD - 1], R, th_max, r100); ee[ux] = R ** 2 - rhat[ux, KPD - 1] ** 2; ee[P] = eeP
        # 4. lists: p's own list from its members at k_pd, and p into the lists of its 100 nearest
        rk2pd = rhat[:, KPD - 1] ** 2; mpd = pe ** 2 <= rk2pd[px]
        ky = pe[mpd] ** 2 - rk2pd[px[mpd]]; o = np.lexsort((ky, pp[mpd])); qq, xx = pp[mpd][o], px[mpd][o]
        qst = np.searchsorted(qq, np.arange(len(P))); qen = np.searchsorted(qq, np.arange(len(P)), "right")
        for t_, pi in enumerate(P):
            e = min(qen[t_], qst[t_] + W); Lst[pi, :e - qst[t_]] = xx[qst[t_]:e]; lcnt[pi] = e - qst[t_]
        evs = np.argpartition(ev, KPD, 1)[:, :KPD]; ys = sid[np.arange(len(P))[:, None], evs]; d2y = np.take_along_axis(ev, evs, 1) ** 2
        okv = np.isfinite(d2y) & (ys >= 0)
        probes = lists_add(Lst, lcnt, lkeys, X, rk2pd, ys[okv].astype(np.int64), np.repeat(P, KPD).reshape(len(P), KPD)[okv].astype(np.int64), d2y[okv])
        # 5. graph
        ix.add_items(np.hstack([X[P], E2P]), P, num_threads=16)
        # readout of the insert path
        rec_mem = float(np.mean(np.bincount(pp, minlength=len(P))[nmem > 0] / nmem[nmem > 0]))
        row = dict(batch=b + 1, sq_ndc=float(sndc.mean()), sq_ndc_p95=float(np.percentile(sndc, 95)), cap_hit=int((sne >= CAP).sum()),
                   members_found_recall=rec_mem, members_mean=float(nmem.mean()), rows_reached=int(len(ux)), pairs=int(len(px)), true_pairs=int(len(tx)),
                   list_probes_per_insert=float(probes / len(P)), list_rescans_per_insert=float(lcnt[ys[okv]].sum() / len(P)), **kq, s=time.time() - t)
        res["ins"].append(row); log(f"batch {b + 1}/{nb_}: " + json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in row.items()}))
        if b + 1 in cps: checkpoint(b + 1, rebuild=rebuild and (b + 1 == max(cps)))
    json.dump(res, open(fo, "w")); log(f"-> {fo}")


DEV = ip.DEV
if __name__ == "__main__":
    opt = {a.split("=")[0][2:]: a.split("=")[1] for a in sys.argv[1:] if a.startswith("--") and "=" in a}
    main(opt.get("split", "uni"), opt.get("mode", "smp"), int(opt.get("bs", 10000)), int(opt.get("nq", 1000)),
         tuple(int(x) for x in opt.get("cps", "1,2,5,10").split(",")), int(opt.get("nb", 0)),
         int(opt.get("sqE", 24)), opt.get("rebuild", "1") == "1", opt.get("tag", ""))
