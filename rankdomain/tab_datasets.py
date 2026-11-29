# Table 2: data sets. n and d from rankdomain/out/p4_memory.csv, test queries from rankdomain/out/n2f_bootstrap.csv
# (column nq of the ft rows), median local intrinsic dimension from the code's LID classes (data/cache/code_<ds>.npz: class centre of every
# point, MLE over 256 neighbours, 16 classes; codepack.py / codec.py), 10th-90th percentile in brackets.
#   python -I rankdomain/tab_datasets.py -> rankdomain/paper/tab/datasets.tex
import csv, pathlib
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
SETS = [("sift", "SIFT", "sift", "image descriptors~\\cite{jegou2011pq}"), ("gist", "GIST", "gist", "image descriptors~\\cite{jegou2011pq}"),
        ("t2i", "T2I", "t2i_holdout2", "image embeddings~\\cite{simhadri2022bigann}"), ("msong", "Msong", "msong_holdout2", "audio features~\\cite{mcfee2012msong}"),
        ("dbpedia", "DBpedia", "dbpedia_holdout", "text embeddings \\todo{cite}"), ("msmarco", "MSMARCO", "msmarco_holdout", "text embeddings~\\cite{nguyen2016msmarco}"),
        ("sift10m", "SIFT-10M", "sift10m", "image descriptors~\\cite{simhadri2022bigann}")]
MEM = {r["set"]: r for r in csv.DictReader(open(ROOT / "rankdomain/out/p4_memory.csv"))}
NQ = {}
for r in csv.DictReader(open(ROOT / "rankdomain/out/n2f_bootstrap.csv")):
    if r["variant"] == "ft" and r["job"] == f"n2f_{r['set']}@s1": NQ.setdefault(r["set"], set()).add(int(r["nq"]))

L = [r"\begin{tabular}{lrrrl}", r"\toprule", r"set & $n$ & $d$ & test queries & LID \\", r"\midrule"]   # sources: in the caption (sec_6_eval.tex)
for s, name, ds, kind in SETS:
    n, d = int(MEM[s]["n"]), int(MEM[s]["d"]); q = NQ.get(s, set())
    assert len(q) == 1, (s, q)
    z = np.load(ROOT / f"data/cache/code_{ds}.npz"); m = z["cen"][z["cls"]]; med, p10, p90 = np.median(m), *np.percentile(m, [10, 90])
    L.append(f"{name} & {n:,} & {d:,} & {q.pop():,} & {med:.0f} ({p10:.0f}--{p90:.0f}) \\\\".replace(",", "{,}"))
    print(L[-1])
L += [r"\bottomrule", r"\end{tabular}"]
# Table 2 data sets (from out/p4_memory.csv, out/n2f_bootstrap.csv, data/cache/code_<ds>.npz). LID: median (10th-90th percentile) of the per-point
# MLE class. No comment header in the .tex file.
(ROOT / "rankdomain/paper/tab/datasets.tex").write_text("\n".join(L) + "\n", encoding="utf-8")
print("wrote rankdomain/paper/tab/datasets.tex")
