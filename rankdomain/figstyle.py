# Shared figure style: vector PDF into rankdomain/paper/fig/, column width 8.475 cm (acmart sigconf), Okabe-Ito colours (colour-blind safe; the
# validator's CVD warning for some adjacent pairs is covered by markers, line styles and direct labels in every figure).
import pathlib, math, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

FIG = pathlib.Path(__file__).resolve().parent / "paper" / "fig"
COL, FULL = 8.475 / 2.54, 17.80 / 2.54         # inches
C = dict(hrnn="#D55E00", graph="#0072B2", compact="#009E73", list="#CC79A7", const="#666666", bound="#000000", warm="#E69F00", sky="#56B4E9")
# One style per method for every paper figure. Names must match the macros in paper/main.tex
# (\sys, \sysG, \sysL); ARC's tiers are shades of one blue with distinct markers, every other method has one fixed colour and marker.
METHOD = {
    "arc":    dict(label="ARC",     color="#0072B2", marker="o", ls="-",  mfc="#0072B2"),
    "arc0":   dict(label="ARC-0",   color="#56B4E9", marker="^", ls=":",  mfc="#56B4E9"),
    "arc512": dict(label="ARC-512", color="#003A63", marker="s", ls="--", mfc="#003A63"),
    "hrnn":   dict(label="HRNN",    color="#D55E00", marker="D", ls="-",  mfc="white"),
    "hamg":   dict(label="HAMG",    color="#CC79A7", marker="v", ls="-",  mfc="white"),
    "sft":    dict(label="HNSW-SFT", color="#E69F00", marker="<", ls="-", mfc="white"),
    "rdt":    dict(label="HNSW-RDT", color="#009E73", marker="s", ls="-", mfc="white"),   # open square (ARC-512's filled square never shares a figure)
    "bf":     dict(label="linear scan", color="#000000", marker="x", ls="-", mfc="#000000"),
}


def mstyle(m, **kw):
    """matplotlib keyword arguments of method m (plot / scatter), overridable"""
    s = METHOD[m]; d = dict(color=s["color"], marker=s["marker"], linestyle=s["ls"], markerfacecolor=s["mfc"], markeredgecolor=s["color"], label=s["label"])
    d.update(kw); return d
TIER_LABEL = dict(graph="graph tier", compact="compact tier (W)", list="list tier")
MARK = dict(sift="o", gist="s", t2i="^", msong="D", msmarco="v", sixth="P")
NAMES = dict(sift="SIFT", gist="GIST", t2i="T2I", msong="Msong", msmarco="MSMARCO", sixth="sixth")

plt.rcParams.update({
    "figure.dpi": 150, "savefig.dpi": 300, "pdf.fonttype": 42, "ps.fonttype": 42,
    "font.family": "sans-serif", "font.size": 7, "axes.labelsize": 7, "axes.titlesize": 7, "xtick.labelsize": 6.5, "ytick.labelsize": 6.5,
    "legend.fontsize": 6.5, "axes.linewidth": 0.6, "xtick.major.width": 0.5, "ytick.major.width": 0.5, "xtick.major.size": 2.5, "ytick.major.size": 2.5,
    "lines.linewidth": 1.2, "lines.markersize": 4, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#dddddd", "grid.linewidth": 0.4, "axes.axisbelow": True, "legend.frameon": False,
    "figure.constrained_layout.use": True,
})


def save(fig, name):
    FIG.mkdir(parents=True, exist_ok=True)
    p = FIG / f"{name}.pdf"
    fig.savefig(p)
    if os.environ.get("FIGPNG"):
        fig.savefig(pathlib.Path(os.environ["FIGPNG"]) / f"{name}.png", dpi=200)
    plt.close(fig)
    print("wrote", p)
    return p


def spread(ys, gap):
    """label y positions (log scale): relax neighbours apart to a minimum gap in log10 units, keeping the order"""
    order = sorted(range(len(ys)), key=lambda i: ys[i])
    v = [math.log10(ys[i]) for i in order]
    for _ in range(500):
        moved = False
        for j in range(1, len(v)):
            if v[j] - v[j - 1] < gap - 1e-9:
                m = (gap - (v[j] - v[j - 1])) / 2
                v[j - 1] -= m; v[j] += m; moved = True
        if not moved:
            break
    res = [0] * len(ys)
    for j, i in enumerate(order):
        res[i] = 10 ** v[j]
    return res


def placeholder_note(ax, text, loc=(0.02, 0.02)):
    ax.text(*loc, text, transform=ax.transAxes, fontsize=5.5, color="#777777", va="bottom", ha="left")


def logaxes(ax, x=True, y=True, subs=(1, 2, 5)):
    """log axes with plain-number tick labels (1, 2, 5 x 10^n) instead of mathtext powers"""
    from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter
    fm = FuncFormatter(lambda v, _: f"{v:g}")
    for on, axis, name in ((x, ax.xaxis, "x"), (y, ax.yaxis, "y")):
        if on:
            getattr(ax, f"set_{name}scale")("log")
            axis.set_major_locator(LogLocator(subs=subs, numticks=20))
            axis.set_major_formatter(fm)
            axis.set_minor_locator(LogLocator(subs=range(1, 10), numticks=20))
            axis.set_minor_formatter(NullFormatter())
