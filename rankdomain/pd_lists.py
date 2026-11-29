# Power-distance edge lists for the arc's best-first search.
# For each base point y the points x with y in kNN_kpd(x), i.e. d(y,x) <= r_kpd(x), ranked by d(y,x)^2 - r_kpd(x)^2 (most
# negative first), first P kept: the arc's answer if the query sat at y. The ids come from the exact kNN pass that gives
# the k-distances anyway (float32 here: only the order matters), on the GPU if there is one, else on the CPU.
# Rows in HRNN's order (arcdata.load), raw int32 n x P, -1 padded, read by arc_search --pd.
#   python rankdomain/pd_lists.py sift|gist|<base>_holdout 32,100 [P=32]  -> data/cache/rd_<ds>_pd<kpd>_P<P>.i32
# CSR (seeded-list search): P given as cW (e.g. c256) writes each list untruncated up to W entries as
#   data/cache/rd_<ds>_pdc<kpd>_W<W>.off (int64 n+1) and .i32 (ids), read by arc_search --pdc. The kNN pass is taken from
#   the cache data/cache/rd_<ds>_knnI256.i32 / _knnD2_256.f32 when present.
import sys, os, time, numpy as np, torch
sys.path.insert(0, "rankdomain")
from arcdata import load, load_dataset, STEMS

DS, KPD = sys.argv[1], [int(k) for k in sys.argv[2].split(",")]
PA = sys.argv[3] if len(sys.argv) > 3 else "32"; CSR = PA.startswith("c"); P = int(PA.lstrip("c"))
DEV = "cuda" if torch.cuda.is_available() else "cpu"
T0 = time.time()
K = max(KPD); CACHE = f"data/cache/rd_{DS}_knnI256.i32"
if K <= 256 and os.path.exists(CACHE): n = os.path.getsize(CACHE) // (4 * 256); d = 0   # rows from the cache alone (re-split sets have no load())
else: X = load_dataset(DS) if DS in STEMS else load(DS)[0]; n, d = X.shape   # sift/gist: base rows only (no k-distance table needed)
if K <= 256 and os.path.exists(CACHE):
    I = np.fromfile(CACHE, np.int32).reshape(n, 256)[:, :K]; D2 = np.fromfile(f"data/cache/rd_{DS}_knnD2_256.f32", np.float32).reshape(n, 256)[:, :K]
    print(f"kNN from {CACHE}", flush=True); n_ = 0
else:
    Xt = torch.from_numpy(np.ascontiguousarray(X, dtype=np.float32)).to(DEV); sq = (Xt * Xt).sum(1)
    I = np.empty((n, K), np.int32); D2 = np.empty((n, K), np.float32); n_ = n
CH = 1024 if DEV == "cpu" or d > 512 else 2048
with torch.no_grad():
    for s in range(0, n_, CH):
        e = min(s + CH, n)
        G = torch.addmm(sq[None, :], Xt[s:e], Xt.T, alpha=-2.0).add_(sq[s:e, None])
        G[torch.arange(e - s), torch.arange(s, e)] = float("inf")
        v, i = torch.topk(G, K, dim=1, largest=False, sorted=True)
        I[s:e] = i.cpu().numpy(); D2[s:e] = v.clamp_(min=0).cpu().numpy()
        if s // CH % 100 == 0: print(f"[{time.time() - T0:6.0f}s] knn {e}/{n} on {DEV}", flush=True)
for kp in KPD:
    y = I[:, :kp].ravel(); x = np.repeat(np.arange(n, dtype=np.int32), kp)
    key = (D2[:, :kp] - D2[:, kp - 1:kp]).ravel()           # d(y,x)^2 - r_kpd(x)^2 <= 0
    o = np.lexsort((key, y)); y, x = y[o], x[o]
    pos = np.arange(len(y)) - np.searchsorted(y, np.arange(n))[y]
    c = np.bincount(y, minlength=n)
    if CSR:
        ok = pos < P; f = f"data/cache/rd_{DS}_pdc{kp}_W{P}"
        x[ok].astype(np.int32).tofile(f + ".i32"); np.concatenate([[0], np.cumsum(np.minimum(c, P))]).astype(np.int64).tofile(f + ".off")
        print(f"[{time.time() - T0:6.0f}s] {DS} k_pd={kp} CSR W={P}: {ok.sum()} entries, {4 * ok.sum() / n + 8:.0f} B/pt -> {f}.i32/.off; reverse list "
              f"length mean {c.mean():.1f} p50 {np.median(c):.0f} p90 {np.percentile(c, 90):.0f} p99 {np.percentile(c, 99):.0f} max {c.max()}, "
              f"empty {(c == 0).mean():.4f}, truncated at W {(c > P).mean():.4f} (entries cut {1 - ok.sum() / len(y):.4f}); kNN on {DEV}", flush=True)
        continue
    L = np.full((n, P), -1, np.int32); ok = pos < P; L[y[ok], pos[ok]] = x[ok]
    L.tofile(f"data/cache/rd_{DS}_pd{kp}_P{P}.i32")
    print(f"[{time.time() - T0:6.0f}s] {DS} k_pd={kp}: reverse list length mean {c.mean():.1f} p50 {np.median(c):.0f} p99 {np.percentile(c, 99):.0f}, "
          f"empty {(c == 0).mean():.4f}, full (>= {P}) {(c >= P).mean():.3f} -> data/cache/rd_{DS}_pd{kp}_P{P}.i32", flush=True)
