# Does HRNN gain from a rank threshold theta below k? Our HRNN grids kept
# k <= theta <= K; HRNN's published grid (PVLDB 20(4)) is theta in {10, 50, 100} at every k. Jobs a12_<set>: same_node_job.sh with
# CPP=0, HRNN_THETA_MIN=10, HRNN_K=100,256,500, k = 10, 50, 100, 256, HRNN_SELECT=20 (counting on the tuning half, timed on the test half).
#   python rankdomain/a12_theta.py [results/a12_<set>/out ...]     (default: every results/a12_*/out)   -> rankdomain/out/a12_theta.md
# Per set, K, k and target: fewest distance computations of a cell that reaches the target on the tuning half, with theta >= k and
# with theta < k; fastest timed cell that reaches the target on the test half, in the two groups. Then HRNN's fastest index over K
# with and without the cells theta < k: the factor by which HRNN's time falls is the factor by which Arc's speed ratios would fall.
import sys, csv, glob, pathlib, os, statistics as st

HSTAT = st.median if os.environ.get("HRNN_STAT") == "median" else min   # fastest pass for HRNN as for Arc; HRNN_STAT=median takes the median pass instead
TARGETS = [0.9, 0.95, 0.98, 0.99]
OUTF = next((a for a in sys.argv[1:] if a.endswith(".md")), "rankdomain/out/a12_theta.md")   # an argument ending in .md is the output file
dirs = [pathlib.Path(d) for d in ([a for a in sys.argv[1:] if not a.endswith(".md")] or sorted(glob.glob("results/a12_*/out")))]
out = ["# HRNN with theta below k (rankdomain/a12_theta.py)\n",
       "count = fewest distance computations of a grid cell reaching the target on the tuning half; ms = fastest timed cell reaching the "
       "target on the test half (20 cells per k and target with the fewest distance computations, any theta). lo = theta < k, hi = theta >= k. "
       "A ratio lo / hi below 1 means that the cells with theta below k are cheaper.\n"]
summary, summary_pg, bestc = [], [], {}
PAPER = {10, 20, 30, 50, 100, 200, 256, 300, 500}   # theta values of the paper's HRNN grid (rankdomain/same_node_job.sh default)
for D in dirs:
    name = D.parent.name; best = {}   # (k, t) -> {"hi": (ms, cfg), "lo": ...} over K
    out.append(f"\n## {name}\n\n| K | k | target | count hi | count lo | lo / hi | theta of the best lo | ms hi | ms lo | lo / hi | theta, m of the fastest lo |\n|---|---|---|---|---|---|---|---|---|---|---|")
    for K in sorted(int(p.stem.split("K")[1]) for p in D.glob("hrnn_count_K*.csv") if p.stem.split("K")[1].isdigit()):
        cf = D / f"hrnn_count_K{K}.csv"
        cnt = [r for r in csv.DictReader(open(cf)) if r["count_mode"] == "1"]
        rows = list(csv.DictReader(open(D / f"hrnn_time_K{K}.csv"))) if (D / f"hrnn_time_K{K}.csv").exists() else []
        seen, grp = set(), {}
        for r in rows:                                   # the first cell of every pass is the warm-up
            if r["pass"] not in seen: seen.add(r["pass"]); continue
            grp.setdefault((int(r["k"]), int(r["ef"]), int(r["theta"]), int(r["m"])), []).append(r)
        timed = [dict(k=key[0], th=key[2], m=key[3], ef=key[1], ms=HSTAT(float(x["ms_mean"]) for x in v), rec=float(v[0]["macro_recall"])) for key, v in grp.items()]
        for k in sorted({int(r["k"]) for r in cnt}):
            for t in TARGETS:
                c = {g: [(float(r["ndc"]), int(r["theta"])) for r in cnt if int(r["k"]) == k and float(r["macro_recall"]) >= t and ((int(r["theta"]) < k) == (g == "lo"))] for g in ("hi", "lo")}
                m = {g: [(x["ms"], x["th"], x["m"]) for x in timed if x["k"] == k and x["rec"] >= t and ((x["th"] < k) == (g == "lo"))] for g in ("hi", "lo")}
                ch, cl, mh, ml = (min(c["hi"], default=None), min(c["lo"], default=None), min(m["hi"], default=None), min(m["lo"], default=None))
                f = lambda x, d=0: "-" if x is None else f"{x[0]:.{d}f}"
                r1 = f"{cl[0] / ch[0]:.3f}" if ch and cl else "-"; r2 = f"{ml[0] / mh[0]:.3f}" if mh and ml else "-"
                if k > 10: out.append(f"| {K} | {k} | {t} | {f(ch)} | {f(cl)} | {r1} | {cl[1] if cl else '-'} | {f(mh, 4)} | {f(ml, 4)} | {r2} | {f'{ml[1]}, {ml[2]}' if ml else '-'} |")
                cp = min((x for x in c["hi"] if x[1] in PAPER), default=None); ca = min(c["hi"] + c["lo"], default=None)   # counts: selection-free
                for g, x in (("pg", cp), ("any", ca)):
                    if x and (g not in bestc.setdefault((name, k, t), {}) or x[0] < bestc[name, k, t][g][0]): bestc[name, k, t][g] = x
                mp = min((x for x in m["hi"] if x[1] in PAPER), default=None)   # theta >= k from the grid of the paper's runs
                for g, x in (("hi", mh), ("lo", ml), ("pg", mp)):
                    if x and (g not in best.setdefault((k, t), {}) or x[0] < best[k, t][g][0]): best[k, t][g] = (x[0], f"K{K} th{x[1]} m{x[2]}")
    out.append(f"\nHRNN's fastest index over K, {name}: time with theta >= k only, with any theta, and the factor.\n\n| k | target | ms, theta >= k | cell | ms, any theta | cell | any / hi | ms, paper's grid with theta >= k | cell | any / paper's grid |\n|---|---|---|---|---|---|---|---|---|---|")
    for (k, t), b in sorted(best.items()):
        if k == 10 or "hi" not in b: continue
        a = min(b.values()); pg = b.get("pg")
        out.append(f"| {k} | {t} | {b['hi'][0]:.4f} | {b['hi'][1]} | {a[0]:.4f} | {a[1]} | {a[0] / b['hi'][0]:.3f} |" + (f" {pg[0]:.4f} | {pg[1]} | {a[0] / pg[0]:.3f} |" if pg else " - | - | - |"))
        summary.append((name, k, t, a[0] / b["hi"][0])); 
        if pg: summary_pg.append((name, k, t, a[0] / pg[0], b["hi"][0] / pg[0]))
