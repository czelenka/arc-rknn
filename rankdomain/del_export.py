# Deletion experiment, C++ side: inputs of arc_delete.cpp
# (rskip/third_party/hrnn/src) and the readout of the state it leaves. On the model of ins_export.py.
#   export:  the full set's code to k = 500 (c2m48k500 `_hi`, head to 64, classes) as raw arrays, the codec for the re-encode
#            (knots, weights, rate tables: codepack.py does not save them, its fit is repeated here and reproduces the stored
#            levels of the check rows), the lift's frozen
#            parameters (R, theta_max, sorted decoded r_100), two self-checks for the C++ side (served radii at k = 100 / 256 /
#            384 / 500, Viterbi levels of 4096 rows from the GPU encoder with the same tables) and the splits of the insert
#            experiment (A = the 90 % that stay, B = deletion order). The vectors and the lists are read by arc_delete from the
#            existing files (--base, --pdc).
#   eval:    membership test d(q, x) <= served r_k(x) on the 90 % after the deletions (state dump of arc_delete) against the exact
#            radii of the 90 %, next to the fresh code of the 90 % and the prototype's arms (rankdomain/out/del/<ds>_<split>.json);
#            as del_proto.py evaluates (first nq test queries of the hdf5, macro recall and precision, k = 10, 50, 100, 256)
#   rebuild: arc_search's inputs of an index built fresh on the 90 % (rows of A renumbered 0..|A|-1: base, fresh c2m48 code, lift,
#            exact lists) and the truth of the 90 % for both query halves, once with the rebuild's ids and once with the ids of
#            the full set (for the index after the deletions, which keeps every row)
#   lowk:    k below 8: the stored first radii r_1 .. r_7 in rankdomain/lowk.py's encoding, of the
#            full set against the start state's head (<dd>/lowk.bin, arc_delete --lowk) and of the 90 % against the fresh code of the
#            rebuild (rb_<split>/lowk_c2m48.bin, arc_search --lowk), and the truth of the 90 % at --ks (default 1,2,4) in rb_<split>/ and
#            gt_<split>/; for a start state that exists (export and rebuild write the two files as well, rebuild the truth at its --ks).
#            eval --ks=1,2,4,10,50,100,256 reads a dump of arc_delete --eks with the same k; the fresh arm then has the rebuild's
#            stored radii at k < 8.
#   (env DEL_DS=gist: the second set, as del_proto.py)
#   python rankdomain/del_export.py export                                  -> data/cache/del/<ds>/
#   python rankdomain/del_export.py eval --split=uni [--state=del] [--tag=] [--nq=2000] [--ks=10,50,100,256] -> rankdomain/out/del/e2e/<ds>_<split>_<state><tag>.json
#   python rankdomain/del_export.py rebuild --split=uni [--ks=10,50,100,256]  -> data/cache/del/<ds>/rb_<split>/, gt_<split>/
#   python rankdomain/del_export.py lowk --split=uni [--ks=1,2,4]           -> data/cache/del/<ds>/lowk.bin, rb_<split>/lowk_c2m48.bin, truth at --ks
import sys, os, json, numpy as np, torch
sys.path.insert(0, "rankdomain")
import del_proto as dp                       # sets ins_proto's data set from DEL_DS; full_curves
import ins_proto as ip
from codec import Codec, DEV
from codepack import KMIN, j0_of

DS, NAME, KX, KM, KH, KS = dp.DS, dp.NAME, dp.KX, dp.KM, dp.KH, dp.KS
KPD, W, M, EFC, KQ = 100, 64, 16, 200, 384
DD, OUT = f"data/cache/del/{DS}", "rankdomain/out/del"
HDIR = {"sift": "sift-128-euclidean", "gist": "gist-960-euclidean"}[DS]
log = ip.log


def wr(a, f): np.ascontiguousarray(a).tofile(f)


