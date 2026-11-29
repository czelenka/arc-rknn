# Tuning / test query halves, truth in HRNN's rknn_gt format for both halves, the re-split bases
# (msong_holdout2, t2i_holdout2: a second held-out draw, rng(2026), from the rows left after the rng(1) draw) with their
# K=257 tables, radius columns, kNN caches and pdc lists, the kNN caches pd_lists.py reads for sift / gist, and the checks.
# Truth as gen_rknn_gt_local.py: float64 (|q|^2 - 2 q.x) + |x|^2 on the GPU, member iff d2 <= r_k^2 (float64 table),
# squared distances stored as float32, ids by distance (ties by id). No half has its queries inside the base.
# Run with python -I (reads downloaded files):
#   python -I rankdomain/split_prep.py queries|table|knncache|truth|check|manifest [set ...] [--force]
#   python -I rankdomain/split_prep.py pdc <set> 256:512,100:128 [--force]      (re-split sets; others: pd_lists.py)
import sys, os, struct, time, json, hashlib, glob, numpy as np, torch
sys.path.insert(0, "rskip/src"); sys.path.insert(0, "rankdomain")
from rskip.data import load_dataset, load_queries, load_msmarco
from codepack import base_table

DIR = {"sift": "sift-128-euclidean", "gist": "gist-960-euclidean", "t2i": "t2i_holdout2", "msong": "msong_holdout2", "msmarco": "msmarco_holdout"}
RESPLIT = {"t2i", "msong"}
KS = [8, 10, 16, 32, 50, 100, 150, 200, 256]
KT, DEV, FORCE = 257, "cuda", "--force" in sys.argv
T0 = time.time()
def log(s): print(f"[{time.time() - T0:6.0f}s] {s}", flush=True)


def load_set(s):
    """Base X (float32, HRNN row order), queries {half: Q}, ids {half: rows of each half in its source}."""
    if s == "sift":
        X, Q = load_dataset("sift"), load_queries("sift"); p = np.random.default_rng(2026).permutation(len(Q))
        ids = {"tune": p[:5000], "test": p[5000:]}
        return X, {h: Q[i] for h, i in ids.items()}, ids
    if s == "gist":
        L = np.memmap("data/gist_learn/gist/gist_learn.fvecs", np.float32, "r").reshape(-1, 961)
        assert (L[:, 0].view(np.int32) == 960).all()
        X, Qs = load_dataset("gist"), load_queries("gist"); f = "data/hrnn/gist-960-euclidean/qid_tune.npy"
        i = np.load(f) if os.path.exists(f) and not (FORCE and sys.argv[1] == "queries") else gist_tune_ids(L, X, Qs)
        return X, {"tune": np.ascontiguousarray(L[i, 1:]), "test": Qs}, {"tune": i, "test": np.arange(1000)}
    if s == "msmarco":
        # rows 10^6.. (segments of documents outside the base) as tuning queries gave mean |RkNN_10| 3.37 vs
        # 9.77 on the test rows, so tune / test = rng(2026) 500 / 500 split of the 1,000 held-out rows
        A = load_msmarco(1_000_000); q1 = np.random.default_rng(1).choice(1_000_000, 1000, replace=False)
        keep = np.ones(1_000_000, bool); keep[q1] = False; p = np.random.default_rng(2026).permutation(1000)
        ids = {"tune": q1[p[:500]], "test": q1[p[500:]]}
        return np.ascontiguousarray(A[keep]), {h: A[i] for h, i in ids.items()}, ids
    A = load_dataset(s); n = len(A); q1 = np.random.default_rng(1).choice(n, 1000, replace=False)
    keep = np.ones(n, bool); keep[q1] = False; rest = np.flatnonzero(keep)
    q2 = rest[np.random.default_rng(2026).choice(len(rest), 1000, replace=False)]; keep[q2] = False
    return np.ascontiguousarray(A[keep]), {"tune": A[q2], "test": A[q1]}, {"tune": q2, "test": q1}


