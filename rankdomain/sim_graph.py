# Local search simulator, part 1: build an HNSW with the hnswlib wheel on
# given build coordinates, parse its links out of the saved file and keep them in row (label) order: level-0 lists (n x maxM0,
# -1 padded), upper levels as CSR per level, entry point and max level. sim_search.py runs the search policies on it in numba
# and counts distance computations (the cluster runs time them).
# Arms: the build coordinates differ, the stored per-point extra term ee = |e(x)|^2 = R^2 - r_kref(x)^2 of the arc
# is the same in every arm, so query distances (q at (q, 0, 0): D = d^2 + ee) are identical and only the topology differs.
#   raw   [x]                          (d coordinates; topology kref-free, a raw graph of another kref is reused)
#   plain [x, sqrt(R^2 - r^2), 0]
#   arc   [x, z cos theta, z sin theta] (arcdata.arc_extra)
# r = decoded c2m radius at kref (code_<ds>.npz; exact radius from the kNN cache for subsets without a code, e.g. sift100k).
#   python rankdomain/sim_graph.py <ds> <arm> [kref=256] [M=16] [efC=200] [--threads N] [--force]
#       -> data/cache/sim_<ds>_<arm>_kref<kref>_M<M>.npz
#   python rankdomain/sim_graph.py msmarco_holdout legacy   -> the older graph sim_msmarco_holdout_M16.npz (+ _lift.f32)
#       rewritten as sim_msmarco_holdout_arc_kref32_M16.npz (acceptance check of the new search on the old graph)
#   python rankdomain/sim_graph.py sift100k knn              -> kNN cache of a subset (GPU, chunked, float32 as pd_lists.py)
import sys, os, time, glob, numpy as np
sys.path.insert(0, "rankdomain")
from arcdata import arc_extra

T0 = time.time()
def log(s): print(f"[{time.time() - T0:6.0f}s] {s}", flush=True)
SUB = {"sift100k": ("sift", 100_000)}      # smoke subsets: first n rows of the base
KH = 256


def base(DS):
    """float32 base rows in HRNN's row order."""
    if DS in SUB:
        sys.path.insert(0, "rskip/src"); from rskip.data import load_sift
        b, n = SUB[DS]; assert b == "sift"; return np.ascontiguousarray(load_sift(n=n))
    if DS in ("sift", "gist"):
        import h5py
        with h5py.File(f"data/modern/{ {'sift': 'sift-128-euclidean', 'gist': 'gist-960-euclidean'}[DS] }.hdf5", "r") as f:
            return np.ascontiguousarray(f["train"][:], np.float32)      # one float32 copy (GIST 3.8 GB)
    f = f"data/hrnn/{DS}/base.fbin"                                    # held-out sets: HRNN's base file if shipped, else the source
    if os.path.exists(f):
        h = np.fromfile(f, np.uint32, 2); return np.fromfile(f, np.float32, offset=8).reshape(int(h[0]), int(h[1]))
    from arcdata import load
    return load(DS)[0]


def knn(DS, X=None):
    """exact kNN ids (int32 n x 256) and squared distances (float32) of the base, self excluded; cached as pd_lists.py reads it.
    Computed here only for the smoke subsets; the 1M caches come from split_prep.py."""
    fI, fD = f"data/cache/rd_{DS}_knnI{KH}.i32", f"data/cache/rd_{DS}_knnD2_{KH}.f32"
    if not os.path.exists(fI):
        assert DS in SUB, f"{fI} missing (written by split_prep.py / policy_probe.py)"
        import torch
        X = base(DS) if X is None else X; n, d = X.shape
        Xt = torch.from_numpy(X).cuda(); sq = (Xt * Xt).sum(1); I = np.empty((n, KH), np.int32); D2 = np.empty((n, KH), np.float32)
        CH = 1024 if d <= 512 else 512
        with torch.no_grad():
            for s in range(0, n, CH):
                e = min(s + CH, n); G = torch.addmm(sq[None, :], Xt[s:e], Xt.T, alpha=-2.0).add_(sq[s:e, None])
                G[torch.arange(e - s), torch.arange(s, e)] = float("inf")
                v, i = torch.topk(G, KH, dim=1, largest=False, sorted=True); I[s:e] = i.cpu().numpy(); D2[s:e] = v.clamp_(min=0).cpu().numpy()
        del Xt, G; torch.cuda.empty_cache()
        I.tofile(fI + ".tmp"); D2.tofile(fD + ".tmp"); os.replace(fI + ".tmp", fI); os.replace(fD + ".tmp", fD); log(f"kNN {DS} -> {fI}")
    n = os.path.getsize(fI) // (4 * KH)
    return np.memmap(fI, np.int32, "r", shape=(n, KH)), np.memmap(fD, np.float32, "r", shape=(n, KH))


