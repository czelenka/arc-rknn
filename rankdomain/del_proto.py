# Deletion prototype, the code alone, on the model of ins_proto.py. The full set
# carries the code to k = 500 (c2m48k500, unconstrained tail, exact head to 64); the 10 % of the insert experiment's split (B of
# data/cache/ins/<ds>_A_<split>.npz, uni or clu) is deleted and the membership test d(q, x) <= served r_k(x) is evaluated on the
# remaining 90 % against their exact radii. A deletion removes one neighbour from every row whose ball held the deleted point; the
# row keeps the deleted distance in a buffer and serves the decoded value v_j at the least j with j = k + #{buffered e <= v_j}.
# A row whose j passes 500 at k = 256 is beyond the slack (244) and would be re-encoded.
# Arms:
#   mark        radii untouched, deleted points only skipped (floor)
#   exact       buffer, affected rows exact: d(x, b) <= exact r_500(x); beyond-slack rows take the fresh code's value (re-encode)
#   exact_clamp the same, beyond-slack rows serve v_500 (no re-encode)
#   code        buffer, affected rows as the code's reverse query gives them: d(x, b) <= decoded v_500(x), no miss
#   miss<p>     code, every (row, deletion) pair missed independently with probability p (model of the graph search; ins_proto.py
#               has no reverse query in reusable form)
#   g<g>        miss0.004 with the self-query at k = 256 + g on the served state, in deletion order (g = 244 is miss0.004)
#   rank, rank_miss<p>   code / miss<p> with ranks in the buffer instead of distances (9 bits per entry or a 500-bit map per row)
#   fresh       the c2m48 code built on the 90 % (ins_proto.py build; reference)
#   python rankdomain/del_proto.py run --split=uni [--nq=2000] [--nd=0] [--tag=]   -> rankdomain/out/del/<ds>_<split><tag>.json
#   python rankdomain/del_proto.py readout                                           -> rankdomain/out/del/readout.md
#   DEL_DS=gist python rankdomain/del_proto.py prep --split=uni   (second set: split, exact table and fresh code by ins_proto's functions)
import sys, os, time, json, numpy as np, torch, numba as nb
sys.path.insert(0, "rankdomain")
DS = os.environ.get("DEL_DS", "sift")
import ins_proto as ip
from codec import Codec, DEV
from codepack import KMIN

OUT, NAME, KX, KM, KH = "rankdomain/out/del", "c2m48k500", 500, 256, 64
KS = np.array([10, 50, 100, 256])
PM, GS = (0.004, 0.02), (0, 16, 64, 128)
log = ip.log


def gist():
    import h5py
    with h5py.File("data/modern/gist-960-euclidean.hdf5", "r") as f:
        return np.ascontiguousarray(f["train"][:], np.float32), np.ascontiguousarray(f["test"][:], np.float32)


if DS != "sift": ip.DS = DS; ip.sift = {"gist": gist}[DS]


def full_curves(A):
    """decoded curve of the full set's code for the rows A: (m, 500) radii, columns k = 1..500 (k < 8 := v_8, never read)."""
    z = np.load(f"data/cache/code_{DS}.npz"); ks = z[NAME + "_ks"]; eta = float(z[NAME + "_eta"]); mq = z["cen"][z["cls"][A]]
    I = z[NAME + "_hi"][A]; gh = z[f"{NAME}_head{KH}"][A]; c = Codec(ks, eta, "vol", two_sided=True)
    V = np.empty((len(A), KX))
    for s in range(0, len(A), ip.CH):
        V[s:s + ip.CH, KMIN - 1:] = c.decode(torch.tensor(I[s:s + ip.CH], device=DEV).long(), torch.tensor(mq[s:s + ip.CH], device=DEV)).cpu().numpy()
    V[:, KMIN - 1:KH] = gh * (eta / mq)[:, None]; V[:, :KMIN - 1] = V[:, KMIN - 1:KMIN]
    return np.maximum.accumulate(np.exp(V), axis=1)


@nb.njit
def fix(v, kept, nk, k):
    """least j with j = k + #{kept <= v_j}; KX + 1 when it leaves the code's range."""
    j = k
    while True:
        c = np.searchsorted(kept[:nk], v[j - 1], side="right"); jn = k + c
        if jn > KX: return KX + 1
        if jn == j: return j
        j = jn


