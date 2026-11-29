# K = 512 tables for the k = 500 spot check on SIFT and MSMARCO, truth at k = 500 for both query halves, and
# the k = 256 re-derivation that must equal the existing truth files byte for byte. Same math as the existing tables (rskip.scale.knn_graph_gpu:
# float64 |a|^2 + |b|^2 - 2 a.b, self excluded by index, sqrt) and the same truth pass as split_prep.py (gt_pass / write_gt).
# Run from the repo root with python -I (split_prep.load_set reads downloaded files):
#   python -I rankdomain/jobs/p25_prep.py table sift|msmarco      -> data/cache/rd_<key>_knn512.npy (+ bitwise check of columns 1..256)
#   python -I rankdomain/jobs/p25_prep.py truth sift|msmarco      -> data/hrnn/<dir>/rknn_gt_{tune,test}_k500.bin; k = 256 to scratch, compared
#   python -I rankdomain/jobs/p25_prep.py spot|table|truth gist   (spot: first 2,048 rows vs rd_gist_knn400.npy and the peak GPU)
# Existing outputs are skipped. Table chunks: sift 128 (integer data: every float64 distance is exact, the chunk cannot matter),
# msmarco 48 (the original rd_msmarco_holdout_knn256.npy used knn_graph_gpu chunk 96; 48 keeps the GPU under 10 GB with the 8.2 GB
# float64 base resident; the column check below reports whether the matmul rounding changed).
# gist (n 1M, d 960) the same way, K = 512 table checked against rd_gist_knn400.npy (columns 1..400). The float64 base
# is 7.7 GB; knn_graph_gpu forms Xt * Xt (another 7.7 GB) for the norms, which is what took MSMARCO to 16.4 GB. knn_table_lowmem
# keeps the float64 base resident, takes the norms in row blocks and calls the same _dist64 / topk per query chunk (chunk 32:
# three 32 x 1M float64 temporaries, 0.8 GB), so the process stays under 10 GB with the float64 distances unchanged.
import sys, os, time, filecmp, numpy as np, torch
sys.path.insert(0, "rskip/src"); sys.path.insert(0, "rankdomain")
import split_prep as sp
from codepack import base_table
from rskip.scale import knn_graph_gpu, _dist64

KEY = {"sift": "sift", "msmarco": "msmarco_holdout", "gist": "gist"}   # codepack.base_table key (KTAB=512 reads data/cache/rd_<key>_knn512.npy)
CHUNK = {"sift": 128, "msmarco": 48, "gist": 32}
LOWMEM = {"gist"}   # knn_table_lowmem instead of knn_graph_gpu
KT = 512
SCRATCH = os.environ.get("P25_SCRATCH", "rankdomain/jobs/p25_scratch")
T0 = time.time()
def log(s): print(f"[{time.time() - T0:6.0f}s] {s}", flush=True)


def cmd_table(s):
    f = f"data/cache/rd_{KEY[s]}_knn{KT}.npy"
    if os.path.exists(f): log(f"{f} exists, skipped"); return
    X = sp.load_set(s)[0]; n = len(X); log(f"{s}: base {X.shape} {X.dtype}, chunk {CHUNK[s]}")
    T = knn_table_lowmem(X, KT, CHUNK[s]) if s in LOWMEM else knn_graph_gpu(X, K=KT, chunk=CHUNK[s])
    log(f"table done, peak GPU {torch.cuda.max_memory_allocated() / 1e9:.2f} GB allocated / {torch.cuda.max_memory_reserved() / 1e9:.2f} GB reserved")
    np.save(f + ".tmp.npy", T); os.replace(f + ".tmp.npy", f); log(f"{f}: {T.shape}")
    check_cols(s, T)


