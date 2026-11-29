"""Dataset adapters and per-candidate feature extraction."""
from __future__ import annotations

import pathlib
import sys

import numpy as np
import pandas as pd
from sklearn.datasets import make_blobs
from sklearn.neighbors import BallTree, kneighbors_graph

_REPO = pathlib.Path(__file__).resolve().parents[3]
if str(_REPO / "baseline") not in sys.path:
    sys.path.insert(0, str(_REPO / "baseline"))
import settings  # noqa: E402
from linear_approx import MRkNNCoPTree  # noqa: E402

DATA_ROOT = _REPO / "data"


def load_blobs(d: int, log2n: int, centers: int = 8, seed: int = 42) -> np.ndarray:
    """SISAP'19 synthetic blob dataset."""
    n = 2 ** log2n
    X, _ = make_blobs(n_samples=n, n_features=d, centers=centers, random_state=seed)
    return X.astype(np.float32)


def load_road_network(name: str, root: pathlib.Path | None = None, shuffle: bool = True, seed: int = 42) -> np.ndarray:
    """Load a road network .cnode.txt file as (n, 2) float32 coordinates."""
    if root is None:
        root = DATA_ROOT / "road_networks"
    df = pd.read_csv(root / f"{name}.cnode.txt", sep=" ", header=None, names=["node_id", "x", "y"])
    X = df[["x", "y"]].values.astype(np.float32)
    if shuffle:
        rng = np.random.default_rng(seed)
        rng.shuffle(X)
    return X


def _load_annb(fname: str, n: int | None, root: pathlib.Path | None, split: str) -> np.ndarray:
    """Read an ann-benchmarks HDF5 file. `split` is "train" (base vectors) or
    "test" (the held-out query set: 10K for SIFT, 1K for GIST)."""
    import h5py

    if root is None:
        root = DATA_ROOT / "modern"
    with h5py.File(root / fname, "r") as f:
        X = f[split][:n] if n is not None else f[split][:]
    return X.astype(np.float32)


def load_sift(n: int | None = None, root: pathlib.Path | None = None, split: str = "train") -> np.ndarray:
    """Load SIFT-128-euclidean from ann-benchmarks HDF5.

    Optional subset to first n rows (uniform: vectors are in dataset order;
    suitable for reproducible smaller-n runs).
    """
    return _load_annb("sift-128-euclidean.hdf5", n, root, split)


def load_gist(n: int | None = None, root: pathlib.Path | None = None, split: str = "train") -> np.ndarray:
    """Load GIST-960-euclidean from ann-benchmarks HDF5 (1M x 960 base, 1K queries)."""
    return _load_annb("gist-960-euclidean.hdf5", n, root, split)


def load_queries(name: str) -> np.ndarray:
    """Held-out query vectors for the datasets that ship a query set
    (ann-benchmarks "test": SIFT 10K x 128, GIST 1K x 960)."""
    base = name.split(".")[0]
    if base == "sift":
        return load_sift(split="test")
    if base == "gist":
        return load_gist(split="test")
    if base == "t2i":
        return load_t2i(split="query")
    raise ValueError(f"No held-out query set for: {name}")


def load_fbin(path, n: int | None = None) -> np.ndarray:
    """big-ann-benchmarks .fbin: [n uint32][d uint32][n*d float32]."""
    with open(path, "rb") as f:
        n_all, dim = np.fromfile(f, dtype=np.uint32, count=2)
        rows = int(n_all) if n is None else min(int(n), int(n_all))
        X = np.fromfile(f, dtype=np.float32, count=rows * int(dim)).reshape(rows, int(dim))
    return X


