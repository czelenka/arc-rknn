# Consolidated speed table of the table-decode (ft) re-time, compact tier against HRNN, from rankdomain/out/n2f_bootstrap.csv.
#   python -I rankdomain/n2f_summary.py   -> rankdomain/out/n2f_summary.{csv,md}, rankdomain/paper/tab/speed.tex,
#                                            rankdomain/paper/tab/k500.tex
# One source job per (set, group): the n2f jobs (one node, both methods, ft) for k <= 256 and k = 500; SIFT k = 500 from n2c2_sift500 (ft
# already timed there). Per set and reference (fast = HRNN's fastest timed index at any K; dp6 = smallest served K >= 256 reaching
# the target, else plain K = 500): cells at least as fast (point ratio >= 1), median ratio, bootstrap side counts (above / below / straddles 1;
# variant S, rankdomain/n2f_bootstrap.py). Also listed: cells with a point ratio in [1 / 1.13, 1).
import csv, sys, pathlib, statistics
OUT = pathlib.Path(__file__).resolve().parent / "out"
TAB = pathlib.Path(__file__).resolve().parent / "paper" / "tab"
SRC = {("sift", "s1"): "n2f_sift@s1", ("sift", "k500"): "n2c2_sift500", ("gist", "s1"): "n2f_gist@s1", ("gist", "k500"): "n2f_gist@k500",
       ("t2i", "s1"): "n2f_t2i@s1", ("msong", "s1"): "n2f_msong@s1", ("dbpedia", "s1"): "n2f_dbpedia@s1", ("msmarco", "s1"): "n2f_msmarco@s1",
       ("msmarco", "k500"): "n2f_msmarco@k500", ("sift10m", "s1"): "n2f_sift10m@s1"}
