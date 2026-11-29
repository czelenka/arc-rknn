# MSMARCO analysis, causal check of the MSMARCO mechanism: the statistics of a4_concentration.py recomputed on the
# MSMARCO base with the queries' same-document neighbours removed. msmarco_v2.1_doc_segmented_00 stores the segments of one
# document in consecutive rows; the held-out queries are single rows of it, so their siblings stay in the base. Here every base
# row within R source rows of a test query is removed (set E), and everything that depends on the base is recomputed exactly
# from the 256-wide kNN table with E struck out: r'_k(x) (k + |E in x's list| <= 256), the truth {x : d(q, x) <= r'_k(x)}, the
# proxy ranks, HRNN's reverse lists and ranks, q's nearest base points. R = 0 reproduces the setting of a4_concentration.py
# (truth recomputed in float32, compared with the truth files as a check). Compact lists: the W = 64 lists with E struck out.
#   python -I rankdomain/a4_siblings.py [R ...]   -> rankdomain/out/a4_siblings.csv
# Also the source-row gaps of q's 10 nearest base points (share within 1, 5, 20, 100, 1000 rows) for every held-out set.
import sys, os, csv, time, pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import a4_concentration as C

ROOT = C.ROOT; OUT = C.OUT
KS = [10, 50, 100]
MMAX, PCL, T = 50, 64, [0.9, 0.95, 0.98, 0.99]
HOLD = ["msmarco_holdout", "t2i_holdout2", "msong_holdout2", "dbpedia_holdout"]
log = C.log


def src_map(DS, n):
    """base row -> source row, test-query source rows (the held-out rows of both halves are not in the base)"""
    H = ROOT / "data/hrnn" / C.SETS[DS]
    qt, qu = np.load(H / "qid_test.npy"), np.load(H / "qid_tune.npy")
    keep = np.ones(n + len(np.union1d(qt, qu)), bool); keep[np.union1d(qt, qu)] = False
    return np.flatnonzero(keep), qt


def gaps():
    import torch
    rows = []
    for DS in HOLD:
        X = C.base(DS); n = len(X); Q = C.read_fbin(ROOT / "data/hrnn" / C.SETS[DS] / "query_test.fbin")
        src, qs = src_map(DS, n)
        Xt = torch.from_numpy(X).cuda(); sq = (Xt * Xt).sum(1); P = []
        for s in range(0, len(Q), 100):
            Qt = torch.from_numpy(Q[s:s + 100]).cuda()
            G = torch.addmm(sq[None, :], Qt, Xt.T, alpha=-2.0); P.append(torch.topk(G, 10, dim=1, largest=False).indices.cpu().numpy()); del G
        P = np.concatenate(P); gp = np.abs(src[P] - qs[:, None])
        r = dict(set=DS, **{f"gap_le_{w}": float(np.mean(gp <= w)) for w in (1, 5, 20, 100, 1000)}); rows.append(r); log(str(r))
        del Xt; torch.cuda.empty_cache()
    return rows


