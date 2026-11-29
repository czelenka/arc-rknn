# Insertion prototype (side experiment, not in the paper). Phase 1, the code alone: the c2m48 code
# (tail Viterbi, unconstrained `_hi` form, plus the exact head to K_H = 64) is built on a random 90 % of SIFT-1M and the other
# 10 % is inserted in batches. The exact k-distance table of the current set is kept by merging the inserted distances into
# every row they reach (the truth); new rows are encoded from their exact table with the frozen codec (rate model, LID classes,
# floor of the build). Arms for the rows of points already in the set:
#   lazy      nothing changes (stored radii only grow too large: precision, no recall loss)
#   oracle    affected rows re-encoded from their exact table (what a rebuild with the frozen codec gives)
#   buffer    rows unchanged, the inserted distances kept per row, answered as the k-th smallest of (decoded curve, buffer)
#   vit_b     per batch: decoded curve merged with the batch's distances, tail re-encoded by Viterbi, head re-latticed
#   vit_s     the same once per inserted point (sequential: emulates single inserts)
#   smp_s     per inserted point, cheap O(J) update: the merged curve sampled at the knots and rounded (C++ candidate)
# Readout per checkpoint: code-only macro recall / precision on the test queries at several k against the exact answer.
#   (env INS_DS=t2i: the t2i_holdout2 set, files t2i_* instead of sift_*)
#   python rankdomain/ins_proto.py prep                -> data/cache/ins/sift_A.npz (split, exact table of the 90 % set)
#   python rankdomain/ins_proto.py build               -> data/cache/ins/sift_code.pt (codec) + code arrays of the 90 % set
#   python rankdomain/ins_proto.py run [--bs 10000] [--nq 2000] [--arms ...]   -> rankdomain/out/ins/p1_<tag>.json
import sys, os, time, json, numpy as np, torch, numba as nb
sys.path.insert(0, "rankdomain")
from codec import Codec, lid_mle, m_classes, DEV
from codepack import knots_of, head_encode, KMIN

T0 = time.time()
def log(s): print(f"[{time.time() - T0:7.0f}s] {s}", flush=True)
DD, OUT = "data/cache/ins", "rankdomain/out/ins"
NAME, JN, ETA, LAM, KH, K = "c2m48", 64, 0.005, 0.00005, 64, 256
KS = [8, 10, 16, 32, 50, 64, 65, 100, 128, 150, 200, 256]
CH = 32768
LOW = os.environ.get("INS_LOW", "exp")      # r_1..r_7 of the served curve: "exp" exponent law from r_8, "keep" r_8, "store" own lattice values
LOWT, LOWS = int(os.environ.get("INS_LOWT", 7)), int(os.environ.get("INS_LOWS", 1))   # store: ranks 8-t..7 kept, lattice step s u


DS = os.environ.get("INS_DS", "sift")      # sift (SIFT-1M, the hdf5's train / test) or t2i (t2i_holdout2: base, test half)
CPP = {"sift": "cpp_", "t2i": "cpp_t2i_"}[DS]                                   # export directory prefix (data/cache/ins/<CPP><split>)
TRUTH = {"sift": "data/cache/rd_sift_knn512.npy", "t2i": "data/cache/rd_t2i_holdout2_knn257.npy"}[DS]   # exact table of the full set


def fbin(f):
    n, d = np.fromfile(f, np.uint32, 2); return np.fromfile(f, np.float32, offset=8).reshape(int(n), int(d))


def sift():
    if DS == "t2i": return fbin("data/hrnn/t2i_holdout2/base.fbin"), fbin("data/hrnn/t2i_holdout2/query_test.fbin")
    import h5py
    with h5py.File("data/modern/sift-128-euclidean.hdf5", "r") as f:
        return np.ascontiguousarray(f["train"][:], np.float32), np.ascontiguousarray(f["test"][:], np.float32)


def d2_gpu(A, B, sqB):
    return (sqB[None, :] - 2.0 * (A @ B.T) + (A * A).sum(1)[:, None]).clamp_(min=0)


def knn_self(XS, KK=257, ch=256):
    """exact KK-NN distances (sqrt, float64) and ids (positions in XS) of every row of XS, self excluded by index."""
    Xt = torch.from_numpy(XS).double().to(DEV); sq = (Xt * Xt).sum(1); n = len(XS)
    R = np.empty((n, KK)); I = np.empty((n, KK), np.int32)
    for s in range(0, n, ch):
        e = min(s + ch, n); D = d2_gpu(Xt[s:e], Xt, sq); D[torch.arange(e - s), torch.arange(s, e)] = float("inf")
        v, i = torch.topk(D, KK, dim=1, largest=False, sorted=True); R[s:e] = v.sqrt().cpu().numpy(); I[s:e] = i.cpu().numpy()
    del Xt; torch.cuda.empty_cache(); return R, I


