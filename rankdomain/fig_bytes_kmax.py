# Structure bytes per point beyond the vectors against k_max (= HRNN's build depth K), six 1M sets.
#   python -I rankdomain/fig_bytes_kmax.py   -> rankdomain/paper/fig/bytes_kmax.pdf (+ prints arrays, checks, crossovers)
# Reads rankdomain/out/p4_memory.csv. Arc lines: the index built for k_max = K. Points at k_max 10 / 50 / 100 are format-derived rows
# (arc_source "format-derived (k_max = K index)", open markers); 256 (78 B code row) and 500 (82 B) are the base rows (filled markers).
# HRNN: served = hrnn_a_used (140 + 4K + eK + 8, logged where timed), own count = hrnn_b (140 + 4K); both at K = k_max.
# One panel: per series the median over the six sets, band = min-max over the sets; styles from figstyle.METHOD.
import sys, csv, pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

OUT = pathlib.Path(__file__).resolve().parent / "out"
SETS = ["sift", "gist", "t2i", "msong", "dbpedia", "msmarco"]
TIERS = ["compact", "list", "graph"]
KS = [10, 50, 100, 256, 500]
DER = "format-derived (k_max = K index)"
NAMES = dict(sift="SIFT", gist="GIST", t2i="T2I", msong="Msong", dbpedia="DBpedia", msmarco="MSMARCO")


def load():
    rows = list(csv.DictReader(open(OUT / "p4_memory.csv")))
    arc, hs, ht = {}, {}, {}
    for r in rows:
        s, t, K = r["set"], r["tier"], int(r["K"])
        if K not in KS or s not in SETS: continue
        der = r["arc_source"] == DER
        if K in (256, 500):
            if der: continue
        else:
            if not der: continue
        arc[(s, t, K)] = float(r["arc_B_pt"])
        hs[(s, K)] = float(r["hrnn_a_used"]); ht[(s, K)] = float(r["hrnn_b"])
    return arc, hs, ht


def crossover(ks, arc, hr):
    """smallest k_max from which arc <= HRNN stays true: HRNN is linear in K, arc linear between grid points; None-side strings otherwise"""
    d = [a - h for a, h in zip(arc, hr)]
    if d[0] <= 0: return f"<{ks[0]}"
    for i in range(1, len(ks)):
        if d[i] <= 0:
            return ks[i - 1] + (ks[i] - ks[i - 1]) * d[i - 1] / (d[i - 1] - d[i])
    return f">{ks[-1]}"


def draw(arc, hs, ht):
    """one column-width panel: per series the median over the six sets (line, markers) and the min-max range (band)"""
    from figstyle import plt, COL, METHOD, mstyle, logaxes
    from matplotlib.lines import Line2D
    fig, ax = plt.subplots(figsize=(COL, 0.58 * COL))
    fig.get_layout_engine().set(w_pad=0.01, h_pad=0.01)
    x = np.array(KS, float); printed = []
    TM = dict(compact="arc", list="arc512", graph="arc0")
    series = [(TM[t], {K: [arc[(s, t, K)] for s in SETS] for K in KS}, True) for t in ("graph", "compact", "list")]
    series += [("hrnn", {K: [hs[(s, K)] for s in SETS] for K in KS}, False), ("hrnn_own", {K: [ht[(s, K)] for s in SETS] for K in KS}, False)]
    hdl, lab = [], []
    for m, v, is_arc in series:
        st = mstyle("hrnn", linestyle="-.", label="HRNN own count") if m == "hrnn_own" else mstyle(m, **({"label": "ARC-64"} if m == "arc" else {}))   # compact tier next to the other tiers: ARC-64
        lo, md, hi = (np.array([f(v[K]) for K in KS]) for f in (np.min, np.median, np.max))
        ax.fill_between(x, lo, hi, color=st["color"], alpha=0.18, lw=0)
        ax.plot(x, md, color=st["color"], ls=st["linestyle"], lw=1.0)
        if is_arc:   # k_max 10 / 50 / 100: derived from the format of the measured index (open markers)
            ax.plot(x[3:], md[3:], ls="none", marker=st["marker"], color=st["color"], mfc=st["color"], ms=3.4)
            ax.plot(x[:3], md[:3], ls="none", marker=st["marker"], color=st["color"], mfc="white", mew=0.7, ms=3.4)
        else:
            ax.plot(x, md, ls="none", marker=st["marker"], color=st["color"], mfc="white", mew=0.7, ms=3.2)
        hdl.append(Line2D([], [], color=st["color"], ls=st["linestyle"], marker=st["marker"], mfc=st["color"] if is_arc else "white", ms=3.4, lw=1.0))
        lab.append(st["label"])
        printed.append((m, "min", lo)); printed.append((m, "median", md)); printed.append((m, "max", hi))
    logaxes(ax)
    ax.set_xticks(KS); ax.set_xticklabels([str(k) for k in KS]); ax.xaxis.set_minor_locator(plt.NullLocator())
    ax.set_xlim(8, 650); ax.set_ylim(100, 10000)
    ax.set_xlabel("largest supported $k$ ($k_{\\max}$; HRNN: $K$)"); ax.set_ylabel("bytes per point\nbeyond the vectors")
    ax.legend(hdl, lab, loc="upper left", ncol=2, handlelength=2.2, columnspacing=1.0)
    return fig, printed, len(series), [(ax.get_xlim(), ax.get_ylim())]