@nb.njit(parallel=True)
def serve(V, off, E, use, g, ks):
    """rows i with deleted distances E[off[i]:off[i+1]] in deletion order (use: the pair is found). A found distance is buffered
    when it is within the radius of the self-query at k = 256 + g on the served state (capped at v_500). Returns the served
    radii at ks, the buffer length, the number of buffered values the answer at k = 256 needs, and the beyond-slack flag."""
    m = V.shape[0]; out = np.empty((m, len(ks))); cnt = np.zeros(m, np.int32); rel = np.zeros(m, np.int32); over = np.zeros(m, np.bool_)
    for i in nb.prange(m):
        v = V[i]; n = off[i + 1] - off[i]; kept = np.empty(n); nk = 0
        for t in range(off[i], off[i + 1]):
            if not use[t]: continue
            e = E[t]; rad = v[KX - 1]
            if KM + g < KX:
                j = fix(v, kept, nk, KM + g)
                if j <= KX: rad = v[j - 1]
            if e <= rad:
                p = np.searchsorted(kept[:nk], e)
                for q in range(nk, p, -1): kept[q] = kept[q - 1]
                kept[p] = e; nk += 1
        cnt[i] = nk
        for a in range(len(ks)):
            j = fix(v, kept, nk, ks[a])
            if j > KX:
                out[i, a] = v[KX - 1]
                if ks[a] == KM: over[i] = True; rel[i] = nk
            else:
                out[i, a] = v[j - 1]
                if ks[a] == KM: rel[i] = j - KM
    return out, cnt, rel, over


@nb.njit(parallel=True)
def serve_rank(V, off, E, use, ks):
    """variant: the buffer holds ranks, not distances. A found distance e within v_500 marks the rank 1 + #{v_j < e} of the decoded
    curve as removed (the next free rank above when taken); served r_k = the k-th value whose rank is not removed."""
    m = V.shape[0]; out = np.empty((m, len(ks))); cnt = np.zeros(m, np.int32); rel = np.zeros(m, np.int32); over = np.zeros(m, np.bool_)
    for i in nb.prange(m):
        v = V[i]; gone = np.zeros(KX, np.bool_); nk = 0
        for t in range(off[i], off[i + 1]):
            if not use[t] or E[t] > v[KX - 1]: continue
            p = np.searchsorted(v, E[t])
            while p < KX and gone[p]: p += 1
            if p < KX: gone[p] = True; nk += 1
        cnt[i] = nk; a = 0; k = 0
        for j in range(KX):
            if gone[j]: continue
            k += 1
            if k == ks[a]:
                out[i, a] = v[j]
                if k == KM: rel[i] = j + 1 - KM
                a += 1
                if a == len(ks): break
        for a2 in range(a, len(ks)):
            out[i, a2] = v[KX - 1]
            if ks[a2] == KM: over[i] = True; rel[i] = nk
    return out, cnt, rel, over


@nb.njit(parallel=True)
def remove_exact(T, off, E, KK):
    """exact check: the row T[i] (sorted, 500 values) without the values E[off[i]:off[i+1]] (each equals one entry of the row);
    first KK remaining values, nan where the 500 columns do not reach."""
    m = T.shape[0]; out = np.full((m, KK), np.nan)
    for i in nb.prange(m):
        b = np.sort(E[off[i]:off[i + 1]]); ib = 0; k = 0
        for ia in range(T.shape[1]):
            if ib < len(b) and b[ib] <= T[i, ia] * (1 + 1e-9): ib += 1; continue
            out[i, k] = T[i, ia]; k += 1
            if k == KK: break
    return out


def stats(x): return dict(mean=float(x.mean()), p50=float(np.percentile(x, 50)), p99=float(np.percentile(x, 99)), max=int(x.max()), rows=int((x > 0).sum()))


