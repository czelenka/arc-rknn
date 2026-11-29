# Codes for the same-node index: one npz per dataset with the operating points of the k-distance code,
# encoded on the GPU from the K=256 table in the row order of lift_same_node.py, decoded with numpy (class Code).
# Two-sided points (c2a 6 knots eta 0.1, c2b 9 knots eta 0.05) give a central estimate for answering without verification; one-sided points (c1a 4 knots eta 0.1 gap step 2, c1b 9 knots eta
# 0.05 step 3) carry the upper envelope (recall 1 by construction) and the lower envelope for the
# accept / verify / reject band. Radii floored (floored()) so that every point (duplicates included) has a code.
# c2m: two-sided, 39 knots eta 0.005, rate weight 0.01 eta, aimed at the geometric midpoint
# of r_k and r_{k+1} (every value in [r_k, r_{k+1}) answers exactly); r_257 by the exponent law on K=256 tables.
#   python rankdomain/codepack.py sift|gist|t2i_holdout [c2m,...]      -> data/cache/code_<ds>.npz
# `--pack` adds to the npz, next to the unchanged c2m keys, the P1-feasible tail c2m_hic (knot
# deltas in [0, 255]), the exact heads c2m_head{32,50} (lattice ceil of ln r_k, uint8 increments with error feedback),
# and the block rows of the variants in VARIANTS exactly as arc_search.cpp reads them (layout: pack_rows).
#   python rankdomain/codepack.py msong_holdout2 c2m --pack      (encode c2m on a new base, then head + rows)
#   python rankdomain/codepack.py sift --pack                    (head + rows on the existing c2m)
#   python rankdomain/codepack.py sift --check                   (acceptance checks of the stored keys)
#   python rankdomain/codepack.py sift c2m48 --pack              (48-knot tail, heads K_H 50 / 64, keys c2m48_*)
#   KTAB=512 python rankdomain/codepack.py sift c2m48k500 --pack (range to k_max 500 on the K = 512 table, keys c2m48k500_*)
import sys, os, time, json, numpy as np

POINTS = {"c2a": (6, 0.1, 0.004, True, 0), "c2b": (9, 0.05, 0.004, True, 0),
          "c1a": (4, 0.1, 0.004, False, 2), "c1b": (9, 0.05, 0.004, False, 3), "c2m": (48, 0.005, 0.00005, True, 0),
          "c2m48": (64, 0.005, 0.00005, True, 0),   # c2m48: the same recipe with the knot budget raised
          # from 48 to 64 nominal knots, which knot_grid(8, 256, J, 0.5) rounds to 48 distinct knots (c2m: 39)
          "c2m48k500": (64, 0.005, 0.00005, True, 0)}   # for k = 500: c2m48's 48 knots plus 298, 353, 423, 500 (knots_of), k_max 500;
          # needs the K = 512 table (KTAB=512); the c2m48 keys are not touched
MID = {"c2m", "c2m48", "c2m48k500"}
KMIN, K, CH = 8, 256, 32768
KMAX = {"c2m48k500": 500}   # codes whose range ends above 256 (the module's K is set to this value in __main__)
HEAD_KH = {"c2m": (32, 50), "c2m48": (50, 64), "c2m48k500": (64,)}
FMT = {"U": 0, "P1": 1, "P2": 2}
# per code: constrained tails (key suffix, K_H of the knot drop whose stored knots are constrained; 0 = every knot) and the
# variants, name -> (tail format, K_H, knots below K_H dropped, key suffix of the tail it packs). c2m: the index stores P1 at
# K_H = 50, with or without the knot drop; the other variants are alternatives (code_heldout.py). c2m48: the 48-knot code, K_H = 64.
CONSTRAINTS = {"c2m": (("_hic", 0), ("_hic_d50", 50)), "c2m48": (("_hic", 0), ("_hic_d64", 64)), "c2m48k500": (("_hic", 0), ("_hic_d64", 64))}
VARIANTS = {"c2m": {"P1_KH50": (1, 50, False, "_hic"), "P1_KH50_drop": (1, 50, True, "_hic_d50"), "P1_KH32": (1, 32, False, "_hic"),
                    "P2_KH50": (2, 50, False, "_hic"), "U_KH50": (0, 50, False, "_hic")},
            "c2m48": {"P1_KH64": (1, 64, False, "_hic"), "P1_KH64_drop": (1, 64, True, "_hic_d64"), "P1_KH50": (1, 50, False, "_hic")},
            "c2m48k500": {"P1_KH64": (1, 64, False, "_hic"), "P1_KH64_drop": (1, 64, True, "_hic_d64")}}


