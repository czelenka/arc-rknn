# Cluster smoke run: a 200-query SIFT directory for rankdomain/same_node_job.sh, cut from the tune / test split files.
#   python rankdomain/jobs/p09_smoke_prep.py [NQ=200]  -> data/hrnn/sift-128-euclidean-smoke/{query_tune,query_test}.fbin, rknn_gt_{tune,test}_k{10,256}.bin
# The base, the HRNN indexes, the code and the lists are those of sift-128-euclidean (symlinked on the node by p09_smoke.sh).
import os, struct, sys, numpy as np

NQ = int(sys.argv[1]) if len(sys.argv) > 1 else 200
SRC, DST = "data/hrnn/sift-128-euclidean", "data/hrnn/sift-128-euclidean-smoke"
os.makedirs(DST, exist_ok=True)
for h in ("tune", "test"):
    with open(f"{SRC}/query_{h}.fbin", "rb") as f:
        n, d = struct.unpack("II", f.read(8)); Q = np.fromfile(f, np.float32, NQ * d).reshape(NQ, d)
    with open(f"{DST}/query_{h}.fbin", "wb") as f:
        f.write(struct.pack("II", NQ, d)); Q.tofile(f)
    print(f"query_{h}: {NQ} of {n} x {d}")
    for k in (10, 256):
        with open(f"{SRC}/rknn_gt_{h}_k{k}.bin", "rb") as f:
            nq = struct.unpack("I", f.read(4))[0]; off = np.frombuffer(f.read(4 * (nq + 1)), np.uint32)
            ids = np.frombuffer(f.read(4 * off[-1]), np.uint32); dd = np.frombuffer(f.read(4 * off[-1]), np.float32)
        m = int(off[NQ])
        with open(f"{DST}/rknn_gt_{h}_k{k}.bin", "wb") as f:
            f.write(struct.pack("I", NQ)); f.write(off[:NQ + 1].tobytes()); f.write(ids[:m].tobytes()); f.write(dd[:m].tobytes())
        sz = np.diff(off[:NQ + 1].astype(np.int64))
        print(f"rknn_gt_{h}_k{k}: {NQ} of {nq} queries, {m} members, mean |RkNN| {sz.mean():.2f}, empty {(sz == 0).mean():.3f}")