@torch.no_grad()
def gist_tune_ids(L, X, Qs, m=1200):
    """First 1,000 learn rows of an rng(2026) permutation whose nearest base row and nearest test query are at distance > 0
    (relative d2 > 1e-6) and that repeat no earlier pick; sorted. 22 of the first sorted draw of 1,000 were base rows."""
    p = np.random.default_rng(2026).permutation(len(L))[:m]; C = torch.from_numpy(np.ascontiguousarray(L[p, 1:])).to(DEV).double()
    cn = (C * C).sum(1); best = torch.full((m,), float("inf"), device=DEV, dtype=torch.float64)
    for B in (X, Qs):
        for b in range(0, len(B), 65536):
            Bc = torch.from_numpy(np.ascontiguousarray(B[b:b + 65536])).to(DEV).double()
            best = torch.minimum(best, (cn[:, None] - 2.0 * (C @ Bc.T) + (Bc * Bc).sum(1)[None, :]).clamp_(min=0).min(1).values)
    ok = (best > 1e-6 * cn).cpu().numpy(); seen = set(); keep = []
    for j in range(m):
        r = L[p[j], 1:].tobytes()
        if ok[j] and r not in seen: keep.append(p[j]); seen.add(r)
    log(f"gist tune: {m - ok.sum()} of the first {m} drawn learn rows at distance 0 to base / test, dropped")
    return np.sort(np.array(keep[:1000]))


def table(s):
    """(n, >= 256) float64 k-distance table of the set's base."""
    if s in RESPLIT: return np.load(f"data/cache/rd_{DIR[s]}_knn{KT}.npy", mmap_mode="r")
    return base_table("msmarco_holdout" if s == "msmarco" else s)


def write_fbin(path, A):
    with open(path, "wb") as f:
        f.write(struct.pack("II", *A.shape)); np.ascontiguousarray(A, dtype=np.float32).tofile(f)
    log(f"{path}: {A.shape}")


def read_gt(path):
    with open(path, "rb") as f:
        nq = struct.unpack("I", f.read(4))[0]; off = np.frombuffer(f.read(4 * (nq + 1)), np.uint32).astype(np.int64)
        ids = np.frombuffer(f.read(4 * off[-1]), np.uint32); d = np.frombuffer(f.read(4 * off[-1]), np.float32)
    return off, ids, d


def write_gt(path, nq, qi, xj, d):
    o = np.lexsort((xj, d, qi)); qi, xj, d = qi[o], xj[o], d[o]
    off = np.concatenate([[0], np.cumsum(np.bincount(qi, minlength=nq))]).astype(np.uint32)
    with open(path, "wb") as f:
        f.write(struct.pack("I", nq)); f.write(off.tobytes()); f.write(xj.astype(np.uint32).tobytes()); f.write(d.astype(np.float32).tobytes())
    sz = np.diff(off.astype(np.int64))
    log(f"{path}: nq={nq} mean|RkNN|={sz.mean():.3f} empty={(sz == 0).mean():.3f} max={sz.max()}")


@torch.no_grad()
def gt_pass(X, Q, r2, BC=65536, QC=1024):
    """{k: (qi, xj, d2 float32)} for x in RkNN_k(q), d2 <= r2[k][x], float64 expansion as gen_rknn_gt_local.py."""
    Xg = torch.from_numpy(X).to(DEV); Qd = torch.from_numpy(np.ascontiguousarray(Q)).to(DEV).double(); qn = (Qd * Qd).sum(1)
    R = {k: torch.from_numpy(np.ascontiguousarray(v)).to(DEV) for k, v in r2.items()}; out = {k: [] for k in r2}
    for b in range(0, len(X), BC):
        Xc = Xg[b:b + BC].double(); xn = (Xc * Xc).sum(1)
        for a in range(0, len(Q), QC):
            d2 = (qn[a:a + QC, None] - 2.0 * (Qd[a:a + QC] @ Xc.T) + xn[None, :]).clamp_(min=0)
            for k, r in R.items():
                qi, xj = torch.where(d2 <= r[None, b:b + BC])
                out[k].append(((qi + a).cpu().numpy(), (xj + b).cpu().numpy(), d2[qi, xj].float().cpu().numpy()))
    return {k: tuple(np.concatenate(z) for z in zip(*v)) for k, v in out.items()}


def cmd_queries(s):
    d = f"data/hrnn/{DIR[s]}"; os.makedirs(d, exist_ok=True)
    if not FORCE and all(os.path.exists(f"{d}/{f}") for f in ("query_tune.fbin", "query_test.fbin")) and (s not in RESPLIT or os.path.exists(f"{d}/base.fbin")): return
    X, Q, ids = load_set(s)
    for h in ("tune", "test"):
        write_fbin(f"{d}/query_{h}.fbin", Q[h]); np.save(f"{d}/qid_{h}.npy", ids[h])
    if s in RESPLIT: write_fbin(f"{d}/base.fbin", X)