def knots_of(name, J):
    """Knot list of a code: knot_grid(8, 256, J, 0.5) as before; a code with KMAX > 256 continues that grid's spacing in k^-1/2
    beyond 256 (about four knots per doubling) and ends at KMAX, so its knots up to 256 are those of the K = 256 code."""
    from codec import knot_grid
    ks = knot_grid(KMIN, 256, J, 0.5); Kx = KMAX.get(name, 256)
    if Kx > 256:
        s = (KMIN ** -0.5 - 256 ** -0.5) / (J - 1); g = 256 ** -0.5 - s * np.arange(1, 64); g = g[g > Kx ** -0.5]
        ks = np.append(ks, np.append(np.round(g ** -2).astype(int), Kx))
    return ks


class Code:
    """numpy decoder: hi(idx, k) upper bound / central estimate, lo(idx, k) lower bound (one-sided points only).
    hic=True reads the P1-feasible tail <name>_hic (a string: that key suffix, e.g. "_hic_d50"); head=K_H answers k <= K_H from
    the exact head <name>_head<K_H>."""
    def __init__(self, z, name, head=0, hic=False):
        self.ks = z[name + "_ks"]; eta = float(z[name + "_eta"]); self.mq = z["cen"][z["cls"]]
        q = (eta / self.mq)[:, None]
        self.A = z[name + (hic if isinstance(hic, str) else "_hic" if hic else "_hi")].astype(np.float64) * q
        self.Al = z[name + "_lo"].astype(np.float64) * q if name + "_lo" in z else None
        self.bits = float(z[name + "_bits"])
        self.KH = head
        self.G = z[f"{name}_head{head}"].astype(np.float64) * q if head else None

    def _at(self, A, idx, k):
        j = max(int(np.searchsorted(self.ks, k, side="left")), 1); ka, kb = self.ks[j - 1], self.ks[j]; s = (k - ka) / (kb - ka)
        a, b, mm = A[idx, j - 1], A[idx, j], self.mq[idx]
        return np.exp(a + np.log((1 - s) + s * np.exp(mm * (b - a))) / mm)

    def hi(self, idx, k):
        if self.KH and k <= self.KH: return np.exp(self.G[idx, k - KMIN])
        return self._at(self.A, idx, k)

    def lo(self, idx, k): return self._at(self.Al, idx, k)


def base_table(ds):
    """K=256 float64 table in the runner's row order."""
    # KTAB=<K> in the environment: the K-column table data/cache/rd_<ds>_knn<K>.npy (the K = 512 tables of sift and msmarco_holdout, for k = 500)
    if os.environ.get("KTAB"): return np.load(f"data/cache/rd_{ds}_knn{os.environ['KTAB']}.npy", mmap_mode="r")
    if ds.endswith("_holdout2"):   # re-split bases (split_prep.py): exact K=257 table
        return np.load(f"data/cache/rd_{ds}_knn257.npy", mmap_mode="r")
    if ds.endswith("_holdout"):
        f = f"data/cache/rd_{ds}_knn256.npy"
        if not os.path.exists(f) and os.path.exists(f"data/cache/rd_{ds}_knn257.npy"): return np.load(f"data/cache/rd_{ds}_knn257.npy", mmap_mode="r")   # dbpedia_holdout
        if not os.path.exists(f):
            sys.path.insert(0, "rskip/src")
            from rskip.data import load_dataset
            from rskip.scale import knn_graph_gpu
            X = load_dataset(ds.replace("_holdout", "")); QID = np.random.default_rng(1).choice(len(X), 1000, replace=False)
            keep = np.ones(len(X), bool); keep[QID] = False
            t = time.time(); T = knn_graph_gpu(np.ascontiguousarray(X[keep]), K=K, chunk=512 if X.shape[1] <= 512 else 96); np.save(f, T)   # 1M x 1024 in float64 is 8 GB on the GPU; 512-row chunks overflow 24 GB
            print(f"{f}: {T.shape} in {time.time() - t:.0f}s", flush=True)
        return np.load(f, mmap_mode="r")
    f = f"data/cache/{ds}_knn256_f64.npy"      # for gist the K=400 table stands in; same exact GPU distances
    return np.load(f if os.path.exists(f) else f"data/cache/rd_{ds}_knn400.npy", mmap_mode="r")


