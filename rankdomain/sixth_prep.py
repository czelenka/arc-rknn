# Sixth set, DBpedia 1M OpenAI ada-002 (1536-d), Qdrant's benchmark tarball (vector-db-benchmark key
# dbpedia-openai-1M-1536-angular; the venv has no parquet reader for the HF shards). Held-out protocol of split_prep.py's
# re-split keys: test = rng(1) draw of 1,000 rows, tune = rng(2026) draw of 1,000 from the rest, base = the other 973,000 (tarball
# holds 975,000 of the 1M rows).
# Same math as split_prep.py (float64 expansion on the GPU, member iff d2 <= r_k^2), but the base streams from host memory in
# blocks so the GPU stays under 8 GB (1M x 1536 is 6.1 GB in float32, 12.3 GB in float64).
# Run with python -I (reads downloaded files):
#   python -I rankdomain/sixth_prep.py extract|queries|table|lid|truth|check|pdc|cap|manifest [--force]
import sys, os, json, time, tarfile, hashlib, glob, subprocess, numpy as np, torch
sys.path.insert(0, "rankdomain")
import split_prep as sp
from split_prep import write_fbin, write_gt, read_gt, KS, KT

KEY, SRC = "dbpedia_holdout", "data/dbpedia"
D, C = f"data/hrnn/{KEY}", f"data/cache/rd_{KEY}"
URL = "https://storage.googleapis.com/ann-filtered-benchmark/datasets/dbpedia_openai_1M.tgz"
DEV, FORCE = "cuda", "--force" in sys.argv
sp.DIR["dbpedia"] = KEY; sp.RESPLIT.add("dbpedia")     # lets split_prep.cmd_pdc / table() serve this key
T0 = time.time()
def log(s): print(f"[{time.time() - T0:6.0f}s] {s}", flush=True)


def fbin(path):
    n, d = np.fromfile(path, np.uint32, 2); return np.memmap(path, np.float32, "r", 8, (int(n), int(d)))


def source():
    f = glob.glob(f"{SRC}/**/*.npy", recursive=True); assert len(f) == 1, f
    return np.load(f[0], mmap_mode="r", allow_pickle=False)


def blocks(X, B=65536):
    """(start, float64 GPU block) over the rows of X, streamed from host memory."""
    for b in range(0, len(X), B):
        yield b, torch.from_numpy(np.ascontiguousarray(X[b:b + B])).to(DEV).double()


def cmd_extract():
    tf = tarfile.open(f"{SRC}/dbpedia_openai_1M.tgz", "r:gz"); info = []
    for m in tf:
        info.append((m.name, m.size, m.type.decode() if isinstance(m.type, bytes) else m.type))
        safe = m.isfile() and not os.path.isabs(m.name) and ".." not in m.name.split("/")
        if safe and m.name.endswith(".npy"):
            out = f"{SRC}/{os.path.basename(m.name)}"
            if FORCE or not os.path.exists(out):
                with tf.extractfile(m) as g, open(out, "wb") as h:
                    for blk in iter(lambda: g.read(1 << 24), b""): h.write(blk)
        log(f"member {info[-1]}")
    A = source(); nrm = np.linalg.norm(A[::100].astype(np.float64), axis=1)
    rep = {"url": URL, "members": info, "shape": list(A.shape), "dtype": str(A.dtype),
           "norm_every_100th": {"min": float(nrm.min()), "max": float(nrm.max()), "mean": float(nrm.mean())},
           "finite": bool(np.isfinite(A[::100]).all())}
    json.dump(rep, open(f"{SRC}/source_info.json", "w"), indent=1); log(json.dumps(rep))


def cmd_queries():
    os.makedirs(D, exist_ok=True)
    if not FORCE and all(os.path.exists(f"{D}/{f}") for f in ("query_tune.fbin", "query_test.fbin", "base.fbin")): return
    A = np.asarray(source(), np.float32); n = len(A)
    q1 = np.random.default_rng(1).choice(n, 1000, replace=False)
    keep = np.ones(n, bool); keep[q1] = False; rest = np.flatnonzero(keep)
    q2 = rest[np.random.default_rng(2026).choice(len(rest), 1000, replace=False)]; keep[q2] = False
    for h, i in (("tune", q2), ("test", q1)):
        write_fbin(f"{D}/query_{h}.fbin", A[i]); np.save(f"{D}/qid_{h}.npy", i)
    write_fbin(f"{D}/base.fbin", A[keep])


