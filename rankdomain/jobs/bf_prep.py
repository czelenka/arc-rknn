# Brute-force baseline: float32 columns r_k(x)^2 of the exact float64 k-distance table (self excluded; column j holds the
# (j+1)-th neighbour distance, rankdomain/big_prep.py), one file per k, read by rankdomain/jobs/bf_scan.cpp. Untimed.
#   python -I rankdomain/jobs/bf_prep.py <table.npy> <out_dir> k [k ...]   -> <out_dir>/r2_k<k>.f32
import sys, pathlib
import numpy as np
tab, out, ks = sys.argv[1], pathlib.Path(sys.argv[2]), [int(k) for k in sys.argv[3:]]
T = np.load(tab, mmap_mode="r")
out.mkdir(parents=True, exist_ok=True)
for k in ks:
    c64 = np.square(np.asarray(T[:, k - 1], np.float64)); c = c64.astype(np.float32)
    lo = c.astype(np.float64) < c64; c[lo] = np.nextafter(c[lo], np.float32(np.inf))   # round up: no exact member is lost to the float32 cast
    c.tofile(out / f"r2_k{k}.f32")
    print(f"{tab} k={k}: n={len(c)} r2 median {float(np.median(c)):.6g}")