def load_t2i(split: str = "base", n: int | None = None, root: pathlib.Path | None = None) -> np.ndarray:
    """Yandex Text-to-Image (big-ann-benchmarks), L2-normalised so Euclidean kNN
    matches cosine kNN; the benchmark's own inner-product metric is not used.

    split "base": 1M image embeddings, 200 d. split "query": 100K text
    embeddings, a different distribution from the base (a shifted query set).
    """
    root = DATA_ROOT / "t2i" if root is None else root
    X = load_fbin(root / ("base.1M.fbin" if split == "base" else "query.public.100K.fbin"), n)
    norms = np.linalg.norm(X, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return (X / norms).astype(np.float32, copy=False)


def load_muse(
    lang: str = "en",
    n_words: int | None = 200_000,
    root: pathlib.Path | None = None,
) -> np.ndarray:
    """Load MUSE / FastText word vectors for language `lang`, L2-normalised.

    Reads `data/muse/wiki.<lang>.vec` (or `.vec.gz`) in the standard FastText
    text format: a header line `n_vocab dim`, then `word v1 v2 ... vD` per line.
    Vectors are L2-normalised so Euclidean kNN matches cosine kNN.

    Returns (n, dim) float32 with each row unit-norm.
    """
    import gzip
    import io

    if root is None:
        root = DATA_ROOT / "muse"
    vec_path = root / f"wiki.{lang}.vec"
    gz_path = root / f"wiki.{lang}.vec.gz"
    if vec_path.exists():
        opener = lambda: io.open(vec_path, "r", encoding="utf-8", newline="\n", errors="ignore")
        used = vec_path
    elif gz_path.exists():
        opener = lambda: gzip.open(gz_path, mode="rt", encoding="utf-8", newline="\n", errors="ignore")
        used = gz_path
    else:
        raise FileNotFoundError(
            f"MUSE file not found at {vec_path}; download from "
            f"https://dl.fbaipublicfiles.com/arrival/vectors/wiki.{lang}.vec"
        )

    with opener() as f:
        header = next(f).split()
        n_vocab, dim = int(header[0]), int(header[1])
        cap = n_vocab if n_words is None else min(n_words, n_vocab)
        X = np.empty((cap, dim), dtype=np.float32)
        n_read = 0
        for line in f:
            if n_read >= cap:
                break
            _word, vect = line.rstrip().split(" ", 1)
            X[n_read] = np.fromstring(vect, sep=" ", dtype=np.float32)
            n_read += 1
    X = X[:n_read]
    norms = np.linalg.norm(X, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    X /= norms
    return X.astype(np.float32, copy=False)


def load_msong(n: int | None = None) -> np.ndarray:
    """Msong (nns_benchmark millionSong.hdf5, 992 272 x 420, audio features), float32 as stored."""
    import h5py
    with h5py.File(DATA_ROOT / "msong" / "millionSong.hdf5", "r") as f:
        X = f["dataset"][: (n or f["dataset"].shape[0])]
    return np.ascontiguousarray(X, dtype=np.float32)


def load_msmarco(n: int | None = 1_000_000) -> np.ndarray:
    """MS MARCO v2.1 passages, Cohere embed-english-v3 (1024 d, unit norm, float16 on disk): the first n rows of
    passages_npy/msmarco_v2.1_doc_segmented_00.npy (1.76 M rows), re-normalised in float32."""
    X = np.load(DATA_ROOT / "msmarco" / "msmarco_v2.1_doc_segmented_00.npy", mmap_mode="r")
    X = np.asarray(X[: (n or X.shape[0])], dtype=np.float32)
    norms = np.linalg.norm(X, axis=1, keepdims=True); norms[norms == 0] = 1.0
    return np.ascontiguousarray(X / norms, dtype=np.float32)


def load_dataset(name: str, seed: int = 42) -> np.ndarray:
    """Dispatch by name. `seed` controls the data realisation:
      - for `blobs.*`: forwarded to `make_blobs(random_state=seed)`.
      - for road networks: controls the shuffle order.
      - for `sift.*` / `gist.*`: ignored (deterministic file slice, no randomness).
      - for `muse.*`: ignored (deterministic file slice, no randomness).

    Known prefixes:
      - 'blobs.<d>.<log2n>' for synthetic SISAP'19 blobs;
      - one of {OL, cal, TG, SF} for road networks;
      - 'sift.<log2n>' for a SIFT-128-euclidean subset of size 2**log2n.
      - 'gist.<log2n>' for a GIST-960-euclidean subset of size 2**log2n.
      - 'muse.<lang>' for L2-normalised 300-d MUSE/FastText word vectors.
      - 't2i[.<log2n>]' for the L2-normalised Yandex Text-to-Image base; its
        held-out query set is the text embeddings, a shifted distribution.
    """
    if name.startswith("blobs."):
        _, d, log2n = name.split(".")
        return load_blobs(d=int(d), log2n=int(log2n), seed=seed)
    if name in ("OL", "cal", "TG", "SF", "NA"):
        return load_road_network(name, seed=seed)
    if name.startswith("sift."):
        _, log2n = name.split(".")
        return load_sift(n=2 ** int(log2n))
    if name == "sift":
        return load_sift()
    if name.startswith("gist."):
        _, log2n = name.split(".")
        return load_gist(n=2 ** int(log2n))
    if name == "gist":
        return load_gist()
    if name == "t2i":
        return load_t2i()
    if name.startswith("t2i."):
        return load_t2i(n=2 ** int(name.split(".")[1]))
    if name == "msong":
        return load_msong()
    if name == "msmarco":
        return load_msmarco()
    if name.startswith("muse."):
        parts = name.split(".")
        lang = parts[1]
        n_words = 2 ** int(parts[2]) if len(parts) > 2 else None
        return load_muse(lang=lang, n_words=n_words)
    raise ValueError(f"Unknown dataset: {name}")


def fit_mrknn_bounds(X: np.ndarray, k: int, metric: str = "euclidean") -> tuple[np.ndarray, np.ndarray]:
    """Fit MRkNNCoP and return per-point (lower, upper) k-distance bounds at k.
    The bound family only needs the sorted k-distances, so any metric the
    neighbour search supports works (e.g. "manhattan")."""
    knn_graph = kneighbors_graph(X, n_neighbors=settings.K_MAX, mode="distance", n_jobs=-1, metric=metric)
    kd = knn_graph.data.reshape(X.shape[0], -1)
    assert kd.shape == (X.shape[0], settings.K_MAX), (
        f"kneighbors_graph row counts inconsistent: got {kd.shape}, "
        f"expected ({X.shape[0]}, {settings.K_MAX}). "
        f"This may indicate duplicate points or a sparser-than-expected graph."
    )
    skd = np.sort(kd, axis=-1)
    tree = MRkNNCoPTree()
    tree.fit(y=skd)
    lower_all, upper_all = tree.predict_bounds()
    return lower_all[:, k - 1].astype(np.float32), upper_all[:, k - 1].astype(np.float32)


def precompute(X: np.ndarray, k: int, metric: str = "euclidean"):
    """Returns lower, upper, true_kdist, kdist_pct, balltree. `metric` is any
    BallTree metric; the scorer and the calibration never use it directly."""
    lower, upper = fit_mrknn_bounds(X, k, metric=metric)
    balltree = BallTree(X, metric=metric)
    knn_d, _ = balltree.query(X, k=k + 1)
    # Kept in float64 on purpose: the k-th neighbour q of x sits exactly at
    # d(q, x) == kdist(x) and is a member of RkNN(q) by definition. Casting
    # kdist to float32 turned half of these structural ties into non-members
    # (one such pair per query on average).
    true_kdist = knn_d[:, k]
    ranks = np.argsort(np.argsort(true_kdist))
    kdist_pct = ranks.astype(np.float32) / max(len(X) - 1, 1)
    return lower, upper, true_kdist, kdist_pct, balltree


def collect_pairs(X, balltree, lower, upper, true_kdist, kdist_pct, query_idx, k):
    """For the given query indices, gather (q, x) candidate pairs.

    Returns:
        features: (N, 7) float32 - [dist, lower, upper, slack_below, slack_above, kdist_pct, k]
        labels:   (N,)   float32 - 1 iff x in RkNN(q) (among candidates only)
        slack:    (N,)   float32 - upper(x) - lower(x)
        qids:     (N,)   int64   - which q each row came from
        rkn_size: dict[int -> int] - per-query |RkNN(q)|, i.e. certain_in_count
                                     plus true positives among candidates. Used as
                                     the recall denominator in CRC.
    """
    feats, labels, slacks, qids = [], [], [], []
    rkn_size: dict[int, int] = {}
    r = float(upper.max())
    for qi in query_idx:
        q = X[qi]
        idx_arr, dist_arr = balltree.query_radius(q.reshape(1, -1), r=r, return_distance=True)
        idx, dist = idx_arr[0], dist_arr[0]
        keep = idx != qi
        idx, dist = idx[keep], dist[keep]
        certain_in_mask = dist <= lower[idx]
        cand_mask = (dist > lower[idx]) & (dist <= upper[idx])
        n_certain_in = int(certain_in_mask.sum())
        cand_idx = idx[cand_mask]
        cand_dist = dist[cand_mask]
        if len(cand_idx) == 0:
            rkn_size[int(qi)] = n_certain_in
            continue
        lo = lower[cand_idx]
        up = upper[cand_idx]
        f = np.stack(
            [
                cand_dist,
                lo,
                up,
                cand_dist - lo,
                up - cand_dist,
                kdist_pct[cand_idx],
                np.full_like(cand_dist, float(k)),
            ],
            axis=1,
        ).astype(np.float32)
        y = (cand_dist <= true_kdist[cand_idx] * (1.0 + 1e-9)).astype(np.float32)
        feats.append(f)
        labels.append(y)
        slacks.append(up - lo)
        qids.append(np.full(len(cand_idx), qi, dtype=np.int64))
        rkn_size[int(qi)] = n_certain_in + int(y.sum())
    if not feats:
        return (
            np.zeros((0, 7), dtype=np.float32),
            np.zeros((0,), dtype=np.float32),
            np.zeros((0,), dtype=np.float32),
            np.zeros((0,), dtype=np.int64),
            rkn_size,
        )
    return (
        np.concatenate(feats),
        np.concatenate(labels),
        np.concatenate(slacks),
        np.concatenate(qids),
        rkn_size,
    )
