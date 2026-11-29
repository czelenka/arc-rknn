# AG-P26g (b1): MSMARCO kNN id cache, policy_probe.py's kNN block verbatim (lines 30-42 of rankdomain/policy_probe.py), outputs to scratch.
import sys, os, time, hashlib, numpy as np, torch
sys.path.insert(0, "rankdomain")
from arcdata import load
DS, KH, DEV, OUT = "msmarco_holdout", 256, "cuda", sys.argv[1]
T0 = time.perf_counter()
X, Q, rk = load(DS); n, d = X.shape; tl = time.perf_counter() - T0
print(f"{DS}: n={n} d={d}, load {tl:.1f}s", flush=True)
fI, fD = f"{OUT}/rd_{DS}_knnI{KH}.i32", f"{OUT}/rd_{DS}_knnD2_{KH}.f32"
torch.cuda.reset_peak_memory_stats(); t = time.perf_counter()
Xt = torch.from_numpy(np.ascontiguousarray(X, dtype=np.float32)).to(DEV); sq = (Xt * Xt).sum(1)
I = np.empty((n, KH), np.int32); D2 = np.empty((n, KH), np.float32)
with torch.no_grad():
    for s in range(0, n, 1024):
        e = min(s + 1024, n)
        G = torch.addmm(sq[None, :], Xt[s:e], Xt.T, alpha=-2.0).add_(sq[s:e, None])
        G[torch.arange(e - s), torch.arange(s, e)] = float("inf")
        v, i = torch.topk(G, KH, dim=1, largest=False, sorted=True)
        I[s:e] = i.cpu().numpy(); D2[s:e] = v.clamp_(min=0).cpu().numpy()
        del G, v, i   # AG-P26g run 2: free the previous chunk before the next addmm (peak under 10 GiB); arithmetic unchanged
        if s < 4096:   # first four chunks
            pk = torch.cuda.max_memory_reserved() / 2**30; print(f"after chunk {s // 1024 + 1}: GPU peak reserved {pk:.2f} GiB", flush=True)
            if pk > 10: sys.exit("over 10 GiB, stopped")
del Xt; torch.cuda.empty_cache(); tk = time.perf_counter() - t
I.tofile(fI); D2.tofile(fD); tw = time.perf_counter() - t
print(f"kNN ids ready: GPU pass {tk:.1f}s, with the two file writes {tw:.1f}s (load {tl:.1f}s before); GPU peak allocated {torch.cuda.max_memory_allocated() / 2**30:.2f} GiB, reserved {torch.cuda.max_memory_reserved() / 2**30:.2f} GiB; torch {torch.__version__}", flush=True)
md5 = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest()
for f, g in ((fI, f"data/cache/rd_{DS}_knnI{KH}.i32"), (fD, f"data/cache/rd_{DS}_knnD2_{KH}.f32")):
    a, b = md5(f), md5(g); print(f"md5 {os.path.basename(f)} scratch {a} cache {b} equal {a == b}", flush=True)
I0 = np.fromfile(f"data/cache/rd_{DS}_knnI{KH}.i32", np.int32).reshape(n, KH); D0 = np.fromfile(f"data/cache/rd_{DS}_knnD2_{KH}.f32", np.float32).reshape(n, KH)
ri = (I0 != I).any(1); print(f"ids: rows differing {int(ri.sum())}, entries differing {int((I0 != I).sum())}; d2: entries differing {int((D0 != D2).sum())}, max abs diff {float(np.abs(D0 - D2).max()):.3e}", flush=True)
if ri.any():   # differing ids at equal d2 = tie order only
    same_set = sum(np.array_equal(np.sort(I0[r]), np.sort(I[r])) for r in np.flatnonzero(ri)); print(f"rows with differing ids but the same id set: {same_set}", flush=True)
