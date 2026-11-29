# The code alone, no search. Every base point is tested against every held-out query at the nine k:
# truth as split_prep.py / gen_rknn_gt_local.py (float64 d^2 <= r_k^2, r_k from the exact table), answer as arc_search's `member`
# decides at the boundary (float32 d^2 <= r_hat^2, r_hat the decoded radius; the column arm uses r_k (1 + 1e-6) as the driver).
# Arms: col (exact column), c2m (unconstrained knots), c2m_p1 (the P1-feasible tail the index stores), head32 / head50 (tail +
# exact head, decoded from the packed P1 rows), head50_drop (knots below K_H dropped). Predictions: head 1 - eta/2, tail 1 - 0.5/k.
# Queries: the test half (data/hrnn/<dir>/query_test.fbin) when present, else the set's standard queries.
#   python rankdomain/code_heldout.py <set> [--fmts U,P2] [--force]   -> rankdomain/out/code_heldout_<set>.json (skipped if complete)
#   python rankdomain/code_heldout.py <set> --name=c2m48               -> code_heldout_<set>_k48.json: the 48-knot code:
#                                      arms col, c2m48, c2m48_p1, head64, head64_drop, head50_48 (K_H 50 on the 48-knot tail)
#   python rankdomain/code_heldout.py --table [set ...]                 markdown table from the JSONs; --dp1: summary per head arm
import sys, os, json, time, numpy as np
sys.path.insert(0, "rankdomain"); sys.path.insert(0, "rskip/src")
from codepack import Code, base_table, code_from_rows, KMIN

KS = [8, 10, 16, 32, 50, 100, 150, 200, 256]
DIR = {"sift": "sift-128-euclidean", "gist": "gist-960-euclidean", "t2i_holdout2": "t2i_holdout2", "msong_holdout2": "msong_holdout2", "msmarco_holdout": "msmarco_holdout",
       "dbpedia_holdout": "dbpedia_holdout"}
# code name -> (arms: arm -> packed variant or None, K_H per head arm, JSON suffix)
CODES = {"c2m": ({"col": None, "c2m": None, "c2m_p1": None, "head32": "P1_KH32", "head50": "P1_KH50", "head50_drop": "P1_KH50_drop"},
                 {"head32": 32, "head50": 50, "head50_drop": 50}, ""),
         "c2m48": ({"col": None, "c2m48": None, "c2m48_p1": None, "head64": "P1_KH64", "head64_drop": "P1_KH64_drop", "head50_48": "P1_KH50"},
                   {"head64": 64, "head64_drop": 64, "head50_48": 50}, "_k48")}
QC, BC = 1024, 65536


def fbin(path):
    hdr = np.fromfile(path, np.uint32, 2); return np.memmap(path, np.float32, "r", 8, (int(hdr[0]), int(hdr[1])))


def load_base(ds):
    """Base rows in the runner's order (arcdata.load without its table read, which needs files not present locally)."""
    if ds.endswith("_holdout2") or ds == "dbpedia_holdout": return fbin(f"data/hrnn/{ds}/base.fbin")   # base.fbin holds the base itself
    from rskip.data import load_dataset
    X = load_dataset(ds.replace("_holdout", ""))
    if ds.endswith("_holdout"):
        keep = np.ones(len(X), bool); keep[np.random.default_rng(1).choice(len(X), 1000, replace=False)] = False; X = np.ascontiguousarray(X[keep])
    return X


def load_test_queries(ds):
    f = f"data/hrnn/{DIR[ds]}/query_test.fbin"
    if os.path.exists(f): return np.ascontiguousarray(fbin(f)), f + " (AG-3 test half)"
    from arcdata import load
    return np.ascontiguousarray(load(ds)[1]), "standard queries via arcdata.load (no test half yet)"


def metrics(tp, ret, tr):
    tp, ret, tr = (x.astype(np.float64) for x in (tp, ret, tr)); has_t, has_r = tr > 0, ret > 0
    return dict(recall_macro=float((tp[has_t] / tr[has_t]).mean()), recall_micro=float(tp.sum() / tr.sum()),
                precision_macro=float((tp[has_r] / ret[has_r]).mean()), precision_micro=float(tp.sum() / ret.sum()) if ret.sum() else None,
                fp_per_query=float((ret - tp).mean()), fn_per_query=float((tr - tp).mean()), ret_mean=float(ret.mean()), truth_mean=float(tr.mean()),
                queries_with_fp=float(((ret - tp) > 0).mean()), nq=int(len(tp)))