def prep(split):
    X, _ = sift(); n = len(X); rng = np.random.default_rng(0); perm = rng.permutation(n); nA = int(0.9 * n)
    if split == "clu":                                                  # clustered: the 10 % nearest to 20 random seeds
        Xt = torch.from_numpy(X).double().to(DEV); sd = Xt[torch.from_numpy(rng.choice(n, 20, replace=False)).to(DEV)]
        dmin = d2_gpu(sd, Xt, (Xt * Xt).sum(1)).min(0).values.cpu().numpy(); del Xt; torch.cuda.empty_cache()
        perm = np.concatenate([np.argsort(dmin)[n - nA:], rng.permutation(np.argsort(dmin)[:n - nA])])
    A = np.sort(perm[:nA]); B = perm[nA:]                                # B: insertion order
    t = time.time(); R, I = knn_self(X[A]); log(f"exact 257-NN table of the 90 % set ({nA} rows) in {time.time() - t:.0f}s")
    os.makedirs(DD, exist_ok=True); np.savez(f"{DD}/{DS}_A_{split}.npz", A=A, B=B, R=R, I=A[I].astype(np.int32))


# ---------------- codec ----------------

def logmid(T, fl):
    """encoder target log sqrt(r_k r_{k+1}), k = 1..256, from a (m, 257) table (floored)."""
    L = np.log(np.maximum(T[:, :257], fl)); return 0.5 * (L[:, :256] + L[:, 1:257])


def lidm(T, fl): return np.clip(lid_mle(np.maximum(T[:, :256], fl)), 2, 100)


def classes_of(m, cen): return np.abs(np.log(m)[:, None] - np.log(cen)[None]).argmin(1).astype(np.uint8)


def new_codec(): return Codec(knots_of(NAME, JN), ETA, "vol", Q=24, lam=LAM, two_sided=True)


def encode_tail(c, Lt, mq):
    """Viterbi tail levels (m, J) int32 for targets Lt (m, 256) (numpy), lattice classes mq (m,)."""
    out = np.empty((len(Lt), len(c.ks)), np.int32)
    for s in range(0, len(Lt), CH):
        L = torch.tensor(Lt[s:s + CH], device=DEV); q = torch.tensor(mq[s:s + CH], device=DEV)
        out[s:s + CH] = c.encode(L, q).cpu().numpy()
    return out


def decode_tail(c, I, mq):
    """log values (m, 249) for k = 8..256."""
    out = np.empty((len(I), K - KMIN + 1))
    for s in range(0, len(I), CH):
        out[s:s + CH] = c.decode(torch.tensor(I[s:s + CH], device=DEV).long(), torch.tensor(mq[s:s + CH], device=DEV)).cpu().numpy()
    return out


def save_codec(c, extra, f):
    torch.save(dict(bits=[(o, t.cpu()) for o, t in c.bits], **extra), f)


def load_codec(f):
    z = torch.load(f, weights_only=False); c = new_codec(); c.bits = [(o, t.to(DEV)) for o, t in z["bits"]]; return c, z


def build(split):
    z = np.load(f"{DD}/{DS}_A_{split}.npz"); A, R = z["A"], z["R"]; nA = len(A)
    fl = 1e-3 * float(np.median(R[::100, 0])); m = lidm(R, fl); cls, cen = m_classes(m); mq = cen[cls]
    c = new_codec(); sub = np.sort(np.random.default_rng(0).choice(nA, 65536, replace=False))
    Lf = torch.tensor(logmid(R[sub], fl), device=DEV); mqs = torch.tensor(mq[sub], device=DEV)
    for _ in range(3):
        Ih = c.encode(Lf, mqs); H = c.fit_rate(Ih)
    log(f"codec fitted on 65536 rows of the 90 % set: {len(c.ks)} knots, entropy {H / 8:.1f} B")
    t = time.time(); I = encode_tail(c, logmid(R, fl), mq); te = time.time() - t
    gh, nclip, _ = head_encode(np.maximum(R[:, :256], fl), mq, KH, ETA)
    log(f"tail encoded ({nA} rows) in {te:.0f}s = {1e6 * te / nA:.1f} us/row on the GPU; head clipped increments {nclip}")
    save_codec(c, dict(fl=fl, cen=cen, enc_us=1e6 * te / nA), f"{DD}/{DS}_code_{split}.pt")
    np.savez(f"{DD}/{DS}_code_A_{split}.npz", I=I, gh=gh, cls=cls)