@torch.no_grad()
def cmd_table(QB=16384, SB=2048, BB=32768):
    """Exact float64 K=257 table (self excluded by index), kNN cache (ids, float32 d2) for 256, cols (as split_prep.cmd_table)."""
    f, fI, fD, fC = f"{C}_knn{KT}.npy", f"{C}_knnI256.i32", f"{C}_knnD2_256.f32", f"{C}_cols.npz"
    if not FORCE and all(map(os.path.exists, (f, fI, fD, fC))): return
    X = np.ascontiguousarray(fbin(f"{D}/base.fbin")); n = len(X)
    T = np.empty((n, KT)); I = np.empty((n, 256), np.int32); D2 = np.empty((n, 256), np.float32)
    sq = torch.cat([(B * B).sum(1) for _, B in blocks(X)])
    for a in range(0, n, QB):
        e = min(a + QB, n); Qd = torch.from_numpy(X[a:e]).to(DEV).double()
        V = torch.full((e - a, KT), float("inf"), device=DEV, dtype=torch.float64); J = torch.zeros((e - a, KT), dtype=torch.long, device=DEV)
        for b, Xb in blocks(X, BB):
            for s in range(0, e - a, SB):
                t = min(s + SB, e - a)
                G = (sq[a + s:a + t, None] + sq[None, b:b + len(Xb)] - 2.0 * (Qd[s:t] @ Xb.T)).clamp_(min=0.0)   # as scale._dist64
                r = torch.arange(a + s, a + t, device=DEV); m = (r >= b) & (r < b + len(Xb))
                G[torch.nonzero(m).squeeze(1), r[m] - b] = float("inf")
                v, i = torch.topk(G, min(KT, len(Xb)), dim=1, largest=False, sorted=False)
                v, o = torch.topk(torch.cat([V[s:t], v], 1), KT, dim=1, largest=False, sorted=True)
                J[s:t] = torch.gather(torch.cat([J[s:t], i + b], 1), 1, o); V[s:t] = v
        T[a:e] = V.sqrt().cpu().numpy(); I[a:e] = J[:, :256].cpu().numpy(); D2[a:e] = V[:, :256].float().cpu().numpy()
        log(f"{KEY} table {e}/{n}")
    np.save(f, T); I.tofile(fI); D2.tofile(fD)
    np.savez(fC, ks=np.array(KS), cols=np.ascontiguousarray(T[:, [k - 1 for k in KS]]))
    log(f"{f} {T.shape}, {fI}, {fD}, {fC}: median r_10 {np.median(T[:, 9]):.4f}, r_1 = 0 rows {int((T[:, 0] == 0).sum())}")


def lid_rows(r, K=256):
    return -1 / np.mean(np.log(r[:, :K - 1] / r[:, K - 1:K]), axis=1)


def cmd_lid():
    """Median per-point MLE LID at K=256 as readout.lid (100,000 rows rng(0), r_1 > 0) and over all rows; member-weighted
    LID (weights = membership counts over the test half) at k in {10, 100, 256} once truth exists."""
    T = np.load(f"{C}_knn{KT}.npy", mmap_mode="r"); n = len(T)
    idx = np.sort(np.random.default_rng(0).choice(n, min(n, 100000), replace=False)); r = np.asarray(T[idx, :256]); r = r[r[:, 0] > 0]
    res = {"lid_mle256_median_100k": float(np.median(lid_rows(r)))}
    R = np.asarray(T[:, :256]); ok = R[:, 0] > 0; m = np.full(n, np.nan); m[ok] = lid_rows(R[ok])
    res.update(lid_mle256_median_all=float(np.nanmedian(m)), lid_iqr=[float(np.nanpercentile(m, 25)), float(np.nanpercentile(m, 75))], zero_r1_rows=int((~ok).sum()),
               median_r={k: float(np.median(R[:, k - 1])) for k in (1, 10, 100, 256)})
    for h in ("test", "tune"):
        for k in (10, 100, 256):
            p = f"{D}/rknn_gt_{h}_k{k}.bin"
            if os.path.exists(p):
                w = np.bincount(read_gt(p)[1], minlength=n).astype(np.float64); w[~ok] = 0
                res[f"member_lid_{h}_k{k}"] = float((w[ok] * np.clip(m[ok], 1, 200)).sum() / w[ok].sum())
    json.dump(res, open(f"{D}/lid.json", "w"), indent=1); log(json.dumps(res))