def run(ds, fmts, force, ks=KS, name="c2m"):
    """ks: the k to measure; results merge into the set's JSON (the nine KS by default, `--ks=51,65` adds k near K_H)."""
    import torch
    ARMS, KH_OF, suffix = CODES[name]
    out = f"rankdomain/out/code_heldout_{ds}{suffix}.json"; prev = json.load(open(out)) if os.path.exists(out) and not force else None
    if prev is not None and prev.get("nq_done") == prev.get("nq"):
        ks = [k for k in ks if str(k) not in prev["results"]["col"]]
        if not ks: print(f"{out} complete, skipped"); return
    KS = ks
    t0 = time.time(); Tab = base_table(ds); n = len(Tab); z = np.load(f"data/cache/code_{ds}.npz"); eta = float(z[name + "_eta"])
    X = load_base(ds); Q, qsrc = load_test_queries(ds); nq, d = Q.shape; assert len(X) == n == len(z["cls"])
    R2 = np.stack([np.asarray(Tab[:, k - 1], np.float64) ** 2 for k in KS])                                   # truth radii
    dec = {"col": None, name: Code(z, name), name + "_p1": Code(z, name, hic=True)}
    for a, v in ARMS.items():
        if v: dec[a] = code_from_rows(z, name, v)
    idx = np.arange(n); names = list(ARMS)
    RH = np.empty((len(names), len(KS), n), np.float64)
    for ai, a in enumerate(names):
        for ki, k in enumerate(KS): RH[ai, ki] = np.asarray(Tab[:, k - 1], np.float64) * (1 + 1e-6) if a == "col" else dec[a].hi(idx, k)
    fmt_check = {}
    for f in fmts:   # the other tail formats decode to the same radii as the stored P1 rows (exact equality)
        cf = code_from_rows(z, name, f"{f}_KH50")
        fmt_check[f] = bool(all(np.array_equal(cf.hi(idx, k), RH[names.index("head50"), ki]) for ki, k in enumerate(KS)))
    print(f"{ds}: n={n} d={d} nq={nq} ({qsrc}); radii ready [{time.time() - t0:.0f}s]; formats equal to P1: {fmt_check}", flush=True)
    dev = torch.device("cuda")
    R2t = torch.from_numpy(R2).to(dev); RHt = torch.from_numpy(RH ** 2).to(dev); del RH
    tp = np.zeros((len(names), len(KS), nq), np.int64); ret = np.zeros_like(tp); tr = np.zeros((len(KS), nq), np.int64)
    Qd = torch.from_numpy(Q).to(dev).double(); qn = (Qd * Qd).sum(1)
    res = dict(set=ds, code=name, knots=[int(k) for k in z[name + "_ks"]], n=int(n), d=int(d), nq=int(nq), queries=qsrc, eta=eta, ks=sorted(set(KS) | set(map(int, prev["results"]["col"])) if prev else KS), arms=names, fmt_equal_to_P1=fmt_check or (prev or {}).get("fmt_equal_to_P1", {}),
               truth="float64 (|q|^2 - 2 q.x + |x|^2) <= r_k^2, r_k from the exact table (split_prep.py)",
               membership="float32(d^2) <= r_hat^2 (arc_search member: boundary decided by the float32 distance); col arm r_hat = r_k (1 + 1e-6)",
               prediction="head (k <= K_H): precision 1 - eta/2; tail: 1 - 0.5/k")
    def flush(nq_done):
        res["nq_done"] = int(nq_done); res["seconds"] = round(time.time() - t0, 1); res["results"] = prev["results"] if prev and nq_done == nq else {}
        for ai, a in enumerate(names):
            res["results"].setdefault(a, {})
            for ki, k in enumerate(KS):
                m = metrics(tp[ai, ki, :nq_done], ret[ai, ki, :nq_done], tr[ki, :nq_done])
                m["pred_precision"] = None if a == "col" else 1 - eta / 2 if k <= KH_OF.get(a, 0) else 1 - 0.5 / k
                res["results"][a][str(k)] = m
        os.makedirs(os.path.dirname(out), exist_ok=True); json.dump(res, open(out, "w"), indent=1)
    with torch.no_grad():
        for qa in range(0, nq, QC):
            qb = min(qa + QC, nq)
            for b in range(0, n, BC):
                e = min(b + BC, n); Xc = torch.from_numpy(np.ascontiguousarray(X[b:e], dtype=np.float32)).to(dev).double(); xn = (Xc * Xc).sum(1)
                d2 = (qn[qa:qb, None] - 2.0 * (Qd[qa:qb] @ Xc.T) + xn[None, :]).clamp_(min=0); d2f = d2.float().double()
                for ki in range(len(KS)):
                    t = d2 <= R2t[ki, b:e][None]; tr[ki, qa:qb] += t.sum(1).cpu().numpy()
                    for ai in range(len(names)):
                        p = d2f <= RHt[ai, ki, b:e][None]
                        tp[ai, ki, qa:qb] += (p & t).sum(1).cpu().numpy(); ret[ai, ki, qa:qb] += p.sum(1).cpu().numpy()
            flush(qb); print(f"  {qb}/{nq} queries [{time.time() - t0:.0f}s]", flush=True)
    print(f"wrote {out}", flush=True)
    table([ds], suffix)


