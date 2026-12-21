# Insertion prototype, C++ side: inputs of arc_insert.cpp
# (rskip/third_party/hrnn/src) and the readout of the state it leaves.
#   export: the start state of ins_e2e.py as raw arrays (vectors, split, code of the 90 % set, frozen codec with its rate tables,
#           lift, power-distance lists pdc100_W64 with their keys) plus two self-checks for the C++ side (served radii of the 90 %
#           set at k = 100 / 256, Viterbi levels of 4096 rows)
#   eval:   the C++ state (graph, ee, served radii at k = 10 / 100 / 256, lists) on the simulator grid of ins_e2e.py; truth from
#           the exact table of the final set (rd_sift_knn512 when every point is present, else knn_self on the GPU)
#   (env INS_DS=t2i: the t2i_holdout2 set -> data/cache/ins/cpp_t2i_<split>/; order.bin: A, then B, for hrnn_dynamic_test --order)
#   python rankdomain/ins_export.py export [--split uni]                 -> data/cache/ins/cpp_<split>/
#   python rankdomain/ins_export.py lowk --split=uni                     -> data/cache/ins/cpp_<split>/lowk.bin alone (the export writes it
#           too): r_1 .. r_7 of the 90 % set in rankdomain/lowk.py's encoding, for arc_insert --lowk
#   python rankdomain/ins_export.py eval [--split uni] [--state s] [--nq 1000] -> rankdomain/out/ins/p3_<split>_<state>.json
import sys, os, json, numpy as np, numba as nb, torch
sys.path.insert(0, "rankdomain")
import ins_proto as ip
from ins_proto import log, DD, OUT, KH, K, KMIN, ETA, LAM, d2_gpu, served, logmid, load_codec, sift, knn_self, DS, CPP, TRUTH
from ins_e2e import KPD, W, M, EFC, GRID, EKS, lift, exact_lists
from sim_search import PATS
from sim_graph import parse


def wr(a, f): np.ascontiguousarray(a).tofile(f)


def export(split):
    o = f"{DD}/{CPP}{split}"; os.makedirs(o, exist_ok=True)
    X, Q = sift(); n, d = X.shape
    with open(f"{o}/X.fbin", "wb") as f: np.array([n, d], np.uint32).tofile(f); X.tofile(f)
    with open(f"{o}/Q.fbin", "wb") as f: np.array([len(Q), d], np.uint32).tofile(f); Q.tofile(f)
    z = np.load(f"{DD}/{DS}_A_{split}.npz"); A, B = z["A"], z["B"]
    c, cz = load_codec(f"{DD}/{DS}_code_{split}.pt"); fl, cen = cz["fl"], cz["cen"]; zc = np.load(f"{DD}/{DS}_code_A_{split}.npz")
    J = len(c.ks); I = np.zeros((n, J), np.int32); gh = np.zeros((n, KH - KMIN + 1), np.int32); cls = np.zeros(n, np.uint8)
    I[A] = zc["I"]; gh[A] = zc["gh"]; cls[A] = zc["cls"]
    VA = served(c, zc["I"], zc["gh"], cen[zc["cls"]])
    R = float(VA[:, KPD - 1].max()); r100 = np.sort(VA[:, KPD - 1]); th_max = min(0.25 * np.pi, 3.5 * float(np.median(r100)) / R)
    E2, _ = lift(VA[:, KPD - 1], R, th_max, r100); E2n = np.zeros((n, 2), np.float32); E2n[A] = E2
    Lst, lcnt, lkeys = exact_lists(z["R"], z["I"], A, n)
    np.concatenate([np.sort(A), B]).astype(np.uint32).tofile(f"{o}/order.bin")   # hrnn_dynamic_test --order: the initial set, then B in order
    for nm, a in dict(A=A.astype(np.int32), B=B.astype(np.int32), I=I, gh=gh, cls=cls, cen=cen.astype(np.float64), ks=c.ks.astype(np.int32),
                      w=c.w.astype(np.float64), Fs=r100, E2=E2n, Lst=Lst, lcnt=lcnt.astype(np.int32), lkeys=lkeys,
                      chk_r=np.stack([VA[:, KPD - 1], VA[:, K - 1]], 1)).items():
        wr(a, f"{o}/{nm}.bin")
    boff = np.array([b[0] for b in c.bits], np.int64); blen = np.array([len(b[1]) for b in c.bits], np.int64)
    wr(boff, f"{o}/boff.bin"); wr(blen, f"{o}/blen.bin"); wr(np.concatenate([b[1].cpu().numpy() for b in c.bits]).astype(np.float64), f"{o}/btab.bin")
    s = np.sort(np.random.default_rng(1).choice(len(A), 4096, replace=False))   # Viterbi check: targets, classes and levels of the build
    wr(s.astype(np.int32), f"{o}/chk_rows.bin"); wr(logmid(z["R"][s], fl), f"{o}/chk_L.bin"); wr(zc["I"][s], f"{o}/chk_I.bin")
    with open(f"{o}/params.txt", "w") as f:
        f.write(f"n {n}\nd {d}\nnA {len(A)}\nnB {len(B)}\nJ {J}\nQ {c.Q}\neta {ETA!r}\nlam {LAM!r}\nfl {fl!r}\nKMIN {KMIN}\nKH {KH}\nK {K}\n"
                f"R {R!r}\nth_max {th_max!r}\nKPD {KPD}\nW {W}\nM {M}\nefC {EFC}\nlow {ip.LOW}\nnchk {len(s)}\n")
    log(f"exported {split} to {o}: n {n}, |A| {len(A)}, |B| {len(B)}, J {J}, R {R:.2f}, th_max {th_max:.4f}, low {ip.LOW}")
    lowk_file(split)


