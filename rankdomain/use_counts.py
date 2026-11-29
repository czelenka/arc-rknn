# Reverse-neighbour counts of the test queries at k in {10, 50, 100, 256} from one index (arc compact tier, k_ref 100)
# and from HRNN served at K = 256, read from the per-query records of the jobs s1_<set> (no search is run here).
#   python rankdomain/use_counts.py [--sets sift gistm t2i msmarco] [--kref 100] [--hk 256]
# count of a query = 'returned' of its per-query record in the timed cell the readout picks (fastest timed cell with macro recall >= t, stage1_table.best).
# arc: returned = all members the query reports, false positives included; HRNN: returned = size of searchRknn's result list (hrnn_search.cpp
# all_results[q]), also counted before the truth comparison, so false positives would be included as well (macro precision is reported next to it).
# exact count = truth file data/hrnn/<ds>/rknn_gt_test_k<k>.bin (offsets) and must equal the records' 'truth' field.
# Writes rankdomain/out/use_counts_<set>.json and rankdomain/out/use_counts.md.
import sys, json, argparse, pathlib
import numpy as np
from scipy.stats import spearmanr
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import stage1_table as S

ROOT = S.ROOT
KS, TS = [10, 50, 100, 256], [0.95, 0.99]


def gt_counts(ds, k):
    raw = np.fromfile(ROOT / "data" / "hrnn" / ds / f"rknn_gt_test_k{k}.bin", np.uint32)
    return np.diff(raw[1:2 + int(raw[0])].astype(np.int64))


def ok(c):
    return c is not None and "pq" in c


def rel_err(c, ex):
    m = ex > 0
    return float(np.mean(np.abs(c[m] - ex[m]) / ex[m]))