@torch.no_grad()
def cmd_table(s):
    """Re-split sets: exact float64 K=257 table (self excluded by index), kNN cache (ids, float32 d2) for 256, cols."""
    key = DIR[s]; f, fI, fD, fC = (f"data/cache/rd_{key}_{x}" for x in (f"knn{KT}.npy", "knnI256.i32", "knnD2_256.f32", "cols.npz"))
    if not FORCE and all(map(os.path.exists, (f, fI, fD, fC))): return
    X = load_set(s)[0]; n = len(X)
    Xt = torch.from_numpy(X).to(DEV).double(); sq = (Xt * Xt).sum(1)
    T = np.empty((n, KT)); I = np.empty((n, 256), np.int32); D2 = np.empty((n, 256), np.float32)
    for a in range(0, n, 64):
        e = min(a + 64, n)
        G = ((Xt[a:e] * Xt[a:e]).sum(1, keepdim=True) + sq[None, :] - 2.0 * (Xt[a:e] @ Xt.T)).clamp_(min=0.0)   # as scale._dist64
        G[torch.arange(e - a), torch.arange(a, e)] = float("inf")
        v, i = torch.topk(G, KT, dim=1, largest=False, sorted=True)
        T[a:e] = v.sqrt().cpu().numpy(); I[a:e] = i[:, :256].cpu().numpy(); D2[a:e] = v[:, :256].float().cpu().numpy()
        if a // 64 % 2000 == 0: log(f"{key} table {e}/{n}")
    np.save(f, T); I.tofile(fI); D2.tofile(fD)
    np.savez(fC, ks=np.array(KS), cols=np.ascontiguousarray(T[:, [k - 1 for k in KS]]))
    log(f"{f} {T.shape}, {fI}, {fD}, {fC}: median r_10 {np.median(T[:, 9]):.4f}, r_1 = 0 rows {int((T[:, 0] == 0).sum())}")


@torch.no_grad()
def cmd_knncache(s):
    """sift / gist: float32 kNN ids and d2 for pd_lists.py (its math and file names), 512-row chunks."""
    fI, fD = f"data/cache/rd_{s}_knnI256.i32", f"data/cache/rd_{s}_knnD2_256.f32"
    if not FORCE and os.path.exists(fI) and os.path.exists(fD): return
    X = load_set(s)[0]; n = len(X); Xt = torch.from_numpy(X).to(DEV); sq = (Xt * Xt).sum(1)
    I = np.empty((n, 256), np.int32); D2 = np.empty((n, 256), np.float32)
    for a in range(0, n, 512):
        e = min(a + 512, n)
        G = torch.addmm(sq[None, :], Xt[a:e], Xt.T, alpha=-2.0).add_(sq[a:e, None])
        G[torch.arange(e - a), torch.arange(a, e)] = float("inf")
        v, i = torch.topk(G, 256, dim=1, largest=False, sorted=True)
        I[a:e] = i.cpu().numpy(); D2[a:e] = v.clamp_(min=0).cpu().numpy()
    I.tofile(fI); D2.tofile(fD); log(f"{fI}, {fD}")


def cmd_truth(s):
    d = f"data/hrnn/{DIR[s]}"; X = Q = None; T = table(s)
    for h in ("tune", "test"):
        ks = [k for k in KS if FORCE or not os.path.exists(f"{d}/rknn_gt_{h}_k{k}.bin")]
        if not ks: continue
        if X is None: X, Q, _ = load_set(s); assert len(T) == len(X)
        R = gt_pass(X, Q[h], {k: np.asarray(T[:, k - 1], np.float64) ** 2 for k in ks})
        for k in ks: write_gt(f"{d}/rknn_gt_{h}_k{k}.bin", len(Q[h]), *R[k])


def cmd_pdc(s, spec):
    """pd_lists.py's CSR lists (same code path) from the re-split set's kNN cache."""
    key = DIR[s]; n = len(table(s))
    for kp, W in (map(int, x.split(":")) for x in spec.split(",")):
        f = f"data/cache/rd_{key}_pdc{kp}_W{W}"
        if not FORCE and os.path.exists(f + ".off"): continue
        I = np.fromfile(f"data/cache/rd_{key}_knnI256.i32", np.int32).reshape(n, 256)[:, :kp]
        D2 = np.fromfile(f"data/cache/rd_{key}_knnD2_256.f32", np.float32).reshape(n, 256)[:, :kp]
        y = I.ravel(); x = np.repeat(np.arange(n, dtype=np.int32), kp); kk = (D2 - D2[:, kp - 1:kp]).ravel()
        o = np.lexsort((kk, y)); y, x = y[o], x[o]
        pos = np.arange(len(y)) - np.searchsorted(y, np.arange(n))[y]; c = np.bincount(y, minlength=n); ok = pos < W
        x[ok].astype(np.int32).tofile(f + ".i32"); np.concatenate([[0], np.cumsum(np.minimum(c, W))]).astype(np.int64).tofile(f + ".off")
        log(f"{f}: {ok.sum()} entries, list length mean {c.mean():.1f} p90 {np.percentile(c, 90):.0f} max {c.max()}, truncated {(c > W).mean():.4f}")