@torch.no_grad()
def knn_table_lowmem(X, K, chunk, rows=None):
    """knn_graph_gpu's math (float64 base, _dist64, topk K + 1 minus self) with the norms taken in 65,536-row blocks, so the GPU
    holds the float64 base plus per-chunk temporaries only. rows: compute only the first `rows` query rows (spot check)."""
    Xt = torch.from_numpy(np.ascontiguousarray(X)).double().to("cuda")
    Bsq = torch.cat([(Xt[b:b + 65536] * Xt[b:b + 65536]).sum(1) for b in range(0, len(Xt), 65536)])
    m = len(X) if rows is None else rows; out = np.empty((m, K), dtype=np.float64)
    for i in range(0, m, chunk):
        D = _dist64(Xt[i:min(i + chunk, m)], Xt, Bsq)
        out[i:i + chunk] = torch.topk(D, K + 1, dim=1, largest=False, sorted=True).values[:, 1:].cpu().numpy(); del D
        if i % (chunk * 3125) == 0: log(f"  row {i}: GPU {torch.cuda.max_memory_allocated() / 1e9:.2f} GB allocated / {torch.cuda.max_memory_reserved() / 1e9:.2f} GB reserved (peak)")
    return out


def cmd_spot(s, rows=2048):
    """First `rows` rows through knn_table_lowmem against the existing table (bitwise), with the peak GPU memory."""
    X = sp.load_set(s)[0]; old = base_table(KEY[s]); m = min(old.shape[1], KT); t = time.time()
    T = knn_table_lowmem(X, KT, CHUNK[s], rows); d = T[:, :m] != np.asarray(old[:rows, :m])
    log(f"{s} spot: {rows} rows in {time.time() - t:.0f}s, columns 1..{m}: {int(d.sum())} of {d.size} differ; "
        f"peak GPU {torch.cuda.max_memory_allocated() / 1e9:.2f} GB allocated / {torch.cuda.max_memory_reserved() / 1e9:.2f} GB reserved")


def check_cols(s, T=None):
    """Columns 1..m of the new table against the existing table (bitwise); m = 256 (sift, msmarco), 400 (gist's K = 400 table)."""
    if T is None: T = np.load(f"data/cache/rd_{KEY[s]}_knn{KT}.npy", mmap_mode="r")
    old = base_table(KEY[s]); n = len(old); assert len(T) == n; m = min(old.shape[1], KT)
    ne = 0; mx = 0.0
    for a in range(0, n, 100000):
        A = np.asarray(T[a:a + 100000, :m]); B = np.asarray(old[a:a + 100000, :m]); d = A != B
        ne += int(d.sum())
        if d.any(): mx = max(mx, float(np.abs(A[d] / B[d] - 1).max()))
    log(f"{s}: columns 1..{m} vs the existing table: {ne} of {n * m} entries differ" + (f", max rel diff {mx:.3e}" if ne else " (bitwise equal)"))
    return ne


def cmd_truth(s):
    d = f"data/hrnn/{sp.DIR[s]}"; os.makedirs(SCRATCH, exist_ok=True)
    T = np.load(f"data/cache/rd_{KEY[s]}_knn{KT}.npy", mmap_mode="r")
    X = Q = None
    for h in ("tune", "test"):
        f500 = f"{d}/rknn_gt_{h}_k500.bin"; f256 = f"{SCRATCH}/rknn_gt_{sp.DIR[s]}_{h}_k256.bin"
        if os.path.exists(f500) and os.path.exists(f256): log(f"{f500} and {f256} exist, skipped"); continue
        if X is None: X, Q, _ = sp.load_set(s); assert len(T) == len(X)
        R = sp.gt_pass(X, Q[h], {k: np.asarray(T[:, k - 1], np.float64) ** 2 for k in (256, 500)})
        sp.write_gt(f500, len(Q[h]), *R[500]); sp.write_gt(f256, len(Q[h]), *R[256])
    for h in ("tune", "test"):
        f256 = f"{SCRATCH}/rknn_gt_{sp.DIR[s]}_{h}_k256.bin"; ref = f"{d}/rknn_gt_{h}_k256.bin"
        eq = filecmp.cmp(f256, ref, shallow=False); log(f"{s} {h}: k = 256 from the K = {KT} table {'EQUALS' if eq else 'DIFFERS FROM'} {ref} (byte for byte)")
        if not eq:
            o1, i1, d1 = sp.read_gt(f256); o2, i2, d2 = sp.read_gt(ref); c1, c2 = np.diff(o1), np.diff(o2)
            log(f"  queries with a different count: {int((c1 != c2).sum())}; total members {o1[-1]} vs {o2[-1]}")


if __name__ == "__main__":
    c = sys.argv[1]
    for s in sys.argv[2:] or list(KEY):
        globals()[f"cmd_{c}"](s) if c != "check" else check_cols(s)
