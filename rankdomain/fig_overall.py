# Figure 1 (teaser) and its all-set version: query time against structure bytes per point for every method, recall 0.95,
# from rankdomain/out/overall.csv (rankdomain/overall_table.py). HRNN: one point per timed index K (memory grows with K), joined by a line.
# Methods that do not reach the target are not drawn (the caption says which). Styles: figstyle.METHOD.
#   python -I rankdomain/fig_overall.py   -> paper/fig/overall_sift.pdf (column width, k = 10 and 100), paper/fig/overall_all.pdf
import csv, math, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import figstyle as F
import matplotlib.pyplot as plt

ROWS = [dict(r, k=int(r["k"]), target=float(r["target"]), ms=float(r["ms"]), bytes_pt=float(r["bytes_pt"])) for r in csv.DictReader(open(F.FIG.parent.parent / "out" / "overall.csv"))]
POINT = ["arc", "hamg", "sft", "rdt", "bf"]


def panel(ax, s, k, t=0.95, labels=True, compact=False, Ks=None):
    R = [r for r in ROWS if r["set"] == s and r["k"] == k and r["target"] == t and math.isfinite(r["ms"]) and math.isfinite(r["bytes_pt"])]
    H = sorted((r for r in R if r["method"].startswith("hrnn_K") and (Ks is None or int(r["K"]) in Ks)), key=lambda r: int(r["K"]))
    if H:
        ax.plot([r["bytes_pt"] for r in H], [r["ms"] for r in H], **F.mstyle("hrnn"))
        if labels:
            up = 4   # a label closer than 0.35 decades to its left neighbour is raised by one line, so that the two do not overprint
            for i, r in enumerate(H):
                up = 10 if i and up == 4 and math.log10(r["bytes_pt"] / H[i - 1]["bytes_pt"]) < 0.35 else 4
                ax.annotate(f"K={r['K']}", (r["bytes_pt"], r["ms"]), textcoords="offset points", xytext=(0, up), ha="center", va="bottom", fontsize=5.5, color=F.METHOD["hrnn"]["color"])
    for m in POINT:
        r = next((x for x in R if x["method"] == m), None)
        if r: ax.plot([r["bytes_pt"]], [r["ms"]], **F.mstyle(m, linestyle="none", markersize=7 if (m == "arc" and compact) else 5, zorder=3 if m == "arc" else 2))
    F.logaxes(ax, subs=(1,) if compact else (1, 2, 5))
    if compact: ax.set_xticks([100, 300, 1000, 3000]); ax.set_xlim(110, None)
    ax.set_title(f"{F.NAMES.get(s, s.upper() if s != 'dbpedia' else 'DBpedia')}, $k$ = {k}", fontsize=7)
    printed = [(r["method"], r.get("K", ""), round(r["bytes_pt"]), round(r["ms"], 3)) for r in R if r["method"] in POINT or r["method"].startswith("hrnn_K")]
    print(f"{s} k={k} t={t}:", printed)


def teaser():
    fig, axs = plt.subplots(1, 2, figsize=(F.COL, 1.7), sharey=False)
    for ax, k in zip(axs, (10, 100)): panel(ax, "sift", k, compact=True, labels=False, Ks=(256,))   # one HRNN index, K = k_max of ARC
    axs[0].set_ylabel("ms per query"); fig.supxlabel("bytes per point beyond the vectors", fontsize=7)
    h, l = axs[1].get_legend_handles_labels()
    # our method first in the legend and named as ours, with a larger marker in the panels
    hl = sorted(zip(h, l), key=lambda x: x[1] != "ARC"); h = [x[0] for x in hl]; l = ["ARC (ours)" if x[1] == "ARC" else x[1] for x in hl]
    fig.legend(h, l, loc="outside upper center", ncol=3, fontsize=6, handlelength=1.2, handletextpad=0.4, columnspacing=0.8)
    fig.get_layout_engine().set(w_pad=0.01, h_pad=0.01)
    F.save(fig, "overall_sift")


def all_sets():
    sets = ["sift", "gist", "t2i", "msong", "dbpedia", "msmarco"]
    fig, axs = plt.subplots(2, 6, figsize=(F.FULL, 3.0))
    for j, s in enumerate(sets):
        for i, k in enumerate((10, 100)): panel(axs[i][j], s, k, labels=False)
    for i in range(2): axs[i][0].set_ylabel("ms per query")
    for ax in axs[1]: ax.set_xlabel("bytes per point")
    handles = {}
    for ax in axs.flat:
        for h, l in zip(*ax.get_legend_handles_labels()): handles.setdefault(l, h)
    fig.legend(list(handles.values()), list(handles), loc="outside lower center", ncol=len(handles), fontsize=6)
    F.save(fig, "overall_all")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    F.NAMES.update(dbpedia="DBpedia")
    teaser(); all_sets()