def export():
    os.makedirs(DD, exist_ok=True)
    z = np.load(f"data/cache/code_{DS}.npz"); ks = z[NAME + "_ks"].astype(np.int32); eta = float(z[NAME + "_eta"]); cen = z["cen"].astype(np.float64); cls = z["cls"].astype(np.uint8)
    I = z[NAME + "_hi"].astype(np.int32); gh = z[f"{NAME}_head{KH}"].astype(np.int32); n, J = I.shape; assert ks[-1] == KX and eta == ip.ETA
    T = np.load(f"data/cache/rd_{DS}_knn512.npy", mmap_mode="r"); fl = 1e-3 * float(np.median(T[::100, 0]))   # codepack.floored
    V = dp.full_curves(np.arange(n)); log(f"decoded the full code: {V.shape}")
    r100 = V[:, KPD - 1]; R = float(r100.max()); Fs = np.sort(r100); th_max = min(0.25 * np.pi, 3.5 * float(np.median(Fs)) / R)   # ins_export.py
    c = Codec(ks, eta, "vol", Q=24, lam=ip.LAM, two_sided=True)
    def logmid(rows):                                                                                             # codepack's logmid, k = 1..500
        L = np.log(np.maximum(np.asarray(T[rows, :KX + 1]), fl)); return 0.5 * (L[:, :KX] + L[:, 1:])
    sub = np.sort(np.random.default_rng(0).choice(n, 65536, replace=False)); Lf = torch.tensor(logmid(sub), device=DEV); mqs = torch.tensor(cen[cls[sub]], device=DEV)
    for _ in range(3): H = c.fit_rate(c.encode(Lf, mqs))                                                          # the fit of codepack.py's __main__, repeated
    s = np.sort(np.random.default_rng(1).choice(n, 4096, replace=False)); Ls = logmid(s)
    Ie = c.encode(torch.tensor(Ls, device=DEV), torch.tensor(cen[cls[s]], device=DEV)).cpu().numpy().astype(np.int32)
    same = int((Ie == I[s]).all(1).sum()); log(f"rate tables refitted as codepack.py fits them: entropy {H / 8:.1f} B; GPU encode with them equals the stored levels in {same} / {len(s)} rows")
    for nm, a in dict(I=I, gh=gh, cls=cls, cen=cen, ks=ks, w=c.w.astype(np.float64), Fs=Fs, chk_r=V[:, [KPD - 1, KM - 1, KQ - 1, KX - 1]],
                      chk_rows=s.astype(np.int32), chk_L=Ls, chk_I=Ie).items():
        wr(a, f"{DD}/{nm}.bin")
    wr(np.array([b[0] for b in c.bits], np.int64), f"{DD}/boff.bin"); wr(np.array([len(b[1]) for b in c.bits], np.int64), f"{DD}/blen.bin")
    wr(np.concatenate([b[1].cpu().numpy() for b in c.bits]).astype(np.float64), f"{DD}/btab.bin")
    for sp in ("uni", "clu"):
        f = f"{ip.DD}/{DS}_A_{sp}.npz"
        if not os.path.exists(f): log(f"no {f}, split {sp} skipped"); continue
        zz = np.load(f); wr(zz["A"].astype(np.int32), f"{DD}/{sp}_A.bin"); wr(zz["B"].astype(np.int32), f"{DD}/{sp}_B.bin")
    d = ip.sift()[0].shape[1]
    with open(f"{DD}/params.txt", "w", newline="\n") as f:
        f.write(f"n {n}\nd {d}\nJ {J}\nQ {c.Q}\neta {eta!r}\nlam {ip.LAM!r}\nfl {fl!r}\nKMIN {KMIN}\nKH {KH}\nKX {KX}\nK {KM}\nR {R!r}\nth_max {th_max!r}\n"
                f"KPD {KPD}\nW {W}\nM {M}\nefC {EFC}\nnchk {len(s)}\nchk_same_as_stored {same}\n")
    log(f"exported {DS} to {DD}: n {n}, J {J}, R {R:.2f}, th_max {th_max:.4f}, fl {fl:.4g}")
    lowk_start()


def params():
    return {l.split()[0]: l.split()[1] for l in open(f"{DD}/params.txt")}


