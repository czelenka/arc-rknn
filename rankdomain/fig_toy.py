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
LEAD = {1, 2, 3}   # panel (b): thin leader lines for the three labels spread above the x1-x3 cluster


def label(ax, i, xy, c, off, lead=False):
    dx, dy, ha, va = off.get(i + 1, (2.5, 2.5, "left", "bottom"))
    ax.annotate(f"$x_{{{i + 1}}}$", xy, xytext=(dx, dy), textcoords="offset points", fontsize=6, color=c, ha=ha, va=va,
                arrowprops=dict(arrowstyle="-", color=c, lw=0.4, shrinkA=0, shrinkB=2) if lead else None)


def table():
    print(f"k = {K}, R = {R:.3f}; nearest neighbours of q: {', '.join(f'x{i + 1}' for i in np.argsort(d)[:3])}")
    print("point  r_k    d(q,x)  power   lifted  member")
    for i in np.argsort(d ** 2 - r ** 2):
        print(f"x{i + 1:<4d} {r[i]:.3f}  {d[i]:.3f}   {d[i] ** 2 - r[i] ** 2:+.3f}  {np.hypot(d[i], z[i]):.3f}   {bool(member[i])}")


def main():
    table()
    fig, (a, b) = plt.subplots(1, 2, figsize=(F.COL, 1.65), gridspec_kw=dict(width_ratios=[1.15, 1]))
    fig.get_layout_engine().set(w_pad=0.01, h_pad=0.01)
    for i, (x, y) in enumerate(P):
        c = IN if member[i] else OUT
        a.add_patch(Circle((x, y), r[i], fill=member[i], fc=IN, alpha=0.08 if member[i] else 1, ec="none" if member[i] else c, lw=0.5, ls=":"))
        if member[i]: a.add_patch(Circle((x, y), r[i], fill=False, ec=c, lw=0.7))
        a.plot(x, y, "o", ms=3.2, color=c, zorder=3)
        label(a, i, (x, y), c, OFF_A)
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
        label(b, i, (d[i], z[i]), c, OFF_B, lead=i + 1 in LEAD)
    b.plot(0, 0, "*", ms=7, color="black", zorder=4, clip_on=False)
    b.set_xlim(0, 3.6); b.set_ylim(0, 3.6); b.set_aspect("equal")
    b.set_xlabel("$d(q, x)$"); b.set_ylabel(r"$\sqrt{R^2 - r_2(x)^2}$")
    b.set_title("(b) lifted, seen from $q$", fontsize=7)
    F.save(fig, "toy")


if __name__ == "__main__":
    main()
