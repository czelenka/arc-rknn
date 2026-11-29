# AG-P26g (a): SIFT K=256 exact kNN table, the producer of data/cache/sift_knn256_f64.npy (rskip.scale.ground_truth -> knn_graph_gpu), output to scratch.
import sys, time, hashlib, numpy as np, torch
sys.path.insert(0, "rskip/src")
from rskip.scale import knn_graph_gpu, load_dataset, settings
OUT = sys.argv[1]; T0 = time.perf_counter()
X = load_dataset("sift").astype(np.float32); tl = time.perf_counter() - T0
torch.cuda.reset_peak_memory_stats()
t = time.perf_counter(); skd = knn_graph_gpu(X); torch.cuda.synchronize(); tk = time.perf_counter() - t   # as ground_truth times it
print(f"[sift] kNN graph n={len(X)} K={settings.K_MAX}: {tk:.1f}s (load {tl:.1f}s); GPU peak allocated {torch.cuda.max_memory_allocated() / 2**30:.2f} GiB, reserved {torch.cuda.max_memory_reserved() / 2**30:.2f} GiB; torch {torch.__version__}", flush=True)
np.save(OUT, skd); print(f"saved {OUT}, total wall {time.perf_counter() - T0:.1f}s", flush=True)
ref = np.load("data/cache/sift_knn256_f64.npy", mmap_mode="r")
print(f"array_equal vs data/cache/sift_knn256_f64.npy: {ref.shape == skd.shape and bool(np.array_equal(ref, skd))}; max abs diff {float(np.abs(np.asarray(ref) - skd).max()):.3e}", flush=True)
md5 = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest()
print(f"md5 scratch {md5(OUT)} cache {md5('data/cache/sift_knn256_f64.npy')}", flush=True)