def floored(Tab):
    """Radii the encoders see: the K=256 columns floored at 1e-3 of the median r_1 (duplicates get a code); and the floor."""
    fl = 1e-3 * float(np.median(Tab[::100, 0]))
    return np.maximum(np.asarray(Tab[:, :K]), fl), fl


def head_encode(Tn, mq, KH, eta):
    """g_k = ceil(ln r_k / u) on the point's lattice u = eta / mq, k = 8..KH (non-decreasing); stored as uint8
    increments with error feedback: gh_8 = g_8, gh_k = gh_{k-1} + min(255, g_k - gh_{k-1}), so gh_k <= g_k with equality
    unless an increment was clipped. Returns gh int32 (n, KH - 7), clipped increments, rows with a clip."""
    u = eta / mq
    g = np.ceil(np.log(Tn[:, KMIN - 1:KH]) / u[:, None] - 1e-9).astype(np.int64)
    assert (np.diff(g, 1) >= 0).all()
    gh = np.empty_like(g); gh[:, 0] = g[:, 0]; clip = np.zeros(len(g), bool); nclip = 0
    for i in range(1, g.shape[1]):
        inc = g[:, i] - gh[:, i - 1]; c = inc > 255; nclip += int(c.sum()); clip |= c
        gh[:, i] = gh[:, i - 1] + np.minimum(inc, 255)
    return gh.astype(np.int32), nclip, clip


