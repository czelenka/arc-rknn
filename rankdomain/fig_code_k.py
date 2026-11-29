# Held-out precision / recall of the served 78 B code (arm base) against k, six sets, micro and macro.
#   python rankdomain/fig_code_k.py -> rankdomain/paper/fig/code_precision_k.pdf (double column)
import sys, csv, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import figstyle as F
import matplotlib.pyplot as plt

R = [r for r in csv.DictReader(open("rankdomain/out/p4_code_arms.csv")) if r["arm"] == "base"]
assert all(r["row_bytes"] == "78" for r in R)
SETS = ["sift", "gist", "t2i", "msong", "dbpedia", "msmarco"]
CSVSET = dict(sift="sift", gist="gist", t2i="t2i_holdout2", msong="msong_holdout2", dbpedia="dbpedia_holdout", msmarco="msmarco_holdout")
NM = dict(F.NAMES, dbpedia="DBpedia")
SER = [("precision_micro", "precision (micro)", "-", "#000000", 1.2), ("precision_macro", "precision (macro)", "--", "#555555", 1.0),
       ("recall_micro", "recall (micro)", ":", "#000000", 1.4), ("recall_macro", "recall (macro)", "-.", "#888888", 1.0)]
fig, axs = plt.subplots(2, 3, figsize=(F.FULL, 4.2 / 2.54), sharex=True, sharey=True)
nser = 0; ylo, yhi = 1.0, 0.0
for ax, s in zip(axs.flat, SETS):
    rr = sorted([r for r in R if r["set"] == CSVSET[s]], key=lambda r: int(r["k"]))
    ks = [int(r["k"]) for r in rr]
    for key, lab, ls, col, lw in SER:
        v = [float(r[key]) for r in rr]; nser += 1; ylo = min(ylo, min(v)); yhi = max(yhi, max(v))
        ax.plot(ks, v, ls=ls, color=col, lw=lw, label=lab)
        print(s, key, "k=", ks); print(s, key, "v=", [round(x, 5) for x in v])
    pm = min(rr, key=lambda r: float(r["precision_micro"])); pM = min(rr, key=lambda r: float(r["precision_macro"])); rm = min(rr, key=lambda r: float(r["recall_micro"]))
    print(f"MIN {s}: precision_micro {float(pm['precision_micro']):.5f} k={pm['k']}; precision_macro {float(pM['precision_macro']):.5f} k={pM['k']}; recall_micro {float(rm['recall_micro']):.5f} k={rm['k']}")
    ax.axvline(64, color="#999999", lw=0.6); ax.axhline(0.99, color="#bbbbbb", lw=0.5, ls=(0, (1, 2)))
    ax.set_xscale("log"); ax.set_xticks([8, 16, 32, 64, 128, 256]); ax.set_xticklabels(["8", "16", "32", "64", "128", "256"]); ax.minorticks_off()
    ax.grid(axis="x", visible=False); ax.text(0.04, 0.05, NM[s], transform=ax.transAxes, fontsize=7, ha="left", va="bottom")
for ax in axs[1]: ax.set_xlabel("k")
fig.supylabel("precision / recall", fontsize=7)
axs[0, 0].set_yticks([0.99, 0.995, 1.0]); axs[0, 0].set_yticklabels(["0.99", "0.995", "1.0"])
fig.legend(*axs[0, 0].get_legend_handles_labels(), loc="outside lower center", ncol=4, fontsize=6, handlelength=2.2)
print("series", nser, "xlim", axs[0, 0].get_xlim(), "ylim", axs[0, 0].get_ylim(), "data y range", ylo, yhi)
F.save(fig, "code_precision_k")