ORDER = ["sift", "gist", "t2i", "msong", "dbpedia", "msmarco", "sift10m"]
NAME = dict(sift="SIFT", gist="GIST", t2i="T2I", msong="Msong", dbpedia="DBpedia", msmarco="MSMARCO", sift10m="SIFT-10M")
D8 = 1 / 1.13


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rows = [r for r in csv.DictReader(open(OUT / "n2f_bootstrap.csv")) if r["variant"] == "ft" and r["side"] != "no_cell"]
    by = {}
    for r in rows: by.setdefault(r["job"], []).append(r)
    summ, d8, missing, k500 = [], [], [], []
    for s in ORDER:
        for g in ("s1", "k500"):
            job = SRC.get((s, g))
            if not job: continue
            if job not in by: missing.append(job); continue
            R = [r for r in by[job] if (int(r["k"]) == 500) == (g == "k500")]
            for ref in ("fast", "dp6"):
                C = [r for r in R if r["reference"] == ref]
                rat = [float(r["ratio"]) for r in C]
                side = {x: sum(r["side"] == x for r in C) for x in ("above", "below", "straddles")}
                summ.append(dict(set=s, group=g, job=job, reference=ref, cells=len(C), won=sum(x >= 1 for x in rat),
                                 median=statistics.median(rat) if rat else float("nan"), min=min(rat, default=float("nan")),
                                 above=side["above"], below=side["below"], straddles=side["straddles"],
                                 s1_median=statistics.median(float(r["s1_ratio"]) for r in C if r["s1_ratio"]) if any(r["s1_ratio"] for r in C) else float("nan")))
                for r in C:
                    x = float(r["ratio"])
                    if D8 <= x < 1: d8.append(dict(set=s, k=r["k"], target=r["target"], reference=ref, ratio=x, lo=float(r["lo"]), hi=float(r["hi"]), job=job))
                    if g == "k500": k500.append(dict(set=s, target=float(r["target"]), reference=ref, ratio=x, lo=float(r["lo"]), hi=float(r["hi"]), side=r["side"]))
    with open(OUT / "n2f_summary.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, list(summ[0])); w.writeheader(); w.writerows(summ)
    L = ["# n2f summary (rankdomain/n2f_summary.py; table decode, compact tier, same-job ratios HRNN ms / arc ms)", "",
         f"Sources: {', '.join(f'{a}/{b}: {j}' for (a, b), j in SRC.items())}. Missing: {', '.join(missing) or 'none'}.", "",
         "| set | group | reference | cells | at least as fast | median | min | above / below / straddles | source-job median |", "|---|---|---|---|---|---|---|---|---|"]
    for r in summ:
        L.append(f"| {r['set']} | {r['group']} | {r['reference']} | {r['cells']} | {r['won']} | {r['median']:.2f} | {r['min']:.2f} | {r['above']} / {r['below']} / {r['straddles']} | {r['s1_median']:.2f} |")
    L += ["", f"## Cells just below 1 (point ratio in [1 / 1.13, 1) = [{D8:.3f}, 1))", ""]
    L += [f"- {d['set']} k {d['k']} / {d['target']} {d['reference']}: {d['ratio']:.3f} [{d['lo']:.3f}-{d['hi']:.3f}] ({d['job']})" for d in d8] or ["- none"]
    (OUT / "n2f_summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    # speed.tex: per set, both references: at least as fast of n, median, bootstrap above / below / straddles
    # speed.tex (from rankdomain/out/n2f_bootstrap.csv): compact tier, table decode, k in {10, 50, 100, 256} x targets
    # 0.9 / 0.95 / 0.98 / 0.99 (SIFT-10M: k in {10, 100, 256} x 0.95 / 0.99); won = point ratio HRNN ms / arc ms >= 1; a/b/s = 95 % bootstrap
    # interval above / below / straddling 1. fast = HRNN's fastest timed index at any K; dp6 = smallest served K >= 256 reaching the target.
    # No comment header in speed.tex. k500.tex is not in the paper and keeps its header.
    # The interval counts of the matched index are not in the table (they stay in n2f_summary.csv); two more columns, k = 1, 2, 4 against HRNN's fastest index (12 combinations per set, the paper's recall
    # convention), from rankdomain/out/m2b/cells.csv as rankdomain/tab_supp_lowk.py; not measured on SIFT-10M.
    low = [r for r in csv.DictReader(open(OUT / "m2b" / "cells.csv")) if r["k"] in ("1", "2", "4") and r["target"] in ("0.9", "0.95", "0.98", "0.99")]
    T = ["\\begin{tabular}{lrrrrrrr}", "\\toprule",
         " & \\multicolumn{3}{c}{fastest index} & \\multicolumn{2}{c}{matched index} & \\multicolumn{2}{c}{$k = 1, 2, 4$} \\\\",
         "\\cmidrule(lr){2-4}\\cmidrule(lr){5-6}\\cmidrule(lr){7-8}", "set & faster & median & CI & faster & median & faster & median \\\\", "\\midrule"]
    for s in ORDER:
        rr = {r["reference"]: r for r in summ if r["set"] == s and r["group"] == "s1"}
        if len(rr) < 2: T.append(f"{NAME[s]} & \\multicolumn{{7}}{{c}}{{pending}} \\\\"); continue
        f, d = rr["fast"], rr["dp6"]
        v = [float(r["ratio"]) for r in low if r["set"] == s]; assert len(v) in (0, 12) and all(x == x for x in v), (s, len(v))
        lk = f"{sum(x >= 1 for x in v)}/{len(v)} & {statistics.median(v):.2f}" if v else "-- & --"
        T.append(f"{NAME[s]} & {f['won']}/{f['cells']} & {f['median']:.2f} & {f['above']}/{f['below']}/{f['straddles']} & {d['won']}/{d['cells']} & {d['median']:.2f} & {lk} \\\\")
    T += ["\\bottomrule", "\\end{tabular}"]
    TAB.mkdir(parents=True, exist_ok=True)
    (TAB / "speed.tex").write_text("\n".join(T) + "\n", encoding="utf-8")
    # k500.tex: k = 500 against HRNN's fastest index (the plain K = 500 file), ratio [interval] per target
    A = ["% A5 k = 500 (rankdomain/n2f_summary.py): compact tier with the k_max 500 code row (82 B), table decode, against HRNN's fastest timed index;",
         "% point ratio HRNN ms / arc ms [95 % bootstrap interval]. SIFT from n2c2_sift500, MSMARCO and GIST from their n2f jobs.",
         "\\begin{tabular}{lcccc}", "\\toprule", "set & 0.9 & 0.95 & 0.98 & 0.99 \\\\", "\\midrule"]
    for s in ("sift", "msmarco", "gist"):
        c = {x["target"]: x for x in k500 if x["set"] == s and x["reference"] == "fast"}
        hi = lambda x: "$\\infty$" if x == float("inf") else f"{x:.2f}"
        A.append(f"{NAME[s]} & " + " & ".join(f"{c[t]['ratio']:.2f} [{c[t]['lo']:.2f}--{hi(c[t]['hi'])}]" if t in c else "pending" for t in (0.9, 0.95, 0.98, 0.99)) + " \\\\")
    A += ["\\bottomrule", "\\end{tabular}"]
    (TAB / "k500.tex").write_text("\n".join(A) + "\n", encoding="utf-8")
    print("wrote", OUT / "n2f_summary.csv", TAB / "speed.tex", TAB / "k500.tex")


if __name__ == "__main__":
    main()