def p1_constrain(hi, ks, eta, mq, logmid, j0=0):
    """P1 stores uint8 knot deltas: rows whose c2m deltas at the stored knots (j > j0) leave [0, 255] are re-encoded with the
    codec's fixed windows (zero rate inside, 1e6 outside, Q widened 24 -> 96 -> 384; knots up to j0 unconstrained); the residue
    (rows with one jump above 255 lattice units) is raised backwards, h_j = max(h_j, h_{j+1} - 255) for j >= j0. logmid(rows) ->
    the midpoint targets of those rows on DEV. Returns the feasible copy and the counts."""
    import torch
    from codec import Codec, DEV
    hi = hi.copy(); J = hi.shape[1]; D = np.diff(hi[:, j0:], 1)
    st = dict(deltas_over_255=int((D > 255).sum()), deltas_negative=int((D < 0).sum()))
    bad = np.flatnonzero((D < 0).any(1) | (D > 255).any(1)); st["rows_reencoded"] = int(len(bad))
    h0, h1 = int(hi[:, 0].min()), int(hi[:, 0].max()); wide = (-(1 << 20), torch.zeros(1 << 21, dtype=torch.float64, device=DEV))
    bits = [(h0 - (1 << 18), torch.zeros(h1 - h0 + (1 << 19), dtype=torch.float64, device=DEV))] + [wide] * j0 + [(0, torch.zeros(256, dtype=torch.float64, device=DEV))] * (J - 1 - j0)
    for Q in (24, 96, 384):
        if len(bad) == 0: break
        cw = Codec(ks, eta, "vol", Q=Q, lam=1.0, two_sided=True); cw.bits = bits; cw.fixed = True
        hi[bad] = cw.encode(logmid(bad), torch.tensor(mq[bad], device=DEV), chunk=max(1, 2 ** 24 // Q ** 2)).cpu().numpy().astype(np.int32)
        D = np.diff(hi[bad][:, j0:], 1); bad = bad[(D < 0).any(1) | (D > 255).any(1)]
    st["rows_raised"] = int(len(bad))
    for x in bad:
        for j in range(J - 2, j0 - 1, -1): hi[x, j] = max(hi[x, j], hi[x, j + 1] - 255)
    D = np.diff(hi[:, j0:], 1); assert D.min() >= 0 and D.max() <= 255, (D.min(), D.max())
    return hi, st


def j0_of(ks, KH, drop):
    """First stored knot: the largest j with ks[j] <= K_H when the knots below K_H are dropped (for k > K_H the bracketing
    knots j-1, j of Code._at satisfy j-1 >= j0), else 0."""
    return int(np.searchsorted(ks, KH, side="right") - 1) if drop and KH else 0


def widths(hi, j0, fmt):
    """lo, w per stored knot as arc_search Code::derive_widths: lo = min over points of the field (h_{j0}, then the knot
    deltas), w = bit length of max - min; the first field is a plain int32 (lo 0, w 32) except in P2; P1 deltas 8 bits,
    U offsets 16 bits (informational)."""
    h = hi[:, j0:].astype(np.int64); v = np.hstack([h[:, :1], np.diff(h, 1)]); mn, mx = v.min(0), v.max(0)
    lo = [int(x) for x in mn]; w = [int(x).bit_length() or 1 for x in (mx - mn)]
    if fmt != 2: lo[0] = 0; w[0] = 32
    if fmt == 1:
        assert max(w[1:]) <= 8, "P1: knot delta range exceeds uint8"
        w[1:] = [8] * (len(w) - 1)
    if fmt == 0: w[1:] = [16] * (len(w) - 1)
    return lo, w


def row_bytes(fmt, Jt, KH, w):
    T = 4 + 2 * Jt if fmt == 0 else 4 + Jt - 1 if fmt == 1 else (sum(w) + 7) // 8
    H = 2 + (KH - 8) if KH else 0
    return T, H, 2 + T + H


def pack_rows(hi, cls, gh, fmt, j0, KH, lo, w):
    """Block rows (n, R) uint8 in the layout arc_search.cpp reads: F | cls | tail (knots j0..J-1 in format fmt) | head (int16 off8 = gh_8 - h_{j0},
    uint8 increments of gh). gh: the head_encode output for K_H (None when KH == 0)."""
    n, J = hi.shape; Jt = J - j0; h = hi[:, j0:].astype(np.int64); T, H, R = row_bytes(fmt, Jt, KH, w)
    rows = np.zeros((n, R), np.uint8); rows[:, 0] = fmt | (4 if KH else 0); rows[:, 1] = cls
    t = rows[:, 2:2 + T]; d = np.diff(h, 1)
    if fmt == 0:
        t[:, :4] = h[:, 0].astype(np.int32).view(np.uint8).reshape(n, 4)
        off = h - h[:, :1]; assert off.min() >= -32768 and off.max() <= 32767
        t[:, 4:] = off.astype(np.int16).view(np.uint8).reshape(n, 2 * Jt)
    elif fmt == 1:
        t[:, :4] = h[:, 0].astype(np.int32).view(np.uint8).reshape(n, 4)
        v = d - np.asarray(lo[1:], np.int64)[None]; assert v.min() >= 0 and v.max() <= 255
        t[:, 4:] = v.astype(np.uint8)
    else:
        v = np.hstack([h[:, :1], d]) - np.asarray(lo, np.int64)[None]; wa = np.asarray(w)
        assert v.min() >= 0 and (v < (np.int64(1) << wa)[None]).all() and wa.max() <= 24
        bits = np.zeros((n, T * 8), np.uint8); pos = 0
        for i in range(Jt):   # field i: w[i] bits, LSB first, in knot order
            for b in range(w[i]): bits[:, pos + b] = (v[:, i] >> b) & 1
            pos += w[i]
        t[:] = np.packbits(bits, axis=1, bitorder="little")
    if KH:
        hb = rows[:, 2 + T:]; g = gh.astype(np.int64); off8 = g[:, 0] - h[:, 0]
        assert off8.min() >= -32768 and off8.max() <= 32767, "head: off8 outside int16"
        hb[:, :2] = off8.astype(np.int16).view(np.uint8).reshape(n, 2)
        inc = np.diff(g, 1); assert inc.min() >= 0 and inc.max() <= 255
        hb[:, 2:] = inc.astype(np.uint8)
    return rows


def unpack_rows(rows, fmt, j0, KH, lo, w, J):
    """Inverse of pack_rows: stored knots h (n, Jt) int64, head gh (n, KH - 7) int64 or None, class bytes."""
    n = len(rows); Jt = J - j0; T, H, R = row_bytes(fmt, Jt, KH, w); assert rows.shape[1] == R
    assert (rows[:, 0] == (fmt | (4 if KH else 0))).all()
    t = rows[:, 2:2 + T]
    if fmt == 2:
        bits = np.unpackbits(t, axis=1, bitorder="little"); pos = 0; v = np.zeros((n, Jt), np.int64)
        for i in range(Jt):
            for b in range(w[i]): v[:, i] |= bits[:, pos + b].astype(np.int64) << b
            pos += w[i]
        h = np.cumsum(v + np.asarray(lo, np.int64)[None], 1)
    else:
        h0 = np.ascontiguousarray(t[:, :4]).view(np.int32).reshape(n).astype(np.int64)
        if fmt == 0: h = h0[:, None] + np.ascontiguousarray(t[:, 4:]).view(np.int16).reshape(n, Jt).astype(np.int64)
        else: h = h0[:, None] + np.hstack([np.zeros((n, 1), np.int64), np.cumsum(t[:, 4:].astype(np.int64) + np.asarray(lo[1:], np.int64)[None], 1)])
    gh = None
    if KH:
        hb = rows[:, 2 + T:]; off8 = np.ascontiguousarray(hb[:, :2]).view(np.int16).reshape(n).astype(np.int64)
        gh = (h[:, 0] + off8)[:, None] + np.hstack([np.zeros((n, 1), np.int64), np.cumsum(hb[:, 2:].astype(np.int64), 1)])
    return h, gh, rows[:, 1]


def hic_of(z, name, variant):
    """The constrained tail a variant packs (VARIANTS key suffix)."""
    return z[name + VARIANTS[name][variant][3]]


def rows_of(z, name, variant):
    """Block rows of a variant: stored in the npz for the P1 variants, packed on the fly (deterministic) for U and P2."""
    if f"{name}_blk_{variant}" in z: return z[f"{name}_blk_{variant}"]
    fmt, KH, drop, _ = VARIANTS[name][variant]; ks = z[name + "_ks"]; j0 = j0_of(ks, KH, drop)
    return pack_rows(hic_of(z, name, variant), z["cls"], z[f"{name}_head{KH}"] if KH else None, fmt, j0, KH, z[f"{name}_lo_{variant}"].tolist(), z[f"{name}_w_{variant}"].tolist())


def code_from_rows(z, name, variant, rows=None):
    """Decoder over the unpacked rows of a variant (what the index holds): a Code whose A and G come from the bytes."""
    fmt, KH, drop, _ = VARIANTS[name][variant]; ks = z[name + "_ks"]; j0 = j0_of(ks, KH, drop); J = len(ks)
    lo, w = z[f"{name}_lo_{variant}"].tolist(), z[f"{name}_w_{variant}"].tolist()
    if rows is None: rows = rows_of(z, name, variant)
    h, gh, cls = unpack_rows(rows, fmt, j0, KH, lo, w, J)
    hi = np.empty((len(rows), J), np.int64); hi[:, j0:] = h; hi[:, :j0] = h[:, :1]   # dropped knots are never read
    zz = {name + "_ks": ks, name + "_eta": z[name + "_eta"], "cen": z["cen"], "cls": cls, name + "_hi": hi, name + "_bits": z[name + "_bits"]}
    if KH: zz[f"{name}_head{KH}"] = gh
    return Code(zz, name, head=KH)


def pack_main(ds, Tab, Tn, fl, m, outf, name="c2m"):
    """Constrained tail, heads, rows of VARIANTS into the npz (new keys only), then the acceptance checks."""
    import torch
    from codec import DEV
    z = {k: v for k, v in np.load(outf).items() if not k.startswith(f"{name}_blk_")}; ks = z[name + "_ks"]; eta = float(z[name + "_eta"]); mq = z["cen"][z["cls"]]; cls = z["cls"]
    hi = z[name + "_hi"]; n, J = hi.shape; t0 = time.time()
    def logmid(rows):   # the encoder's targets: log sqrt(r_k r_{k+1}), k = 1..K, r_257 exact or by the exponent law
        T1 = np.maximum(np.asarray(Tab[rows, K]), fl) if Tab.shape[1] > K else Tn[rows, K - 1] * (257 / 256) ** (1 / m[rows])
        L = np.log(Tn[rows]); return torch.tensor(0.5 * (L + np.hstack([L[:, 1:], np.log(T1)[:, None]])), device=DEV)
    for key, KHd in CONSTRAINTS[name]:   # all knots / the stored knots of the knot drop at K_H = KHd
        j0 = j0_of(ks, KHd, True)
        if name + key in z and "--force" not in sys.argv: print(f"  {name}{key} kept from the npz", flush=True); continue
        hic, st = p1_constrain(hi, ks, eta, mq, logmid, j0)
        z[name + key] = hic
        for k, v in st.items(): z[f"{name}{key}_{k}"] = np.int64(v)
        print(f"  {name}{key} P1 constraint (knots from j0 = {j0}, k >= {ks[j0]}): {st}  [{time.time() - t0:.0f}s]", flush=True)
    hic = z[name + "_hic"]
    for KH in HEAD_KH[name]:
        gh, nclip, clip = head_encode(Tn, mq, KH, eta)
        z[f"{name}_head{KH}"] = gh; z[f"{name}_head{KH}_nclip"] = np.int64(nclip); z[f"{name}_head{KH}_cliprows"] = np.int64(clip.sum())
        print(f"  head KH={KH}: clipped increments {nclip} in {int(clip.sum())} rows; off8 range {int((gh[:, 0] - hic[:, 0]).min())}..{int((gh[:, 0] - hic[:, 0]).max())}", flush=True)
    for v, (fmt, KH, drop, hkey) in VARIANTS[name].items():
        j0 = j0_of(ks, KH, drop); lo, w = widths(z[name + hkey], j0, fmt)
        rows = pack_rows(z[name + hkey], cls, z[f"{name}_head{KH}"] if KH else None, fmt, j0, KH, lo, w)
        if fmt == 1: z[f"{name}_blk_{v}"] = rows   # U and P2 rows are regenerated by rows_of (npz size)
        z[f"{name}_lo_{v}"] = np.asarray(lo, np.int32); z[f"{name}_w_{v}"] = np.asarray(w, np.int32)
        z[f"{name}_meta_{v}"] = np.asarray([fmt, j0, KH, rows.shape[1]], np.int32)
        print(f"  rows {v}: fmt {fmt} j0 {j0} (ks[j0] {ks[j0]}) KH {KH} row {rows.shape[1]} B (tail {row_bytes(fmt, J - j0, KH, w)[0]}, head {row_bytes(fmt, J - j0, KH, w)[1]})", flush=True)
    np.savez_compressed(outf, **z)
    print(f"  wrote {outf} ({os.path.getsize(outf) / 1e6:.1f} MB) [{time.time() - t0:.0f}s]", flush=True)
    check_main(ds, Tn, outf, name)


def check_main(ds, Tn, outf, name="c2m"):
    """Acceptance checks: rows unpack to the stored arrays exactly; the head equals a direct recomputation except after
    a clipped increment and is never below r_k otherwise; packed decodes (P1, P2, U) equal the array decode (1e-9 relative)."""
    z = np.load(outf); ks = z[name + "_ks"]; eta = float(z[name + "_eta"]); mq = z["cen"][z["cls"]]; hic = z[name + "_hic"]; n, J = hic.shape
    res = {"set": ds, "code": name, "n": int(n), "knots": [int(k) for k in ks]}
    for KH in HEAD_KH[name]:
        gh = z[f"{name}_head{KH}"].astype(np.int64); u = eta / mq
        g = np.ceil(np.log(Tn[:, KMIN - 1:KH]) / u[:, None] - 1e-9).astype(np.int64)   # direct recomputation
        diff = gh != g; rows_diff = diff.any(1)
        clipped = np.zeros(n, bool); pre = g[:, 0].copy()   # rows with a clip, recomputed from the walk
        for i in range(1, g.shape[1]): inc = g[:, i] - pre; clipped |= inc > 255; pre = pre + np.minimum(inc, 255)
        r = np.exp(gh * u[:, None]); below = r < Tn[:, KMIN - 1:KH] * (1 - 1e-9)
        res[f"head{KH}"] = dict(nclip=int(z[f"{name}_head{KH}_nclip"]), rows_clipped=int(clipped.sum()), rows_ne_recompute=int(rows_diff.sum()),
                                ne_only_in_clipped_rows=bool((rows_diff <= clipped).all()), values_below_rk=int(below.sum()),
                                below_only_in_clipped_rows=bool((below.any(1) <= clipped).all()), ge_recompute_everywhere=bool((gh <= g).all()))
    idx = np.arange(n); dec = {}; KHmax = max(HEAD_KH[name])
    for v, (fmt, KH, drop, hkey) in VARIANTS[name].items():
        j0 = j0_of(ks, KH, drop); lo, w = z[f"{name}_lo_{v}"].tolist(), z[f"{name}_w_{v}"].tolist(); ref = Code(z, name, hic=hkey)
        rows = rows_of(z, name, v); h, gh, cls = unpack_rows(rows, fmt, j0, KH, lo, w, J)
        ok = bool(np.array_equal(h, z[name + hkey][:, j0:]) and np.array_equal(gh, z[f"{name}_head{KH}"]) and np.array_equal(cls, z["cls"]))
        cd = code_from_rows(z, name, v, rows); mx = 0.0
        for k in [k for k in (KMIN, 10, 16, 32, 33, 50, 51, 64, 65, 100, 150, 200, 256, 257, 300, 400, 500) if k <= ks[-1]]:
            a = cd.hi(idx, k); b = np.exp(z[f"{name}_head{KH}"][:, k - KMIN] * eta / mq) if k <= KH else ref.hi(idx, k)
            mx = max(mx, float(np.abs(a / b - 1).max()))
            if KH == KHmax and not drop: dec.setdefault(k, []).append(a)
        res[v] = dict(unpack_exact=ok, max_rel_dev_vs_arrays=mx, row_bytes=int(rows.shape[1]), stored=f"{name}_blk_{v}" in z)
    res[f"KH{KHmax}_undropped_variants_decode_identical"] = bool(all(all(np.array_equal(a[0], x) for x in a[1:]) for a in dec.values()))
    print("  check:", json.dumps(res), flush=True)
    return res


if __name__ == "__main__":
    import torch
    sys.path.insert(0, "rankdomain")
    from codec import Codec, knot_grid, lid_mle, m_classes, encode_lower, DEV
    flags = {a for a in sys.argv[1:] if a.startswith("--")}; args = [a for a in sys.argv[1:] if not a.startswith("--")]
    ds = args[0]; which = args[1].split(",") if len(args) > 1 else ([] if flags else list(POINTS))
    pname = which[-1] if which else "c2m"   # `sift c2m48 --pack` packs c2m48; `sift --pack` the c2m keys
    K = KMAX.get(pname, K)                  # the code's range (module global, read by floored / logmid / pack_main)
    Tab = base_table(ds); n = len(Tab)
    assert pname not in KMAX or Tab.shape[1] > K, f"{pname} needs r_{K + 1}: a table with more than {K} columns (KTAB=512 for the P2.5 codes)"   # the 256-column tables serve the K = 256 codes as before
    Tn, fl = floored(Tab)
    m = np.clip(lid_mle(Tn), 2, 100); cls, cen = m_classes(m)
    out = dict(cen=cen, cls=cls.astype(np.uint8), n=n)
    outf = f"data/cache/code_{ds}.npz"
    if os.path.exists(outf):
        out.update({k: v for k, v in np.load(outf).items()})
    sub = np.sort(np.random.default_rng(0).choice(n, 65536, replace=False))
    def logmid(rows):   # log of sqrt(r_k r_{k+1}), k = 1..K
        T1 = np.maximum(np.asarray(Tab[rows, K]), fl) if Tab.shape[1] > K else Tn[rows, K - 1] * (257 / 256) ** (1 / m[rows])
        L = np.log(Tn[rows]); return torch.tensor(0.5 * (L + np.hstack([L[:, 1:], np.log(T1)[:, None]])), device=DEV)
    Ls = torch.log(torch.tensor(Tn[sub], device=DEV)); mqs = torch.tensor(cen[cls[sub]], device=DEV); Lks = Ls[:, KMIN - 1:]
    print(f"{ds}: n={n} LID median {np.median(m):.1f}", flush=True)

    def encode_upper(c, L, mq, Lk):      # widen the window for rows infeasible at 24 levels, flat fallback
        Ih = c.encode(L, mq)
        for Q in (96, 384, 1536, 6144):
            bad = ((c.decode(Ih, mq) - Lk).min(1).values < -1e-9).nonzero()[:, 0]
            if len(bad) == 0: return Ih
            cw = Codec(c.ks, c.eta, c.mode, Q=Q, lam=c.lam); cw.bits = c.bits
            Ih[bad] = cw.encode(L[bad], mq[bad], chunk=max(1, 2 ** 25 // Q ** 2))
        bad = ((c.decode(Ih, mq) - Lk).min(1).values < -1e-9).nonzero()[:, 0]
        Ih[bad] = torch.ceil(Lk[bad].max(1, keepdim=True).values / (c.eta / mq[bad])[:, None] - 1e-9).long().expand(-1, len(c.ks)).clone()
        assert float((c.decode(Ih, mq) - Lk).min()) > -1e-9
        return Ih

    for name in which:
        if name + "_hi" in out and "--force" not in flags: print(f"  {name} already in {outf} ({len(out[name + '_ks'])} knots), kept", flush=True); continue
        J, eta, lam, two, step = POINTS[name]; t0 = time.time()
        c = Codec(knots_of(name, J), eta, "vol", Q=24, lam=lam, two_sided=two)
        Lfit = logmid(sub) if name in MID else Ls
        for _ in range(3):
            Ih = c.encode(Lfit, mqs); c.fit_rate(Ih)
        if not two:
            cl = Codec(c.ks, eta, "vol", Q=24, lam=0.05, lower=True, step=step)
            for _ in range(3):
                Il = encode_lower(cl, Ls, mqs, Ih, Lks); cl.fit_rate(Il, ref=Ih)
        H, Lo = [], []; xh = xl = 0.0
        for i in range(0, n, CH):
            L = torch.log(torch.tensor(Tn[i:i + CH], device=DEV)); mq = torch.tensor(cen[cls[i:i + CH]], device=DEV); Lk = L[:, KMIN - 1:]
            if name in MID: L = logmid(np.arange(i, min(i + CH, n)))
            Ihc = c.encode(L, mq) if two else encode_upper(c, L, mq, Lk)
            S = c.symbols(Ihc); xh += sum(float(c._rate(j, S[:, j]).sum()) for j in range(S.shape[1])); H.append(Ihc.cpu().numpy())
            if not two:
                Ilc = encode_lower(cl, L, mq, Ihc, Lk); Sl = cl.symbols(Ilc, ref=Ihc); xl += sum(float(cl._rate(j, Sl[:, j]).sum()) for j in range(Sl.shape[1]))
                assert float((cl.decode(Ilc, mq) - Lk).max()) < 1e-9; Lo.append(Ilc.cpu().numpy())
        bits = xh / n + 6 + xl / n
        out[name + "_ks"] = c.ks; out[name + "_eta"] = eta; out[name + "_hi"] = np.vstack(H).astype(np.int32); out[name + "_bits"] = bits
        if not two: out[name + "_lo"] = np.vstack(Lo).astype(np.int32)
        print(f"  {name}: {len(c.ks)} knots {c.ks.tolist()} eta {eta} {'two-sided' if two else f'one-sided + lower (step {step})'}: {bits / 8:.2f} B/pt  [{time.time() - t0:.0f}s]", flush=True)
        np.savez_compressed(outf, **out)
    # self-check of the numpy decoder against the torch one on the first chunk
    z = np.load(outf)
    for name in which:
        cd = Code(z, name); idx = np.arange(min(n, 2000)); T0 = Tn[idx]
        for k in (10, 32, 100):
            hi = cd.hi(idx, k)
            if POINTS[name][3]:
                print(f"  check {name} k={k}: median hi/r {np.median(hi / T0[:, k - 1]):.4f}")
            else:
                lo = cd.lo(idx, k); assert (hi >= T0[:, k - 1] * (1 - 1e-9)).all() and (lo <= T0[:, k - 1] * (1 + 1e-9)).all()
                print(f"  check {name} k={k}: mean hi/r {np.mean(hi / T0[:, k - 1]):.4f}  lo/r {np.mean(lo / T0[:, k - 1]):.4f}  envelopes hold")
    if which: print(f"wrote {outf} ({os.path.getsize(outf) / 1e6:.1f} MB)")
    if "--pack" in flags: pack_main(ds, Tab, Tn, fl, m, outf, pname)
    elif "--check" in flags: check_main(ds, Tn, outf, pname)