def code_tag(DS):
    """the code the radius comes from: "exact" (no code_<ds>.npz, smoke subsets), else SIM_CODE: unset -> "c2m" (tail only),
    <name> -> tail <name>_hi only, <name>:<KH> -> packed tail <name>_hic + exact head to KH, <name>:<KH>:drop -> the knot-drop
    tail <name>_hic_d<KH> (the index row); P1_KH50 is an alias of c2m:50."""
    if not os.path.exists(f"data/cache/code_{DS}.npz"): return "exact"
    c = os.environ.get("SIM_CODE") or "c2m"
    return "c2m:50" if c == "P1_KH50" else c


def radius(DS, n, ks):
    """{k: decoded radius (float64)} of the code code_tag(DS); subsets without a code: exact radius from the kNN cache."""
    tag = code_tag(DS)
    if tag != "exact":
        from codepack import Code
        z = np.load(f"data/cache/code_{DS}.npz"); name, kh, drop = (tag.split(":") + ["", ""])[:3]
        code = Code(z, name, int(kh), f"_hic_d{kh}" if drop == "drop" else True) if kh else Code(z, name)
        return {k: code.hi(np.arange(n), k) for k in ks}
    D2 = knn(DS)[1]; return {k: np.sqrt(D2[:, k - 1].astype(np.float64)) for k in ks}


def stale(out, DS, kref):
    """None if the cached graph was built on the current code (tag and ee), else the reason. Graphs without a tag: c2m / exact."""
    with np.load(out) as z: g = dict(code=z["code"] if "code" in z.files else None, ee=z["ee"])
    tag = str(g["code"]) if g["code"] is not None else ("exact" if code_tag(DS) == "exact" else "c2m")
    if tag != code_tag(DS): return f"built on code {tag}, SIM_CODE gives {code_tag(DS)}"
    r = radius(DS, len(g["ee"]), [kref])[kref]; dee = np.abs(g["ee"] - (r.max() ** 2 - r ** 2)).max() / r.max() ** 2
    return f"ee off by {dee:.2e} R^2 against code_{DS}.npz" if dee >= 1e-5 else None


