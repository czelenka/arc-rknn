# Supplement table: deletions on SIFT, from the readout rankdomain/out/del/cluster_sift_lowk.md (rankdomain/del_readout.py on the output of
# job del_lowk_sift, the run with the stored first radii; no csv exists, so the tables of the readout are parsed). 100,000 points (10 %) deleted
# one by one on one thread from the full index with the code to k = 500, splits uni (deleted points spread uniformly) and clu (clustered).
# Rows: Arc ms per deletion; re-encoding of the buffered rows at the end (the readout's compaction), ms per deletion; affected points per
# deletion; share of them found by the query (the readout's recall at KQ); points encoded again from a k-NN search; HRNN deleteBatch, ms
# per deleted point with all points in one call, and seconds per call for a single point; queries after the deletions and the re-encoding
# against an index rebuilt on the remaining points, same configuration in both: median time ratio and mean recall loss (rebuild minus
# deleted), each as the range over k = 1, 2, 4, 10, 50, 100, 256.
#   python rankdomain/tab_supp_del.py -> rankdomain/paper/tab/supp_del.tex
import pathlib, re

SRC = pathlib.Path("rankdomain/out/del/cluster_sift_lowk.md")
T = SRC.read_text(encoding="utf-8").splitlines()
SPL = ["uni", "clu"]


def table(start):
    """rows (lists of cells) of the first markdown table after the first line that starts with `start`"""
    i = next(n for n, l in enumerate(T) if l.startswith(start))
    j = next(n for n in range(i, len(T)) if T[n].startswith("|"))
    rows = []
    while j < len(T) and T[j].startswith("|"):
        rows.append([c.strip() for c in T[j].strip().strip("|").split("|")]); j += 1
    return rows[0], rows[2:]


def col(head, name):
    return next(i for i, h in enumerate(head) if h.startswith(name))


hd, rd = table("## Deletions"); D = {r[0]: r for r in rd}
hh, rh = table("## HRNN deleteBatch"); H = {r[0]: r for r in rh}
num = lambda s: float(re.match(r"-?[\d.]+", s)[0])
rng = lambda v, dec: (lambda a, b: a if a == b else f"{a}--{b}")(*(f"{x:.{dec}f}" for x in (min(v), max(v))))
Q = {}
for s in SPL:
    i = next(n for n, l in enumerate(T) if l.startswith("Same configuration") and f"del_{s} " in l)
    j = next(n for n in range(i, len(T)) if T[n].startswith("|"))
    hq = [c.strip() for c in T[j].strip().strip("|").split("|")]; rq = []
    j += 2
    while j < len(T) and T[j].startswith("|"):
        rq.append([c.strip() for c in T[j].strip().strip("|").split("|")]); j += 1
    assert [r[0] for r in rq] == ["1", "2", "4", "10", "50", "100", "256"], rq
    Q[s] = (rng([num(r[col(hq, "ms ratio")]) for r in rq], 2), rng([-float(r[col(hq, "recall diff")].split()[0]) for r in rq], 3))
ROWS = [(r"\sys, ms per deletion", lambda s: f"{num(D[s][col(hd, 'arc ms')]):.1f}"),
        ("re-encoding, ms per deletion", lambda s: f"{num(D[s][col(hd, 'compaction')]):.1f}"),
        ("affected points per deletion", lambda s: f"{num(D[s][col(hd, 'affected rows')]):.0f}"),
        ("share of them found by the query", lambda s: f"{100 * num(D[s][col(hd, 'recall at KQ')]):.1f}\\,\\%"),
        ("points encoded again", lambda s: f"{int(re.search(r'[(](\d+)[)]', D[s][col(hd, 're-encodes')])[1]):,}".replace(",", "{,}")),
        ("HRNN, one call for all, ms per point", lambda s: f"{num(H[s][col(hh, 'one call with all')]):.2f}"),
        ("HRNN, one call for one point, s", lambda s: f"{num(H[s][col(hh, 'calls of 1,')]) / 1000:.0f}"),
        ("query time relative to a rebuild", lambda s: Q[s][0]),
        ("recall below that of a rebuild", lambda s: Q[s][1])]
L = [r"\begin{tabular}{lrr}", r"\toprule", r"deleted points & uniform & clustered \\", r"\midrule"]
for lab, f in ROWS:
    cs = [f(s) for s in SPL]
    L.append(lab + " & " + " & ".join(cs) + r" \\")
    print(f"{lab:48s}" + "".join(f"{c:>22s}" for c in cs))
L += [r"\bottomrule", r"\end{tabular}"]
out = pathlib.Path("rankdomain/paper/tab"); (out / "supp_del.tex").write_text("\n".join(L) + "\n", encoding="utf-8")
print("wrote", out / "supp_del.tex")
