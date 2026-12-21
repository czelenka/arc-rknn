# Memory table, structure bytes per point and total footprint, compact / list / graph against HRNN served
# (140 + 8K + 8) and Table 5 (140 + 4K) at K = 100 / 256 / 500, ranges over the six 1M sets, from rankdomain/out/p4_memory.csv
# (rows with arc_source not 'format-derived': the k_max 256 index, and at K = 500 the k_max 500 row; SIFT-10M excluded).
# Marker \dag on a cell: at least one of the six values is a formula or derived value, not a measurement (arc: 'k_max 256 + 4 B (formula)'
# or 'k_max 500 delta measured on compact'; HRNN: hrnn_a_source 'formula', i.e. no timed K file; the RkNN-graph term of HRNN served is
# formula everywhere). Fragment = tabular only; width: set \small and \tabcolsep 3pt around it.
#   python -I rankdomain/tab_memory.py -> rankdomain/paper/tab/memory.tex
import csv, pathlib

SETS = ["sift", "gist", "t2i", "msong", "dbpedia", "msmarco"]
R = [r for r in csv.DictReader(open("rankdomain/out/p4_memory.csv")) if r["set"] in SETS and not r["arc_source"].startswith("format-derived")]
KS = [100, 256, 500]
MEAS = ("measured", "measured (k_max 500 code)")
TIERS = ["graph", "compact", "list"]
LAB = {"graph": r"\sysG", "compact": r"\sysC", "list": r"\sysL", "HRNN served": "HRNN", "HRNN Table 5": "HRNN own count"}   # paper macros (main.tex)
DAG = r"$^{\dagger}$"
rows_of = lambda tier, K: [r for r in R if r["tier"] == tier and int(r["K"]) == K]
for t in TIERS:
    for K in KS:
        assert len(rows_of(t, K)) == 6, (t, K, len(rows_of(t, K)))


def rng(vals, dec, flag=False):
    lo, hi = min(vals), max(vals)
    a, b = (f"{v:,.{dec}f}".replace(",", "{,}") for v in (lo, hi))
    s = a if a == b else f"{a}--{b}"
    return s + (DAG if flag else "")


RATIOS = False   # the table holds the bytes only; the ratio blocks (to HRNN, to HRNN's own count, total footprint
                 # with the vectors) follow from its rows and from d in the data-set table, and the text states them in words. True prints them again.
L = [r"\begin{tabular}{lrrr}", r"\toprule", r"$k_{\max}$ (HRNN: $K$) & 100 & 256 & 500 \\", r"\midrule"]
if RATIOS: L.append(r"\multicolumn{4}{l}{\emph{structure bytes per point beyond the vectors}} \\")
printed = []
blk = ["bytes"]


def line(label, cells):
    L.append(f"{LAB.get(label, label)} & " + " & ".join(cells) + r" \\")
    printed.append((blk[0] + ": " + label, cells))


for t in TIERS:
    cs = []
    for K in KS:
        rr = rows_of(t, K)
        cs.append(rng([float(r["arc_B_pt"]) for r in rr], 0, any(r["arc_source"] not in MEAS for r in rr)))
    line(t, cs)
# The HRNN row is the count 140 + 8K + 8 at every K (hrnn_a_formula); the measured arrays at K = 500 (hrnn_a_used) are 4,147.5 to 4,148.0.
for key, srckey, lab in (("hrnn_a_formula", "hrnn_a_source", "HRNN served"), ("hrnn_b", "hrnn_a_source", "HRNN Table 5")):
    cs = []
    for K in KS:
        rr = rows_of("compact", K)
        cs.append(rng([float(r[key]) for r in rr], 0, any(r[srckey] == "formula" for r in rr)))
    line(lab, cs)
PAPER_END = len(L)   # the rows below are kept for the printed check and are cut from the file unless RATIOS
L.append(r"\midrule")
L.append(r"\multicolumn{4}{l}{\emph{ratio to HRNN ($140 + 8K + 8$)}} \\"); blk[0] = "ratio served"
for t in TIERS:
    cs = [rng([float(r["ratio_a"]) for r in rows_of(t, K)], 3, any(r["arc_source"] not in MEAS or r["hrnn_a_source"] == "formula" for r in rows_of(t, K))) for K in KS]
    line(t, cs)
L.append(r"\multicolumn{4}{l}{\emph{ratio to HRNN, own count ($140 + 4K$)}} \\"); blk[0] = "ratio T5"
for t in TIERS:
    cs = [rng([float(r["ratio_b"]) for r in rows_of(t, K)], 3, any(r["arc_source"] not in MEAS or r["hrnn_a_source"] == "formula" for r in rows_of(t, K))) for K in KS]
    line(t, cs)
L.append(r"\midrule")
L.append(r"\multicolumn{4}{l}{\emph{total footprint with float32 vectors, ratio to HRNN}} \\"); blk[0] = "total served"
for t in TIERS:
    if t == "list": continue   # the total-footprint block shows the graph and compact tiers against HRNN served only
    cs = [rng([float(r["ratio_c_a"]) for r in rows_of(t, K)], 3, any(r["arc_source"] not in MEAS or r["hrnn_a_source"] == "formula" for r in rows_of(t, K))) for K in KS]
    line(t, cs)
# (the "total footprint, ratio to HRNN own count" block, ratio_c_b, is not in the paper table)
if not RATIOS: L = L[:PAPER_END]
L += [r"\bottomrule", r"\end{tabular}"]

out = pathlib.Path("rankdomain/paper/tab"); out.mkdir(parents=True, exist_ok=True)
# Table 4, memory (from rankdomain/out/p4_memory.csv). Ranges over the six 1M sets. Compact / list / graph are the k_max 256 index
# (at K = 500 the k_max 500 row); HRNN served and Table 5 at build depth K.  \dag: at least one of the six values is a formula or derived
# value (arc at K = 500 on four sets: k_max 256 + 4 B, list / graph at K = 500 on all sets: delta measured on the compact tier; HRNN at K = 500
# on four sets: no timed K = 500 file). HRNN served: the RkNN-graph term is formula on every set.
# No comment header in the .tex file.
(out / "memory.tex").write_text("\n".join(L) + "\n", encoding="utf-8")
print("wrote", out / "memory.tex")
print(f"{'':40s}{'K=100':>14s}{'K=256':>14s}{'K=500':>14s}")
for lab, cs in printed:
    print(f"{lab:40s}" + "".join(f"{c.replace(DAG, '+'):>14s}" for c in cs))
