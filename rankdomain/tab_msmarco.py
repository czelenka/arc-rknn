# MSMARCO table: segment-level hold-out (primary) and document-level hold-out (a4od).
# Rows: k = 10 / 50 / 100 / 256 at target 0.95; columns: mechanism statistics (median d(q, p_1) / r_k, share of the members that hold p_1 among
# their own k nearest, HRNN exact-proxy yield at 0.95; a4_concentration.csv), speed ratio HRNN ms / arc ms against HRNN's matched index
# (built and served with K = 256) and against HRNN's fastest index for the compact tier (segment level: n2f_bootstrap.csv variant ft,
# job n2f_msmarco@s1; document level: a4odf_table.csv) and
# for the list tier (segment level: stage2_lgf_msmarco_list.csv). Summary rows: cells won of the 16 cells (k in {10, 50, 100, 256} x the
# four targets 0.9-0.99) and the median ratio. Speed columns on the table decode; the LG re-time (stage2_lg_msmarco_*.csv) is printed only.
#   python -I rankdomain/tab_msmarco.py -> rankdomain/paper/tab/msmarco.tex
import csv, math, statistics, pathlib

OUT = pathlib.Path("rankdomain/out")
KS = [10, 50, 100, 256]
TS = {0.9, 0.95, 0.98, 0.99}
rd = lambda f: list(csv.DictReader(open(OUT / f)))
fl = lambda x: float(x) if x not in ("", None) else float("nan")


def conc(setname):
    return {int(r["k"]): r for r in rd("a4_concentration.csv") if r["set"] == setname}


def seg(f, kref=None):
    rows = [r for r in rd(f) if int(r["k"]) <= 256 and float(r["target"]) in TS and (kref is None or r["kref"] == kref)]
    assert len(rows) == 16, (f, len(rows))
    return rows


def summ(vals):
    v = [x for x in vals if math.isfinite(x)]
    return len(v), sum(x >= 1 for x in v), statistics.median(v)


def f2(x):
    return "--" if not math.isfinite(x) else f"{x:.2f}"


def fy(x):
    return "--" if not math.isfinite(x) else (f"{x:.2f}" if x >= 0.1 else f"{x:.3f}")


S1 = seg("stage1_s1_msmarco.csv", "100")
FT = {}
for r in rd("n2f_bootstrap.csv"):
    if r["job"] == "n2f_msmarco@s1" and r["variant"] == "ft" and int(r["k"]) <= 256:
        FT.setdefault((r["k"], r["target"]), {"k": r["k"], "target": r["target"]})[{"dp6": "ratio", "fast": "ratio_bestK"}[r["reference"]]] = r["ratio"]
FT = list(FT.values())
assert len(FT) == 16, len(FT)
LI = seg("stage2_lgf_msmarco_list.csv")   # list tier on the table decode (job lgf_msmarco): HRNN K = 256 only in that job, no fastest-index column
OD = [r for r in rd("a4odf_table.csv") if r["set"].startswith("msmarco (out-of-document")]
assert len(OD) == 16
CS, CO = conc("msmarco_holdout"), conc("msmarco_holdout_od")
at = lambda rows, k, col, t="0.95": fl(next(r for r in rows if int(r["k"]) == k and r["target"] == t)[col])

L = [r"\begin{tabular}{rrrrccc}", r"\toprule",
     r" & & & & \multicolumn{2}{c}{\sysC} & \sysL \\", r"\cmidrule(lr){5-6}",
     r"$k$ & $d_1/r_k$ & $p_1$ held & yield & ref & fast & ref \\", r"\midrule",
     r"\multicolumn{7}{l}{\emph{queries: segments of base documents, target 0.95}} \\"]
pr = []
for k in KS:
    row = [str(k), f2(fl(CS[k]["rel_nn_p50"])), f2(fl(CS[k]["rho1_le_k"])), fy(fl(CS[k]["hrnn_0.95_yield"])),
           f2(at(FT, k, 'ratio')), f2(at(FT, k, 'ratio_bestK')), f2(at(LI, k, "ratio"))]
    L.append(" & ".join(row) + r" \\"); pr.append(("seg", row))