@torch.no_grad()
def gt_pass(X, Q, r2, QC=1000):
    """split_prep.gt_pass with the base streamed from host memory (same float64 expansion and test)."""
    Qd = torch.from_numpy(np.ascontiguousarray(Q)).to(DEV).double(); qn = (Qd * Qd).sum(1)
    R = {k: torch.from_numpy(np.ascontiguousarray(v)).to(DEV) for k, v in r2.items()}; out = {k: [] for k in r2}
    for b, Xc in blocks(X):
        xn = (Xc * Xc).sum(1)
        for a in range(0, len(Q), QC):
            d2 = (qn[a:a + QC, None] - 2.0 * (Qd[a:a + QC] @ Xc.T) + xn[None, :]).clamp_(min=0)
            for k, r in R.items():
                qi, xj = torch.where(d2 <= r[None, b:b + len(Xc)])
                out[k].append(((qi + a).cpu().numpy(), (xj + b).cpu().numpy(), d2[qi, xj].float().cpu().numpy()))
    return {k: tuple(np.concatenate(z) for z in zip(*v)) for k, v in out.items()}


def cmd_truth():
    T = np.load(f"{C}_knn{KT}.npy", mmap_mode="r"); X = None
    for h in ("tune", "test"):
        ks = [k for k in KS if FORCE or not os.path.exists(f"{D}/rknn_gt_{h}_k{k}.bin")]
        if not ks: continue
        if X is None: X = np.ascontiguousarray(fbin(f"{D}/base.fbin")); assert len(T) == len(X)
        Q = np.asarray(fbin(f"{D}/query_{h}.fbin"))
        R = gt_pass(X, Q, {k: np.asarray(T[:, k - 1], np.float64) ** 2 for k in ks})
        for k in ks: write_gt(f"{D}/rknn_gt_{h}_k{k}.bin", len(Q), *R[k])


@torch.no_grad()
def cmd_check():
    """split_prep.cmd_check for this key: answer sizes, disjointness (ids and exact rows), nearest base distance, brute force."""
    X = np.ascontiguousarray(fbin(f"{D}/base.fbin")); T = np.load(f"{C}_knn{KT}.npy", mmap_mode="r"); n = len(X)
    Q = {h: np.asarray(fbin(f"{D}/query_{h}.fbin")) for h in ("tune", "test")}; ids = {h: np.load(f"{D}/qid_{h}.npy") for h in Q}
    res = {"set": "dbpedia", "dir": KEY, "n": n, "d": X.shape[1], "source_rows": int(len(source()))}
    gts = {(h, k): read_gt(f"{D}/rknn_gt_{h}_k{k}.bin") for h in Q for k in KS}
    res["sizes"] = {h: {k: [float(np.diff(gts[h, k][0]).mean()), float(np.percentile(np.diff(gts[h, k][0]), 90))] for k in (10, 100, 256)} for h in Q}
    res["size_dev"] = {k: abs(res["sizes"]["tune"][k][0] / res["sizes"]["test"][k][0] - 1) for k in (10, 100, 256)}
    res["size_ok"] = bool(max(res["size_dev"].values()) <= 0.2)
    v = lambda A: {bytes(r) for r in np.ascontiguousarray(A, np.float32)}
    res["dup_within"] = {h: len(Q[h]) - len(v(Q[h])) for h in Q}; res["tune_test_equal_rows"] = len(v(Q["tune"]) & v(Q["test"]))
    keep = np.ones(res["source_rows"], bool); keep[ids["tune"]] = False; keep[ids["test"]] = False
    res["ids_overlap"] = int(len(np.intersect1d(ids["tune"], ids["test"]))); res["base_is_rest"] = bool(keep.sum() == n)
    S = source(); res["query_rows_match_source"] = {h: bool(np.array_equal(Q[h], S[ids[h]])) for h in Q}
    kidx = np.flatnonzero(keep); res["base_rows_match_source"] = bool(all(np.array_equal(X[a:a + 100000], S[kidx[a:a + 100000]]) for a in (0, n - 100000)))
    res["base"] = {}
    for h in Q:
        Qd = torch.from_numpy(Q[h]).to(DEV).double(); qn = (Qd * Qd).sum(1); thr = 1e-9 * float(qn.max())
        best = torch.full((len(Q[h]),), float("inf"), device=DEV, dtype=torch.float64); arg = torch.zeros(len(Q[h]), dtype=torch.long, device=DEV); near = []
        for b, Xc in blocks(X):
            d2 = (qn[:, None] - 2.0 * (Qd @ Xc.T) + (Xc * Xc).sum(1)[None, :]).clamp_(min=0)
            mm, i = d2.min(1); u = mm < best; best[u] = mm[u]; arg[u] = i[u] + b
            qi, xj = torch.where(d2 <= thr); near += list(zip(qi.tolist(), (xj + b).tolist()))
        arg = arg.cpu().numpy(); dmin = np.sqrt(((X[arg].astype(np.float64) - Q[h].astype(np.float64)) ** 2).sum(1))
        eq = sum(np.array_equal(X[j], Q[h][i]) for i, j in near)
        res["base"][h] = {"equal_rows": int(eq), "near_pairs": len(near), "nearest_min": float(dmin.min()), "nearest_p50": float(np.median(dmin))}
    res["brute"] = {}
    r2 = {k: torch.from_numpy(np.asarray(T[:, k - 1], np.float64) ** 2).to(DEV) for k in KS}
    for h in Q:
        sel = np.random.default_rng(0).choice(len(Q[h]), 20, replace=False); bad = []; nm = 0
        qs = torch.from_numpy(Q[h][sel].astype(np.float64)).to(DEV)
        d2s = torch.cat([torch.stack([((Xc - q) ** 2).sum(1) for q in qs]) for _, Xc in blocks(X, 16384)], 1)   # direct differences
        for t, qi in enumerate(sel):
            d2 = d2s[t]
            for k in KS:
                j = torch.where(d2 <= r2[k])[0]; dj = d2[j].float().cpu().numpy(); j = j.cpu().numpy(); o = np.lexsort((j, dj))
                off, fi, fd = gts[h, k]; a, e = off[qi], off[qi + 1]
                if np.array_equal(j[o], fi[a:e]) and np.array_equal(dj[o], fd[a:e]): nm += 1; continue
                sd = np.setxor1d(j, fi[a:e]).astype(np.int64)
                bad.append({"q": int(qi), "k": k, "sym_diff": len(sd), "same_ids": bool(np.array_equal(np.sort(j), np.sort(fi[a:e]))),
                            "rel_margin": (d2[sd].cpu().numpy() / r2[k][sd].cpu().numpy() - 1).tolist()[:5] if len(sd) else []})
        res["brute"][h] = {"units": 20 * len(KS), "exact": nm, "mismatch": bad}
    json.dump(res, open(f"{D}/check_tune_test.json", "w"), indent=1); log(json.dumps(res))