def run(split="uni", nq=2000, nd=0, tag=""):
    X, Qall = ip.sift(); Q = Qall[:nq]; nq = len(Q)
    z = np.load(f"{ip.DD}/{DS}_A_{split}.npz"); A, B, R = z["A"], z["B"], z["R"]; m = len(A)
    if nd: B = B[:nd]
    res = dict(ds=DS, split=split, nq=nq, n_del=len(B), m=m, ks=KS.tolist(), slack=KX - KM, arms={}, cost={})
    c, cz = ip.load_codec(f"{ip.DD}/{DS}_code_{split}.pt"); zc = np.load(f"{ip.DD}/{DS}_code_A_{split}.npz")
    thr = dict(fresh=ip.served(c, zc["I"], zc["gh"], cz["cen"][zc["cls"]])[:, KS - 1].copy())
    V = full_curves(A); thr["mark"] = V[:, KS - 1].copy(); log(f"decoded the full code for {m} rows")
    T = np.ascontiguousarray(np.load(f"data/cache/rd_{DS}_knn512.npy", mmap_mode="r")[A, :KX])
    res["fresh_vs_full_code_at_0"] = "fresh: c2m48 of the 90 % (ins_proto build); deletion arms: c2m48k500 of the full set"
    # pairs (row, deletion) with d <= max(exact r_500, decoded v_500)
    Xg = torch.from_numpy(X[A]).double().to(DEV); sq = (Xg * Xg).sum(1); Bg = torch.from_numpy(X[B]).double().to(DEV)
    cand = torch.tensor((np.maximum(T[:, -1], V[:, -1]) * (1 + 1e-9)) ** 2, device=DEV)
    px, pb, pe = [], [], []; t = time.time(); ch = 256 if X.shape[1] <= 256 else 128
    for s in range(0, len(B), ch):
        D = ip.d2_gpu(Bg[s:s + ch], Xg, sq); hit = (D <= cand[None]).nonzero()
        px.append(hit[:, 1].int().cpu().numpy()); pb.append((s + hit[:, 0]).int().cpu().numpy()); pe.append(D[hit[:, 0], hit[:, 1]].sqrt().cpu().numpy())
    px = np.concatenate(px); pb = np.concatenate(pb); pe = np.concatenate(pe)
    o = np.lexsort((pb, px)); px, pb, pe = px[o], pb[o], pe[o]              # by row, deletion order inside
    off = np.concatenate([[0], np.cumsum(np.bincount(px, minlength=m))]).astype(np.int64)
    log(f"{len(B)} deletions, {len(px)} candidate pairs in {time.time() - t:.0f}s")
    ex = pe <= T[px, -1] * (1 + 1e-9); cd = pe <= V[px, -1]
    res["cost"]["pairs"] = dict(candidates=len(px), exact_r500=int(ex.sum()), code_v500=int(cd.sum()), code_not_exact=int((cd & ~ex).sum()), exact_not_code=int((ex & ~cd).sum()))
    # check of the pairs against the exact table of the 90 %
    if not nd:
        offe = np.concatenate([[0], np.cumsum(np.bincount(px[ex], minlength=m))]).astype(np.int64)
        Rr = remove_exact(T, offe, pe[ex], KM); ok = ~np.isnan(Rr)
        chk = float(np.nanmax(np.abs(Rr - R[:, :KM]) / np.maximum(R[:, :KM], 1e-30))); short = int((~ok[:, -1]).sum())
        res["truth_check"] = dict(max_rel_diff=chk, rows_where_500_exact_columns_do_not_reach_256=short)
        log(f"exact full table minus the deleted pairs vs the exact table of the 90 %: max rel diff {chk:.2e}; rows short of 256 values: {short}")
    rng = np.random.default_rng(1); u = rng.random(len(px)); ksn = KS.astype(np.int64)
    def arm(name, use, g=KX - KM, clamp=False):
        t = time.time(); out, cnt, rel, over = serve_rank(V, off, pe, use, ksn) if name.startswith("rank") else serve(V, off, pe, use, g, ksn)
        if not clamp: out[over] = thr["fresh"][over]
        thr[name] = out; nov = cnt[~over]
        res["cost"][name] = dict(buffered_pairs=int(cnt.sum()), rows_touched_per_deletion=float(cnt.sum() / len(B)), entries_per_row=stats(cnt),
                                 entries_needed_at_256=stats(rel), share_rows_beyond_slack=float(over.mean()), rows_beyond_slack=int(over.sum()),
                                 bytes_per_point_f32=float(4 * cnt.sum() / m), bytes_per_point_f32_without_beyond=float(4 * nov.sum() / m),
                                 bytes_per_point_needed_at_256_f32=float(4 * rel[~over].sum() / m))
        log(f"arm {name}: {cnt.sum() / len(B):.1f} rows per deletion, {4 * cnt.sum() / m:.1f} B/pt, beyond slack {over.mean():.4f} ({time.time() - t:.0f}s)")
    arm("exact", ex); arm("exact_clamp", ex, clamp=True); arm("code", cd)
    for p in PM: arm(f"miss{p}", cd & (u >= p))
    arm("rank", cd); arm(f"rank_miss{PM[0]}", cd & (u >= PM[0]))
    for g in GS: arm(f"g{g}", cd & (u >= PM[0]), g=g)
    del T, V
    # evaluation (as ins_proto.evaluate)
    arms = list(thr); Qg = torch.from_numpy(Q).double().to(DEV); t = time.time()
    th = {a: torch.tensor((thr[a] ** 2).T, device=DEV) for a in arms}; tru = torch.tensor(((R[:, KS - 1] * (1 + 1e-9)) ** 2).T, device=DEV)
    tp = {a: np.zeros((nq, len(KS))) for a in arms}; rt = {a: np.zeros((nq, len(KS))) for a in arms}; ts = np.zeros((nq, len(KS)))
    for s in range(0, nq, 32):
        D = ip.d2_gpu(Qg[s:s + 32], Xg, sq)
        for j in range(len(KS)):
            Tm = D <= tru[j][None]; ts[s:s + 32, j] = Tm.sum(1).cpu().numpy()
            for a in arms:
                M = D <= th[a][j][None]; tp[a][s:s + 32, j] = (M & Tm).sum(1).cpu().numpy(); rt[a][s:s + 32, j] = M.sum(1).cpu().numpy()
    res["truth_mean"] = ts.mean(0).tolist()
    for a in arms:
        rec = [float((tp[a][ts[:, j] > 0, j] / ts[ts[:, j] > 0, j]).mean()) for j in range(len(KS))]
        pre = [float((tp[a][rt[a][:, j] > 0, j] / rt[a][rt[a][:, j] > 0, j]).mean()) for j in range(len(KS))]
        res["arms"][a] = dict(recall=rec, prec=pre)
    f = res["arms"]["fresh"]
    for a in arms:
        r = res["arms"][a]; d = [x - y for x, y in zip(r["recall"] + r["prec"], f["recall"] + f["prec"])]
        r["min_diff_to_fresh"] = min(d); r["max_abs_diff_to_fresh"] = max(abs(x) for x in d); r["g3_not_worse_by_0.002"] = bool(min(d) >= -0.002); r["g3_abs_0.002"] = bool(max(abs(x) for x in d) <= 0.002)
        log(f"  {a:12s} rec " + " ".join(f"{v:.4f}" for v in r["recall"]) + " | prec " + " ".join(f"{v:.4f}" for v in r["prec"]) + f" | min diff {min(d):+.4f}")
    log(f"evaluated in {time.time() - t:.0f}s")
    os.makedirs(OUT, exist_ok=True); json.dump(res, open(f"{OUT}/{DS}_{split}{tag}.json", "w"), indent=1)


