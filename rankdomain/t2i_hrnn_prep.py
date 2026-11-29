# T2I inputs for the same-node job: HRNN's .fbin files (L2-normalised base; 1000 held-out base rows as
# queries, an rng(1) draw, since the shipped text queries have empty answers) and
# its rknn_gt for each k from the shipped radius columns (data/cache/rd_t2i_cols.npz), self excluded,
# float32 squared-L2 <= kth2 as gen_rknn_gt_local.py. Idempotent; CPU only.
# Second argument t2i_holdout: the 1000 query rows are removed from the base (both indexes and the truth), so no
# reverse-graph lookup of a stored point; radii from rd_t2i_holdout_cols.npz (built locally on the reduced base).
import sys, os, struct, time, numpy as np
sys.path.insert(0, "rskip/src")
from rskip.data import load_dataset
DS = sys.argv[2] if len(sys.argv) > 2 else "t2i"; HOLD = DS.endswith("_holdout"); BASE = DS.replace("_holdout", "")   # t2i, t2i_holdout, msong_holdout, msmarco_holdout
DIR = os.environ.get("HRNN_DIR", f"data/hrnn/{DS}"); os.makedirs(DIR, exist_ok=True)
NQ = int(os.environ.get("NQ", "1000"))
KS = [int(k) for k in (sys.argv[1] if len(sys.argv) > 1 else "10,50,100").split(",")]
X = load_dataset(BASE); QID = np.random.default_rng(1).choice(len(X), NQ, replace=False); Q = X[QID]
if HOLD:
    keep = np.ones(len(X), bool); keep[QID] = False; X = np.ascontiguousarray(X[keep])

def write_fbin(path, A):
    with open(path, "wb") as f:
        f.write(struct.pack("II", *A.shape)); np.ascontiguousarray(A, dtype=np.float32).tofile(f)
    print(f"{path}: {A.shape}", flush=True)

if not os.path.exists(f"{DIR}/base.fbin"): write_fbin(f"{DIR}/base.fbin", X)
write_fbin(f"{DIR}/query.fbin", Q); np.save(f"{DIR}/qid.npy", QID)
z = np.load(f"data/cache/rd_{DS}_cols.npz"); col = dict(zip(z["ks"].tolist(), z["cols"].T))
Xd = X.astype(np.float64); Xn = (Xd * Xd).sum(1)
for k in KS:
    out = f"{DIR}/rknn_gt_k{k}.bin"
    if os.path.exists(out): continue
    t = time.perf_counter(); kth2 = col[k] ** 2
    ids_all, d_all, off = [], [], np.zeros(NQ + 1, np.uint32)
    for s in range(0, NQ, 100):
        qi = QID[s:s + 100]; Qd = Q[s:s + 100].astype(np.float64)
        D2 = np.maximum((Qd * Qd).sum(1)[:, None] - 2.0 * (Qd @ Xd.T) + Xn[None, :], 0)
        for j in range(len(qi)):
            m = D2[j] <= kth2
            if not HOLD: m[qi[j]] = False
            ids = np.flatnonzero(m).astype(np.uint32); ds = D2[j, ids].astype(np.float32); o = np.argsort(ds, kind="stable")
            ids_all.append(ids[o]); d_all.append(ds[o]); off[s + j + 1] = off[s + j] + len(ids)
    with open(out, "wb") as f:
        f.write(struct.pack("I", NQ)); f.write(off.tobytes()); f.write(np.concatenate(ids_all).tobytes()); f.write(np.concatenate(d_all).tobytes())
    sz = np.diff(off.astype(np.int64))
    print(f"{out}: nq={NQ} k={k} mean|RkNN|={sz.mean():.3f} empty={(sz == 0).mean():.3f} max={sz.max()} {time.perf_counter() - t:.0f}s", flush=True)
