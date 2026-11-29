# Pure truncation of a CSR edge file (pd_lists.py c<W> format: .off int64 n+1, .i32 ids) to the first W entries per row,
# with a check that every capped row equals the first min(len, W) entries of the source row.
#   python rankdomain/edges_cap.py data/cache/rd_<ds>_pdc<kpd>_W<Wsrc> 16,32,64[,128] [--force]  -> data/cache/rd_<ds>_pdc<kpd>_W<W>.{off,i32}
import sys, os, re, numpy as np

src = sys.argv[1]; Ws = [int(w) for w in sys.argv[2].split(",")]; FORCE = "--force" in sys.argv
off = np.fromfile(src + ".off", np.int64); ids = np.fromfile(src + ".i32", np.int32); n = len(off) - 1; c = np.diff(off)
assert off[0] == 0 and off[-1] == len(ids)
Wsrc = int(re.search(r"_W(\d+)$", src).group(1))
for W in Ws:
    assert W <= Wsrc
    dst = re.sub(r"_W\d+$", f"_W{W}", src)
    if FORCE or not os.path.exists(dst + ".off"):
        pos = np.arange(len(ids)) - np.repeat(off[:-1], c)
        ids[pos < W].tofile(dst + ".i32"); np.concatenate([[0], np.cumsum(np.minimum(c, W))]).astype(np.int64).tofile(dst + ".off"); del pos
    o2 = np.fromfile(dst + ".off", np.int64); i2 = np.fromfile(dst + ".i32", np.int32); c2 = np.diff(o2)
    assert len(o2) == n + 1 and o2[-1] == len(i2) and (c2 == np.minimum(c, W)).all()
    assert np.array_equal(i2, ids[np.repeat(off[:-1], c2) + (np.arange(len(i2)) - np.repeat(o2[:-1], c2))])
    print(f"{dst}: n={n} entries {len(i2)} ({4 * len(i2) / n + 8:.1f} B/pt), rows cut {(c > W).mean():.4f}, prefix check ok", flush=True)