def readout():
    import glob
    L = ["# Deletion prototype: membership test after deleting 10 %", "",
         "Producer rankdomain/del_proto.py; arms in its header. Macro recall / precision of d(q, x) <= served r_k(x) on the remaining 90 %,",
         "first 2000 test queries, against the exact radii of the 90 %. Gate: within 0.002 of `fresh` at all four k (per split).", ""]
    for f in sorted(glob.glob(f"{OUT}/*.json")):
        r = json.load(open(f)); ks = r["ks"]; L += [f"## {os.path.basename(f)} ({r['ds']}, {r['split']}, {r['n_del']} deletions, {r['m']} rows left, {r['nq']} queries)", ""]
        if "truth_check" in r: L += [f"Pairs check: {r['truth_check']}; pairs {r['cost']['pairs']}", ""]
        L += ["| arm | " + " | ".join(f"rec {k}" for k in ks) + " | " + " | ".join(f"prec {k}" for k in ks) + " | min diff to fresh | gate (not worse by 0.002) | gate (abs 0.002) |", "|" + "---|" * (4 + 2 * len(ks))]
        for a, v in r["arms"].items():
            L.append(f"| {a} | " + " | ".join(f"{x:.4f}" for x in v["recall"] + v["prec"]) + f" | {v['min_diff_to_fresh']:+.4f} | {'pass' if v['g3_not_worse_by_0.002'] else 'fail'} | {'pass' if v['g3_abs_0.002'] else 'fail'} |")
        L += ["", "| arm | rows touched per deletion | buffer entries per row mean / p50 / p99 / max | B/pt (4 B per entry) | B/pt at 9 bits per entry (rank form) | B/pt without beyond-slack rows | B/pt needed at k = 256 | rows with a buffer | share beyond slack |", "|---|---|---|---|---|---|---|---|---|"]
        for a, v in r["cost"].items():
            if a == "pairs": continue
            e = v["entries_per_row"]
            L.append(f"| {a} | {v['rows_touched_per_deletion']:.1f} | {e['mean']:.1f} / {e['p50']:.0f} / {e['p99']:.0f} / {e['max']} | {v['bytes_per_point_f32']:.1f} | {v['bytes_per_point_f32'] * 9 / 32:.1f} | {v['bytes_per_point_f32_without_beyond']:.1f} | {v['bytes_per_point_needed_at_256_f32']:.1f} | {e['rows'] / r['m']:.3f} | {v['share_rows_beyond_slack']:.4f} |")
        L.append("")
    open(f"{OUT}/readout.md", "w").write("\n".join(L)); print("\n".join(L))


if __name__ == "__main__":
    av = sys.argv[1:]; cmd = av[0]; opt = {a.split("=")[0][2:]: a.split("=")[1] for a in av[1:] if a.startswith("--") and "=" in a}
    sp = opt.get("split", "uni")
    if cmd == "prep": ip.prep(sp); ip.build(sp)
    elif cmd == "run": run(sp, int(opt.get("nq", 2000)), int(opt.get("nd", 0)), opt.get("tag", ""))
    elif cmd == "readout": readout()
