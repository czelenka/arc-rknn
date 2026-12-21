# Figure 2: the toy example of RkNN and of the lift, on one hand-placed point set (k = 2).
# (a) the points with their k-NN balls (radius r_k(x)); the reverse k-NN of q are the points whose ball contains q.
# (b) the lift of Lemma 1 seen from q: horizontal d(q, x), vertical z(x) = sqrt(R^2 - r_k(x)^2), R = max r_k. The lifted distance
#     ||psi(x) - psi(q)|| is the distance from the origin in this plane, so the members are exactly the points inside the circle of
#     radius R around q (Lemma 1). The same set is Example 1 (Section 2) and Example 2 (Section 4); the printed table is their data.
#   python -I rankdomain/fig_toy.py   -> paper/fig/toy.pdf
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
import figstyle as F
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Arc

P = np.array([(1.0, 1.0), (1.3, 1.1), (1.1, 1.4), (3.0, 3.2), (4.2, 2.6), (3.6, 4.4), (0.4, 3.6), (5.6, 0.6), (2.4, 0.5), (2.2, 2.2)])
Q, K = np.array([2.8, 1.5]), 2
D = np.linalg.norm(P[:, None] - P[None], axis=2); np.fill_diagonal(D, np.inf)
r = np.sort(D, 1)[:, K - 1]; d = np.linalg.norm(P - Q, axis=1); R = r.max(); z = np.sqrt(R ** 2 - r ** 2)
member = d <= r
IN, OUT = F.METHOD["arc"]["color"], "#999999"
# label offsets (points, ha, va) for the points whose default upper-right label collides; others keep (2.5, 2.5)
OFF_A = {1: (-2, -2, "right", "top"), 2: (2.5, -2, "left", "top"), 3: (-2, 2, "right", "bottom"), 9: (2.5, -2, "left", "top")}
OFF_B = {2: (-10, 6, "center", "bottom"), 3: (0, 6, "center", "bottom"), 1: (10, 6, "center", "bottom"), 4: (3, 0, "left", "center"),
         5: (2.5, -2, "left", "top"), 10: (-2, 2, "right", "bottom"), 9: (2.5, -2, "left", "top")}
NAMED_A = {2, 5, 8, 9, 10}      # panel (a): only the points that Example 1 names
NAMED_B = {2, 4, 5, 7, 8, 9, 10}   # panel (b): the points that the examples name
NAMED_C = {4, 5, 7, 8, 9, 10}   # panel (c): the points that Example 2 names
OFF_C = {9: (-3, -3, "right", "top"), 10: (-3, 3, "right", "bottom"), 4: (3, 3, "left", "bottom"), 5: (3, 3, "left", "bottom"), 8: (3, -3, "left", "top")}
LEAD = {2}   # panel (b): a thin leader line for the label above the x1-x3 cluster


def label(ax, i, xy, c, off, lead=False, fs=6):
    dx, dy, ha, va = off.get(i + 1, (2.5, 2.5, "left", "bottom"))
    ax.annotate(f"$x_{{{i + 1}}}$", xy, xytext=(dx, dy), textcoords="offset points", fontsize=fs, color=c, ha=ha, va=va,
                arrowprops=dict(arrowstyle="-", color=c, lw=0.4, shrinkA=0, shrinkB=2) if lead else None)


def table():
    print(f"k = {K}, R = {R:.3f}; nearest neighbours of q: {', '.join(f'x{i + 1}' for i in np.argsort(d)[:3])}")
    print("point  r_k    d(q,x)  power   lifted  member")
    for i in np.argsort(d ** 2 - r ** 2):
        print(f"x{i + 1:<4d} {r[i]:.3f}  {d[i]:.3f}   {d[i] ** 2 - r[i] ** 2:+.3f}  {np.hypot(d[i], z[i]):.3f}   {bool(member[i])}")