def run(R):
    import torch
    DS = "msmarco_holdout"; H = ROOT / "data/hrnn" / C.SETS[DS]
    X = C.base(DS); n = len(X); Q = C.read_fbin(H / "query_test.fbin"); nq = len(Q)
    src, qs = src_map(DS, n)
    near = np.zeros(n, bool)
    if R > 0:
        pos = np.searchsorted(src, qs)                    # base rows around each query's source row
        for p, s0 in zip(pos, qs):
            a = np.searchsorted(src, s0 - R); b = np.searchsorted(src, s0 + R, side="right"); near[a:b] = True
    E = np.flatnonzero(near); log(f"R {R}: {len(E)} base rows removed")
    I = np.asarray(np.memmap(ROOT / f"data/cache/rd_{DS}_knnI256.i32", np.int32, "r", shape=(n, 256)))
    D2 = np.asarray(np.memmap(ROOT / f"data/cache/rd_{DS}_knnD2_256.f32", np.float32, "r", shape=(n, 256)))
    bad = near[I]                                         # n x 256: neighbour removed
    cnt = np.cumsum(~bad, axis=1)                         # rank of each kept neighbour in the reduced base
    rk2 = {}
    for k in KS:
        assert cnt[:, -1].min() >= k, (k, cnt[:, -1].min())
        idx = np.argmax(cnt >= k, axis=1); rk2[k] = D2[np.arange(n), idx].astype(np.float64)
    mb = int(bad.sum(1).max()); KP = min(192, 256 - mb)   # HRNN prefix K' that every reduced list still covers
    log(f"radii recomputed; max removed per list {mb}, K' {KP}")
    # inverted index of the reduced table: p -> (x, rank') for kept entries of kept rows
    keepx = ~near
    m = (~bad) & keepx[:, None]
    flat_p = I[m]; flat_x = np.broadcast_to(np.arange(n, dtype=np.int32)[:, None], I.shape)[m]; flat_r = cnt[m].astype(np.int16)
    order = np.argsort(flat_p, kind="stable"); off = np.zeros(n + 1, np.int64); np.cumsum(np.bincount(flat_p, minlength=n), out=off[1:])
    xs, rk = flat_x[order], flat_r[order]; del flat_p, flat_x, flat_r, order
    po, pl = C.pdlists(DS)
    Xt = torch.from_numpy(X).cuda(); sq = (Xt * Xt).sum(1); nearT = torch.from_numpy(near).cuda()
    R2 = {k: torch.from_numpy(rk2[k]).cuda() for k in KS}
    mark = np.zeros(n, np.int64); tag = 0; rows = []
    files = {k: C.read_gt(H / f"rknn_gt_test_k{k}.bin") for k in KS}
    stats = {k: dict(cov=np.zeros((nq, MMAX)), cand=np.zeros((nq, MMAX)), covl=np.zeros((nq, 5)), candl=np.zeros((nq, 5)), nm=np.zeros(nq),
                     rel=[], rho1=[], jac=[]) for k in KS}
    for q in range(nq):
        Qt = torch.from_numpy(Q[q:q + 1]).cuda()
        G = (torch.addmm(sq[None, :], Qt, Xt.T, alpha=-2.0) + (Qt * Qt).sum()).clamp_(min=0)[0]
        G[nearT] = float("inf")
        v, i = torch.topk(G, 257, largest=False); px = i.cpu().numpy(); pd = np.sqrt(v.double().cpu().numpy())
        for k in KS:
            st = stats[k]
            mem = torch.nonzero(G.double() <= R2[k] * (1 + 1e-6)).flatten().cpu().numpy()
            if R == 0:
                go, gm = files[k]; ref = gm[go[q]:go[q + 1]]; u = len(np.union1d(ref, mem)); st["jac"].append(len(np.intersect1d(ref, mem)) / u if u else 1.0)
            if len(mem) == 0: continue
            st["nm"][q] = len(mem); pp = px[:MMAX]
            Dm = torch.cdist(Xt[torch.from_numpy(mem).cuda()].double(), Xt[torch.from_numpy(pp).cuda()].double()).cpu().numpy()
            rank = np.empty(Dm.shape, np.int64)
            for a, x in enumerate(mem):
                rx = np.sqrt(D2[x][~bad[x]].astype(np.float64)); rank[a] = np.searchsorted(rx, Dm[a] * (1 - 1e-7), side="left") + 1
            rank[rank > 256 - mb] = 10 ** 5
            self_ = mem[:, None] == pp[None, :]; rank[self_] = 10 ** 6
            rmin = np.minimum.accumulate(rank, axis=1); st["cov"][q] = (rmin <= KP).mean(0)
            tag += 1; c = 0
            for j, p in enumerate(pp):
                s0, s1 = off[p], off[p + 1]; ids = xs[s0:s1][rk[s0:s1] <= KP]; new = ids[mark[ids] != tag]; mark[new] = tag; c += len(new); st["cand"][q, j] = c
            tag += 1; c = 0; seen = np.zeros(len(mem), bool); ms = {int(x): a for a, x in enumerate(mem)}
            for j in range(5):
                ids = pl[po[pp[j]]:min(po[pp[j] + 1], po[pp[j]] + PCL)]; ids = ids[~near[ids]]; new = ids[mark[ids] != tag]; mark[new] = tag; c += len(new)
                for x in new:
                    a = ms.get(int(x))
                    if a is not None: seen[a] = True
                st["covl"][q, j] = seen.mean(); st["candl"][q, j] = c
            st["rel"].append(pd[0] / pd[k - 1] if pd[k - 1] > 0 else np.nan); st["rho1"].append(rank[:, 0][~self_[:, 0]])
        del G
    for k in KS:
        st = stats[k]; ok = st["nm"] > 0; rho1 = np.concatenate(st["rho1"])
        row = dict(R=R, removed=len(E), Kp=KP, k=k, nq=int(ok.sum()), members_mean=float(st["nm"][ok].mean()), rel_nn_p50=float(np.nanmedian(st["rel"])),
                   rho1_le_k=float(np.mean(rho1 <= k)), rho1_p50_over_k=float(np.median(rho1) / k),
                   truth_jaccard=float(np.mean(st["jac"])) if st["jac"] else np.nan)
        for t in T:
            rc = st["cov"][ok].mean(0); cn = st["cand"][ok].mean(0); fd = (st["cov"][ok] * st["nm"][ok, None]).sum(0)
            j = next((m for m in range(MMAX) if rc[m] >= t), None)
            row[f"hrnn_{t}_m"] = j + 1 if j is not None else np.nan; row[f"hrnn_{t}_cand"] = float(cn[j]) if j is not None else np.nan
            row[f"hrnn_{t}_yield"] = float(fd[j] / st["cand"][ok, j].sum()) if j is not None else np.nan
        row["cl_L5_recall"] = float(st["covl"][ok, 4].mean()); row["cl_L5_yield"] = float((st["covl"][ok, 4] * st["nm"][ok]).sum() / st["candl"][ok, 4].sum())
        rows.append(row); log(" ".join(f"{a}={b:.4g}" if isinstance(b, float) else f"{a}={b}" for a, b in row.items()))
    del Xt; torch.cuda.empty_cache()
    return rows


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    Rs = [int(x) for x in sys.argv[1:]] or [0, 20, 100]
    rows = []
    for R in Rs: rows += run(R)
    g = gaps()
    with open(OUT / "a4_siblings.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
    with open(OUT / "a4_gaps.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, list(g[0])); w.writeheader(); w.writerows(g)
    log("done")


if __name__ == "__main__":
    main()
