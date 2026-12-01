# Readout of the MSMARCO analysis: measured per-phase work of both methods at the fastest cells of
# rankdomain/out/n2_kprofile.csv, and the exact neighbourhood statistics of rankdomain/a4_concentration.py.
#   python -I rankdomain/a4_table.py   -> rankdomain/out/a4_table.{md,csv}
# Arc: ph_ndc / ph_mem of the timed cell (beam, lists, continuation; counting pass on the test half, arc_cpp_*_kref100_dec.json).
# HRNN: ndc_nav / ndc_verify / candidates of the same (k, ef, theta, m) cell in the first-batch count csv (tuning half); its members
# found = macro recall x mean answer size (approximate, the csv has no micro count). Yield = members found / evaluated points.
import sys, csv, json, pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import stage1_table as S

ROOT = pathlib.Path(__file__).resolve().parents[1]
RES, OUT = ROOT / "results", ROOT / "rankdomain" / "out"
SETS = ["sift", "gist", "t2i", "msong", "dbpedia", "msmarco"]
DSN = {"sift": "sift", "gist": "gist", "t2i": "t2i_holdout2", "msong": "msong_holdout2", "dbpedia": "dbpedia_holdout", "msmarco": "msmarco_holdout"}


def g(x, n=2): return "-" if x is None or x != x else f"{x:.{n}f}"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    n2 = list(csv.DictReader(open(OUT / "n2_kprofile.csv")))
    conc = {(r["set"], int(r["k"])): r for r in csv.DictReader(open(OUT / "a4_concentration.csv"))}
    js, hc, rows = {}, {}, []
    for r in n2:
        if not r["arc_cfg"] or not r["fast_cfg"]: continue
        job, k, t = r["job"], r["k"], float(r["target"])
        if job not in js:
            js[job] = json.load(open(next((RES / job / "out").glob("arc_cpp_*_arc_kref100_dec.json"))))
        key, gg = r["arc_cfg"].rsplit(" g", 1)
        o = js[job]["runs"][k][next(x for x in js[job]["runs"][k] if x.endswith(key))][gg]
        K, ef, th, m = [int(x.lstrip("Kefthm")) for x in r["fast_cfg"].split()]
        if (job, K) not in hc:
            hc[(job, K)] = {(int(c["k"]), int(c["ef"]), int(c["theta"]), int(c["m"])): c for c in csv.DictReader(open(RES / job / "out" / f"hrnn_count_K{K}.csv")) if c["count_mode"] == "1"}
        h = hc[(job, K)][(int(k), ef, th, m)]
        truth = js[job]["env"]["truth"][k]["mean"] if k in js[job]["env"]["truth"] else float("nan")
        pn, pm = o["ph_ndc"], o["ph_mem"]
        hmem = float(h["macro_recall"]) * truth
        rows.append(dict(set=r["set"], k=int(k), target=t, ratio=float(r["fast_ratio"]), count=float(r["count_ratio"]), cost=float(r["cost_ratio"]),
                         arc_nav=pn[0], arc_list=pn[1], arc_cont=pn[2], arc_m_nav=pm[0], arc_m_list=pm[1], arc_m_cont=pm[2],
                         arc_y_list=pm[1] / pn[1] if pn[1] else float("nan"), arc_y_cont=pm[2] / pn[2] if pn[2] else float("nan"),
                         hrnn_m=m, hrnn_th=th, hrnn_K=K, hrnn_nav=float(h["ndc_nav"]), hrnn_cand=float(h["candidates"]),
                         hrnn_y=hmem / float(h["candidates"]) if float(h["candidates"]) else float("nan"), truth=truth))
    with open(OUT / "a4_table.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
    L = ["# MSMARCO: where each method spends its distance computations, and why MSMARCO differs", "",
         "Source `rankdomain/a4_table.py` (measured: n2_kprofile.csv cells, arc json ph_ndc / ph_mem, HRNN s1 count csv) and "
         "`rankdomain/a4_concentration.py` (exact, test half). Yield = answer members found per evaluated point.", ""]
    for t in (0.95, 0.99):
        L += [f"## Measured at target {t} (fastest cell of each side; arc counts on the test half, HRNN on the tuning half)", ""]
        tb = []
        for s in SETS:
            for r in sorted((r for r in rows if r["set"] == s and r["target"] == t), key=lambda r: r["k"]):
                tb.append([s, r["k"], g(r["ratio"]), g(r["count"]), f"{r['arc_nav']:.0f} / {r['arc_list']:.0f} / {r['arc_cont']:.0f}",
                           f"{r['arc_m_nav']:.0f} / {r['arc_m_list']:.0f} / {r['arc_m_cont']:.0f}", g(r["arc_y_list"]), g(r["arc_y_cont"], 3),
                           f"K{r['hrnn_K']} m{r['hrnn_m']} th{r['hrnn_th']}", f"{r['hrnn_nav']:.0f} / {r['hrnn_cand']:.0f}", g(r["hrnn_y"], 3)])
        S.md(L, ["set", "k", "speed ratio", "count ratio", "arc ndc beam / lists / cont.", "arc members beam / lists / cont.", "arc yield lists",
                 "arc yield cont.", "HRNN cell", "HRNN ndc nav / verify", "HRNN yield"], tb)
    L += ["## Exact neighbourhood statistics (test half; p_1 = the query's nearest base point)", "",
          "rel NN = d(q, p_1) / r_k(q), median. rho_x(p_1) <= k: share of members x of RkNN_k(q) that hold p_1 among their own k nearest neighbours "
          "(so HRNN's reverse list of p_1 at prefix k contains them). HRNN exact: cheapest global (m proxies, prefix K' <= 256) with exact proxies "
          "reaching macro recall 0.95, candidates per query and yield. Compact lists L5: the first 64 entries of the k_pd = 100 power-distance lists "
          "of q's 5 nearest base points: recall and yield.", ""]
    tb = []
    for s in SETS:
        for k in (10, 50, 100, 256):
            c = conc.get((DSN[s], k))
            if not c: continue
            f = lambda x: float(c[x]) if c.get(x, "") not in ("", "nan") else float("nan")
            tb.append([s, k, g(f("rel_nn_p50")), g(f("rho1_le_k")), g(f("rho1_p50_over_k")), g(f("rho5_le_4k")), c.get("hrnn_0.95_cfg", "-"),
                       g(f("hrnn_0.95_cand"), 0), g(f("hrnn_0.95_yield"), 3), g(f("cl_L5_recall")), g(f("cl_L5_yield"), 3)])
    S.md(L, ["set", "k", "rel NN", "rho_x(p_1) <= k", "median rho_x(p_1) / k", "min_{j<=5} rho_x(p_j) <= 4k", "HRNN exact 0.95 cfg", "cand / query",
             "yield", "compact lists L5 recall", "yield"], tb)
    a = conc.get(("msmarco_holdout", 10), {})
    if a.get("adjacent_rows_top10"):
        L += [f"MSMARCO source order: {float(a['adjacent_rows_top10']):.3f} of the queries' 10 nearest base points lie within 20 rows of the query in "
              f"msmarco_v2.1_doc_segmented_00 (random rows: {float(a['adjacent_rows_random']):.4f}).", ""]
    (OUT / "a4_table.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
