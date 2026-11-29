# MSMARCO analysis: where the members of RkNN_k(q) sit relative to the query's nearest base
# points, measured exactly on the test half of the six sets, to explain why HRNN needs few candidates on MSMARCO.
#   python -I rankdomain/a4_concentration.py [sets]   -> rankdomain/out/a4_concentration.csv (+ .log per run)
# Per query q (test half; exact top-64 of q in the base on the GPU, p_j = q's j-th nearest base point) and member x of the exact
# truth RkNN_k(q) (rknn_gt_test_k<k>.bin): proxy rank rho_x(p_j) = rank of p_j in x's own neighbour list (1 = x's nearest
# neighbour; from x's sorted kNN distances, the knn512 radii where cached, else the 256 float32 table; beyond the table censored).
# HRNN with exact proxies: its reverse list of p at prefix K' is {x : rho_x(p) <= K'}, the candidate set with m proxies is the
# union of those lists, the recall the share of members with min_{j<=m} rho_x(p_j) <= K' (a member that is itself p_j counts only
# through the other proxies, as in HRNN). Candidates are counted exactly from the inverted kNN id table (K' <= 256).
# "hrnn*": one global (m, K') over the queries as HRNN's grid, m in 1..50, K' in {k, 2k, 4k, 256} (<= 256), the cheapest in mean
# candidates whose macro recall reaches the target; yield = members found / candidates over all queries (micro). "cl*": the compact tier's lists with exact
# seeds, the first P = 64 entries of the power-distance lists at k_pd = 100 (rd_<ds>_pdc100_W64, the timed index's lists) of q's
# L = 1..5 nearest base points. "rho": proxy-rank quantiles. "rel_nn": d(q, p_1) / r_k(q). "adjacent_rows_top10" (MSMARCO): share of
# q's 10 nearest base points within 20 rows of q in the source file (segments of one document lie in consecutive rows).
import sys, os, csv, time, pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "rankdomain" / "out"
SETS = {"sift": "sift-128-euclidean", "gist": "gist-960-euclidean", "t2i_holdout2": "t2i_holdout2", "msong_holdout2": "msong_holdout2",
        "dbpedia_holdout": "dbpedia_holdout", "msmarco_holdout": "msmarco_holdout"}
KS = [10, 50, 100, 256]
MMAX, LMAX, PCL = 50, 5, 64
T = [0.9, 0.95, 0.98, 0.99]
T0 = time.time()
def log(s): print(f"[{time.time() - T0:6.0f}s] {s}", flush=True)


def read_fbin(p):
    h = np.fromfile(p, np.uint32, 2); return np.fromfile(p, np.float32, offset=8).reshape(int(h[0]), int(h[1]))


def read_gt(p):
    raw = np.fromfile(p, np.uint32); nq = int(raw[0]); off = raw[1:2 + nq].astype(np.int64)
    return off, raw[2 + nq:2 + nq + off[-1]].astype(np.int64)


def base(DS):
    os.chdir(ROOT)
    import sim_graph
    return sim_graph.base(DS)


def radii(DS):
    """sorted neighbour distances of every base point (self excluded) and whether they are squared"""
    f = ROOT / f"data/cache/rd_{DS}_knn512.npy"
    if f.exists(): return np.load(f, mmap_mode="r"), False
    n = os.path.getsize(ROOT / f"data/cache/rd_{DS}_knnI256.i32") // 1024
    return np.memmap(ROOT / f"data/cache/rd_{DS}_knnD2_256.f32", np.float32, "r", shape=(n, 256)), True


