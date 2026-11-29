# SIFT-10M = first 10^7 rows of BIGANN base.1B.u8bin (HTTP range read, data/sift10m/raw/),
# 10,000 BIGANN public queries split 5,000 tune / 5,000 test by rng(2026).permutation as SIFT (split_prep.py load_set).
# Keys: sift10m (n = 10^7), sift10m_s1m (smoke, first 10^6 rows). Files as the 1M sets: data/hrnn/<key>/{base,query_tune,query_test}.fbin,
# qid_{tune,test}.npy, rknn_gt_{tune,test}_k{10,100,256}.bin; data/cache/rd_<key>_knn257.npy (float64 exact table, self excluded),
# rd_<key>_knnI256.i32 (ids, ties by id), rd_<key>_pdc100_W64.{off,i32} (pd_lists.py CSR), code_<key>.npz (codepack.py c2m48 --pack).
# Exactness: BIGANN rows and queries are uint8, so every dot product is an integer below 128 * 255^2 < 2^24 and float32 GEMM partial sums,
# |x|^2 + |y|^2 - 2 x.y and the squared distance are exact integers (TF32 would also be exact for 8-bit inputs). The table is
# sqrt(d2) in float64 as split_prep.py's float64 path gives it; truth is member iff d2 <= r_k^2 (float64 r_k^2), evaluated as
# d2 <= floor(r_k^2) on the integer d2 (equivalent). Both are checked against float64 brute force (checktable, checktruth).
# Run with python -I (reads downloaded files):
#   python -I rankdomain/big_prep.py raw                         header and row-0 check of the range read -> data/sift10m/raw_check.json
#   python -I rankdomain/big_prep.py files|table|checktable|truth|checktruth|code|heldout|edges|export <key> [--force]
#   python -I rankdomain/big_prep.py d2cache <key>                smoke only: float32 d2 cache so pd_lists.py can build the reference lists
# Interruption-safe: every unit skips an existing output; the table resumes from data/cache/rd_<key>_knn257.done (rows finished).
import sys, os, struct, time, json, numpy as np, torch
sys.path.insert(0, "rskip/src"); sys.path.insert(0, "rankdomain")