def main():
    table()
    fig = plt.figure(figsize=(F.COL, 1.65 + 1.32))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.15, 1], height_ratios=[1.65, 1.32])
    a, b, c3 = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[1, :])
    fig.get_layout_engine().set(w_pad=0.01, h_pad=0.02)
    for i, (x, y) in enumerate(P):
        c = IN if member[i] else OUT
        a.add_patch(Circle((x, y), r[i], fill=member[i], fc=IN, alpha=0.08 if member[i] else 1, ec="none" if member[i] else c, lw=0.5, ls=":"))
        if member[i]: a.add_patch(Circle((x, y), r[i], fill=False, ec=c, lw=0.7))
        a.plot(x, y, "o", ms=3.2, color=c, zorder=3)
        if i + 1 in NAMED_A: label(a, i, (x, y), c, OFF_A, fs=7)
    a.plot(*Q, "*", ms=7, color="black", zorder=4); a.annotate("$q$", Q, xytext=(3, -7), textcoords="offset points", fontsize=7)
    lo = np.minimum(P.min(0), (P - r[:, None])[member].min(0)) - 0.3; hi = np.maximum(P.max(0), (P + r[:, None])[member].max(0)) + 0.3
    a.set_xlim(lo[0], hi[0]); a.set_ylim(lo[1], hi[1]); a.set_aspect("equal")   # member balls whole, others may be clipped
    print("panel (a) limits", np.round(lo, 2), np.round(hi, 2)); a.set_xticks([]); a.set_yticks([]); a.grid(False)
    a.set_title(f"(a) balls of radius $r_{K}(x)$", fontsize=7)

    b.add_patch(Arc((0, 0), 2 * R, 2 * R, theta1=0, theta2=90, ec=IN, lw=0.9, ls="--"))
    b.annotate("$R$", (R * 0.72, R * 0.72), xytext=(2, 2), textcoords="offset points", fontsize=6.5, color=IN)
    for i in range(len(P)):
        c = IN if member[i] else OUT
        b.plot(d[i], z[i], "o", ms=3.2, color=c, zorder=3)
        if i + 1 in NAMED_B: label(b, i, (d[i], z[i]), c, OFF_B, lead=i + 1 in LEAD, fs=7)
    b.plot(0, 0, "*", ms=7, color="black", zorder=4, clip_on=False)
    b.set_xlim(0, 3.6); b.set_ylim(0, 3.6); b.set_aspect("equal")
    b.set_xlabel("$d(q, x)$"); b.set_ylabel(r"$\sqrt{R^2 - r_2(x)^2}$")
    b.set_title("(b) lifted, seen from $q$", fontsize=7)

    # (c) the query of Example 2 (k = k_pd = 2, graph = two nearest neighbours, E = L = 2, exact radii), computed from its definitions
    nn = np.argsort(D, 1)[:, :K]
    edges = {y: sorted((x for x in range(len(P)) if y in nn[x]), key=lambda x: D[x, y] ** 2 - r[x] ** 2) for y in range(len(P))}
    beam = [int(i) for i in np.argsort(d)[:2]]
    assert sorted(i + 1 for i in beam) == [9, 10] and [x + 1 for x in edges[9]] == [4, 7] and [x + 1 for x in edges[8]] == [8], (beam, edges)
    pw = d ** 2 - r ** 2; first = int(np.argmin(pw)); assert first + 1 == 8 and 4 in nn[first] and member[4]   # x8 first, its neighbour x5
    for i in range(len(P)):
        for j in nn[i]: c3.plot(*zip(P[i], P[j]), "-", color="#cccccc", lw=0.5, zorder=1)
    arrow = lambda p0, p1, col, ls="-", lw=0.9: c3.annotate("", p1, xytext=p0, zorder=2, arrowprops=dict(arrowstyle="-|>", color=col, lw=lw, ls=ls, shrinkA=3, shrinkB=3, mutation_scale=6))
    for i in beam:
        c3.plot(*zip(Q, P[i]), ":", color="black", lw=0.7, zorder=1); c3.plot(*P[i], "o", ms=6.5, mfc="none", mec="black", mew=0.6, zorder=3)
    for y in beam:
        for x in edges[y]: arrow(P[y], P[x], IN if member[x] else "#666666")
    arrow(P[first], P[4], IN, lw=1.3)
    for i, (x, y) in enumerate(P):
        cc = IN if member[i] else OUT
        c3.plot(x, y, "o", ms=3.2, color=cc, zorder=4)
        if i + 1 in NAMED_C: label(c3, i, (x, y), cc, OFF_C, fs=7)
    c3.plot(*Q, "*", ms=7, color="black", zorder=5); c3.annotate("$q$", Q, xytext=(3, -8), textcoords="offset points", fontsize=7)
    num = lambda t, xy: c3.annotate(t, xy, fontsize=6.5, ha="center", va="center", zorder=6, bbox=dict(boxstyle="circle,pad=0.12", fc="white", ec="black", lw=0.5))
    num("1", (P[9] + P[8]) / 2 + (-0.12, 0.0)); num("2", (P[8] + P[7]) / 2 + (0.0, 0.25)); num("3", (P[7] + P[4]) / 2 + (0.28, 0.05))
    c3.set_xlim(P[:, 0].min() - 0.35, P[:, 0].max() + 6.3); c3.set_ylim(P[:, 1].min() - 0.45, P[:, 1].max() + 0.35); c3.set_aspect("equal")
    c3.set_xticks([]); c3.set_yticks([]); c3.grid(False)
    c3.set_title("(c) query of Example 2", fontsize=7)
    for sp in c3.spines.values(): sp.set_visible(False)
    x0, y0, dy = P[:, 0].max() + 0.7, P[:, 1].max() - 0.35, 0.92
    for n, t in enumerate(["beam search around $q$", "stored edges of its points", "continuation by power distance"]):
        num(str(n + 1), (x0, y0 - n * dy)); c3.text(x0 + 0.38, y0 - n * dy, t, fontsize=6.5, va="center")
    c3.plot([x0 - 0.2, x0 + 0.2], [y0 - 3 * dy] * 2, "-", color="#cccccc", lw=0.8); c3.text(x0 + 0.38, y0 - 3 * dy, "graph link", fontsize=6.5, va="center")
    F.save(fig, "toy")


if __name__ == "__main__":
    main()
