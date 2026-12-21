# Figures 5 and 6: ARC (compact tier) against HRNN in absolute query time, single thread, test half.
#   Figure 5 (tradeoff.pdf): ms per query against macro recall at k = 10, 100, 256, one column per data set; every timed configuration
#     as a small point, the Pareto front of each method as a line. ARC: results/n2f_<set>/out/s1 arc_cpp_*_ft.json (stage1_table.load_arc,
#     compact tier); HRNN: the hrnn_time_K*.csv of the same job (n2f_table.hrnn_cells), all timed index sizes K pooled, so its front is
#     the fastest index at each recall (as in Table 3).
#   Figure 6 (vsk.pdf): ms per query against k at recall 0.95 (top) and 0.99 (bottom): the fastest configuration reaching the target,
#     from rankdomain/out/n2f_bootstrap.csv (variant ft, reference fast, job n2f_<set>@s1), the source of Table 3.
#   python -I rankdomain/fig_arc_hrnn.py   -> paper/fig/tradeoff.pdf, paper/fig/vsk.pdf
import sys, csv, math, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import figstyle as F, stage1_table as S, n2f_table as NT
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parents[1]
SETS = ["sift", "gist", "t2i", "msong", "dbpedia", "msmarco"]
NAME = dict(F.NAMES, dbpedia="DBpedia")
KS5, KS6, T6 = [10, 100, 256], [10, 50, 100, 256], [0.95, 0.99]


def yticks(ax):
    """plain decimal log ticks: 1-2-5 per decade inside the y range, 1-2-3-5 if that leaves fewer than two (narrow ranges)"""
    from matplotlib.ticker import FixedLocator, FuncFormatter, NullFormatter, LogLocator
    lo, hi = ax.get_ylim()
    for subs in ((1, 2, 5), (1, 2, 3, 5), (1, 1.5, 2, 3, 4, 5, 7)):
        t = [m * 10 ** e for e in range(-3, 4) for m in subs if lo <= m * 10 ** e <= hi]
        if len(t) >= 2: break
    ax.yaxis.set_major_locator(FixedLocator(t)); ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    ax.yaxis.set_minor_locator(LogLocator(subs=range(1, 10), numticks=20)); ax.yaxis.set_minor_formatter(NullFormatter())


def cells(s):
    D = S.n2f_dir(f"n2f_{s}", "s1")
    A = [c for c in S.load_arc(D, 100, 100, "_ft")["cells"] if c["tier"] == "compact"]
    H = list(NT.hrnn_cells(D, None, "1").values())
    return A, H


def tradeoff():
    fig, axs = plt.subplots(len(KS5), len(SETS), figsize=(F.FULL, 2.62))
    fig.get_layout_engine().set(w_pad=0.01, h_pad=0.01, hspace=0.02, wspace=0.02)
    for j, s in enumerate(SETS):
        A, H = cells(s)
        for i, k in enumerate(KS5):
            ax = axs[i][j]
            for m, P in (("hrnn", H), ("arc", A)):
                P = [p for p in P if p["k"] == k and p["recall"] >= 0.85]
                st = F.METHOD[m]
                ax.plot([p["recall"] for p in P], [p["ms"] for p in P], ".", ms=1.6, color=st["color"], alpha=0.35, zorder=1)
                fr = S.pareto(P)
                ax.plot([p["recall"] for p in fr], [p["ms"] for p in fr], **F.mstyle(m, ms=2.4, lw=0.9), zorder=2)
                print(f"{s} k={k} {m}: {len(P)} configurations (recall >= 0.85), front {len(fr)}, "
                      f"ms at 0.95 {S.ms_at(P, 0.95) or float('nan'):.3f}, at 0.99 {S.ms_at(P, 0.99) or float('nan'):.3f}")
            ax.set_yscale("log"); yticks(ax); ax.set_xlim(0.85, 1.0); ax.set_xticks([0.9, 0.95, 1.0])
            if i == 0: ax.set_title(NAME[s], fontsize=7)
            if j == 0: ax.set_ylabel(f"$k$ = {k}")   # one shared "ms per query" (supylabel): two-line row labels collided at this height
            if i == len(KS5) - 1: ax.set_xlabel("recall")
            else: ax.set_xticklabels([])
    fig.supylabel("ms per query", fontsize=7)
    h = [plt.Line2D([], [], **F.mstyle(m, ms=3)) for m in ("arc", "hrnn")]
    fig.legend(h, [F.METHOD["arc"]["label"], F.METHOD["hrnn"]["label"] + " (all index sizes $K$ pooled)"], loc="outside lower center", borderaxespad=0, borderpad=0.1, ncol=2, fontsize=6.5)
    F.save(fig, "tradeoff")


def vsk():
    B = {(r["set"], int(r["k"]), float(r["target"])): r for r in csv.DictReader(open(ROOT / "rankdomain/out/n2f_bootstrap.csv"))
         if r["variant"] == "ft" and r["reference"] == "fast" and r["job"] == f"n2f_{r['set']}@s1"}
    fig, axs = plt.subplots(len(T6), len(SETS), figsize=(F.FULL, 1.92))
    fig.get_layout_engine().set(w_pad=0.01, h_pad=0.01, hspace=0.02, wspace=0.02)
    for j, s in enumerate(SETS):
        for i, t in enumerate(T6):
            ax = axs[i][j]
            for m, col in (("hrnn", "hrnn_ms"), ("arc", "arc_ms")):
                pts = [(k, float(B[(s, k, t)][col])) for k in KS6 if (s, k, t) in B and B[(s, k, t)][col] not in ("", "nan")]
                pts = [(k, v) for k, v in pts if math.isfinite(v)]
                ax.plot([k for k, _ in pts], [v for _, v in pts], **F.mstyle(m, ms=3, lw=0.9))
                print(f"{s} t={t} {m}: " + ", ".join(f"k{k} {v:.3f}" for k, v in pts))
            ax.set_xscale("log"); ax.set_yscale("log"); yticks(ax); ax.set_xticks(KS6); ax.set_xticklabels([str(k) for k in KS6]); ax.xaxis.set_minor_locator(plt.NullLocator())
            if i == 0: ax.set_title(NAME[s], fontsize=7)
            if j == 0: ax.set_ylabel(f"recall {t}")
            if i == len(T6) - 1: ax.set_xlabel("$k$")
    fig.supylabel("ms per query", fontsize=7)
    h = [plt.Line2D([], [], **F.mstyle(m, ms=3)) for m in ("arc", "hrnn")]
    fig.legend(h, [F.METHOD["arc"]["label"], F.METHOD["hrnn"]["label"] + " (fastest index $K$)"], loc="outside lower center", borderaxespad=0, borderpad=0.1, ncol=2, fontsize=6.5)
    F.save(fig, "vsk")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    tradeoff(); vsk()