RAW = "data/sift10m/raw"; NROWS = {"sift10m": 10_000_000, "sift10m_s1m": 1_000_000}
KT, KPD, W, KS_T = 257, 100, 64, [10, 100, 256]
DEV, FORCE = "cuda", "--force" in sys.argv
T0 = time.time()
def log(s): print(f"[{time.time() - T0:7.0f}s] {s}", flush=True)
def u8bin(path):   # the range read keeps the 10^9-row header: rows = what the file holds
    n, d = np.fromfile(path, np.uint32, 2); n = min(int(n), (os.path.getsize(path) - 8) // int(d)); return np.memmap(path, np.uint8, "r", 8, (n, int(d)))
def fbin(path):
    n, d = np.fromfile(path, np.uint32, 2); return np.memmap(path, np.float32, "r", 8, (int(n), int(d)))
def hd(key): return f"data/hrnn/{key}"
def tab_path(key): return f"data/cache/rd_{key}_knn257.npy"
def base_u8(key): return u8bin(f"{RAW}/base.10M.u8bin")[:NROWS[key]]


def cmd_raw():
    f, g, q = f"{RAW}/base.10M.u8bin", f"{RAW}/head2.bin", f"{RAW}/query.public.10K.u8bin"
    h1, h2, hq = np.fromfile(f, np.uint32, 2), np.fromfile(g, np.uint32, 2), np.fromfile(q, np.uint32, 2)
    X, R0 = u8bin(f), np.fromfile(g, np.uint8)[8:]
    res = dict(header_range=h1.tolist(), header_second_read=h2.tolist(), header_query=hq.tolist(), range_bytes=os.path.getsize(f),
               expected_range_bytes=8 + 10_000_000 * 128, query_bytes=os.path.getsize(q),
               row0_equal=bool(np.array_equal(X[0], R0)), row0=X[0].tolist(), last_row_nonzero=bool(X[10_000_000 - 1].any()))
    res["ok"] = bool(h1.tolist() == [1_000_000_000, 128] and h2.tolist() == h1.tolist() and hq.tolist() == [10000, 128]
                     and res["range_bytes"] == res["expected_range_bytes"] and res["query_bytes"] == 8 + 10000 * 128 and res["row0_equal"])
    json.dump(res, open("data/sift10m/raw_check.json", "w"), indent=1); log(json.dumps({k: v for k, v in res.items() if k != "row0"}))
    assert res["ok"]


def write_fbin(path, A, chunk=1 << 20):
    with open(path, "wb") as f:
        f.write(struct.pack("II", *A.shape))
        for a in range(0, len(A), chunk): np.ascontiguousarray(A[a:a + chunk], dtype=np.float32).tofile(f)
    log(f"{path}: {A.shape}")


def queries():
    Q = u8bin(f"{RAW}/query.public.10K.u8bin"); p = np.random.default_rng(2026).permutation(len(Q))   # as split_prep.py load_set("sift")
    ids = {"tune": p[:5000], "test": p[5000:]}
    return {h: np.ascontiguousarray(Q[i]) for h, i in ids.items()}, ids


def cmd_files(key):
    d = hd(key); os.makedirs(d, exist_ok=True)
    if FORCE or not os.path.exists(f"{d}/base.fbin"): write_fbin(f"{d}/base.fbin", base_u8(key))
    if not FORCE and all(os.path.exists(f"{d}/query_{h}.fbin") for h in ("tune", "test")): return   # on the node only the base is rebuilt
    Q, ids = queries()
    for h in ("tune", "test"): write_fbin(f"{d}/query_{h}.fbin", Q[h]); np.save(f"{d}/qid_{h}.npy", ids[h])


def gpu_base(key):
    X = base_u8(key); Xg = torch.empty(X.shape, dtype=torch.uint8, device=DEV)
    for a in range(0, len(X), 1 << 20): Xg[a:a + (1 << 20)] = torch.from_numpy(np.ascontiguousarray(X[a:a + (1 << 20)])).to(DEV)
    sq = torch.cat([(Xg[a:a + (1 << 20)].float() ** 2).sum(1) for a in range(0, len(X), 1 << 20)])
    return Xg, sq


@torch.no_grad()
def cmd_table(key, QB=int(os.environ.get("QB", 4096)), CB=int(os.environ.get("CB", 131072))):
    """Exact float64 K=257 table (self excluded by index) and the ids of the first 256 (ties by id), tiled float32 GEMM + top-k merge."""
    n = NROWS[key]; f, fI, fdone = tab_path(key), f"data/cache/rd_{key}_knnI256.i32", f"data/cache/rd_{key}_knn257.done"
    start = int(open(fdone).read()) if os.path.exists(fdone) and not FORCE else 0
    if start >= n: return
    torch.backends.cuda.matmul.allow_tf32 = False
    if start == 0:
        T = np.lib.format.open_memmap(f, "w+", np.float64, (n, KT)); I = np.memmap(fI, np.int32, "w+", shape=(n, 256))
    else:
        T = np.load(f, mmap_mode="r+"); I = np.memmap(fI, np.int32, "r+", shape=(n, 256))
    Xg, sq = gpu_base(key); log(f"{key}: n={n}, start row {start}, QB {QB} CB {CB}, GPU {torch.cuda.memory_allocated() / 1e9:.2f} GB")
    t1 = time.time()
    for a in range(start, n, QB):
        e = min(a + QB, n); m = e - a; Q = Xg[a:e].float(); qn = sq[a:e]
        bv = torch.full((m, KT), float("inf"), device=DEV); bi = torch.full((m, KT), -1, dtype=torch.int64, device=DEV)
        for b in range(0, n, CB):
            g = min(b + CB, n)
            G = torch.addmm(sq[None, b:g], Q, Xg[b:g].float().T, alpha=-2.0).add_(qn[:, None])
            lo, hi = max(a, b), min(e, g)
            if lo < hi: r = torch.arange(lo, hi, device=DEV); G[r - a, r - b] = float("inf")
            v, i = torch.topk(G, KT, dim=1, largest=False, sorted=False); del G
            V = torch.cat([bv, v], 1); J = torch.cat([bi, i + b], 1)
            bv, j = torch.topk(V, KT, dim=1, largest=False, sorted=False); bi = torch.gather(J, 1, j)
        o = torch.argsort(bi, 1); bv, bi = torch.gather(bv, 1, o), torch.gather(bi, 1, o)
        o = torch.sort(bv, dim=1, stable=True).indices; bv, bi = torch.gather(bv, 1, o), torch.gather(bi, 1, o)
        assert float(bv.min()) >= 0 and bool((bv == bv.round()).all())
        T[a:e] = bv.double().sqrt().cpu().numpy(); I[a:e] = bi[:, :256].int().cpu().numpy()
        if (a // QB) % 25 == 24 or e == n:
            T.flush(); I.flush(); open(fdone, "w").write(str(e))
            el = time.time() - t1; log(f"{key} table {e}/{n} rows, {el:.0f}s this run, ETA {el / (e - start) * (n - e):.0f}s")
    T.flush(); I.flush(); open(fdone, "w").write(str(n))
    log(f"{f} ({n}, {KT}) float64, {fI}: median r_10 {np.median(T[::97, 9]):.4f}, r_1 = 0 rows {int((T[:, 0] == 0).sum())}")


@torch.no_grad()
def cmd_checktable(key, npts=1000):
    """Acceptance: 1,000 random base points against float64 brute force (expansion in float64, exact for integer data,
    independent of the float32 path): table values equal, ids of the table at the brute-force distances, id recall with ties."""
    n = NROWS[key]; T = np.load(tab_path(key), mmap_mode="r"); I = np.fromfile(f"data/cache/rd_{key}_knnI256.i32", np.int32).reshape(n, 256) if n <= 2_000_000 else np.memmap(f"data/cache/rd_{key}_knnI256.i32", np.int32, "r", shape=(n, 256))
    sel = np.sort(np.random.default_rng(0).choice(n, npts, replace=False)); X = base_u8(key)
    P = torch.from_numpy(np.ascontiguousarray(X[sel])).to(DEV).double(); pn = (P * P).sum(1)
    bv = torch.full((npts, KT), float("inf"), device=DEV, dtype=torch.float64); bi = torch.full((npts, KT), -1, dtype=torch.int64, device=DEV)
    sel_t = torch.from_numpy(sel).to(DEV); d2_ids = torch.zeros((npts, 256), dtype=torch.float64, device=DEV)
    It = torch.from_numpy(np.ascontiguousarray(I[sel]).astype(np.int64)).to(DEV)
    for b in range(0, n, 1 << 18):
        g = min(b + (1 << 18), n); C = torch.from_numpy(np.ascontiguousarray(X[b:g])).to(DEV).double()
        G = pn[:, None] - 2.0 * (P @ C.T) + (C * C).sum(1)[None, :]
        m = (sel_t >= b) & (sel_t < g); G[m.nonzero()[:, 0], sel_t[m] - b] = float("inf")
        mm = (It >= b) & (It < g); r, c = mm.nonzero(as_tuple=True); d2_ids[r, c] = G[r, It[r, c] - b]
        v, i = torch.topk(G, KT, dim=1, largest=False); V = torch.cat([bv, v], 1); J = torch.cat([bi, i + b], 1)
        bv, j = torch.topk(V, KT, dim=1, largest=False); bi = torch.gather(J, 1, j)
    bv = torch.sort(bv, 1).values.cpu().numpy(); Tb = np.sqrt(bv); Ts = np.asarray(T[sel])
    d2_ids = d2_ids.cpu().numpy()
    # id recall with ties: an id counts if its true d2 <= the true 256-th d2 and ids are distinct
    ok_ids = (d2_ids <= bv[:, 255:256]); distinct = all(len(np.unique(I[s])) == 256 for s in sel) and bool((I[sel] != sel[:, None]).all())
    res = dict(key=key, npts=npts, table_equal=bool(np.array_equal(Ts, Tb)), max_abs_diff=float(np.abs(Ts - Tb).max()),
               ids_d2_equal_table=bool(np.array_equal(np.sqrt(d2_ids), Ts[:, :256])), id_recall_ties=float(ok_ids.mean()), ids_distinct_noself=bool(distinct),
               rows_sorted=bool((np.diff(Ts, 1) >= 0).all()), r1_zero_rows=int((Ts[:, 0] == 0).sum()))
    res["ok"] = res["table_equal"] and res["ids_d2_equal_table"] and res["id_recall_ties"] == 1.0 and distinct
    json.dump(res, open(f"data/sift10m/checktable_{key}.json", "w"), indent=1); log(json.dumps(res))


@torch.no_grad()
def cmd_truth(key, QC=1024, BC=1 << 18):
    """rknn_gt_{tune,test}_k{10,100,256}.bin (split_prep.write_gt), member iff d2 <= r_k^2 on the integer d2; nearest-base d2 per query."""
    from split_prep import write_gt
    d = hd(key); n = NROWS[key]; Qs, _ = queries(); T = np.load(tab_path(key), mmap_mode="r")
    todo = [h for h in ("tune", "test") if FORCE or not all(os.path.exists(f"{d}/rknn_gt_{h}_k{k}.bin") for k in KS_T)]
    if not todo: return
    thr = {k: torch.from_numpy(np.floor(np.asarray(T[:, k - 1], np.float64) ** 2).astype(np.float32)).to(DEV) for k in KS_T}
    assert all(float(t.max()) < 2 ** 24 for t in thr.values())
    Xg, sq = gpu_base(key); near = {}
    for h in todo:
        Q = torch.from_numpy(Qs[h]).to(DEV).float(); qn = (Q * Q).sum(1); out = {k: [] for k in KS_T}; best = torch.full((len(Q),), float("inf"), device=DEV)
        for a in range(0, len(Q), QC):
            for b in range(0, n, BC):
                g = min(b + BC, n); G = torch.addmm(sq[None, b:g], Q[a:a + QC], Xg[b:g].float().T, alpha=-2.0).add_(qn[a:a + QC, None])
                best[a:a + QC] = torch.minimum(best[a:a + QC], G.min(1).values)
                for k in KS_T:
                    qi, xj = torch.where(G <= thr[k][None, b:g])
                    out[k].append(((qi + a).cpu().numpy(), (xj + b).cpu().numpy(), G[qi, xj].cpu().numpy()))
        for k in KS_T: write_gt(f"{d}/rknn_gt_{h}_k{k}.bin", len(Q), *(np.concatenate(z) for z in zip(*out[k])))
        near[h] = best.cpu().numpy(); np.save(f"data/sift10m/nearest_d2_{key}_{h}.npy", near[h])
        log(f"{h}: nearest base d2 min {near[h].min():.0f} median {np.median(near[h]):.0f}, queries equal to a base row {(near[h] == 0).sum()}")


@torch.no_grad()
def cmd_checktruth(key, nb=20):
    """20 random queries per half against direct float64 differences (split_prep.cmd_check semantics); answer sizes;
    tune / test equal rows; queries equal to base rows."""
    from split_prep import read_gt
    d = hd(key); n = NROWS[key]; Qs, ids = queries(); T = np.load(tab_path(key), mmap_mode="r"); X = base_u8(key)
    gts = {(h, k): read_gt(f"{d}/rknn_gt_{h}_k{k}.bin") for h in Qs for k in KS_T}
    res = dict(key=key, n=n, sizes={h: {k: [float(np.diff(gts[h, k][0]).mean()), float(np.percentile(np.diff(gts[h, k][0]), 90))] for k in KS_T} for h in Qs})
    res["size_dev"] = {k: abs(res["sizes"]["tune"][k][0] / res["sizes"]["test"][k][0] - 1) for k in KS_T}; res["size_ok"] = bool(max(res["size_dev"].values()) <= 0.2)
    v = lambda A: {bytes(r) for r in A}
    res["tune_test_equal_rows"] = len(v(Qs["tune"]) & v(Qs["test"])); res["dup_within"] = {h: len(Qs[h]) - len(v(Qs[h])) for h in Qs}
    res["ids_overlap"] = int(len(np.intersect1d(ids["tune"], ids["test"])))
    for h in Qs:
        f = f"data/sift10m/nearest_d2_{key}_{h}.npy"
        if os.path.exists(f): nd = np.load(f); res[f"nearest_{h}"] = dict(equal_base_rows=int((nd == 0).sum()), min=float(np.sqrt(nd.min())), p50=float(np.sqrt(np.median(nd))))
    Xg = torch.empty(X.shape, dtype=torch.uint8, device=DEV)
    for a in range(0, n, 1 << 20): Xg[a:a + (1 << 20)] = torch.from_numpy(np.ascontiguousarray(X[a:a + (1 << 20)])).to(DEV)
    r2 = {k: torch.from_numpy(np.asarray(T[:, k - 1], np.float64) ** 2).to(DEV) for k in KS_T}; res["brute"] = {}
    for h in Qs:
        sel = np.random.default_rng(0).choice(len(Qs[h]), nb, replace=False); nm = 0; bad = []
        for qi in sel:
            q = torch.from_numpy(Qs[h][qi].astype(np.float64)).to(DEV)
            d2 = torch.cat([((Xg[b:b + (1 << 20)].double() - q) ** 2).sum(1) for b in range(0, n, 1 << 20)])
            for k in KS_T:
                j = torch.where(d2 <= r2[k])[0]; dj = d2[j].float().cpu().numpy(); j = j.cpu().numpy(); o = np.lexsort((j, dj))
                off, fi, fd = gts[h, k]; a, e = off[qi], off[qi + 1]
                if np.array_equal(j[o], fi[a:e]) and np.array_equal(dj[o], fd[a:e]): nm += 1
                else: bad.append(dict(q=int(qi), k=k, n_brute=len(j), n_file=int(e - a)))
        res["brute"][h] = dict(units=nb * len(KS_T), exact=nm, mismatch=bad)
    res["ok"] = all(res["brute"][h]["exact"] == nb * len(KS_T) for h in Qs) and res["ids_overlap"] == 0
    json.dump(res, open(f"data/sift10m/checktruth_{key}.json", "w"), indent=1); log(json.dumps(res))


def exec_patched(path, reps, glb):
    src = open(path).read()
    for a, b in reps:
        assert src.count(a) == 1, (path, a); src = src.replace(a, b)
    exec(compile(src, path, "exec"), glb)


BT_DOC = 'def base_table(ds):\n    """K=256 float64 table in the runner\'s row order."""\n'
BT_NEW = BT_DOC + '    if ds.startswith("sift10m"): return np.load(f"data/cache/rd_{ds}_knn257.npy", mmap_mode="r")   # AG-9 big_prep.py\n'


def cmd_code(key):
    """codepack.py <key> c2m48 --pack, unchanged except: base_table serves the sift10m keys; floored() and lid_mle run in row
    chunks (same values; the whole-array temporaries need 3 x 20 GB at n = 10^7)."""
    if os.path.exists(f"data/cache/code_{key}.npz") and not FORCE:
        z = np.load(f"data/cache/code_{key}.npz")
        if "c2m48_blk_P1_KH64_drop" in z: log(f"code_{key}.npz has the packed c2m48 rows, skipped"); return
    reps = [(BT_DOC, BT_NEW),
            ("    return np.maximum(np.asarray(Tab[:, :K]), fl), fl",
             "    out = np.empty((len(Tab), K))\n    for i in range(0, len(Tab), 1 << 19): np.maximum(np.asarray(Tab[i:i + (1 << 19), :K]), fl, out=out[i:i + (1 << 19)])\n    return out, fl"),
            ("m = np.clip(lid_mle(Tn), 2, 100)", "m = np.clip(np.concatenate([lid_mle(Tn[i:i + (1 << 19)]) for i in range(0, n, 1 << 19)]), 2, 100)")]
    sys.argv = ["rankdomain/codepack.py", key, "c2m48", "--pack"]
    exec_patched("rankdomain/codepack.py", reps, {"__name__": "__main__", "__file__": "rankdomain/codepack.py"})


def patch_codepack():
    import codepack
    def bt(ds, _orig=codepack.base_table):
        return np.load(tab_path(ds), mmap_mode="r") if ds.startswith("sift10m") else _orig(ds)
    codepack.base_table = bt
    return codepack


def cmd_heldout(key):
    """code_heldout.py <key> --name=c2m48 at k {10, 100, 256} on the test half (all 5,000 queries, NQ env to cut), with base_table /
    load_base / DIR for the sift10m keys and the JSON in data/sift10m/ (code_heldout_<key>_k48.json). Distances as code_heldout.py (float64)."""
    patch_codepack(); import code_heldout as ch
    nq = int(os.environ.get("NQ", 5000))
    ch.base_table = patch_codepack().base_table; ch.DIR[key] = key
    ch.load_base = lambda ds: fbin(f"{hd(ds)}/base.fbin")
    ch.load_test_queries = lambda ds: (np.ascontiguousarray(fbin(f"{hd(ds)}/query_test.fbin")[:nq]), f"{hd(ds)}/query_test.fbin first {nq} rows (test half)")
    src_out = 'out = f"rankdomain/out/code_heldout_{ds}{suffix}.json"'
    import inspect; src = inspect.getsource(ch.run); assert src.count(src_out) == 1
    src = src.replace(src_out, 'out = f"data/sift10m/code_heldout_{ds}{suffix}' + ('_nq' + str(nq) if nq != 5000 else '') + '.json"')
    g = ch.__dict__; exec(compile(src, "code_heldout.run (patched out path)", "exec"), g)
    tsrc = inspect.getsource(ch.table).replace('f = f"rankdomain/out/code_heldout_{ds}{suffix}.json"', 'f = f"data/sift10m/code_heldout_{ds}{suffix}' + ('_nq' + str(nq) if nq != 5000 else '') + '.json"')
    exec(compile(tsrc, "code_heldout.table (patched path)", "exec"), g)
    g["run"](key, [], FORCE, KS_T, "c2m48")


def cmd_edges(key, stem=None):
    """pd_lists.py's CSR lists rd_<key>_pdc100_W64 (same order: y, then d(y,x)^2 - r_kpd(x)^2, then x, then rank) without its global
    lexsort over n * k_pd entries: entries partitioned by y into buckets of 10^5 ids in row-major order (stable), then a stable sort of
    the integer key (y, d2 - d2_kpd) per bucket. Byte-identical to pd_lists.py on the 10^6-row smoke."""
    n = NROWS[key]; f = stem or f"data/cache/rd_{key}_pdc{KPD}_W{W}"
    if os.path.exists(f + ".off") and not FORCE: return
    I = np.memmap(f"data/cache/rd_{key}_knnI256.i32", np.int32, "r", shape=(n, 256)); T = np.load(tab_path(key), mmap_mode="r")
    RC, BW = 1 << 19, 100_000; nb = (n + BW - 1) // BW; parts = [[] for _ in range(nb)]; cnt = np.zeros(n, np.int64)
    for a in range(0, n, RC):   # d2 as float32-exact integers (rint of the float64 r^2), key d2 - d2_kpd in [-2^23, 0]
        D2 = np.rint(np.asarray(T[a:a + RC, :KPD], np.float64) ** 2).astype(np.int64); kk = (D2 - D2[:, KPD - 1:KPD] + (1 << 23)).ravel()
        y = np.ascontiguousarray(I[a:a + RC, :KPD]).ravel(); x = np.repeat(np.arange(a, a + len(D2), dtype=np.int32), KPD)
        cnt += np.bincount(y, minlength=n); bk = (y // BW).astype(np.int16); o = np.argsort(bk, kind="stable"); cut = np.searchsorted(bk[o], np.arange(nb + 1))
        y, x, kk = y[o], x[o], kk[o]
        for j in range(nb): parts[j].append((y[cut[j]:cut[j + 1]], x[cut[j]:cut[j + 1]], kk[cut[j]:cut[j + 1]].astype(np.int32)))
    log(f"edges: {n * KPD} entries partitioned into {nb} buckets")
    c = np.minimum(cnt, W); off = np.concatenate([[0], np.cumsum(c)]).astype(np.int64); off.tofile(f + ".off")
    with open(f + ".i32", "wb") as fo:
        for j in range(nb):
            lo = j * BW; y, x, kk = (np.concatenate(z) for z in zip(*parts[j])); parts[j] = None
            o = np.argsort(((y - lo).astype(np.int64) << 24) | kk.astype(np.int64), kind="stable"); y, x = y[o], x[o]
            pos = np.arange(len(y)) - np.searchsorted(y, np.arange(lo, min(lo + BW, n)))[y - lo]
            x[pos < W].astype(np.int32).tofile(fo)
    ids = np.fromfile(f + ".i32", np.int32); assert len(ids) == off[-1]
    log(f"{f}: {len(ids)} entries, {4 * len(ids) / n + 8:.1f} B/pt; reverse list length mean {cnt.mean():.1f} p50 {np.median(cnt):.0f} p90 {np.percentile(cnt, 90):.0f} "
        f"p99 {np.percentile(cnt, 99):.0f} max {cnt.max()}, empty {(cnt == 0).mean():.4f}, truncated at W {(cnt > W).mean():.4f}")


def cmd_d2cache(key):
    """Smoke: rd_<key>_knnD2_256.f32 (float32 d2 of the table, exact integers) so pd_lists.py runs from the cache for the edge check."""
    n = NROWS[key]; T = np.load(tab_path(key), mmap_mode="r"); f = f"data/cache/rd_{key}_knnD2_256.f32"
    if os.path.exists(f) and not FORCE: return
    with open(f, "wb") as fo:
        for a in range(0, n, 1 << 18): np.rint(np.asarray(T[a:a + (1 << 18), :256], np.float64) ** 2).astype(np.float32).tofile(fo)
    log(f)


def cmd_export(key):
    """arc_export.py sift10m 10,100,256 data/sift10m/arcin_<key> --fmt P1 --kh 64 --drop --kref 100 with DEC=c2m48 (the job's variant),
    unchanged except base_table and the base check for the sift10m keys (data/hrnn/<key>/base.fbin is the runner's X)."""
    out = f"data/sift10m/arcin_{key}"
    if os.path.exists(f"{out}/meta.json") and not FORCE: log(f"{out} exists, skipped"); return
    patch_codepack(); os.environ["DEC"] = "c2m48"; os.environ["KREF"] = "100"
    sys.argv = ["rankdomain/arc_export.py", key, "10,100,256", out, "--fmt", "P1", "--kh", "64", "--drop", "--kref", "100"]
    exec_patched("rankdomain/arc_export.py", [('if DS.endswith("_holdout2") or DS == "dbpedia_holdout":', 'if DS.endswith("_holdout2") or DS == "dbpedia_holdout" or DS.startswith("sift10m"):')],
                 {"__name__": "__main__", "__file__": "rankdomain/arc_export.py"})


def cmd_manifest(key):
    """data/sift10m/manifest_<key>.md5 (md5sum -c format) over the job's inputs: base.fbin (rebuilt on the node from the range read),
    the range read, queries, qids, truth, edges, the arc export."""
    import glob, hashlib
    fs = [f"{hd(key)}/base.fbin", f"{RAW}/base.10M.u8bin"] + [f"{hd(key)}/{f}" for f in ("query_tune.fbin", "query_test.fbin", "qid_tune.npy", "qid_test.npy")]
    fs += [f"{hd(key)}/rknn_gt_{h}_k{k}.bin" for h in ("tune", "test") for k in KS_T] + [f"data/cache/rd_{key}_pdc{KPD}_W{W}.{x}" for x in ("off", "i32")]
    fs += sorted(p.replace("\\", "/") for p in glob.glob(f"data/sift10m/arcin_{key}/*"))
    with open(f"data/sift10m/manifest_{key}.md5", "w", newline="\n") as fo:
        tot = 0
        for p in fs:
            h = hashlib.md5()
            with open(p, "rb") as g:
                for blk in iter(lambda: g.read(1 << 24), b""): h.update(blk)
            fo.write(f"{h.hexdigest()}  {p}\n"); tot += os.path.getsize(p); log(f"{h.hexdigest()}  {os.path.getsize(p)}  {p}")
    log(f"data/sift10m/manifest_{key}.md5: {len(fs)} files, {tot / 1e9:.2f} GB")


def cmd_arcincheck(d, code, variant, kref, ks):
    """Cluster driver (ARCIN_FROM): a shipped export holds the job's code variant, every KREF arc and every KS column."""
    c = json.load(open(f"{d}/meta.json"))["code"]
    assert c["name"] == code and c["variant"] == variant, (c, code, variant)
    miss = [f for f in [f"extra_arc_kref{K}_dec.bin" for K in kref.split(",")] + [f"col_k{k}.bin" for k in ks.split(",")] + [f"code_{code}_{x}.bin" for x in ("blk", "hi", "ks", "cls", "cen", "eta", "bits")]
            if not os.path.exists(f"{d}/{f}")]
    assert not miss, miss
    print(f"pre-built export {d}: {c}", flush=True)


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if a[0] == "raw": cmd_raw()
    elif a[0] == "arcincheck": cmd_arcincheck(*a[1:])
    else:
        assert a[1] in NROWS, a[1]
        globals()[f"cmd_{a[0]}"](*a[1:])
    log("done")