def lowk_file(split):
    """<export dir>/lowk.bin: stored r_1 .. r_7 of the 90 % set as rankdomain/lowk.py encodes them (n x 7 uint16, rows of B zero;
    exact radii of the 90 % set, the head's g_8 and the class of its code); read by arc_insert --lowk."""
    import lowk
    o = f"{DD}/{CPP}{split}"; z = np.load(f"{DD}/{DS}_A_{split}.npz"); A = z["A"]; zc = np.load(f"{DD}/{DS}_code_A_{split}.npz")
    n, fl = [float(l.split()[1]) for l in open(f"{o}/params.txt") if l.split()[0] in ("n", "fl")]; cen = np.fromfile(f"{o}/cen.bin")
    g8 = zc["gh"][:, 0].astype(np.int64); u = ETA / cen[zc["cls"]]; R = np.asarray(z["R"][:, :lowk.NLOW], np.float64)
    off = lowk.encode(R, g8, u, fl); D = lowk.decode(off, g8, u); L = np.zeros((int(n), lowk.NLOW), np.uint16); L[A] = off; L.tofile(f"{o}/lowk.bin")
    log(f"{o}/lowk.bin: {len(A)} rows of A, {off.nbytes / len(off):.0f} B/pt, r = 0 at {(off == lowk.ZERO).mean():.4%} of the values, "
        f"decoded below exact at {(D < R).sum()} values, decoded / exact - 1 mean {float(np.mean(D[R >= fl] / R[R >= fl] - 1)):.2e}")


def graph_file(path, n):
    """simulator arrays (sim_search) of an hnswlib file whose labels are the global ids."""
    lab, l0, up, ep, maxlevel, _ = parse(path)
    A0 = np.full((n, l0.shape[1]), -1, np.int32); A0[lab] = np.where(l0 >= 0, lab[np.maximum(l0, 0)], -1)
    upos = np.full((max(maxlevel, 1), n), -1, np.int32); uoff, uids = nb.typed.List(), nb.typed.List()
    for lv in range(1, maxlevel + 1):
        dct = up[lv]; ids_ = np.array(sorted(dct, key=lambda i: lab[i]), np.int64)
        upos[lv - 1, lab[ids_]] = np.arange(len(ids_))
        uoff.append(np.concatenate([[0], np.cumsum([len(dct[i]) for i in ids_])]).astype(np.int64))
        uids.append(np.concatenate([lab[dct[i]] for i in ids_]).astype(np.int64))
    if maxlevel == 0: uoff.append(np.zeros(1, np.int64)); uids.append(np.zeros(0, np.int64))
    return dict(adj=A0, ep=int(lab[ep]), maxlevel=maxlevel, upos=upos, uoff=uoff, uids=uids)


