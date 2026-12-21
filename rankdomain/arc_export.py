# Inputs of the C++ driver arc_search (rskip/third_party/hrnn/src/arc_search.cpp) for one data set, built by the same
# code as lift_same_node.py (arcdata.py), raw little-endian arrays in <outdir>:
#   extra_arc_kref<K>.bin / extra_arc_kref<K>_dec.bin  n x 2 float32, the arc's extra coordinates (exact / decoded r_K), K in KREF
#   col_k<k>.bin                                       n float64, exact r_k (filter col)
#   code_<F>_{ks,hi,cls,cen,eta,bits}.bin              knot code F (int32 ks, int32 n x J hi, uint8 cls, float64 cen/eta/bits);
#                                                      hi is the P1-feasible tail (codepack <F>_hic, knot deltas in [0, 255])
#   code_<F>_fmt.txt, _blk.bin, _hd.bin                block layout (codepack.py pack_rows): format, j0, KH, row_bytes, lo, w;
#                                                      the rows as they go into the HNSW blocks; the reconstructed head values
#   lowk_<F>.bin                                       with --lowk: n x 7 uint16, r_1 .. r_7 on the head's lattice (rankdomain/lowk.py; arc_search --lowk)
#   meta.json                                          theta_max per index, the angle rule, the code layout (key "code")
# Checks HRNN's base.fbin / query.fbin (the C++ driver reads those) against the runner's rows where the files exist with the
# same number of rows (the local sift base.fbin is a 100K subset and is skipped with a note).
#   python rankdomain/arc_export.py sift|gist|<base>_holdout|<base>_holdout2 10,50,100 <outdir> [--fmt P1|P2|U] [--kh 50] [--drop]
#                                   [--kref 32,100,256]      (env DEC default c2m, KREF default 32,100,256, NQ default 1000)
#   DEC=c2m48 python rankdomain/arc_export.py sift 10,50,100,256 <outdir> --kh 64 [--drop]     (the 48-knot code, K_H = 64)
import sys, os, json, argparse, numpy as np
sys.path.insert(0, "rankdomain")
from arcdata import load, arc_extra, STEMS, TH_MAX, TH_C
from codepack import Code, base_table, FMT, VARIANTS, j0_of, widths, pack_rows, row_bytes

ap = argparse.ArgumentParser()
ap.add_argument("ds"); ap.add_argument("ks"); ap.add_argument("outdir")
ap.add_argument("--fmt", default="P1", choices=list(FMT)); ap.add_argument("--kh", type=int, default=50); ap.add_argument("--drop", action="store_true")
ap.add_argument("--kref", default=os.environ.get("KREF", "32,100,256")); ap.add_argument("--lowk", action="store_true")
a = ap.parse_args()
DS, KS, OUTD, DEC = a.ds, [int(k) for k in a.ks.split(",")], a.outdir, os.environ.get("DEC", "c2m")
KREF = [int(k) for k in a.kref.split(",")]
os.makedirs(OUTD, exist_ok=True)
Tab = base_table(DS); n = len(Tab); rk = lambda k: np.ascontiguousarray(Tab[:, k - 1], np.float64)
print(f"table {n} x {Tab.shape[1]} (KTAB={os.environ.get('KTAB', '')})", flush=True)   # KTAB=512 selects the K = 512 table (k = 500)
assert max(KS + KREF) <= Tab.shape[1], f"k {max(KS + KREF)} beyond the table's {Tab.shape[1]} columns (KTAB=512 for k = 500)"
HD = f"data/hrnn/{STEMS.get(DS, DS)}"
if DS.endswith("_holdout2") or DS == "dbpedia_holdout":   # re-split bases and dbpedia_holdout: data/hrnn/<ds>/base.fbin is the runner's X itself
    hdr = np.fromfile(f"{HD}/base.fbin", np.uint32, 2); assert int(hdr[0]) == n, (hdr, n)
    print(f"{HD}/base.fbin: {int(hdr[0])} x {int(hdr[1])} (re-split base, no runner copy to compare)", flush=True)
else:
    X, Q, _ = load(DS, int(os.environ.get("NQ", "1000"))); assert len(X) == n
    for f, A in (("base.fbin", X), ("query.fbin", Q)):
        if not os.path.exists(f"{HD}/{f}"): print(f"{HD}/{f} missing (not compared)", flush=True); continue
        hdr = np.fromfile(f"{HD}/{f}", np.uint32, 2); B = np.memmap(f"{HD}/{f}", np.float32, "r", 8, (int(hdr[0]), int(hdr[1])))
        if B.shape != A.shape: print(f"{HD}/{f} has {B.shape} rows, the runner {A.shape}: not compared (local subset)", flush=True); continue
        assert np.array_equal(B[:100], A[:100]) and np.array_equal(B[-100:], A[-100:]), f"{HD}/{f} does not match the runner's rows"