def lowk_start():
    """<dd>/lowk.bin: r_1 .. r_7 of the full set (exact table) against the start state's head g_8 and class, as lowk.py encodes them."""
    import lowk
    p = params(); n, fl, eta = int(p["n"]), float(p["fl"]), float(p["eta"])
    gh = np.fromfile(f"{DD}/gh.bin", np.int32).reshape(n, KH - 7); cls = np.fromfile(f"{DD}/cls.bin", np.uint8); cen = np.fromfile(f"{DD}/cen.bin")
    T = np.load(f"data/cache/rd_{DS}_knn512.npy", mmap_mode="r"); R = np.asarray(T[:, :lowk.NLOW], np.float64)
    g8 = gh[:, 0].astype(np.int64); u = eta / cen[cls]
    assert np.array_equal(np.ceil(np.log(np.maximum(np.asarray(T[:, KMIN - 1]), fl)) / u - 1e-9).astype(np.int64), g8), "g_8 of the start state is not the head of the table"
    off = lowk.encode(R, g8, u, fl); D = lowk.decode(off, g8, u); off.tofile(f"{DD}/lowk.bin")
    log(f"{DD}/lowk.bin: {n} x {lowk.NLOW} uint16, r = 0 at {(off == lowk.ZERO).mean():.4%} of the values, decoded below exact at {(D < R).sum()} values, "
        f"decoded / exact - 1 mean {float(np.mean(D[R >= fl] / R[R >= fl] - 1)):.2e}")


def low_A(split, R, cz=None):
    """stored r_1 .. r_7 of the 90 % (rows of A in A's order) against the fresh code of the 90 %: (offsets, decoded radii)."""
    import lowk
    cz = ip.load_codec(f"{ip.DD}/{DS}_code_{split}.pt")[1] if cz is None else cz; zc = np.load(f"{ip.DD}/{DS}_code_A_{split}.npz")
    g8 = zc["gh"][:, 0].astype(np.int64); u = ip.ETA / cz["cen"][zc["cls"]]
    off = lowk.encode(np.asarray(R[:, :lowk.NLOW], np.float64), g8, u, float(cz["fl"])); return off, lowk.decode(off, g8, u)


