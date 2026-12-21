# Supplement table: Arc with the stored first seven radii against HRNN's fastest index at k = 1, 2, 4 and the
# recall targets 0.9, 0.95, 0.98, 0.99, per set, from rankdomain/out/m2b/cells.csv (rankdomain/m2b_readout.py, jobs m2b_<set>).
# Columns: share of test queries with an empty exact answer at k = 1; under the paper's recall convention (queries with an empty exact
# answer left out; columns ratio) and under HRNN's (such a query counts 1 if nothing is returned, else 0; columns ratio_h): number of
# the 12 combinations in which Arc is at least as fast, median ratio HRNN ms / Arc ms; range of the macro precision of Arc's cells.
#   python rankdomain/tab_supp_lowk.py -> rankdomain/paper/tab/supp_lowk.tex
import csv, pathlib, statistics as st

SETS = ["sift", "gist", "t2i", "msong", "dbpedia", "msmarco"]
NM = dict(sift="SIFT", gist="GIST", t2i="T2I", msong="Msong", dbpedia="DBpedia", msmarco="MSMARCO")
KS, TS = ("1", "2", "4"), ("0.9", "0.95", "0.98", "0.99")
R = [r for r in csv.DictReader(open("rankdomain/out/m2b/cells.csv")) if r["k"] in KS and r["target"] in TS]


def side(X, key):
    v = [float(r[key]) for r in X]
    assert all(x == x for x in v), key   # every target reached by both methods under this convention
    return f"{sum(x >= 1 for x in v)}/{len(v)}", f"{st.median(v):.2f}"


def line(lab, X, empty):
    assert len(X) % 12 == 0 and X, lab
    p = [float(r["arc_prec"]) for r in X]
    cs = [empty, *side(X, "ratio"), *side(X, "ratio_h"), f"{min(p):.4f}--{max(p):.4f}"]
    print(f"{lab:8s}" + "".join(f"{c:>16s}" for c in cs))
    return lab + " & " + " & ".join(cs) + r" \\"


L = [r"\begin{tabular}{lrrrrrr}", r"\toprule",
     r" & & \multicolumn{2}{c}{our recall} & \multicolumn{2}{c}{HRNN's recall} & \\", r"\cmidrule(lr){3-4}\cmidrule(lr){5-6}",
     r"set & empty & faster & median & faster & median & precision \\", r"\midrule"]
for s in SETS:
    X = [r for r in R if r["set"] == s]
    e = {r["empty_test"] for r in X if r["k"] == "1"}; assert len(e) == 1
    L.append(line(NM[s], X, f"{100 * float(e.pop()):.0f}\\,\\%"))
L += [r"\midrule", line("all six", R, ""), r"\bottomrule", r"\end{tabular}"]
out = pathlib.Path("rankdomain/paper/tab"); (out / "supp_lowk.tex").write_text("\n".join(L) + "\n", encoding="utf-8")
print("wrote", out / "supp_lowk.tex")
