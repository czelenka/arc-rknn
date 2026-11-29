# Throughput table: multi-thread throughput (inter-query parallelism) on the table decode (jobs p33f_<set>, readout rankdomain/out/p33f_throughput.csv
# by rankdomain/p33_table.py --prefix p33f_). QPS ratio ARC / HRNN at equal thread count, range over the six cells (k 10 / 100 / 256 x targets
# 0.95 / 0.99), the number of cells below 1 in brackets; HRNN served K = 256, ARC compact tier; memory interleaved over all NUMA nodes.
#   python -I rankdomain/tab_throughput.py -> rankdomain/paper/tab/throughput.tex
import csv, pathlib

SETS = ["sift", "gist", "t2i", "msong", "dbpedia", "msmarco"]
NM = dict(sift="SIFT", gist="GIST", t2i="T2I", msong="Msong", dbpedia="DBpedia", msmarco="MSMARCO")
TS = [1, 8, 16, 32]
M = [r for r in csv.DictReader(open("rankdomain/out/p33f_throughput.csv")) if r["placement"] == "interleave"]


def ratios(s, T):
    """cell (k, target) -> ARC / HRNN QPS ratio at T threads (column ratio_arc_hrnn of the arc rows)"""
    return {(int(r["k"]), r["target"]): float(r["ratio_arc_hrnn"]) for r in M if r["set"] == s and r["method"] == "arc" and int(r["threads"]) == T and r["ratio_arc_hrnn"] != ""}


def cell(d):
    v = list(d.values())
    assert len(v) == 6, d
    lo, hi, nb = min(v), max(v), sum(x < 1 for x in v)
    return f"{lo:.2f}--{hi:.2f}" + (f" ({nb})" if nb else "")


L = [r"\begin{tabular}{l" + "c" * len(TS) + "}", r"\toprule", "set & " + " & ".join(f"$T={T}$" for T in TS) + r" \\", r"\midrule"]
for s in SETS:
    cs = [cell(ratios(s, T)) for T in TS]
    L.append(NM[s] + " & " + " & ".join(cs) + r" \\")
    print(f"{s:8s}" + "".join(f"{c:>16s}" for c in cs))
L += [r"\bottomrule", r"\end{tabular}"]
hdr = ("% T5 throughput (rankdomain/tab_throughput.py from rankdomain/out/p33f_throughput.csv, table decode). QPS ratio ARC / HRNN served K = 256, inter-query\n"
       "% parallelism, memory interleaved over all NUMA nodes; range over six cells (k 10 / 100 / 256 x target 0.95 / 0.99); (n) = number of cells below 1.\n")
out = pathlib.Path("rankdomain/paper/tab"); out.mkdir(parents=True, exist_ok=True)
(out / "throughput.tex").write_text(hdr + "\n".join(L) + "\n", encoding="utf-8")
print("wrote", out / "throughput.tex")