c1, c2, l1, l2 = (summ([fl(r[c]) for r in rows]) for rows, c in ((FT, "ratio"), (FT, "ratio_bestK"), (LI, "ratio"), (LI, "ratio_bestK")))
g = lambda a, b: f"{a[1]} ({a[2]:.2f}) & {b[1]} ({b[2]:.2f})"
row = ["16 cells", "", "", "", g(c1, c2), f"{l1[1]} ({l1[2]:.2f})"]
L.append(r"\multicolumn{4}{r}{faster in (median)} & " + g(c1, c2) + " & " + f"{l1[1]} ({l1[2]:.2f})" + r" \\"); pr.append(("seg-sum", row))
L.append(r"\midrule")
L.append(r"\multicolumn{7}{l}{\emph{queries: documents not in the base, target 0.95}} \\")
for k in KS:
    row = [str(k), f2(fl(CO[k]["rel_nn_p50"])), f2(fl(CO[k]["rho1_le_k"])), fy(fl(CO[k]["hrnn_0.95_yield"])),
           f2(at(OD, k, 'dp6_ratio')), f2(at(OD, k, 'fast_ratio')), "--"]
    L.append(" & ".join(row) + r" \\"); pr.append(("doc", row))
d1, d2 = summ([fl(r["dp6_ratio"]) for r in OD]), summ([fl(r["fast_ratio"]) for r in OD])
row = ["13 cells", "", "", "", g(d1, d2), "--"]
L.append(r"\multicolumn{4}{r}{faster in (median)} & "   # d1[0] = 13 combinations reached, stated in the caption
 + g(d1, d2) + r" & -- \\"); pr.append(("doc-sum", row))
L += [r"\bottomrule", r"\end{tabular}"]

out = pathlib.Path("rankdomain/paper/tab"); out.mkdir(parents=True, exist_ok=True)
# T3 MSMARCO. Mechanism: out/a4_concentration.csv (sets msmarco_holdout, msmarco_holdout_od); segment-level speed: out/n2f_bootstrap.csv
# (compact, n2f_msmarco@s1) and out/stage2_lgf_msmarco_list.csv (list, k_pd 256, job lgf_msmarco); document-level speed: out/a4odf_table.csv (compact tier only; the list tier was not run).
# ref = HRNN's matched index (served K = 256), fastest = HRNN's fastest timed index (not timed in lgf_msmarco); every speed column on the table decode. The document-level k = 10 cell at 0.95 is not reached
# by the code (macro recall ceiling 0.9475). Document-level summary: the 13 of the 16 cells that are reached.
# No comment header in the .tex file.
(out / "msmarco.tex").write_text("\n".join(L) + "\n", encoding="utf-8")
print("wrote", out / "msmarco.tex")
for tag, row in pr:
    print(f"{tag:8s}", " | ".join(row))
print("check KW:81 compact ref 8 of 16 median 0.99; fastest 2 of 16 median 0.75; list 13 of 16 (median 1.40 here / 1.44 in the LG re-time), fastest 9 of 16 (1.09):")
print("   compact ref", c1, "fastest", c2, "| list ref", l1, "fastest", l2)
lg = lambda t, c: summ([fl(r[c]) for r in seg(f"stage2_lg_msmarco_{t}.csv")])
print("LG re-time (KW:81: compact 9 / 16 median 1.02; list 13 / 16, 1.44):", "compact", lg("compact", "ratio"), "list", lg("list", "ratio"))
print("check KW:84/50 document level: against fastest 12 of 13, median 2.11; against DP-6 12 of 13, median 2.15:", "dp6", d1, "fast", d2)
print("   at 0.95 fastest k = 50 / 100 / 256:", [round(at(OD, k, "fast_ratio"), 2) for k in (50, 100, 256)], "KW:50: 2.83 / 2.80 / 1.21; intervals",
      [(round(at(OD, k, "fast_lo"), 2), round(at(OD, k, "fast_hi"), 2)) for k in (50, 100, 256)], "KW:50: [1.66-3.04] [1.34-3.01] [1.14-2.27]")
print("   Stage-1 queries fastest at 0.95 k = 50 / 100 / 256:", [round(at(S1, k, "ratio_bestK"), 2) for k in (50, 100, 256)], "KW:50: 0.92 / 0.56 / 0.38")
print("   mean |RkNN_k| doc level:", {k: round(fl(CO[k]["members_mean"]), 2) for k in KS}, "KW:84: 2.42 / 30.3 / 69.0 / 197 (the concentration file lists the queries with a non-empty answer)")
print("   mean |RkNN_k| segment level:", {k: round(fl(CS[k]["members_mean"]), 2) for k in KS})
print("   KW:42-44 ranges: d/r_k", [round(fl(CS[k]["rel_nn_p50"]), 2) for k in KS], "(0.44-0.61); p1 held", [round(fl(CS[k]["rho1_le_k"]), 3) for k in KS], "(0.69-0.74); yield 0.95",
      [round(fl(CS[k]["hrnn_0.95_yield"]), 3) for k in KS], "(k=50/100: 0.21 / 0.21)")
print("   doc level yield 0.95:", [round(fl(CO[k]["hrnn_0.95_yield"]), 3) for k in KS], "KW:50: k=50/100 0.015 / 0.020")