if summary:
    q = [x[3] for x in summary]
    out.insert(2, f"\nAll sets, k > 10: {sum(x < 0.97 for x in q)} of {len(q)} combinations of set, k and target in which a cell with theta below k makes HRNN more than 3 % faster; "
                  f"factor any / hi: median {st.median(q):.3f}, minimum {min(q):.3f} ({min(summary, key=lambda x: x[3])[:3]}).\n")
cq = {key: b["any"][0] / b["pg"][0] for key, b in bestc.items() if key[1] > 10 and "pg" in b and "any" in b}
if cq:
    out.insert(2, f"\nDistance computations (tuning half, whole grid, HRNN's best index of the job; free of the selection of the timed cells): any theta against theta >= k "
                  f"from the paper's grid: below 0.97 in {sum(x < 0.97 for x in cq.values())} of {len(cq)} combinations, median {st.median(cq.values()):.3f}, "
                  f"minimum {min(cq.values()):.3f} {min(cq, key=cq.get)}.\n")
    out.append("\n## Distance computations, any theta / paper's grid with theta >= k, HRNN's best index (tuning half)\n\n| set | k | " + " | ".join(str(t) for t in TARGETS) + " |\n|---|---|" + "---|" * len(TARGETS))
    for nm, k in sorted({key[:2] for key in cq}):
        out.append(f"| {nm} | {k} | " + " | ".join(f"{cq[nm, k, t]:.3f} (theta {bestc[nm, k, t]['any'][1]})" if (nm, k, t) in cq else "-" for t in TARGETS) + " |")
if summary_pg:
    q = [x[3] for x in summary_pg]; q2 = [x[4] for x in summary_pg]
    out.insert(3, f"\nAgainst the paper's grid (theta >= k from 100, 200, 256, 300, 500): any theta of this job makes HRNN more than 3 % faster in {sum(x < 0.97 for x in q)} of {len(q)} "
                  f"combinations, median {st.median(q):.3f}, minimum {min(q):.3f} ({min(summary_pg, key=lambda x: x[3])[:3]}); of these, by a finer theta at or above k alone: "
                  f"{sum(x < 0.97 for x in q2)} combinations, minimum {min(q2):.3f}.\n")
pathlib.Path(OUTF).write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out[:4])); print(f"-> {OUTF} ({len(dirs)} job dirs)")
