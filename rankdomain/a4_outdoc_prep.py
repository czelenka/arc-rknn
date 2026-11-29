# MSMARCO analysis, measured counterfactual: MSMARCO queries without same-document segments in the base. The base of
# msmarco_holdout is the first 10^6 rows of msmarco_v2.1_doc_segmented_00 (segments of one document in consecutive rows) minus
# the 1,000 held-out query rows, so every original test query has its sibling segments in the base. Here 1,000 rows are drawn (rng(7))
# from rows 1,000,200 .. end of the same file (documents after the base; the margin skips the document cut at row 10^6),
# normalised as load_msmarco, split rng(2026) 500 / 500 into tune / test, with exact truth as split_prep.py (float64 on the GPU,
# member iff d2 <= r_k^2 from the base's float64 table) for k in split_prep.KS. Same base, indexes and lists as the main runs.
#   python -I rankdomain/a4_outdoc_prep.py   -> data/hrnn/msmarco_holdout/{query,qid}_{tune,test}_od.*, rknn_gt_{tune,test}_od_k<k>.bin
# The job reads them with same_node_job.sh QSUF=_od (rankdomain/jobs/a4_outdoc.sh).
import sys, os, numpy as np
sys.path.insert(0, "rskip/src"); sys.path.insert(0, "rankdomain")
import split_prep as sp

D = "data/hrnn/msmarco_holdout"
A = np.load("data/msmarco/msmarco_v2.1_doc_segmented_00.npy", mmap_mode="r")
rows = np.sort(np.random.default_rng(7).choice(np.arange(1_000_200, A.shape[0]), 1000, replace=False))
Q = np.asarray(A[rows], dtype=np.float32); nr = np.linalg.norm(Q, axis=1, keepdims=True); nr[nr == 0] = 1.0; Q = np.ascontiguousarray(Q / nr)
p = np.random.default_rng(2026).permutation(1000); ids = {"tune": rows[p[:500]], "test": rows[p[500:]]}; QQ = {"tune": Q[p[:500]], "test": Q[p[500:]]}
X, _, _ = sp.load_set("msmarco"); T = sp.table("msmarco"); assert len(T) == len(X)
for h in ("tune", "test"):
    sp.write_fbin(f"{D}/query_{h}_od.fbin", QQ[h]); np.save(f"{D}/qid_{h}_od.npy", ids[h])
    R = sp.gt_pass(X, QQ[h], {k: np.asarray(T[:, k - 1], np.float64) ** 2 for k in sp.KS})
    for k in sp.KS: sp.write_gt(f"{D}/rknn_gt_{h}_od_k{k}.bin", len(QQ[h]), *R[k])
