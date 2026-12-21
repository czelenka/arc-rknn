# Grid check: readout of the source jobs gc_<set> (rankdomain/jobs/gc_grid.sh): both tuning grids refined
# (HRNN theta in steps of about 1.2 and from k / 2 on, m in steps of at most 1.5, K = 50 / 100 / 256 / 500; Arc five cells per target and
# a finer patience grid), driver rankdomain/same_node_job.sh, both methods on one node; against the paper's cells (rankdomain/out/n2_kprofile_ft.csv, n2f
# protocol, other nodes, the paper's grids).
#   python rankdomain/gc_readout.py [set ...]   (default: every results/gc_<set>/out with a check.txt)  -> rankdomain/out/gc/readout.md, cells.csv
#   time   fastest timed cell that reaches the target (macro recall) on the test half; HRNN = its fastest index over the four K
#   count  fewest distance computations of any grid cell that reaches the target on the tuning half
import csv, sys, statistics as st
import stage1_table as S

SETS = [x for x in (sys.argv[1:] or ["sift", "gist", "t2i", "msmarco", "msong", "dbpedia"]) if (S.ROOT / "results" / f"gc_{x}" / "out" / "check.txt").exists()]
NAME = dict(sift="SIFT", gist="GIST", t2i="T2I", msmarco="MSMARCO", msong="Msong", dbpedia="DBpedia")
KS, T, HK = [10, 50, 100, 256], [0.9, 0.95, 0.98, 0.99], [50, 100, 256, 500]
PTH = {10, 20, 30, 50, 100, 200, 256, 300, 500}; PM = {1, 3, 5, 10, 20, 30, 50, 100, 150, 200}; PPAT = {0, 4, 8, 16, 32, 64, 96, 128, 192, 256, 384}   # the paper's grids
OUT = S.ROOT / "rankdomain" / "out" / "gc"; OUT.mkdir(parents=True, exist_ok=True)
kp = {(r["set"], int(r["k"]), float(r["target"])): r for r in csv.DictReader(open(S.ROOT / "rankdomain" / "out" / "n2_kprofile_ft.csv"))}
f = S.f; med = lambda v: st.median(v) if v else S.NAN
fastest = lambda cells, t: min((c for c in cells if c["recall"] >= t), key=lambda c: c["ms"], default=None)


def pat(cfg):   # patience of an Arc configuration name (sl_k100_e<E>_l<L>_o64p<pat><D|kk>)
    import re
    m = re.search(r"o\d+p(\d+)", cfg); return int(m.group(1)) if m else -1


rows, checks = [], {}
for s in SETS:
    D = S.ROOT / "results" / f"gc_{s}" / "out"
    A = S.load_arc(D, 100, 100); H = {K: S.load_hrnn(D, K, K < 500) for K in HK}
    hcnt = {K: [r for r in csv.DictReader(open(D / f"hrnn_count_K{K}.csv")) if r["count_mode"] == "1"] for K in HK}
    checks[s] = [l[:150] for l in (D / "check.txt").read_text(errors="replace").splitlines() if l.startswith(("FAIL", "all"))]
    for k in KS:
        ac = [c for c in A["cells"] if c["k"] == k]; hc = [c for K in HK if k <= K for c in H[K]["cells"] if c["k"] == k]
        for t in T:
            a, h = fastest(ac, t), fastest(hc, t); p = kp.get((s, k, t))
            an = min((o["ndc"] for key in A["cnt"]["explore"].get(str(k), {}).values() for o in key.values() if o["r"] >= t), default=S.NAN)
            hn = min((float(r["ndc"]) for K in HK for r in hcnt[K] if int(r["k"]) == k and float(r["macro_recall"]) >= t), default=S.NAN)
            hnp = min((float(r["ndc"]) for K in HK for r in hcnt[K] if int(r["k"]) == k and float(r["macro_recall"]) >= t
                       and int(r["theta"]) >= k and int(r["theta"]) in PTH and int(r["m"]) in PM), default=S.NAN)   # HRNN's count on the paper's grid, same job
            rows.append(dict(set=s, k=k, target=t, arc_ms=a["ms"] if a else S.NAN, arc_cfg=a["cfg"] if a else "", hrnn_ms=h["ms"] if h else S.NAN,
                             hrnn_cfg=h["cfg"] if h else "", hrnn_K=h["K"] if h else "", hrnn_th=h["th"] if h else "", hrnn_m=h["m"] if h else "",
                             ratio=h["ms"] / a["ms"] if a and h else S.NAN, arc_cnt=an, hrnn_cnt=hn, cnt_ratio=hn / an, hrnn_cnt_papergrid=hnp, hrnn_cnt_gain=hn / hnp,
                             paper_arc_ms=float(p["arc_ms"]) if p else S.NAN, paper_hrnn_ms=float(p["fast_ms"]) if p else S.NAN, paper_ratio=float(p["fast_ratio"]) if p else S.NAN,
                             paper_hrnn_cfg=p["fast_cfg"] if p else ""))