z = np.load(f"data/cache/code_{DS}.npz")
fmt, KH = FMT[a.fmt], a.kh; variant = f"{a.fmt}_KH{KH}" + ("_drop" if a.drop else "")
hkey = VARIANTS[DEC][variant][3] if variant in VARIANTS[DEC] else "_hic"   # the knot-drop tail is constrained on the stored knots only
ks = np.ascontiguousarray(z[f"{DEC}_ks"], np.int32); hic = z[f"{DEC}{hkey}"]; cls = np.ascontiguousarray(z["cls"], np.uint8); J = len(ks)
assert len(cls) == n and hic.shape == (n, J)
assert max(KS) <= int(ks[-1]), f"k {max(KS)} beyond the code {DEC}'s last knot {int(ks[-1])} (arc_search does not check)"
ks.tofile(f"{OUTD}/code_{DEC}_ks.bin"); np.ascontiguousarray(hic, np.int32).tofile(f"{OUTD}/code_{DEC}_hi.bin"); cls.tofile(f"{OUTD}/code_{DEC}_cls.bin")
np.ascontiguousarray(z["cen"], np.float64).tofile(f"{OUTD}/code_{DEC}_cen.bin")
for key in ("eta", "bits"): np.ascontiguousarray(z[f"{DEC}_{key}"], np.float64).tofile(f"{OUTD}/code_{DEC}_{key}.bin")
# block rows of the chosen variant; equal to the rows stored in the npz when codepack packed that variant
j0 = j0_of(ks, KH, a.drop); lo, w = widths(hic, j0, fmt)
gh = z[f"{DEC}_head{KH}"] if KH else None
rows = pack_rows(hic, cls, gh, fmt, j0, KH, lo, w); T, H, R = row_bytes(fmt, J - j0, KH, w)
if f"{DEC}_blk_{variant}" in z:
    assert np.array_equal(rows, z[f"{DEC}_blk_{variant}"]) and z[f"{DEC}_lo_{variant}"].tolist() == lo and z[f"{DEC}_w_{variant}"].tolist() == w, "rows differ from the npz"
    print(f"rows equal to the npz variant {variant}", flush=True)
rows.tofile(f"{OUTD}/code_{DEC}_blk.bin")
if KH: np.ascontiguousarray(gh, np.int32).tofile(f"{OUTD}/code_{DEC}_hd.bin")
elif os.path.exists(f"{OUTD}/code_{DEC}_hd.bin"): os.remove(f"{OUTD}/code_{DEC}_hd.bin")
with open(f"{OUTD}/code_{DEC}_fmt.txt", "w") as f:
    f.write(f"format {a.fmt}\nJ {J}\nj0 {j0}\nKH {KH}\nrow_bytes {R}\nn {n}\nlo {' '.join(map(str, lo))}\nw {' '.join(map(str, w))}\n")
print(f"code {DEC}: format {a.fmt} KH {KH} j0 {j0} (first stored knot k={ks[j0]}) row {R} B = 2 + tail {T} + head {H}", flush=True)
for k in KS:
    rk(k).tofile(f"{OUTD}/col_k{k}.bin")
if a.lowk:   # the stored first radii, for k below 8
    import lowk; lowk.export(DS, OUTD, DEC, Tab, z)
meta = dict(theta_rule=dict(THETA_MAX_pi=TH_MAX / np.pi, THETA_C=TH_C), DEC=DEC,
            code=dict(name=DEC, format=a.fmt, KH=KH, j0=j0, row_bytes=R, tail_bytes=T, head_bytes=H, variant=variant, tail_key=DEC + hkey, J=J))
dec = Code(z, DEC, head=KH, hic=hkey); idx = np.arange(n)
for K in KREF:
    for name, r in ((f"arc_kref{K}", rk(K)), (f"arc_kref{K}_dec", dec.hi(idx, K))):
        E, th = arc_extra(r); E.tofile(f"{OUTD}/extra_{name}.bin"); meta[name] = dict(theta_max_pi=th / np.pi)
        print(f"{name}: theta_max {th / np.pi:.5f} pi, R {r.max():.4g}, median r {np.median(r):.4g}", flush=True)
json.dump(meta, open(f"{OUTD}/meta.json", "w"), indent=1)
print(f"exported {DS} n={n} ks={KS} kref={KREF} code {DEC} ({variant}) -> {OUTD}", flush=True)