def table(sets, suffix=""):
    for ds in sets:
        f = f"rankdomain/out/code_heldout_{ds}{suffix}.json"
        if not os.path.exists(f): print(f"{f} missing"); continue
        j = json.load(open(f)); print(f"\n{ds}: n={j['n']} nq={j['nq_done']}/{j['nq']} ({j['queries']}); precision_micro / recall_micro / fp per query; formats equal to P1: {j['fmt_equal_to_P1']}")
        print("| k | truth/q | " + " | ".join(j["arms"]) + " | pred head | pred tail |"); print("|---|---|" + "---|" * (len(j["arms"]) + 2))
        for k in j["ks"]:
            r = j["results"]; cells = [f"{r[a][str(k)]['precision_micro']:.4f} / {r[a][str(k)]['recall_micro']:.4f} / {r[a][str(k)]['fp_per_query']:.2f}" for a in j["arms"]]
            print(f"| {k} | {r['col'][str(k)]['truth_mean']:.1f} | " + " | ".join(cells) + f" | {1 - j['eta'] / 2:.4f} | {1 - 0.5 / k:.4f} |")


def dp1(sets, name="c2m"):
    """Summary from the JSONs: (a) min precision_micro / recall_micro over the measured k per head arm; tail knots needed where
    the tail precision falls below 1 - 0.6/k; (c) largest change of the knot-drop arm against the undropped head at k > K_H."""
    ARMS, KH_OF, suffix = CODES[name]; KHm = max(KH_OF.values()); hd = [a for a in KH_OF if a.endswith("_drop")][0]; hu = hd[:-5]
    print("| set | arm | min prec (k) | min recall (k) | k with prec < 0.99 | k with recall < 0.998 | tail k below 1 - 0.6/k |"); print("|---|---|---|---|---|---|---|")
    for ds in sets:
        f = f"rankdomain/out/code_heldout_{ds}{suffix}.json"
        if not os.path.exists(f): continue
        j = json.load(open(f)); r = j["results"]; ks = sorted(int(k) for k in r["col"])
        for a in KH_OF:
            KH = KH_OF[a]; pm = {k: r[a][str(k)]["precision_micro"] for k in ks}; rm = {k: r[a][str(k)]["recall_micro"] for k in ks}
            kp, kr = min(pm, key=pm.get), min(rm, key=rm.get)
            print(f"| {ds} | {a} | {pm[kp]:.4f} ({kp}) | {rm[kr]:.4f} ({kr}) | {[k for k in ks if pm[k] < 0.99]} | {[k for k in ks if rm[k] < 0.998]} | {[k for k in ks if k > KH and pm[k] < 1 - 0.6 / k]} |")
        d = max(max(abs(r[hd][str(k)][m] - r[hu][str(k)][m]) for m in ("precision_micro", "recall_micro")) for k in ks if k > KHm)
        print(f"| {ds} | (c) {hd} vs {hu}, k > {KHm} | max abs change {d:.5f} | | | | |")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]; flags = [a for a in sys.argv[1:] if a.startswith("--")]
    name = next((f.split("=")[1] for f in flags if f.startswith("--name=")), "c2m")
    if "--table" in flags: table(args or list(DIR), CODES[name][2]); sys.exit()
    if "--dp1" in flags: dp1(args or list(DIR), name); sys.exit()
    fmts = next((f.split("=")[1].split(",") for f in flags if f.startswith("--fmts")), [])
    ks = next(([int(k) for k in f.split("=")[1].split(",")] for f in flags if f.startswith("--ks=")), KS)
    for ds in args: run(ds, fmts, "--force" in flags, ks, name)
