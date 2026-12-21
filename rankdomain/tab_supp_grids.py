# Supplement table: the comparison with both tuning grids refined, per set,
# from rankdomain/out/gc/cells.csv (rankdomain/gc_readout.py, jobs gc_<set>; grids in the header of rankdomain/jobs/gc_grid.sh).
# 16 combinations per set (k = 10, 50, 100, 256 x targets 0.9 to 0.99). Columns: Arc at least as fast as HRNN's fastest index and median
# ratio HRNN ms / Arc ms with the finer grids (ratio) and with the paper's grids (paper_ratio, the cells of out/n2_kprofile_ft.csv);
# median over the combinations of the time with the finer grids relative to the paper's, for Arc and for HRNN.
#   python rankdomain/tab_supp_grids.py -> rankdomain/paper/tab/supp_grids.tex
import csv, pathlib, statistics as st

SETS = ["sift", "gist", "t2i", "msong", "dbpedia", "msmarco"]
NM = dict(sift="SIFT", gist="GIST", t2i="T2I", msong="Msong", dbpedia="DBpedia", msmarco="MSMARCO")
R = list(csv.DictReader(open("rankdomain/out/gc/cells.csv")))


def side(X, key):
    v = [float(r[key]) for r in X]
    assert all(x == x for x in v), key
    return f"{sum(x >= 1 for x in v)}/{len(v)}", f"{st.median(v):.2f}"


def line(lab, X):
    assert len(X) % 16 == 0 and X, lab
    gain = [f"{st.median(float(r[a]) / float(r[b]) for r in X):.2f}" for a, b in (("arc_ms", "paper_arc_ms"), ("hrnn_ms", "paper_hrnn_ms"))]
    cs = [*side(X, "ratio"), *side(X, "paper_ratio"), *gain]
    print(f"{lab:8s}" + "".join(f"{c:>10s}" for c in cs))
    return lab + " & " + " & ".join(cs) + r" \\"


L = [r"\begin{tabular}{lrrrrrr}", r"\toprule",
     r" & \multicolumn{2}{c}{finer grids} & \multicolumn{2}{c}{grids of the paper} & \multicolumn{2}{c}{time, finer / paper} \\",
     r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}\cmidrule(lr){6-7}", r"set & faster & median & faster & median & \sys & HRNN \\", r"\midrule"]
L += [line(NM[s], [r for r in R if r["set"] == s]) for s in SETS]
L += [r"\midrule", line("all six", R), r"\bottomrule", r"\end{tabular}"]
out = pathlib.Path("rankdomain/paper/tab"); (out / "supp_grids.tex").write_text("\n".join(L) + "\n", encoding="utf-8")
print("wrote", out / "supp_grids.tex")