def one_set(name, kref, hk):
    D = ROOT / "results" / f"s1_{name}" / "out"; env = S.load_env(D); ds = env["DS"]; kpd = int(env.get("KPD", 100))
    A = S.load_arc(D, kref, kpd); H = S.load_hrnn(D, hk, env.get("HRNN_SERVE", "1") == "1" and hk < 500)
    nq = A["env"]["nq"]; ex = {k: gt_counts(ds, k) for k in KS}
    acc = dict(nq=nq, exact_vs_truth_field=[], note="every per-query record of every timed cell at these k (arc kref %d, HRNN K %d) vs the truth file" % (kref, hk))
    for k in KS:
        assert len(ex[k]) >= nq, (ds, k)
        n_cells = n_bad = n_q = 0
        for src, cells in (("arc", [c for c in A["cells"] if c["k"] == k and c["tier"] == "compact"]), ("hrnn", [c for c in H["cells"] if c["k"] == k])):
            for c in cells:
                if "pq" not in c: continue
                bad = int((c["pq"]["truth"].astype(np.int64) != ex[k][:nq]).sum()); n_cells += 1; n_bad += bad; n_q += nq
        acc["exact_vs_truth_field"].append(dict(k=k, cells=n_cells, queries=n_q, mismatches=n_bad, exact_total=int(ex[k][:nq].sum())))
    out = dict(set=name, ds=ds, nq=nq, kref=kref, hrnn_K=hk, acceptance=acc, rows=[])
    for t in TS:
        tot = dict(arc_ms=0.0, hrnn_ms=0.0, arc_all=True, hrnn_all=True)
        for k in KS:
            e = ex[k][:nq].astype(np.float64)
            ac = [c for c in A["cells"] if c["k"] == k and c["tier"] == "compact"]; a = S.best(ac, t)
            h = S.best([c for c in H["cells"] if c["k"] == k], t)
            r = dict(k=k, target=t, exact_mean=float(e.mean()), exact_total=int(e.sum()))
            for tag, c in (("arc", a), ("hrnn", h)):
                if not ok(c):
                    r[tag] = None; tot[tag + "_all"] = False; continue
                cnt = c["pq"]["ret"].astype(np.float64); rho = spearmanr(cnt, e)
                r[tag] = dict(cfg=c["cfg"], recall=c["recall"], micro=c["micro"], ms=c["ms"], spearman=float(rho.statistic), rel_err=rel_err(cnt, e),
                              bias=float(cnt.sum() / e.sum() - 1), count_mean=float(cnt.mean()), prec_macro=S.quant(c["pq"])["prec_macro"],
                              pq_ms_mean=float(c["pq"]["ms"].mean()), truth_mismatch=int((c["pq"]["truth"] != ex[k][:nq]).sum()))
                tot[tag + "_ms"] += c["ms"]
            out["rows"].append(r)
        out.setdefault("totals", {})[str(t)] = dict(arc_ms_per_query=tot["arc_ms"] if tot["arc_all"] else None, hrnn_ms_per_query=tot["hrnn_ms"] if tot["hrnn_all"] else None,
                                                    arc_total_s=tot["arc_ms"] * nq / 1000 if tot["arc_all"] else None, hrnn_total_s=tot["hrnn_ms"] * nq / 1000 if tot["hrnn_all"] else None,
                                                    ratio=tot["hrnn_ms"] / tot["arc_ms"] if tot["arc_all"] and tot["hrnn_all"] else None)
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--sets", nargs="*", default=["sift", "gistm", "t2i", "msmarco"])
    ap.add_argument("--kref", type=int, default=100); ap.add_argument("--hk", type=int, default=256); a = ap.parse_args()
    f = lambda x, n=3: "-" if x is None or x != x else f"{x:.{n}f}"
    L = ["# P2.8: reverse-neighbour counts of the test queries at k in {10, 50, 100, 256} (arc compact tier, k_ref %d, vs HRNN served K = %d)" % (a.kref, a.hk), "",
         "Counts = `returned` per query in the timed cell the readout picks (fastest timed cell with macro recall >= t); no search was rerun. Exact counts from "
         "`data/hrnn/<ds>/rknn_gt_test_k<k>.bin`. rho = Spearman correlation of the counts with the exact counts over the test queries (ties averaged). "
         "err = mean over queries with exact > 0 of |count - exact| / exact. bias = sum(count) / sum(exact) - 1 (false positives inflate it). "
         "ms = timed cell mean ms per query. 'sum' rows: ms per query added over the four k, and the ratio HRNN / arc.", ""]
    for name in a.sets:
        o = one_set(name, a.kref, a.hk); json.dump(o, open(ROOT / "rankdomain" / "out" / f"use_counts_{name}.json", "w"), indent=1)
        mm = sum(x["mismatches"] for x in o["acceptance"]["exact_vs_truth_field"]); nn = sum(x["queries"] for x in o["acceptance"]["exact_vs_truth_field"])
        L += [f"## {name} ({o['ds']}, {o['nq']} test queries); truth-field mismatches {mm} of {nn} records", ""]
        rows = []
        for r in o["rows"]:
            A_, H_ = r["arc"], r["hrnn"]
            rows.append([r["target"], r["k"], f(r["exact_mean"], 1), f(A_ and A_["recall"], 4), f(A_ and A_["prec_macro"], 4), f(A_ and A_["spearman"]), f(A_ and A_["rel_err"]), f(A_ and A_["bias"], 4), f(A_ and A_["ms"]),
                         f(H_ and H_["recall"], 4), f(H_ and H_["prec_macro"], 4), f(H_ and H_["spearman"]), f(H_ and H_["rel_err"]), f(H_ and H_["bias"], 4), f(H_ and H_["ms"]),
                         f(H_["ms"] / A_["ms"], 2) if A_ and H_ else "-"])
        for t, v in o["totals"].items():
            rows.append([t, "sum", "", "", "", "", "", "", f(v["arc_ms_per_query"]), "", "", "", "", "", f(v["hrnn_ms_per_query"]), f(v["ratio"], 2)])
        S.md(L, ["t", "k", "exact mean", "arc R", "arc P", "arc rho", "arc err", "arc bias", "arc ms", "HRNN R", "HRNN P", "HRNN rho", "HRNN err", "HRNN bias", "HRNN ms", "ratio"], rows)
        print(name, "mismatches", mm, "of", nn)
    (ROOT / "rankdomain" / "out" / "use_counts.md").write_text("\n".join(L), encoding="utf-8"); print("\n".join(L))


if __name__ == "__main__":
    main()
