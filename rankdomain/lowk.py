# The first seven radii r_1 .. r_7 of a point, stored outside the code row, so that
# the index answers every k from 1 and the code path for k >= 8 (rankdomain/codepack.py) stays as it is.
# Encoding: seven uint16 per point (14 B) on the lattice of the head. The head stores g_8 = ceil(ln r_8 / u), u = eta / m of the
# point's class; here o_k = g_8 - ceil(ln r_k / u) for k = 1 .. 7, so the decoded radius exp((g_8 - o_k) u) is never below r_k
# and at most a factor exp(u) above it. o_k is clamped to [0, 65534] (both clamps raise the radius); 65535 is reserved for
# r_k = 0 (duplicates), decoded as 0. Radii between 0 and the encoders' floor (codepack.floored) get the floor's lattice value.
# File: <outdir>/lowk_<code>.bin, n x 7 uint16, row = point (label order), column = k - 1; read by arc_search --lowk, which
# takes g_8 and the class from the code row in the point's block.
#   python rankdomain/lowk.py check [set ...]             -> rankdomain/out/lowk/store.md, store.csv (default: the six 1M sets)
#   python rankdomain/lowk.py export <set> <outdir> [code] -> <outdir>/lowk_<code>.bin (also: arc_export.py ... --lowk)
import sys, os, numpy as np
sys.path.insert(0, "rankdomain")
from codepack import base_table, KMIN, HEAD_KH

NLOW, ZERO, OMAX = KMIN - 1, 65535, 65534
SETS = {"sift": "SIFT", "gist": "GIST", "t2i_holdout2": "T2I", "msmarco_holdout": "MSMARCO", "msong_holdout2": "Msong", "dbpedia_holdout": "DBpedia"}
OUT = "rankdomain/out/lowk"


def lattice(z, code):
    """g_8 as the head stores it (int64, n) and the lattice step u = eta / m per point."""
    return z[f"{code}_head{HEAD_KH[code][-1]}"][:, 0].astype(np.int64), float(z[f"{code}_eta"]) / z["cen"][z["cls"]]


def floor_of(Tab):
    return 1e-3 * float(np.median(Tab[::100, 0]))   # as codepack.floored


def encode(R, g8, u, fl):
    """R: n x 7 exact r_1 .. r_7 (float64). Returns n x 7 uint16 offsets below g_8 (ZERO where r_k = 0)."""
    g = np.ceil(np.log(np.maximum(R, fl)) / u[:, None]).astype(np.int64)
    off = np.clip(g8[:, None] - g, 0, OMAX)
    low = (np.exp((g8[:, None] - off) * u[:, None]) < R) & (off > 0)   # rounding of log and exp: one lattice step up
    off[low] -= 1
    off[R == 0] = ZERO
    return off.astype(np.uint16)


def decode(off, g8, u):
    """n x 7 radii (upper bounds of r_1 .. r_7); the same expression as arc_search.cpp (lowr)."""
    r = np.exp((g8[:, None] - off.astype(np.int64)) * u[:, None])
    r[off == ZERO] = 0.0
    return r


def export(ds, outdir, code="c2m48", Tab=None, z=None):
    Tab = base_table(ds) if Tab is None else Tab
    z = np.load(f"data/cache/code_{ds}.npz") if z is None else z
    g8, u = lattice(z, code); R = np.asarray(Tab[:, :NLOW], np.float64)
    off = encode(R, g8, u, floor_of(Tab)); assert off.shape == (len(g8), NLOW)
    f = f"{outdir}/lowk_{code}.bin"; off.tofile(f)
    D = decode(np.fromfile(f, np.uint16).reshape(-1, NLOW), g8, u)
    print(f"{f}: {off.shape[0]} x {NLOW} uint16 ({off.nbytes / len(off):.0f} B/pt), r = 0 at {(off == ZERO).mean():.4%} of the values, "
          f"decoded below the exact radius at {(D < R).sum()} values (largest relative deficit {float(np.max(np.where(D < R, 1 - D / np.maximum(R, 1e-300), 0))):.1e})", flush=True)
    return f