# ---------------- curve operations ----------------

@nb.njit(parallel=True)
def kmerge(V, off, E, KK):
    """row i: the KK smallest of (sorted row V[i], the values E[off[i]:off[i+1]])."""
    m = V.shape[0]; out = np.empty((m, KK))
    for i in nb.prange(m):
        b = np.sort(E[off[i]:off[i + 1]]); ia = 0; ib = 0; nb_ = b.shape[0]
        for k in range(KK):
            if ib < nb_ and (ia >= V.shape[1] or b[ib] < V[i, ia]):
                out[i, k] = b[ib]; ib += 1
            else:
                out[i, k] = V[i, ia]; ia += 1
    return out


def lo_of(R, mq, fl):
    """LOW = store: ceilings of r_1..r_7 on the lattice of step LOWS u (upper bounds); only r_{8-LOWT}..r_7 kept, lower ranks
    take r_{8-LOWT} (upper bound)."""
    lo = np.ceil(np.log(np.maximum(R[:, :KMIN - 1], fl)) / (LOWS * ETA / mq)[:, None] - 1e-9).astype(np.int32)
    lo[:, :KMIN - 1 - LOWT] = lo[:, KMIN - 1 - LOWT:KMIN - LOWT]
    return lo


def served(c, I, gh, mq, lo=None):
    """served curve v_k (radii) for k = 1..256 of rows (I, gh, mq): k < 8 by LOW (exponent law from v_8 with the class LID, or
    v_8 itself), 8..64 the exact head (lattice ceil of r_k), 65..256 the tail (aimed at sqrt(r_k r_{k+1})); made non-decreasing."""
    u = ETA / mq; V = np.empty((len(I), K))
    V[:, KMIN - 1:KH] = gh * u[:, None]
    V[:, KH:] = decode_tail(c, I, mq)[:, KH - KMIN + 1:]
    if lo is not None: V[:, :KMIN - 1] = np.minimum(lo * (LOWS * u)[:, None], V[:, KMIN - 1:KMIN])
    elif LOW in ("keep", "store"): V[:, :KMIN - 1] = V[:, KMIN - 1:KMIN]             # r_1..r_7 := r_8: an insert below rank 8 keeps r_8 (upper bound)
    else: V[:, :KMIN - 1] = V[:, KMIN - 1:KMIN] + np.log(np.arange(1, KMIN) / KMIN)[None] / mq[:, None]
    return np.maximum.accumulate(np.exp(V), axis=1)


def from_merged(c, Vn, mq, mode):
    """code of a merged served curve Vn (m, 256): head re-latticed (exact on the lattice), tail by Viterbi ('vit') or by
    sampling the target at the knots and rounding ('smp'). Tail target: midpoints below K_H, the merged values above."""
    u = ETA / mq; Ln = np.log(Vn)
    gh = head_encode(Vn, mq, KH, ETA)[0]                              # lattice values come back unchanged (ceil - 1e-9)
    Lt = Ln.copy(); Lt[:, :KH] = 0.5 * (Ln[:, :KH] + Ln[:, 1:KH + 1])
    if mode == "vit": I = encode_tail(c, Lt, mq)
    else: I = np.round(Lt[:, c.ks - 1] / u[:, None]).astype(np.int32)
    return I, gh


# ---------------- run ----------------