@torch.no_grad()
def cmd_check(s):
    d = f"data/hrnn/{DIR[s]}"; X, Q, ids = load_set(s); T = table(s); n = len(X); res = {"set": s, "dir": DIR[s], "n": n}
    gts = {(h, k): read_gt(f"{d}/rknn_gt_{h}_k{k}.bin") for h in Q for k in KS}
    # answer sizes
    res["sizes"] = {h: {k: [float(np.diff(gts[h, k][0]).mean()), float(np.percentile(np.diff(gts[h, k][0]), 90))] for k in (10, 100, 256)} for h in Q}
    res["size_dev"] = {k: abs(res["sizes"]["tune"][k][0] / res["sizes"]["test"][k][0] - 1) for k in (10, 100, 256)}
    res["size_ok"] = bool(max(res["size_dev"].values()) <= 0.2)
    # disjointness: exact rows tune / test / base
    v = lambda A: {bytes(r) for r in np.ascontiguousarray(A, np.float32)}
    Vt, Vs = v(Q["tune"]), v(Q["test"])
    res["dup_within"] = {h: len(Q[h]) - len(v(Q[h])) for h in Q}; res["tune_test_equal_rows"] = len(Vt & Vs)
    res["ids_overlap"] = int(len(np.intersect1d(ids["tune"], ids["test"]))) if s != "gist" else None
    Xg = torch.from_numpy(X).to(DEV); res["base"] = {}
    for h in Q:
        Qd = torch.from_numpy(np.ascontiguousarray(Q[h])).to(DEV).double(); qn = (Qd * Qd).sum(1); thr = 1e-9 * float(qn.max())
        best = torch.full((len(Q[h]),), float("inf"), device=DEV, dtype=torch.float64); arg = torch.zeros(len(Q[h]), dtype=torch.long, device=DEV); near = []
        for b in range(0, n, 65536):
            Xc = Xg[b:b + 65536].double(); d2 = (qn[:, None] - 2.0 * (Qd @ Xc.T) + (Xc * Xc).sum(1)[None, :]).clamp_(min=0)
            m, i = d2.min(1); u = m < best; best[u] = m[u]; arg[u] = i[u] + b
            qi, xj = torch.where(d2 <= thr); near += list(zip(qi.tolist(), (xj + b).tolist()))
        arg = arg.cpu().numpy(); dmin = np.sqrt(((X[arg].astype(np.float64) - Q[h].astype(np.float64)) ** 2).sum(1))
        eq = sum(np.array_equal(X[j], Q[h][i]) for i, j in near)
        res["base"][h] = {"equal_rows": int(eq), "near_pairs": len(near), "nearest_min": float(dmin.min()), "nearest_p50": float(np.median(dmin))}
    # brute force, direct float64 differences, 20 random queries per half
    res["brute"] = {}
    for h in Q:
        sel = np.random.default_rng(0).choice(len(Q[h]), 20, replace=False); bad = []; nm = 0
        r2 = {k: torch.from_numpy(np.asarray(T[:, k - 1], np.float64) ** 2).to(DEV) for k in KS}
        for qi in sel:
            q = torch.from_numpy(Q[h][qi].astype(np.float64)).to(DEV)
            d2 = torch.cat([((Xg[b:b + 65536].double() - q) ** 2).sum(1) for b in range(0, n, 65536)])
            for k in KS:
                j = torch.where(d2 <= r2[k])[0]; dj = d2[j].float().cpu().numpy(); j = j.cpu().numpy(); o = np.lexsort((j, dj))
                off, fi, fd = gts[h, k]; a, e = off[qi], off[qi + 1]
                if np.array_equal(j[o], fi[a:e]) and np.array_equal(dj[o], fd[a:e]): nm += 1; continue
                sd = np.setxor1d(j, fi[a:e]).astype(np.int64)
                marg = (d2[sd].cpu().numpy() / r2[k][sd].cpu().numpy() - 1).tolist() if len(sd) else []
                bad.append({"q": int(qi), "k": k, "sym_diff": len(sd), "rel_margin": marg[:5], "same_ids": bool(np.array_equal(np.sort(j), np.sort(fi[a:e]))),
                            "max_rel_dist_diff": float(np.abs(np.sort(dj) / np.maximum(np.sort(fd[a:e]), 1e-30) - 1).max()) if len(j) == e - a and len(j) else None})
        res["brute"][h] = {"units": 20 * len(KS), "exact": nm, "mismatch": bad}
    if s == "sift":
        off0, i0, d0 = read_gt("data/hrnn/sift-128-euclidean/rknn_gt_k10.bin"); off, fi, fd = gts["test", 10]
        ok = sum(np.array_equal(i0[off0[q]:off0[q + 1]], fi[off[t]:off[t + 1]]) and np.array_equal(d0[off0[q]:off0[q + 1]], fd[off[t]:off[t + 1]]) for t, q in enumerate(ids["test"]))
        res["sift_k10_vs_existing"] = {"equal": int(ok), "of": len(ids["test"])}
    json.dump(res, open(f"{d}/check_tune_test.json", "w"), indent=1); log(json.dumps(res))