def inverted(DS, n):
    """reverse lists of the 256 table: for p, the x with p in kNN_256(x) and the rank of p there (1-based), CSR by p"""
    I = np.memmap(ROOT / f"data/cache/rd_{DS}_knnI256.i32", np.int32, "r", shape=(n, 256))
    flat = np.asarray(I).reshape(-1)
    order = np.argsort(flat, kind="stable"); del flat
    off = np.zeros(n + 1, np.int64); np.cumsum(np.bincount(np.asarray(I).reshape(-1), minlength=n), out=off[1:])
    return off, (order // 256).astype(np.int32), (order % 256 + 1).astype(np.int16)


def pdlists(DS):
    o = np.fromfile(ROOT / f"data/cache/rd_{DS}_pdc100_W64.off", np.int64)
    return o, np.fromfile(ROOT / f"data/cache/rd_{DS}_pdc100_W64.i32", np.int32)


def run(DS):
    import torch
    stem = SETS[DS]; H = ROOT / "data/hrnn" / stem
    QSUF = os.environ.get("QSUF", "")   # query / truth suffix (_od: rankdomain/a4_outdoc_prep.py)
    X = base(DS); n, d = X.shape; Q = read_fbin(H / f"query_test{QSUF}.fbin"); nq = len(Q)
    log(f"{DS}: n {n} d {d} nq {nq}")
    Xt = torch.from_numpy(X).cuda(); sq = (Xt * Xt).sum(1); Qt = torch.from_numpy(Q).cuda()
    P = np.empty((nq, 257), np.int64); PD = np.empty((nq, 257))
    for s in range(0, nq, 100):
        G = torch.addmm(sq[None, :], Qt[s:s + 100], Xt.T, alpha=-2.0).add_((Qt[s:s + 100] ** 2).sum(1)[:, None]).clamp_(min=0)
        v, i = torch.topk(G, 257, dim=1, largest=False, sorted=True); P[s:s + 100] = i.cpu().numpy(); PD[s:s + 100] = np.sqrt(v.double().cpu().numpy())
        del G
    Rx, squared = radii(DS); W = Rx.shape[1]
    off, xs, rk = inverted(DS, n); po, pl = pdlists(DS); log(f"{DS}: inverted index {len(xs)}, pd lists {len(pl)}")
    mark = np.zeros(n, np.int64); tag = 0
    adjacent = None
    if DS == "msmarco_holdout":   # base row -> source row (arcdata.load: the 1,000 rng(1) query rows removed); query source rows
        qid = np.random.default_rng(1).choice(n + 1000, 1000, replace=False); keep = np.ones(n + 1000, bool); keep[qid] = False
        src = np.nonzero(keep)[0]; qs = np.load(H / f"qid_test{QSUF}.npy")                  # source rows of the test queries (subset of qid)
        adjacent = float(np.mean(np.abs(src[P[:, :10]] - qs[:, None]) <= 20))
        rnd = np.random.default_rng(0).integers(0, n, (nq, 10)); adjacent_rand = float(np.mean(np.abs(src[rnd] - qs[:, None]) <= 20))
    rows = []
    for k in KS:
        go, gm = read_gt(H / f"rknn_gt_test{QSUF}_k{k}.bin")
        KP = sorted({min(x, 256) for x in (k, 2 * k, 4 * k, 256)})
        cov = np.zeros((len(KP), nq, MMAX)); cand = np.zeros((len(KP), nq, MMAX)); covl = np.zeros((nq, LMAX)); candl = np.zeros((nq, LMAX))
        nmem = np.zeros(nq)   # members per query: found = recall x members (micro yield)
        ok = np.zeros(nq, bool); rho1, rho5, rel, tot = [], [], [], 0
        for q in range(nq):
            mem = gm[go[q]:go[q + 1]]
            if len(mem) == 0: continue
            ok[q] = True; tot += len(mem); nmem[q] = len(mem); px = P[q, :MMAX]
            D = torch.cdist(Xt[torch.from_numpy(mem).cuda()].double(), Xt[torch.from_numpy(px).cuda()].double()).cpu().numpy()
            r = np.asarray(Rx[mem]).astype(np.float64)
            if squared: r = np.sqrt(r)
            rank = np.empty(D.shape, np.int64)
            for a in range(len(mem)): rank[a] = np.searchsorted(r[a], D[a] * (1 - 1e-7), side="left") + 1
            rank[rank > W] = W + 1
            self_ = mem[:, None] == px[None, :]; rank[self_] = 10 ** 6
            rmin = np.minimum.accumulate(rank, axis=1)
            for u, K in enumerate(KP):
                cov[u, q] = (rmin <= K).mean(0)
                tag += 1; c = 0
                for j, p in enumerate(px):
                    s0, s1 = off[p], off[p + 1]; ids = xs[s0:s1][rk[s0:s1] <= K]; new = ids[mark[ids] != tag]; mark[new] = tag; c += len(new); cand[u, q, j] = c
            tag += 1; c = 0; seen = np.zeros(len(mem), bool); mset = {int(x): a for a, x in enumerate(mem)}
            for j in range(LMAX):
                ids = pl[po[px[j]]:min(po[px[j] + 1], po[px[j]] + PCL)]; new = ids[mark[ids] != tag]; mark[new] = tag; c += len(new)
                for x in new:
                    a = mset.get(int(x))
                    if a is not None: seen[a] = True
                covl[q, j] = seen.mean(); candl[q, j] = c
            rho1.append(rank[:, 0][~self_[:, 0]]); rho5.append(rmin[:, 4]); rel.append(PD[q, 0] / PD[q, k - 1] if PD[q, k - 1] > 0 else np.nan)
        rho1 = np.concatenate(rho1); rho5 = np.concatenate(rho5); rel = np.array(rel); nm = tot / ok.sum()
        row = dict(set=DS + QSUF, k=k, nq=int(ok.sum()), members_mean=nm, table=W, rel_nn_p50=float(np.nanmedian(rel)), rel_nn_p90=float(np.nanquantile(rel, 0.9)),
                   rho1_p50_over_k=float(np.median(rho1) / k), rho1_le_k=float(np.mean(rho1 <= k)), rho1_le_4k=float(np.mean(rho1 <= 4 * k)),
                   rho5_p50_over_k=float(np.median(rho5) / k), rho5_le_4k=float(np.mean(rho5 <= 4 * k)))
        for m in (1, 3, 5, 10, 20, 50):
            row[f"recall_m{m}_K256"] = float(cov[KP.index(256), ok, m - 1].mean()); row[f"cand_m{m}_K256"] = float(cand[KP.index(256), ok, m - 1].mean())
        for t in T:
            best = None
            for u, K in enumerate(KP):
                rc = cov[u, ok].mean(0); cn = cand[u, ok].mean(0); fd = (cov[u, ok] * nmem[ok, None]).sum(0)
                for m in range(MMAX):
                    if rc[m] >= t and (best is None or cn[m] < best[0]): best = (cn[m], m + 1, K, fd[m] / cand[u, ok, m].sum())
            row[f"hrnn_{t}_cfg"] = f"m{best[1]} K'{best[2]}" if best else "none"
            row[f"hrnn_{t}_cand"] = best[0] if best else np.nan
            row[f"hrnn_{t}_yield"] = best[3] if best else np.nan
        for L in range(1, LMAX + 1):
            row[f"cl_L{L}_recall"] = float(covl[ok, L - 1].mean()); row[f"cl_L{L}_cand"] = float(candl[ok, L - 1].mean())
            row[f"cl_L{L}_yield"] = float((covl[ok, L - 1] * nmem[ok]).sum() / candl[ok, L - 1].sum())
        if adjacent is not None: row["adjacent_rows_top10"] = adjacent; row["adjacent_rows_random"] = adjacent_rand
        rows.append(row)
        log(f"{DS} k {k}: " + " ".join(f"{a}={b:.3g}" if isinstance(b, float) else f"{a}={b}" for a, b in row.items() if a != "set"))
    del Xt, Qt; torch.cuda.empty_cache()
    return rows


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sets = sys.argv[1:] or list(SETS)
    f = OUT / "a4_concentration.csv"
    old = [r for r in csv.DictReader(open(f))] if f.exists() else []
    old = [r for r in old if r["set"] not in [x + os.environ.get("QSUF", "") for x in sets]]
    rows = []
    for DS in sets: rows += run(DS)
    allr = old + [{a: (f"{b:.6g}" if isinstance(b, float) else b) for a, b in r.items()} for r in rows]
    keys = list(dict.fromkeys(k for r in allr for k in r))
    with open(f, "w", newline="") as fh:
        w = csv.DictWriter(fh, keys); w.writeheader(); w.writerows(allr)
    log(f"-> {f}")


if __name__ == "__main__":
    main()
