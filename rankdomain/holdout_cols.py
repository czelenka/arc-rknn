# Radius columns for a held-out set (t2i_holdout protocol) from its K=256 table: the 1000
# query rows (rng(1) draw) removed from the base, table built on the remaining rows on the GPU if missing
# (codepack.base_table), columns k in {10, 32, 50, 100} for lift_same_node.py and t2i_hrnn_prep.py.
#   python rankdomain/holdout_cols.py msong|msmarco|t2i   -> data/cache/rd_<base>_holdout_cols.npz
import sys, numpy as np
sys.path.insert(0, "rankdomain")
from codepack import base_table
KS = [10, 32, 50, 100]
for base in sys.argv[1:]:
    T = base_table(f"{base}_holdout")
    np.savez(f"data/cache/rd_{base}_holdout_cols.npz", ks=np.array(KS), cols=np.ascontiguousarray(np.asarray(T[:, [k - 1 for k in KS]], dtype=np.float64)))
    print(f"rd_{base}_holdout_cols.npz from table {T.shape}: median r_10 {np.median(T[:, 9]):.4f}, r_1 = 0 rows {int((T[:, 0] == 0).sum())}", flush=True)