def check(arc, hs, ht):
    """k_max 256 and 500 points of every series against p4_memory.csv read positionally (independent of load())"""
    with open(OUT / "p4_memory.csv") as fh:
        rd = csv.reader(fh); head = next(rd); ix = {h: i for i, h in enumerate(head)}; rows = list(rd)
    ok = True
    for s in SETS:
        for K in (256, 500):
            for t in TIERS:
                v = [float(r[ix["arc_B_pt"]]) for r in rows if r[ix["set"]] == s and r[ix["tier"]] == t and r[ix["K"]] == str(K) and not r[ix["arc_source"]].startswith("format-derived")]
                ok &= len(v) == 1 and v[0] == arc[(s, t, K)]
                print(f"check {s:8s} {t:8s} K={K}: plotted {arc[(s, t, K)]:9.2f} csv {v[0]:9.2f}")
            r0 = [r for r in rows if r[ix["set"]] == s and r[ix["tier"]] == "compact" and r[ix["K"]] == str(K)][0]
            a, b = float(r0[ix["hrnn_a_used"]]), float(r0[ix["hrnn_b"]])
            ok &= (a == hs[(s, K)]) and (b == ht[(s, K)])
            print(f"check {s:8s} HRNN     K={K}: served plotted {hs[(s, K)]:8.2f} csv {a:8.2f}; Table 5 plotted {ht[(s, K)]:6.1f} csv {b:6.1f}")
    print("ACCEPTANCE (256 / 500 points reproduce p4_memory.csv):", "PASS" if ok else "FAIL")
    return ok


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    from figstyle import save
    arc, hs, ht = load()
    fig, printed, nser, lims = draw(arc, hs, ht)
    print("k_max grid", KS)
    for s, lab, y in printed: print(f"{s:8s} {lab:14s}", np.array2string(y, precision=2, floatmode="fixed", separator=", ", max_line_width=200))
    print("series:", nser, "(median over the six sets, band min-max)")
    print("axis limits (x, y) per panel:", [(tuple(round(float(v), 1) for v in a), tuple(round(float(v), 1) for v in b)) for a, b in lims])
    ok = check(arc, hs, ht)
    save(fig, "bytes_kmax")
    print("crossover k_max (smallest k_max from which the arc tier is no larger than HRNN; linear in K between grid points; '<10': arc smaller already at 10)")
    print(f"{'set':8s} {'tier':8s} {'vs served':>10s} {'vs Table 5':>11s}")
    for s in SETS:
        for t in TIERS:
            y = [arc[(s, t, K)] for K in KS]
            cs, cb = crossover(KS, y, [hs[(s, K)] for K in KS]), crossover(KS, y, [ht[(s, K)] for K in KS])
            f = lambda c: f"{c:.0f}" if isinstance(c, float) else c
            print(f"{s:8s} {t:8s} {f(cs):>10s} {f(cb):>11s}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