with open(OUT / "cells.csv", "w", newline="") as fh: w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
R = {(r["set"], r["k"], r["target"]): r for r in rows}; ok = lambda x: x == x
L = ["# Source jobs gc_<set>: both tuning grids refined, against the paper's cells", "",
     "Written by `rankdomain/gc_readout.py` from `results/gc_<set>/out`. Ratio = HRNN's fastest index / Arc, above 1 = Arc faster. 'paper' = the cells of "
     "`rankdomain/out/n2_kprofile_ft.csv` (n2f protocol, other nodes, the paper's grids, HRNN's fastest index of the indexes timed there). "
     "These jobs use the s1 driver; the paper's new cells come from the n2f step on the cells selected here.", ""]
L += ["## Per set: 16 combinations (k = 10, 50, 100, 256 x targets 0.9 to 0.99)", ""]
tab = []
for s in SETS:
    cs = [R[s, k, t] for k in KS for t in T]; q = [c["ratio"] for c in cs if ok(c["ratio"])]; qp = [c["paper_ratio"] for c in cs if ok(c["paper_ratio"])]
    fa = [c["arc_ms"] / c["paper_arc_ms"] for c in cs if ok(c["arc_ms"]) and ok(c["paper_arc_ms"])]; fh_ = [c["hrnn_ms"] / c["paper_hrnn_ms"] for c in cs if ok(c["hrnn_ms"]) and ok(c["paper_hrnn_ms"])]
    cq = [c["cnt_ratio"] for c in cs if ok(c["cnt_ratio"])]; g = [c["hrnn_cnt_gain"] for c in cs if ok(c["hrnn_cnt_gain"])]
    tab.append([NAME[s], f"{sum(x >= 1 for x in q)} of {len(q)}", f(med(q), 2), f"{sum(x >= 1 for x in qp)} of {len(qp)}", f(med(qp), 2), f(med(fa), 3), f(med(fh_), 3),
                f"{sum(x >= 1 for x in cq)} of {len(cq)}", f(med(cq), 2), f(med(g), 3), f(min(g), 3) if g else "-"])
S.md(L, ["set", "Arc at least as fast", "median ratio", "paper: at least as fast", "paper: median ratio", "Arc ms here / paper (median)", "HRNN ms here / paper (median)",
         "count: Arc at most as many", "median count ratio", "HRNN count, finer / paper's grid (median)", "min"], tab)
for k in KS:
    L += [f"### k = {k}: ratio here / in the paper (Arc ms here / paper; HRNN ms here / paper; HRNN's cell here)", ""]
    S.md(L, ["set"] + [str(t) for t in T],
         [[NAME[s]] + [f"{f(R[s, k, t]['ratio'], 2)} / {f(R[s, k, t]['paper_ratio'], 2)} ({f(R[s, k, t]['arc_ms'])} / {f(R[s, k, t]['paper_arc_ms'])}; "
                       f"{f(R[s, k, t]['hrnn_ms'])} / {f(R[s, k, t]['paper_hrnn_ms'])}; K{R[s, k, t]['hrnn_K']} th{R[s, k, t]['hrnn_th']} m{R[s, k, t]['hrnn_m']})" for t in T] for s in SETS])
L += ["## Which grid values the fastest cells use (64 or fewer combinations per column)", ""]
tab = []
for s in SETS:
    cs = [R[s, k, t] for k in KS for t in T if R[s, k, t]["hrnn_cfg"]]
    tab.append([NAME[s], sum(c["hrnn_th"] < c["k"] for c in cs), sum(c["hrnn_th"] not in PTH for c in cs), sum(c["hrnn_m"] not in PM for c in cs),
                sum(pat(c["arc_cfg"]) not in PPAT for c in cs if c["arc_cfg"]), " ".join(f"K{K}:{sum(c['hrnn_K'] == K for c in cs)}" for K in HK)])
S.md(L, ["set", "HRNN: theta below k", "HRNN: theta not in the paper's grid", "HRNN: m not in the paper's grid", "Arc: patience not in the paper's grid", "HRNN's fastest index"], tab)
L += ["## check_timing.py", ""] + [f"- {NAME[s]}: " + "; ".join(checks[s]) for s in SETS] + [""]
(OUT / "readout.md").write_text("\n".join(L), encoding="utf-8")
sys.stdout.reconfigure(encoding="utf-8"); print("\n".join(L[:14 + len(SETS)])); print(f"wrote {OUT / 'readout.md'} and cells.csv ({len(rows)} rows)")