def run(bs=10000, nq=2000, arms=("lazy", "oracle", "buffer", "vit_b", "vit_s", "smp_s"), cps=(1, 2, 5, 10), tag="uni", nbatch=0, split="uni"):
    X, Qall = sift(); n = len(X); Q = Qall[:nq]
    z = np.load(f"{DD}/{DS}_A_{split}.npz"); A, B = z["A"], z["B"]
    c, cz = load_codec(f"{DD}/{DS}_code_{split}.pt"); fl, cen = cz["fl"], cz["cen"]; zc = np.load(f"{DD}/{DS}_code_A_{split}.npz")
    TR = np.zeros((n, 257)); TR[A] = z["R"]; pres = np.zeros(n, bool); pres[A] = True
    cls = np.zeros(n, np.uint8); cls[A] = zc["cls"]
    S = {a: dict(I=np.zeros((n, len(c.ks)), np.int32), gh=np.zeros((n, KH - KMIN + 1), np.int32)) for a in arms}
    for a in arms: S[a]["I"][A] = zc["I"]; S[a]["gh"][A] = zc["gh"]
    if LOW == "store":
        lo0 = np.zeros((n, KMIN - 1), np.int32); lo0[A] = lo_of(z["R"], cen[zc["cls"]], fl)
        for a in arms: S[a]["lo"] = lo0.copy()
    LO = lambda a, r: S[a]["lo"][r] if LOW == "store" else None
    buf_x, buf_e = [], []                                             # buffer arm: (row, inserted distance) pairs
    Xg = torch.from_numpy(X).double().to(DEV); sqg = (Xg * Xg).sum(1); Qg = torch.from_numpy(Q).double().to(DEV)
    res = dict(tag=tag, split=split, low=LOW, lowt=LOWT, lows=LOWS, bs=bs, nq=nq, ks=KS, arms=list(arms), cps=[], enc_us=cz["enc_us"])
    nb_ = nbatch or len(B) // bs

    def evaluate(step):
        ids = np.flatnonzero(pres); m = len(ids); t = time.time()
        thr = {}
        for a in arms:
            V = served(c, S[a]["I"][ids], S[a]["gh"][ids], cen[cls[ids]], LO(a, ids))
            if a == "buffer" and buf_x:
                bx = np.concatenate(buf_x); be = np.concatenate(buf_e); o = np.argsort(bx, kind="stable")
                pos = np.searchsorted(ids, bx[o]); cnt = np.bincount(pos, minlength=m); off = np.concatenate([[0], np.cumsum(cnt)])
                V = kmerge(V, off, be[o], K); res.setdefault("buffer_len", {})[str(step)] = dict(mean=float(cnt.mean()), p99=float(np.percentile(cnt, 99)), max=int(cnt.max()))
            thr[a] = torch.tensor((V[:, np.array(KS) - 1] ** 2).T, device=DEV)
        tru = torch.tensor(((TR[ids][:, np.array(KS) - 1] * (1 + 1e-9)) ** 2).T, device=DEV)
        Xs = Xg[ids]; sq = sqg[ids]
        tp = {a: np.zeros((nq, len(KS))) for a in arms}; rt = {a: np.zeros((nq, len(KS))) for a in arms}; ts = np.zeros((nq, len(KS)))
        for s in range(0, nq, 32):
            D = d2_gpu(Qg[s:s + 32], Xs, sq)
            for j in range(len(KS)):
                T = D <= tru[j][None]; ts[s:s + 32, j] = T.sum(1).cpu().numpy()
                for a in arms:
                    M = D <= thr[a][j][None]; tp[a][s:s + 32, j] = (M & T).sum(1).cpu().numpy(); rt[a][s:s + 32, j] = M.sum(1).cpu().numpy()
        row = dict(step=step, frac=step * bs / n, n=m, truth_mean=ts.mean(0).tolist(), arms={})
        for a in arms:
            rec = [float((tp[a][ts[:, j] > 0, j] / ts[ts[:, j] > 0, j]).mean()) for j in range(len(KS))]
            pre = [float((tp[a][rt[a][:, j] > 0, j] / rt[a][rt[a][:, j] > 0, j]).mean()) for j in range(len(KS))]
            row["arms"][a] = dict(recall=rec, prec=pre, ret_ratio=(rt[a].sum(0) / np.maximum(ts.sum(0), 1)).tolist())
        res["cps"].append(row)
        log(f"eval step {step} ({m} rows) in {time.time() - t:.0f}s")
        for a in arms:
            r = row["arms"][a]; log(f"  {a:7s} rec " + " ".join(f"{v:.4f}" for v in r["recall"]) + " | prec " + " ".join(f"{v:.4f}" for v in r["prec"]))
        os.makedirs(OUT, exist_ok=True); json.dump(res, open(f"{OUT}/p1_{tag}.json", "w"), indent=1)

    evaluate(0)
    for b in range(nb_):
        P = B[b * bs:(b + 1) * bs]; t = time.time()
        ids = np.flatnonzero(pres); r257 = torch.tensor(TR[ids, 256] ** 2, device=DEV); Xs = Xg[ids]; sq = sqg[ids]
        Pg = Xg[P]; DPP = d2_gpu(Pg, Pg, sqg[P]); DPP[torch.arange(len(P)), torch.arange(len(P))] = float("inf")
        newT = np.empty((len(P), 257)); px, pe, pp = [], [], []
        for s in range(0, len(P), 256):
            D = d2_gpu(Pg[s:s + 256], Xs, sq)
            hit = (D < r257[None]).nonzero()                                  # affected rows: d(x,p) < r_257(x)
            px.append(ids[hit[:, 1].cpu().numpy()]); pe.append(D[hit[:, 0], hit[:, 1]].sqrt().cpu().numpy()); pp.append(s + hit[:, 0].cpu().numpy())
            v = torch.topk(torch.cat([D, DPP[s:s + 256]], 1), 257, dim=1, largest=False, sorted=True).values
            newT[s:s + 256] = v.sqrt().cpu().numpy()
        px = np.concatenate(px); pe = np.concatenate(pe); pp = np.concatenate(pp)
        o = np.lexsort((pp, px)); px, pe, pp = px[o], pe[o], pp[o]          # grouped by row, insertion order inside
        ux, st = np.unique(px, return_index=True); off = np.concatenate([st, [len(px)]]).astype(np.int64)
        TR[ux] = kmerge(TR[ux], off, pe, 257)                                 # exact tables of the affected rows
        pe = np.maximum(pe, fl)                                               # the codes see floored radii (duplicates)
        TR[P] = newT; pres[P] = True
        m = lidm(newT, fl); cls[P] = classes_of(m, cen); mqP = cen[cls[P]]
        IP = encode_tail(c, logmid(newT, fl), mqP); ghP = head_encode(np.maximum(newT[:, :256], fl), mqP, KH, ETA)[0]
        mq = cen[cls[ux]]; cnt = np.diff(off)
        for a in arms:
            S[a]["I"][P] = IP; S[a]["gh"][P] = ghP
            if LOW == "store": S[a]["lo"][P] = lo_of(newT, mqP, fl)
            if a in ("lazy", "buffer"): continue
            if a == "oracle":
                S[a]["I"][ux] = encode_tail(c, logmid(TR[ux], fl), mq); S[a]["gh"][ux] = head_encode(np.maximum(TR[ux, :256], fl), mq, KH, ETA)[0]
                if LOW == "store": S[a]["lo"][ux] = lo_of(TR[ux], mq, fl)
            elif a == "vit_b":
                V = kmerge(served(c, S[a]["I"][ux], S[a]["gh"][ux], mq, LO(a, ux)), off, pe, K)
                S[a]["I"][ux], S[a]["gh"][ux] = from_merged(c, V, mq, "vit")
                if LOW == "store": S[a]["lo"][ux] = lo_of(V, mq, fl)
            else:                                                             # sequential: round r applies the r-th insert of each row
                mode = "vit" if a == "vit_s" else "smp"
                for r in range(int(cnt.max())):
                    sel = np.flatnonzero(cnt > r); xs = ux[sel]; e1 = pe[off[sel] + r]
                    V = kmerge(served(c, S[a]["I"][xs], S[a]["gh"][xs], cen[cls[xs]], LO(a, xs)), np.arange(len(xs) + 1, dtype=np.int64), e1, K)
                    S[a]["I"][xs], S[a]["gh"][xs] = from_merged(c, V, cen[cls[xs]], mode)
                    if LOW == "store": S[a]["lo"][xs] = lo_of(V, cen[cls[xs]], fl)
        if "buffer" in arms: buf_x.append(px.copy()); buf_e.append(pe.copy())
        log(f"batch {b + 1}/{nb_}: {len(P)} inserts, {len(px)} affected pairs on {len(ux)} rows (max {int(cnt.max())} per row) in {time.time() - t:.0f}s")
        if b + 1 in cps: evaluate(b + 1)
    if nb_ == 10:                                                             # final set = full SIFT-1M: check the merged truth
        Tf = np.load(TRUTH, mmap_mode="r")
        chk = np.abs(TR[:, :256] - Tf[:, :256]).max(); res["truth_check_maxabs"] = float(chk); log(f"merged exact table vs {TRUTH}: max abs diff {chk:.3e}")
        json.dump(res, open(f"{OUT}/p1_{tag}.json", "w"), indent=1)


if __name__ == "__main__":
    av = sys.argv[1:]; cmd = av[0]
    opt = {a.split("=")[0][2:]: a.split("=")[1] for a in av[1:] if a.startswith("--") and "=" in a}
    sp = opt.get("split", "uni")
    if cmd == "prep": prep(sp)
    elif cmd == "build": build(sp)
    elif cmd == "run":
        kw = dict(bs=int(opt.get("bs", 10000)), nq=int(opt.get("nq", 2000)), tag=opt.get("tag", "uni"), nbatch=int(opt.get("nb", 0)), split=sp)
        if "arms" in opt: kw["arms"] = tuple(opt["arms"].split(","))
        if "cps" in opt: kw["cps"] = tuple(int(x) for x in opt["cps"].split(","))
        run(**kw)