def evaluate(split, state, tag, nq, KS=KS):
    KS = np.asarray(KS); X, Qall = ip.sift(); Q = Qall[:nq]; nq = len(Q); n = len(X)
    z = np.load(f"{ip.DD}/{DS}_A_{split}.npz"); A, R = z["A"], z["R"]; m = len(A)
    s = f"{DD}/state_{state}_{split}{tag}"; pres = np.fromfile(f"{s}_pres.bin", np.uint8).astype(bool)
    assert np.array_equal(np.flatnonzero(pres), A), "the state is not the 90 % set (every point of B must be deleted)"
    rh = np.fromfile(f"{s}_rh.bin", np.float64).reshape(n, len(KS))[A]
    c, cz = ip.load_codec(f"{ip.DD}/{DS}_code_{split}.pt"); zc = np.load(f"{ip.DD}/{DS}_code_A_{split}.npz")
    V = ip.served(c, zc["I"], zc["gh"], cz["cen"][zc["cls"]]); low = KS < KMIN
    if low.any(): V[:, :KMIN - 1] = low_A(split, R, cz)[1]   # k < 8: the rebuild's stored radii
    thr = dict(fresh=V[:, KS - 1].copy(), cpp=rh)
    res = dict(ds=DS, split=split, state=state, tag=tag, nq=nq, m=m, ks=KS.tolist(), arms={}, radius={})
    for a, v in thr.items():   # served / exact radius per k: mean, 1 % and 99 % quantile, share below the exact radius (the unsafe side)
        r = R[:, KS - 1]; q = np.where(r > 0, v / np.where(r > 0, r, 1), np.where(v == 0, 1.0, np.inf))   # radius 0 (a duplicate) served as 0: 1
        res["radius"][a] = dict(mean=q.mean(0).tolist(), p1=np.percentile(q, 1, 0).tolist(), p99=np.percentile(q, 99, 0).tolist(), below=(q < 1 - 1e-9).mean(0).tolist())
    Xg = torch.from_numpy(X[A]).double().to(DEV); sq = (Xg * Xg).sum(1); Qg = torch.from_numpy(Q).double().to(DEV); arms = list(thr)
    th = {a: torch.tensor((thr[a] ** 2).T, device=DEV) for a in arms}; tru = torch.tensor(((R[:, KS - 1] * (1 + 1e-9)) ** 2).T, device=DEV)
    tp = {a: np.zeros((nq, len(KS))) for a in arms}; rt = {a: np.zeros((nq, len(KS))) for a in arms}; ts = np.zeros((nq, len(KS)))
    for s0 in range(0, nq, 32):
        D = ip.d2_gpu(Qg[s0:s0 + 32], Xg, sq)
        for j in range(len(KS)):
            Tm = D <= tru[j][None]; ts[s0:s0 + 32, j] = Tm.sum(1).cpu().numpy()
            for a in arms:
                Mm = D <= th[a][j][None]; tp[a][s0:s0 + 32, j] = (Mm & Tm).sum(1).cpu().numpy(); rt[a][s0:s0 + 32, j] = Mm.sum(1).cpu().numpy()
    for a in arms:
        rec = [float((tp[a][ts[:, j] > 0, j] / ts[ts[:, j] > 0, j]).mean()) for j in range(len(KS))]
        pre = [float((tp[a][rt[a][:, j] > 0, j] / rt[a][rt[a][:, j] > 0, j]).mean()) for j in range(len(KS))]
        res["arms"][a] = dict(recall=rec, prec=pre)
    pf = f"{OUT}/{DS}_{split}.json"   # the prototype's arms, same queries and truth
    if os.path.exists(pf) and np.array_equal(KS, dp.KS):
        pr = json.load(open(pf))
        if pr["nq"] == nq:
            for a in ("exact", "rank", "rank_miss0.004", "g128", "mark"): res["arms"]["proto_" + a] = dict(recall=pr["arms"][a]["recall"], prec=pr["arms"][a]["prec"])
    f = res["arms"]["fresh"]
    for a, r in res["arms"].items():
        dlt = [x - y for x, y in zip(r["recall"] + r["prec"], f["recall"] + f["prec"])]; r["min_diff_to_fresh"] = min(dlt); r["g3_not_worse_by_0.002"] = bool(min(dlt) >= -0.002)
        log(f"  {a:20s} rec " + " ".join(f"{v:.4f}" for v in r["recall"]) + " | prec " + " ".join(f"{v:.4f}" for v in r["prec"]) + f" | min diff {min(dlt):+.4f}")
    for a, v in res["radius"].items(): log(f"  served / exact radius {a}: mean " + " ".join(f"{x:.4f}" for x in v["mean"]) + " | share below exact " + " ".join(f"{x:.4f}" for x in v["below"]))
    os.makedirs(f"{OUT}/e2e", exist_ok=True); fo = f"{OUT}/e2e/{DS}_{split}_{state}{tag}.json"; json.dump(res, open(fo, "w"), indent=1); log(f"-> {fo}")


def fbin(f):
    h = np.fromfile(f, np.uint32, 2); return np.fromfile(f, np.float32, offset=8).reshape(int(h[0]), int(h[1]))


