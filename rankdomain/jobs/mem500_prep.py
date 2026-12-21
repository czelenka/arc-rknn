# K = 512 tables of T2I, Msong and DBpedia for the code to k_max 500 (c2m48k500), so that the memory of the
# k_max 500 index can be measured on all six sets (rankdomain/jobs/mem500.sh). Runs on a GPU; base = data/hrnn/<key>/base.fbin.
# Same math as the K = 257 tables these sets have: split_prep.cmd_table (t2i, msong: float64 base on the GPU, 64-row chunks) and
# sixth_prep.cmd_table (dbpedia: base streamed in blocks); self excluded by index, top K on d2, then sqrt. The matmul shapes are
# those of the K = 257 runs, so columns 1..257 can be compared bitwise with data/cache/rd_<key>_knn257.npy.
# Run from the repo root with python -I:
#   python -I rankdomain/jobs/mem500_prep.py spot  t2i|msong|dbpedia   first 2,048 rows against the K = 257 table (bitwise), peak GPU
#   python -I rankdomain/jobs/mem500_prep.py table t2i|msong|dbpedia   -> data/cache/rd_<key>_knn512.npy (existing file: skipped), then check
#   python -I rankdomain/jobs/mem500_prep.py check <set>               columns 1..257 of the K = 512 table against the K = 257 table
#   python -I rankdomain/jobs/mem500_prep.py keys  <set> <out.json> [<before.json>]   md5 of every array of code_<key>.npz; with a second
#                                                                      file: the keys of that file must be unchanged
#   python -I rankdomain/jobs/mem500_prep.py code  <set>               after `KTAB=512 python -I rankdomain/codepack.py <key> c2m48k500 --pack`:
#                                                                      classes from the K = 512 table = npz, rows of P1_KH64_drop decode to the table
import sys, os, json, time, hashlib, numpy as np
sys.path.insert(0, "rankdomain")

KEY = {"t2i": "t2i_holdout2", "msong": "msong_holdout2", "dbpedia": "dbpedia_holdout"}
BLOCKED = {"dbpedia"}   # sixth_prep.cmd_table's streaming (the float64 base is 12 GB)
KT, DEV = 512, "cuda"
T0 = time.time()
def log(s): print(f"[{time.time() - T0:6.0f}s] {s}", flush=True)


def base(s):
    f = f"data/hrnn/{KEY[s]}/base.fbin"; n, d = np.fromfile(f, np.uint32, 2)
    return np.ascontiguousarray(np.memmap(f, np.float32, "r", 8, (int(n), int(d))))


def table_dense(X, rows=None):
    """split_prep.cmd_table with KT columns, values only. rows: the first `rows` rows (a multiple of 64)."""
    import torch
    with torch.no_grad():
        Xt = torch.from_numpy(X).to(DEV).double(); sq = (Xt * Xt).sum(1); n = len(X); m = n if rows is None else rows
        T = np.empty((m, KT))
        for a in range(0, m, 64):
            e = min(a + 64, m)
            G = ((Xt[a:e] * Xt[a:e]).sum(1, keepdim=True) + sq[None, :] - 2.0 * (Xt[a:e] @ Xt.T)).clamp_(min=0.0)
            G[torch.arange(e - a), torch.arange(a, e)] = float("inf")
            T[a:e] = torch.topk(G, KT, dim=1, largest=False, sorted=True).values.sqrt().cpu().numpy()
            if a // 64 % 2000 == 0: log(f"  row {e}/{m}")
    return T


def table_blocked(X, rows=None, QB=16384, SB=2048, BB=32768):
    """sixth_prep.cmd_table with KT columns, values only (same block sizes, so the same matmul shapes)."""
    import torch
    with torch.no_grad():
        n = len(X); m = n if rows is None else rows; T = np.empty((m, KT))
        blocks = lambda B: ((b, torch.from_numpy(X[b:b + B]).to(DEV).double()) for b in range(0, n, B))
        sq = torch.cat([(B * B).sum(1) for _, B in blocks(65536)])
        for a in range(0, m, QB):
            e = min(a + QB, m); Qd = torch.from_numpy(X[a:e]).to(DEV).double()
            V = torch.full((e - a, KT), float("inf"), device=DEV, dtype=torch.float64)
            for b, Xb in blocks(BB):
                for s in range(0, e - a, SB):
                    t = min(s + SB, e - a)
                    G = (sq[a + s:a + t, None] + sq[None, b:b + len(Xb)] - 2.0 * (Qd[s:t] @ Xb.T)).clamp_(min=0.0)
                    r = torch.arange(a + s, a + t, device=DEV); mk = (r >= b) & (r < b + len(Xb))
                    G[torch.nonzero(mk).squeeze(1), r[mk] - b] = float("inf")
                    v = torch.topk(G, min(KT, len(Xb)), dim=1, largest=False, sorted=False).values
                    V[s:t] = torch.topk(torch.cat([V[s:t], v], 1), KT, dim=1, largest=False, sorted=True).values
            T[a:e] = V.sqrt().cpu().numpy(); log(f"  row {e}/{m}")
    return T