SHIP_CLUSTER = ["data/hrnn/{d}/query_tune.fbin", "data/hrnn/{d}/query_test.fbin", "data/hrnn/{d}/qid_tune.npy", "data/hrnn/{d}/qid_test.npy", "data/hrnn/{d}/rknn_gt_tune_k*.bin",
                "data/hrnn/{d}/rknn_gt_test_k*.bin", "data/cache/rd_{c}_pdc256_W{{16,32,64,128}}.*", "data/cache/rd_{c}_pdc100_W{{16,32,64,128}}.*"]
SHIP_RESPLIT = ["data/hrnn/{d}/base.fbin", "data/cache/rd_{d}_cols.npz", "data/cache/rd_{d}_pdc256_W512.*"]


def cmd_manifest(sets):
    import itertools
    _glob = glob.glob; glob.glob = lambda p: [q.replace("\\", "/") for q in _glob(p)]
    def expand(p): return sorted(itertools.chain.from_iterable(glob.glob(p.replace("{16,32,64,128}", w)) for w in ("16", "32", "64", "128")) if "{16,32,64,128}" in p else glob.glob(p))
    cache = lambda s: DIR[s] if s in RESPLIT or s == "msmarco" else s
    own = []
    for s in sets:
        dd = DIR[s]; own += sorted(glob.glob(f"data/hrnn/{dd}/*_tune*") + glob.glob(f"data/hrnn/{dd}/*_test*"))
        own += sorted(f for f in glob.glob(f"data/cache/rd_{cache(s)}_pdc*_W*.*") if any(f"_W{w}." in f for w in (16, 32, 64, 128)) and ("pdc100" in f or "pdc256" in f))
        if s in RESPLIT: own += [f"data/hrnn/{dd}/base.fbin"] + sorted(glob.glob(f"data/cache/rd_{dd}_*"))
        if s in ("sift", "gist"): own += [f"data/cache/rd_{s}_knnI256.i32", f"data/cache/rd_{s}_knnD2_256.f32"]
    own = list(dict.fromkeys(own))
    with open("data/hrnn/manifest_stage0.md5", "w") as f:
        f.write("# md5  bytes  path  (AG-3, P0.1; files produced by split_prep.py, pd_lists.py c128, edges_cap.py)\n")
        for p in own:
            h = hashlib.md5()
            with open(p, "rb") as g:
                for blk in iter(lambda: g.read(1 << 24), b""): h.update(blk)
            f.write(f"{h.hexdigest()}  {os.path.getsize(p)}  {p}\n")
        for host, sel in (("cluster", sets), ("gpuhost", [s for s in sets if s in ("sift", "gist")])):
            tot = 0; f.write(f"# ship to {host}\n")
            for s in sel:
                pats = SHIP_CLUSTER + (SHIP_RESPLIT if s in RESPLIT else [])
                for p in pats:
                    for q in expand(p.format(d=DIR[s], c=cache(s))):
                        tot += os.path.getsize(q); f.write(f"#   {os.path.getsize(q)}  {q}\n")
            f.write(f"# total to {host}: {tot / 1e9:.2f} GB\n")
    log(f"data/hrnn/manifest_stage0.md5: {len(own)} files")


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if x != "--force"]; c = a[0]
    if c == "pdc": cmd_pdc(a[1], a[2])
    elif c == "manifest": cmd_manifest(a[1:] or list(DIR))
    else:
        for s in a[1:] or list(DIR): globals()[f"cmd_{c}"](s)