def cmd_cap():
    for kp, W in ((256, 512), (100, 128)):
        subprocess.run([sys.executable, "-I", "rankdomain/edges_cap.py", f"{C}_pdc{kp}_W{W}", "16,32,64" + (",128" if W > 128 else "")]
                       + (["--force"] if FORCE else []), check=True)


SHIP = ["data/hrnn/{d}/query_tune.fbin", "data/hrnn/{d}/query_test.fbin", "data/hrnn/{d}/qid_tune.npy", "data/hrnn/{d}/qid_test.npy",
        "data/hrnn/{d}/rknn_gt_tune_k*.bin", "data/hrnn/{d}/rknn_gt_test_k*.bin", "data/hrnn/{d}/base.fbin", "data/cache/rd_{d}_cols.npz",
        "data/cache/rd_{d}_pdc256_W*.*", "data/cache/rd_{d}_pdc100_W*.*"]


def cmd_manifest():
    g = lambda p: sorted(q.replace("\\", "/") for q in glob.glob(p))
    own = g(f"{D}/*") + g(f"{C}_*") + g("data/cache/code_dbpedia_holdout*.npz")
    own = [p for p in own if not p.endswith(".log")]
    with open("data/hrnn/manifest_sixth.md5", "w") as f:
        f.write(f"# md5  bytes  path  (AG-12, P0.11; files produced by rankdomain/sixth_prep.py, edges_cap.py; source {URL})\n")
        for p in own:
            h = hashlib.md5()
            with open(p, "rb") as fh:
                for blk in iter(lambda: fh.read(1 << 24), b""): h.update(blk)
            f.write(f"{h.hexdigest()}  {os.path.getsize(p)}  {p}\n")
        ship = list(dict.fromkeys(q for p in SHIP for q in g(p.format(d=KEY)))); tot = sum(map(os.path.getsize, ship))
        f.write("# ship to cluster\n"); f.writelines(f"#   {os.path.getsize(q)}  {q}\n" for q in ship)
        f.write(f"# total to cluster: {len(ship)} files, {tot / 1e9:.2f} GB\n")
    log(f"data/hrnn/manifest_sixth.md5: {len(own)} files, ship {len(ship)} files {tot / 1e9:.2f} GB")


if __name__ == "__main__":
    for c in [x for x in sys.argv[1:] if x != "--force"]:
        if c == "pdc": sp.cmd_pdc("dbpedia", "256:512,100:128")
        else: globals()[f"cmd_{c}"]()
