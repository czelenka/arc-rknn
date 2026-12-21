# Exact RkNN truth of the TEST queries at k values without a truth file (untuned-k experiment), on the CPU,
# with split_prep.py's code (load_set, table, gt_pass, write_gt: float64 expansion, member iff d2 <= r_k^2, ties by id).
# Writes data/hrnn/<dir>/rknn_gt_test_k<k>.bin for the k that are missing (never overwrites) and, where the set has no local
# 1M base.fbin (sift: 100K subset; gist, msmarco: none), data/w16b/<set>_base.fbin for arc_search. Check: the same pass at
# CHECK_K (default 256) must equal the existing truth file (ids exactly; float32 d2 compared and the count of differing values printed).
#   python -I rankdomain/w16_truth.py <set> [k,k,...] [test|tune|both]   set in sift gist msmarco t2i msong dbpedia; default k 20,30,75, test
# Third argument, the query half (tune writes rknn_gt_tune_k<k>.bin; the check reads that half's file at CHECK_K).
import sys, os, numpy as np, torch
sys.path.insert(0, "rskip/src"); sys.path.insert(0, "rankdomain")
import split_prep as sp
torch.set_num_threads(int(os.environ.get("W16_THREADS", "6")))
sp.DEV = "cpu"
s = sys.argv[1]; KS = [int(k) for k in (sys.argv[2] if len(sys.argv) > 2 else "20,30,75").split(",")]; CK = int(os.environ.get("CHECK_K", "256"))
HALVES = {"both": ["tune", "test"], "tune": ["tune"], "test": ["test"]}[sys.argv[3] if len(sys.argv) > 3 else "test"]


def fbin(p):
    h = np.fromfile(p, np.uint32, 2); return np.memmap(p, np.float32, "r", 8, (int(h[0]), int(h[1])))


if s == "dbpedia":
    D = "data/hrnn/dbpedia_holdout"; X = np.ascontiguousarray(fbin(f"{D}/base.fbin")); Qh = {h: np.ascontiguousarray(fbin(f"{D}/query_{h}.fbin")) for h in HALVES}
    T = np.load("data/cache/rd_dbpedia_holdout_knn257.npy", mmap_mode="r")
else:
    D = f"data/hrnn/{sp.DIR[s]}"; X, Qh, _ = sp.load_set(s); T = sp.table(s)
    for h in HALVES:
        Qf = fbin(f"{D}/query_{h}.fbin"); assert Qf.shape == Qh[h].shape and np.array_equal(Qf, Qh[h]), f"query_{h}.fbin differs from load_set"
    bf = f"{D}/base.fbin"
    if not os.path.exists(bf) or fbin(bf).shape != X.shape:
        bf = f"data/w16b/{s}_base.fbin"; os.makedirs("data/w16b", exist_ok=True)
        if not os.path.exists(bf): sp.write_fbin(bf, X)
    B = fbin(bf); assert B.shape == X.shape and np.array_equal(B[:1000], X[:1000]) and np.array_equal(B[-1000:], X[-1000:]); sp.log(f"base for arc_search: {bf}")
assert len(T) == len(X) and T.shape[1] >= max(KS + [CK])
sp.log(f"{s}: r_1 = 0 at {int((np.asarray(T[:, 0]) == 0).sum())} points, r_1 median {float(np.median(np.asarray(T[:, 0]))):.4g}")
for h in HALVES:
    Q = Qh[h]; ks = [k for k in KS if not os.path.exists(f"{D}/rknn_gt_{h}_k{k}.bin")]
    sp.log(f"{s} {h}: n={len(X)} d={X.shape[1]} nq={len(Q)} new k {ks} (existing skipped: {[k for k in KS if k not in ks]}), check k {CK}, {torch.get_num_threads()} threads")
    if not ks: continue
    R = sp.gt_pass(X, Q, {k: np.asarray(T[:, k - 1], np.float64) ** 2 for k in ks + [CK]}, BC=32768, QC=1000)
    for k in ks: sp.write_gt(f"{D}/rknn_gt_{h}_k{k}.bin", len(Q), *R[k])
    # check against the existing file at CK (GPU float64 there, CPU float64 here)
    qi, xj, d = R[CK]; o = np.lexsort((xj, d, qi)); off, ids, dd = sp.read_gt(f"{D}/rknn_gt_{h}_k{CK}.bin")
    same_n = len(ids) == len(xj); same_ids = same_n and np.array_equal(ids, xj[o].astype(np.uint32))
    same_sets = same_n and np.array_equal(np.diff(off), np.bincount(qi, minlength=len(Q))) and \
        np.array_equal(np.sort(qi[o].astype(np.int64) * len(X) + xj[o]), np.sort(np.repeat(np.arange(len(Q)), np.diff(off)) * len(X) + ids.astype(np.int64)))
    sp.log(f"check {h} k={CK}: pairs {len(xj)} vs file {len(ids)}; same pair sets {same_sets}; same order {same_ids}; "
           f"float32 d2 differing {int((dd != d[o]).sum()) if same_ids else 'n/a'}")