def parse(path):
    """hnswlib saveIndex layout -> (labels of internal ids, level-0 links n x maxM0 internal, upper links per level, ep, maxlevel)."""
    b = np.fromfile(path, np.uint8); o = 0
    def rd(dt):
        nonlocal o
        v = np.frombuffer(b, dt, 1, o)[0]; o += np.dtype(dt).itemsize; return v
    off0, maxel, cnt, sz, lab_off, data_off = (int(rd(np.uint64)) for _ in range(6))
    maxlevel = int(rd(np.int32)); ep = int(rd(np.uint32)); maxM = int(rd(np.uint64)); maxM0 = int(rd(np.uint64)); rd(np.uint64); rd(np.float64); rd(np.uint64)
    L0 = b[o:o + cnt * sz].reshape(cnt, sz); o += cnt * sz
    lab = L0[:, lab_off:lab_off + 8].copy().view(np.uint64).ravel().astype(np.int64)
    c0 = L0[:, off0:off0 + 2].copy().view(np.uint16).ravel()
    l0 = L0[:, off0 + 4:off0 + 4 + 4 * maxM0].copy().view(np.int32).reshape(cnt, maxM0)
    l0[np.arange(maxM0)[None, :] >= c0[:, None]] = -1
    del L0
    per = 4 * maxM + 4; up = {}
    for i in range(cnt):
        s = int(np.frombuffer(b, np.uint32, 1, o)[0]); o += 4
        if s:
            blk = b[o:o + s]; o += s
            for lv in range(s // per):
                e = blk[lv * per:(lv + 1) * per]; c = int(e[:2].view(np.uint16)[0])
                up.setdefault(lv + 1, {})[i] = e[4:4 + 4 * c].view(np.int32).copy()
    assert o == len(b), (o, len(b))
    return lab, l0, up, ep, maxlevel, maxM0


def graph_arrays(lab, l0, up, ep, maxlevel):
    n = len(lab); inv = np.empty(n, np.int64); inv[lab] = np.arange(n)            # internal -> label is lab; links to labels
    A0 = np.where(l0 >= 0, lab[np.maximum(l0, 0)], -1).astype(np.int32)[inv]   # row order
    out = dict(adj0=A0, ep=lab[ep], maxlevel=maxlevel)
    for lv, dct in up.items():
        ids = np.array(sorted(dct, key=lambda i: lab[i]), np.int64)
        offs = np.concatenate([[0], np.cumsum([len(dct[i]) for i in ids])]).astype(np.int64)
        out[f"up{lv}_nodes"] = lab[ids]; out[f"up{lv}_off"] = offs
        out[f"up{lv}_ids"] = np.concatenate([lab[dct[i]] for i in ids]).astype(np.int32)
    return out


def gpath(DS, arm, kref, M): return f"data/cache/sim_{DS}_{arm}_kref{kref}_M{M}.npz"


def build(DS, arm, kref=256, M=16, EFC=200, threads=16, force=False):
    out = gpath(DS, arm, kref, M); reuse_raw = not force          # a stale code changes ee only: raw topology still reusable
    if os.path.exists(out) and not force:
        why = stale(out, DS, kref)
        if why is None: log(f"{out} exists (code {code_tag(DS)})"); return out
        log(f"{out} {why}: rebuilding"); force = True
    X = base(DS); n, d = X.shape
    r = radius(DS, n, [kref])[kref]; E, th = arc_extra(r)
    ee = (E.astype(np.float64) ** 2).sum(1)                       # the arc's stored |e|^2 in every arm
    meta = dict(ee=ee, theta=th, R=float(r.max()), kref=kref, M=M, efc=EFC, arm=arm, code=code_tag(DS))
    if arm == "raw" and reuse_raw:                                 # raw topology depends on neither kref nor the code
        for f in glob.glob(f"data/cache/sim_{DS}_raw_kref*_M{M}.npz"):
            with np.load(f) as z: g = dict(z)
            g.update(meta); np.savez(out, **g); log(f"raw graph reused from {f} -> {out}"); return out
    if arm == "raw": B = X
    else:
        B = np.empty((n, d + 2), np.float32); B[:, :d] = X
        if arm == "arc": B[:, d:] = E
        else: B[:, d] = np.sqrt(np.maximum(r.max() ** 2 - r ** 2, 0)).astype(np.float32); B[:, d + 1] = 0
    del X
    import hnswlib
    log(f"{DS} {arm} kref={kref}: n={n} d={d} build dims {B.shape[1]}, theta_max {th / np.pi:.4f} pi; building M={M} efC={EFC} threads={threads}")
    t = time.time(); ix = hnswlib.Index("l2", B.shape[1]); ix.init_index(max_elements=n, M=M, ef_construction=EFC, random_seed=1)
    ix.add_items(B, np.arange(n), num_threads=threads); bs = time.time() - t
    log(f"built in {bs:.0f}s"); tmp = out[:-4] + ".hnsw"; ix.save_index(tmp); del ix, B
    lab, l0, up, ep, maxlevel, maxM0 = parse(tmp); os.remove(tmp)
    g = graph_arrays(lab, l0, up, ep, maxlevel); g.update(meta); g["build_s"] = bs
    np.savez(out + ".tmp.npz", **g); os.replace(out + ".tmp.npz", out)
    deg = (g["adj0"] >= 0).sum(1)
    log(f"saved {out}: level-0 degree mean {deg.mean():.1f}, maxlevel {maxlevel}, upper nodes {[len(up[l]) for l in sorted(up)]}")
    return out


def legacy(DS="msmarco_holdout"):
    """Older graph (arc_kref32_dec, M=16, efC 200) -> new cache layout, ee from its lifted rows, checked against the code."""
    out = gpath(DS, "arc", 32, 16)
    if os.path.exists(out): log(f"{out} exists"); return out
    g = dict(np.load(f"data/cache/sim_{DS}_M16.npz")); n = len(g["adj0"])
    fl = f"data/cache/sim_{DS}_lift.f32"; dl = os.path.getsize(fl) // (4 * n)
    XL = np.memmap(fl, np.float32, "r", shape=(n, dl)); ee = (np.asarray(XL[:, dl - 2:], np.float64) ** 2).sum(1)
    r = radius(DS, n, [32])[32]; E, th = arc_extra(r); ee2 = (E.astype(np.float64) ** 2).sum(1)
    log(f"legacy ee vs recomputed from the code: max abs diff {np.abs(ee - ee2).max():.3e} (|ee| max {ee.max():.3e}), theta {g['theta']:.6f} vs {th:.6f}")
    g.update(ee=ee, R=float(r.max()), kref=32, M=16, efc=200, arm="arc"); np.savez(out, **g); log(f"-> {out}"); return out


if __name__ == "__main__":
    av = sys.argv[1:]; TH = 16
    if "--threads" in av: i = av.index("--threads"); TH = int(av[i + 1]); del av[i:i + 2]
    a = [x for x in av if not x.startswith("--")]
    DS, arm = a[0], a[1]
    if arm == "legacy": legacy(DS)
    elif arm == "knn": knn(DS)
    else:
        kref = int(a[2]) if len(a) > 2 else 256; M = int(a[3]) if len(a) > 3 else 16; EFC = int(a[4]) if len(a) > 4 else (200 if M == 16 else 400)
        build(DS, arm, kref, M, EFC, TH, "--force" in sys.argv)
