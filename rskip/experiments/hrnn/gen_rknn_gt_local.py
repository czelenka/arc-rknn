"""RkNN ground truth in HRNN's rknn_gt format from our exact cache, so the
HRNN prep job needs no GPU (their gen_rknn_gt.py is CUDA-only).

Semantics as theirs: x in RkNN(q) iff d2(q, x) <= kth2(x), squared L2, kth2 the
squared distance to x's k-th nearest neighbour excluding x. Distances are
computed in float64 and cast, which on SIFT (integer coordinates) is the exact
integer their float32 expansion also yields. Ids per query sorted by distance.

  python rskip/experiments/hrnn/gen_rknn_gt_local.py sift-128-euclidean [--k 10]
"""
import argparse
import pathlib
import struct
import sys
import time

import h5py
import numpy as np
import torch

REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "rskip" / "src"))
from rskip import scale  # noqa: E402  (puts baseline/ on sys.path)
settings = scale.settings

TAGS = {"sift-128-euclidean": "sift", "gist-960-euclidean": "gist"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dataset")
    ap.add_argument("--k", type=int, default=10)
    ap.add_argument("--chunk", type=int, default=256)
    ap.add_argument("--device", default="cuda")
    a = ap.parse_args()
    tag = TAGS[a.dataset]
    with h5py.File(REPO / "data" / "modern" / f"{a.dataset}.hdf5", "r") as f:
        X = f["train"][:].astype(np.float32)
        Q = f["test"][:].astype(np.float32)
    skd = np.load(REPO / "data" / "cache" / f"{tag}_knn{settings.K_MAX}_f64.npy", mmap_mode="r")
    kth2 = np.ascontiguousarray(skd[:, a.k - 1]).astype(np.float64) ** 2
    dev = torch.device(a.device)
    Xt = torch.from_numpy(X).to(dev).double()
    Xn = (Xt * Xt).sum(1)
    kth2_t = torch.from_numpy(kth2).to(dev)
    n, nq = len(X), len(Q)
    offsets = np.zeros(nq + 1, dtype=np.uint32)
    ids_all, d_all = [], []
    t = time.perf_counter()
    for s in range(0, nq, a.chunk):
        e = min(s + a.chunk, nq)
        Qt = torch.from_numpy(Q[s:e]).to(dev).double()
        d2 = (Qt * Qt).sum(1)[:, None] - 2.0 * (Qt @ Xt.T) + Xn[None, :]
        d2.clamp_(min=0)
        qi, xj = torch.where(d2 <= kth2_t[None, :])
        dv = d2[qi, xj]
        qi, xj, dv = qi.cpu().numpy(), xj.cpu().numpy(), dv.cpu().numpy()
        for i in range(e - s):
            m = qi == i
            ids, ds = xj[m].astype(np.uint32), dv[m].astype(np.float32)
            o = np.argsort(ds, kind="stable")
            ids_all.append(ids[o])
            d_all.append(ds[o])
            offsets[s + i + 1] = offsets[s + i] + len(ids)
    out = REPO / "data" / "hrnn" / a.dataset / f"rknn_gt_k{a.k}.bin"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "wb") as f:
        f.write(struct.pack("I", nq))
        f.write(offsets.tobytes())
        f.write(np.concatenate(ids_all).tobytes())
        f.write(np.concatenate(d_all).tobytes())
    sizes = np.diff(offsets.astype(np.int64))
    print(f"{out}: nq={nq} n={n} k={a.k} total={offsets[nq]} mean|RkNN|={sizes.mean():.3f} "
          f"empty={float((sizes == 0).mean()):.3f} max={sizes.max()} {time.perf_counter() - t:.0f}s")


if __name__ == "__main__":
    main()