def make(s, rows=None):
    import torch
    X = base(s); log(f"{s}: base {X.shape}")
    T = (table_blocked if s in BLOCKED else table_dense)(X, rows)
    log(f"{s}: {T.shape} done, peak GPU {torch.cuda.max_memory_allocated() / 1e9:.2f} GB allocated / {torch.cuda.max_memory_reserved() / 1e9:.2f} GB reserved")
    return T


def compare(s, T):
    """Columns 1..257 of T (first len(T) rows) against the K = 257 table, bitwise."""
    old = np.load(f"data/cache/rd_{KEY[s]}_knn257.npy", mmap_mode="r"); m = len(T); ne = 0; mx = 0.0
    for a in range(0, m, 100000):
        A = np.asarray(T[a:a + 100000, :257]); B = np.asarray(old[a:min(a + 100000, m)]); d = A != B; ne += int(d.sum())
        if d.any(): mx = max(mx, float(np.abs(A[d] / B[d] - 1).max()))
    mono = all(bool((np.diff(np.asarray(T[a:a + 100000]), axis=1) >= 0).all()) for a in range(0, m, 100000))
    log(f"{s}: columns 1..257, {m} rows, against rd_{KEY[s]}_knn257.npy: {ne} of {m * 257} entries differ"
        + (f", max rel diff {mx:.3e}" if ne else " (bitwise equal)") + f"; rows non-decreasing over the {T.shape[1]} columns: {mono}")
    return ne


def cmd_spot(s): compare(s, make(s, 2048))


def cmd_table(s):
    f = f"data/cache/rd_{KEY[s]}_knn{KT}.npy"
    if os.path.exists(f): log(f"{f} exists, skipped"); return cmd_check(s)
    T = make(s); assert len(T) == len(np.load(f"data/cache/rd_{KEY[s]}_knn257.npy", mmap_mode="r"))
    np.save(f + ".tmp.npy", T); os.replace(f + ".tmp.npy", f); log(f"{f}: {T.shape}, {os.path.getsize(f)} B")
    compare(s, T)


def cmd_check(s): compare(s, np.load(f"data/cache/rd_{KEY[s]}_knn{KT}.npy", mmap_mode="r"))


def cmd_keys(s, out, before=None):
    z = np.load(f"data/cache/code_{KEY[s]}.npz"); h = {k: hashlib.md5(np.ascontiguousarray(z[k]).tobytes()).hexdigest() for k in z.files}
    json.dump(h, open(out, "w"), indent=0); log(f"{s}: {len(h)} keys -> {out}")
    if before:
        b = json.load(open(before)); ch = [k for k in b if h.get(k) != b[k]]
        log(f"{s}: {len(b)} keys before, {len(ch)} changed or missing {ch}; new keys {sorted(set(h) - set(b))}")
        assert not ch


def cmd_code(s, name="c2m48k500", variant="P1_KH64_drop"):
    import codepack as cp
    from codec import lid_mle, m_classes
    Tab = np.load(f"data/cache/rd_{KEY[s]}_knn{KT}.npy", mmap_mode="r"); z = np.load(f"data/cache/code_{KEY[s]}.npz"); n = len(Tab)
    Tn, fl = cp.floored(Tab)   # module K = 256 here: columns 1..256, which is all lid_mle reads
    cls, cen = m_classes(np.clip(lid_mle(Tn), 2, 100))
    log(f"{s}: classes from the K = {KT} table equal the npz: cls {bool(np.array_equal(cls, z['cls']))}, cen {bool(np.array_equal(cen, z['cen']))}")
    assert np.array_equal(z[f"{name}_ks"], cp.knots_of(name, cp.POINTS[name][0])) and np.array_equal(z[f"{name}_ks"][:48], z["c2m48_ks"])
    rows = cp.rows_of(z, name, variant); cd = cp.code_from_rows(z, name, variant, rows); idx = np.arange(0, n, 10)
    log(f"{s}: {name} {variant} rows {rows.shape} ({rows.shape[1]} B per point), knots {len(z[name + '_ks'])} (last four {z[name + '_ks'][-4:].tolist()})")
    for k in (8, 64, 100, 256, 300, 400, 500):
        r = cd.hi(idx, k) / np.maximum(np.asarray(Tab[idx, k - 1]), fl); nx = np.maximum(np.asarray(Tab[idx, k]), fl) / np.maximum(np.asarray(Tab[idx, k - 1]), fl)
        log(f"  k={k}: decoded / r_k median {np.median(r):.5f}, 1 % {np.percentile(r, 1):.5f}, 99 % {np.percentile(r, 99):.5f}; "
            f"share with r_k <= decoded < r_k+1: {float(((r >= 1 - 1e-12) & (r < nx)).mean()):.4f}")


if __name__ == "__main__":
    globals()[f"cmd_{sys.argv[1]}"](*sys.argv[2:])