def evaluate(split, state, nq):
    from sim_search import run
    o = f"{DD}/{CPP}{split}"; s = f"{o}/state_{state}"; X, Qa = sift(); n = len(X); Q = np.ascontiguousarray(Qa[:nq], np.float64)
    pres = np.fromfile(f"{s}_pres.bin", np.uint8).astype(bool); ee = np.fromfile(f"{s}_ee.bin", np.float64)
    rh = np.fromfile(f"{s}_rh.bin", np.float64).reshape(n, len(EKS)); Lc = (np.fromfile(f"{s}_loff.bin", np.int64), np.fromfile(f"{s}_lids.bin", np.int32))
    G = graph_file(f"{s}.hnsw", n); ids = np.flatnonzero(pres)
    if pres.all(): TR = np.load(TRUTH, mmap_mode="r")
    else: Rp, _ = knn_self(X[ids]); TR = np.zeros((n, 257)); TR[ids] = Rp
    Xg = torch.from_numpy(X).double().to(ip.DEV); sqg = (Xg * Xg).sum(1); Qg = torch.from_numpy(Q).double().to(ip.DEV)
    nT = nb.config.NUMBA_NUM_THREADS; stamp = np.zeros((nT, n + 1), np.int64); gmark = np.zeros((nT, n), np.int64)
    row = dict(split=split, state=state, n=len(ids), nq=nq, grid=GRID, k={})
    for t, k in enumerate(EKS):
        thr = torch.tensor((np.asarray(TR[ids, k - 1]) * (1 + 1e-9)) ** 2, device=ip.DEV); Xs = Xg[ids]; sq = sqg[ids]; offs = [0]; out = []
        for s0 in range(0, nq, 64):
            hit = (d2_gpu(Qg[s0:s0 + 64], Xs, sq) <= thr[None]).nonzero().cpu().numpy()
            for qi in range(min(64, nq - s0)):
                h = ids[hit[hit[:, 0] == qi, 1]]; out.append(h); offs.append(offs[-1] + len(h))
        off, tid = np.array(offs, np.int64), np.concatenate(out).astype(np.int32)
        rk2 = np.where(pres, rh[:, t] ** 2, -1.0); sz = np.diff(off); okq = sz > 0; cells = []
        for E, L, kk2 in GRID:
            ndc, fnd, ret, nbm, nls = run(X, ee, Q, G["ep"], G["maxlevel"], G["upos"], G["uoff"], G["uids"], G["adj"], Lc[0], Lc[1], rk2,
                                          off, tid, E, L, W, 2, Lc[0], Lc[1], W, np.asarray(PATS, np.int64), kk2, 0, stamp, gmark)
            for j, p in enumerate(PATS):
                okr = ret[:, j] > 0
                cells.append(dict(cfg=f"E{E}|L{L}|{'D' if kk2 == 0 else 'kk'}|pat{p}", recall=float((fnd[okq, j] / sz[okq]).mean()),
                                  prec=float((fnd[okr, j] / ret[okr, j]).mean()), ndc=float(ndc[:, j].mean())))
        best = {}
        for tg in (0.9, 0.95, 0.98, 0.99):
            ok = [x for x in cells if x["recall"] >= tg]; best[str(tg)] = min(ok, key=lambda x: x["ndc"]) if ok else None
        row["k"][str(k)] = dict(best=best, cells=cells, truth_mean=float(sz.mean()))
        log(f"  {state} k={k}: ndc at 0.9/0.95/0.98/0.99 " + " / ".join(f"{b['ndc']:.0f} (p {b['prec']:.4f})" if b else "-" for b in best.values())
            + f"; max recall {max(x['recall'] for x in cells):.4f}")
    fo = f"{OUT}/p3_{split}_{state}.json"; json.dump(row, open(fo, "w")); log(f"-> {fo}")


if __name__ == "__main__":
    opt = {a.split("=")[0][2:]: a.split("=")[1] for a in sys.argv[2:] if a.startswith("--") and "=" in a}
    if sys.argv[1] == "export": export(opt.get("split", "uni"))
    elif sys.argv[1] == "lowk": lowk_file(opt.get("split", "uni"))
    else: evaluate(opt.get("split", "uni"), opt.get("state", "ins"), int(opt.get("nq", 1000)))
