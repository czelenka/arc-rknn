# Tier figure: absolute time per query of the three tiers ARC-0 / ARC / ARC-512 and of HRNN with K = 256 against k
# (10 / 50 / 100 / 256) at recall 0.95 (top row) and 0.99 (bottom row), one column per set. Source: the table-decode tier jobs lgf_<set>, readouts
# rankdomain/out/stage2_lgf_<set>_<tier>.csv (stage1_table.py; ARC ms = arc_ms of the fastest cell reaching the target, HRNN = hrnn_ms of its fastest
# K = 256 cell in the same job). No ratio plot; the win counts over the 16 combinations of k x {0.9, 0.95, 0.98, 0.99} are printed
# for the text. Msong and DBpedia have no table-decode tier job and are not drawn.
#   python -I rankdomain/fig_tiers.py [sets]   -> rankdomain/paper/fig/tiers.pdf
# GIST is read from the re-timed job lgfp_gist (patience 96 / 128 added, rankdomain/jobs/lgfp_cells.py; readouts stage2_lgfp_gist_<tier>.csv).
import sys, csv, math, statistics, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import figstyle as F
from figstyle import plt, mstyle
from matplotlib.lines import Line2D

OUT = pathlib.Path(__file__).resolve().parent / "out"
SETS = sys.argv[1:] or ["sift", "gist", "t2i", "msmarco"]
NM = dict(sift="SIFT", gist="GIST", t2i="T2I", msmarco="MSMARCO")
TIER = dict(graph="arc0", compact="arc", list="arc512")
JOB = dict(gist="lgfp")   # tier job per set, default lgf
KS, T4, SHOW = [10, 50, 100, 256], [0.9, 0.95, 0.98, 0.99], [0.95, 0.99]
num = lambda v: float(v) if v not in ("", None) and math.isfinite(float(v)) else math.nan


def load(s, t):
    R = {(int(r["k"]), float(r["target"])): r for r in csv.DictReader(open(OUT / f"stage2_{JOB.get(s, 'lgf')}_{s}_{t}.csv"))}
    return {key: r for key, r in R.items() if key[0] in KS and key[1] in T4}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    D = {(s, t): load(s, t) for s in SETS for t in TIER}
    fig, axs = plt.subplots(2, len(SETS), figsize=(F.FULL, 4.1 / 2.54), sharex=True, squeeze=False)
    fig.get_layout_engine().set(w_pad=0.01, h_pad=0.01, hspace=0.02, wspace=0.02)
    for j, s in enumerate(SETS):
        for i, tg in enumerate(SHOW):
            ax = axs[i, j]
            for t, m in TIER.items():
                y = [num(D[(s, t)][(k, tg)]["arc_ms"]) if D[(s, t)][(k, tg)]["arc_reaches"] == "True" else math.nan for k in KS]
                ax.plot(KS, y, **mstyle(m, ms=3.2, lw=1.0))
            # HRNN K = 256: identical in the three tier files of one job (same HRNN cells); taken from the compact file, checked below
            yh = [num(D[(s, "compact")][(k, tg)]["hrnn_ms"]) if D[(s, "compact")][(k, tg)]["hrnn_K"] == "256" else math.nan for k in KS]
            for t in TIER:
                yt = [num(D[(s, t)][(k, tg)]["hrnn_ms"]) if D[(s, t)][(k, tg)]["hrnn_K"] == "256" else math.nan for k in KS]
                assert all((math.isnan(a) and math.isnan(b)) or a == b for a, b in zip(yh, yt)), (s, t, tg)
            ax.plot(KS, yh, **mstyle("hrnn", ms=3.2, lw=1.0))
            F.logaxes(ax)
            lo, hi = ax.get_ylim(); ax.set_ylim(lo, hi * (hi / lo) ** 0.22)   # headroom for the panel label
            # a tier that misses the target is named in the panel (a line that merely ends or is absent is easy to miss)
            notes = []
            for t, m in TIER.items():
                miss = [k for k in KS if D[(s, t)][(k, tg)]["arc_reaches"] != "True"]
                if not miss: continue
                where = "" if len(miss) == len(KS) else f" for $k \\geq {miss[0]}$" if miss == KS[-len(miss):] else " at $k$ = " + ", ".join(map(str, miss))
                notes.append(f"{'ARC-64' if m == 'arc' else F.METHOD[m]['label']}: not reached{where}")   # "recall 0.95" stands in the panel label
            if notes:
                top = ax.get_ylim()[1]; ax.set_ylim(lo / (top / lo) ** (0.12 + 0.2 * len(notes)), top)   # room below the curves, one line per note
                ax.text(0.97, 0.04, "\n".join(notes), transform=ax.transAxes, va="bottom", ha="right", fontsize=6, color="#333333", linespacing=1.1)
            ax.set_xticks(KS); ax.set_xticklabels([str(k) for k in KS]); ax.xaxis.set_minor_locator(plt.NullLocator())
            ax.set_xlim(8, 320)
            ax.text(0.04, 0.95, f"{NM[s]}, recall {tg}", transform=ax.transAxes, va="top", ha="left", fontsize=6.5)
            if i == 1: ax.set_xlabel("$k$")
            print(f"{s:8s} {tg}: " + " | ".join(f"{t} {[round(num(D[(s, t)][(k, tg)]['arc_ms']), 3) for k in KS]}" for t in TIER) + f" | hrnn256 {[round(v, 3) for v in yh]}")
            print(f"         y-range {ax.get_ylim()[0]:.3f}..{ax.get_ylim()[1]:.3f}")
    fig.supylabel("ms per query", fontsize=7)
    h = [Line2D([], [], **mstyle(m, ms=3.2, lw=1.0)) for m in ("arc0", "arc", "arc512", "hrnn")]
    h[-1].set_label("HRNN ($K = 256$)"); h[1].set_label("ARC-64")   # compact tier: ARC-64 next to ARC-0 / ARC-512 (figstyle "ARC" stays elsewhere)
    fig.legend(handles=h, loc="outside lower center", borderaxespad=0, borderpad=0.1, ncol=4)
    F.save(fig, "tiers")
    print("speed-up against HRNN K = 256 over the 16 combinations (k 10 / 50 / 100 / 256 x targets 0.9-0.99): won / compared, median, missed")
    for s in SETS:
        parts = []
        for t, m in TIER.items():
            rr = [num(r["ratio"]) for r in D[(s, t)].values()]
            miss = sum(r["arc_reaches"] != "True" for r in D[(s, t)].values())
            v = [x for x in rr if not math.isnan(x)]
            parts.append(f"{F.METHOD[m]['label']} {sum(x >= 1 for x in v)}/{len(v)} med {statistics.median(v):.2f} miss {miss}")
        print(f"  {s:8s} " + " | ".join(parts))


if __name__ == "__main__":
    main()