def check(sets, code="c2m48"):
    import csv
    os.makedirs(OUT, exist_ok=True)
    rows, summ = [], []
    for ds in sets:
        z = np.load(f"data/cache/code_{ds}.npz"); g8, u = lattice(z, code)
        Tab = base_table(ds); fl = floor_of(Tab); R = np.asarray(Tab[:, :KMIN], np.float64); r8 = R[:, NLOW]; R = R[:, :NLOW]; n = len(R)
        assert np.array_equal(np.ceil(np.log(np.maximum(r8, fl)) / u - 1e-9).astype(np.int64), g8), "g_8 differs from the stored head"
        off = encode(R, g8, u, fl); D = decode(off, g8, u)
        assert np.array_equal(decode(np.frombuffer(off.tobytes(), np.uint16).reshape(n, NLOW), g8, u), D)
        graw = g8[:, None] - np.ceil(np.log(np.maximum(R, fl)) / u[:, None]).astype(np.int64)   # offsets before the clamps
        below = D < R; dfc = float(np.max(np.where(below, 1 - D / np.maximum(R, 1e-300), 0)))
        assert (np.diff(D, axis=1) >= 0).all() and (D[:, -1] <= np.exp(g8 * u) * (1 + 1e-12)).all(), "decoded radii not monotone up to r_8"
        for k in range(1, NLOW + 1):
            r, d = R[:, k - 1], D[:, k - 1]; reg = r >= fl; e = d[reg] / r[reg] - 1
            rows.append(dict(set=SETS.get(ds, ds), k=k, zero=float((r == 0).mean()), floored=float(((r > 0) & (r < fl)).mean()),
                             at_g8=float((off[:, k - 1] == 0).mean()), clamp_hi=float((graw[:, k - 1] > OMAX).mean()),
                             below=int(below[:, k - 1].sum()), err_mean=float(e.mean()), err_med=float(np.median(e)),
                             err_p99=float(np.percentile(e, 99)), err_max=float(e.max()),
                             vol_mean=float(np.mean(np.log(d[reg] / r[reg]) * (float(z[f"{code}_eta"]) / u[reg]))),   # m ln(decoded / r): relative growth of the ball's volume
                             max_off=int(graw[:, k - 1].max())))
        summ.append(dict(set=SETS.get(ds, ds), ds=ds, n=n, bytes=off.nbytes / n, m_med=float(np.median(float(z[f"{code}_eta"]) / u)), bound=float(np.exp(u.max()) - 1),
                         below=int(below.sum()), deficit=dfc, max_off=int(graw.max()), clamp_hi=int((graw > OMAX).sum()), clamp_lo=int((graw < 0).sum()),
                         zero_pts=float((R[:, 0] == 0).mean()), floor_pts=float(((R[:, 0] > 0) & (R[:, 0] < fl)).mean())))
        s = summ[-1]
        print(f"{ds}: n {n}, {s['bytes']:.0f} B/pt, decoded below exact {s['below']} (deficit {dfc:.1e}), max offset {s['max_off']}, "
              f"clamped high {s['clamp_hi']} low {s['clamp_lo']}, r_1 = 0 at {s['zero_pts']:.3%}", flush=True)
    with open(f"{OUT}/store.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)
    hdr = lambda c0: ["| " + c0 + " | " + " | ".join(s["set"] for s in summ) + " |", "|---|" + "---|" * len(summ)]
    row = lambda k, fn: " | ".join(fn(x) for x in rows if x["k"] == k)
    L = ["# Stored first radii r_1 .. r_7 (rankdomain/lowk.py check)", "",
         f"Seven uint16 per point, offsets below the head's g_8 on the lattice u = eta / m (code {code}, eta = {float(z[f'{code}_eta'])}); "
         "65535 = radius 0. All base points of each set.", "",
         "## Per set", "",
         "| set | n | B / point | median m | bound exp(u_max) - 1 | decoded below exact (values) | largest relative deficit | largest offset | "
         "clamped at 65534 | clamped at g_8 | r_1 = 0 | 0 < r_1 < floor |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in summ:
        L.append(f"| {s['set']} | {s['n']} | {s['bytes']:.0f} | {s['m_med']:.1f} | {s['bound']:.2e} | {s['below']} | {s['deficit']:.1e} | {s['max_off']} | "
                 f"{s['clamp_hi']} | {s['clamp_lo']} | {s['zero_pts']:.3%} | {s['floor_pts']:.3%} |")
    L += ["", "Decoded below exact: values with decoded r_k < exact r_k. \"Clamped at g_8\": ceil(ln r_k / u) above the stored g_8, which the head",
          "rounds with a slack of 1e-9 lattice steps (r_k equal to r_8 up to that slack); the decoded value is then the head's r_8.",
          "arc_search multiplies the decoded radius by 1 + 1e-6, as it does with the exact column.", "",
          "## Relative error of the stored radius, decoded / exact - 1 (points with r_k at or above the floor): mean, 99th percentile, maximum", ""] + hdr("k")
    for k in range(1, NLOW + 1): L.append(f"| {k} | " + row(k, lambda x: f"{x['err_mean']:.2e}, {x['err_p99']:.2e}, {x['err_max']:.2e}") + " |")
    L += ["", "## Mean of m ln(decoded / exact): relative growth of the volume of the ball (upper bound eta)", ""] + hdr("k")
    for k in range(1, NLOW + 1): L.append(f"| {k} | " + row(k, lambda x: f"{x['vol_mean']:.3%}") + " |")
    L += ["", "## Share of points with r_k = 0 (reserved value; decoded as 0)", ""] + hdr("k")
    for k in range(1, NLOW + 1): L.append(f"| {k} | " + row(k, lambda x: f"{x['zero']:.3%}") + " |")
    L += ["", "## Share of points with 0 < r_k < floor (stored as the floor)", ""] + hdr("k")
    for k in range(1, NLOW + 1): L.append(f"| {k} | " + row(k, lambda x: f"{x['floored']:.3%}") + " |")
    L += ["", "## Share of points whose stored r_k is the head's r_8 (offset 0)", ""] + hdr("k")
    for k in range(1, NLOW + 1): L.append(f"| {k} | " + row(k, lambda x: f"{x['at_g8']:.3%}") + " |")
    L += ["", "## Largest offset below g_8 (before the clamp)", ""] + hdr("k")
    for k in range(1, NLOW + 1): L.append(f"| {k} | " + row(k, lambda x: str(x["max_off"])) + " |")
    open(f"{OUT}/store.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "export": export(*sys.argv[2:5])
    else: check(sys.argv[2:] or list(SETS))