def rebuild(split, ks):
    """arc_search inputs of the index built fresh on the 90 % and the truth of the 90 % for both query halves."""
    sys.path.insert(0, "rskip/src")
    import split_prep as sp
    from ins_e2e import lift, exact_lists
    X, _ = ip.sift(); z = np.load(f"{ip.DD}/{DS}_A_{split}.npz"); A, R = z["A"], z["R"]; nA = len(A); XA = np.ascontiguousarray(X[A])
    o = f"{DD}/rb_{split}"; g = f"{DD}/gt_{split}"; os.makedirs(o, exist_ok=True); os.makedirs(g, exist_ok=True)
    sp.write_fbin(f"{o}/base.fbin", XA)
    c, cz = ip.load_codec(f"{ip.DD}/{DS}_code_{split}.pt"); cen = cz["cen"]; zc = np.load(f"{ip.DD}/{DS}_code_A_{split}.npz"); I, gh, cls = zc["I"], zc["gh"], zc["cls"]
    VA = ip.served(c, I, gh, cen[cls]); r100 = np.sort(VA[:, KPD - 1]); Rm = float(r100[-1]); th_max = min(0.25 * np.pi, 3.5 * float(np.median(r100)) / Rm)
    E2, _ = lift(VA[:, KPD - 1], Rm, th_max, r100); wr(E2, f"{o}/extra.bin")
    j0 = j0_of(c.ks, KH, True); dl = np.diff(I[:, j0:].astype(np.int64), axis=1); rng = int((dl.max(0) - dl.min(0)).max()); fmt = "P1" if rng <= 255 else "P2"
    p = f"{o}/code_c2m48"
    for nm, a in dict(ks=c.ks.astype(np.int32), hi=I.astype(np.int32), hd=gh.astype(np.int32), cls=cls.astype(np.uint8), cen=cen.astype(np.float64),
                      eta=np.array([ip.ETA]), bits=np.array([0.0])).items(): wr(a, f"{p}_{nm}.bin")
    open(f"{p}_fmt.txt", "w", newline="\n").write(f"format {fmt}\nJ {len(c.ks)}\nj0 {j0}\nKH {KH}\nn {nA}\n")
    Il = np.searchsorted(A, z["I"][:, :KPD]).astype(np.int32); assert np.array_equal(A[Il], z["I"][:, :KPD])
    Lst, lcnt, _ = exact_lists(R, Il, np.arange(nA, dtype=np.int32), nA)
    wr(np.concatenate([[0], np.cumsum(lcnt)]).astype(np.int64), f"{o}/pdc{KPD}.off"); wr(Lst[Lst >= 0].astype(np.int32), f"{o}/pdc{KPD}.i32")
    log(f"rebuild inputs -> {o}: {nA} rows, code {fmt} (j0 {j0}, widest knot-delta range {rng}), R {Rm:.2f}, th_max {th_max:.4f}, lists {int(lcnt.sum())} entries")
    lowk_rebuild(split, R, cz)
    truth(split, ks, XA, A, R)


def lowk_rebuild(split, R, cz=None):
    off, D = low_A(split, R, cz); f = f"{DD}/rb_{split}/lowk_c2m48.bin"; off.tofile(f); R7 = np.asarray(R[:, :7])
    log(f"{f}: {len(off)} rows, decoded below exact at {(D < R7).sum()} values, r = 0 at {(off == 65535).mean():.4%} of the values")


def truth(split, ks, XA, A, R):
    """truth of the 90 % for both query halves: member iff d2 <= r_k^2 with the exact table of the 90 % (split_prep.py's pass), rebuild's ids
    in rb_<split>/, full set's ids in gt_<split>/."""
    import split_prep as sp
    o = f"{DD}/rb_{split}"; g = f"{DD}/gt_{split}"; os.makedirs(g, exist_ok=True)
    for h in ("tune", "test"):
        Q = fbin(f"data/hrnn/{HDIR}/query_{h}.fbin")
        G = sp.gt_pass(XA, Q, {k: R[:, k - 1] ** 2 for k in ks}, BC=32768, QC=1000)
        for k in ks:
            qi, xj, d2 = G[k]; sp.write_gt(f"{o}/rknn_gt_{h}_k{k}.bin", len(Q), qi, xj, d2); sp.write_gt(f"{g}/rknn_gt_{h}_k{k}.bin", len(Q), qi, A[xj], d2)
            log(f"truth {split} {h} k = {k}: {len(qi)} pairs")


def lowk(split, ks):
    """the k < 8 inputs for a start state and a rebuild that exist: <dd>/lowk.bin, rb_<split>/lowk_c2m48.bin, truth at ks."""
    lowk_start()
    X, _ = ip.sift(); z = np.load(f"{ip.DD}/{DS}_A_{split}.npz"); A, R = z["A"], z["R"]
    lowk_rebuild(split, R)
    truth(split, ks, np.ascontiguousarray(X[A]), A, R)


if __name__ == "__main__":
    opt = {a.split("=")[0][2:]: a.split("=")[1] for a in sys.argv[2:] if a.startswith("--") and "=" in a}
    if sys.argv[1] == "export": export()
    elif sys.argv[1] == "eval": evaluate(opt.get("split", "uni"), opt.get("state", "del"), opt.get("tag", ""), int(opt.get("nq", 2000)), [int(k) for k in opt.get("ks", "10,50,100,256").split(",")])
    elif sys.argv[1] == "rebuild": rebuild(opt.get("split", "uni"), [int(k) for k in opt.get("ks", "10,50,100,256").split(",")])
    elif sys.argv[1] == "lowk": lowk(opt.get("split", "uni"), [int(k) for k in opt.get("ks", "1,2,4").split(",")])
