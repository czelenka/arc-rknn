"""Convert an ann-benchmarks hdf5 set to the .fbin files the HRNN drivers read.

    python rskip/experiments/hrnn/hdf5_to_fvecs.py sift-128-euclidean [--limit N] [--queries M]

Writes data/hrnn/<name>/base.fbin and query.fbin. Despite the file name the
output is .fbin, not .fvecs: third_party/hrnn/include/utils.h only implements
load_fbin ([n uint32][d uint32][n*d float32]); the README's claim that .fvecs is
auto-detected is wrong.
"""
import argparse
import struct
from pathlib import Path

import h5py
import numpy as np

ROOT = Path(__file__).resolve().parents[3]


def write_fbin(path, arr):
    arr = np.ascontiguousarray(arr, dtype=np.float32)
    with open(path, "wb") as f:
        f.write(struct.pack("II", arr.shape[0], arr.shape[1]))
        arr.tofile(f)
    print(f"  {path.name}: n={arr.shape[0]} d={arr.shape[1]} "
          f"{path.stat().st_size / 1e6:.1f} MB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name", help="hdf5 stem under data/modern, e.g. sift-128-euclidean")
    ap.add_argument("--limit", type=int, default=0, help="first N base rows (0 = all)")
    ap.add_argument("--queries", type=int, default=0, help="first M query rows (0 = all)")
    ap.add_argument("--out", default="", help="output dir (default data/hrnn/<name>)")
    a = ap.parse_args()

    src = ROOT / "data" / "modern" / f"{a.name}.hdf5"
    out = Path(a.out) if a.out else ROOT / "data" / "hrnn" / a.name
    out.mkdir(parents=True, exist_ok=True)
    print(f"{src} -> {out}")

    with h5py.File(src, "r") as f:
        train, test = f["train"], f["test"]
        nb = train.shape[0] if a.limit <= 0 else min(a.limit, train.shape[0])
        nq = test.shape[0] if a.queries <= 0 else min(a.queries, test.shape[0])
        write_fbin(out / "base.fbin", train[:nb])
        write_fbin(out / "query.fbin", test[:nq])


if __name__ == "__main__":
    main()
