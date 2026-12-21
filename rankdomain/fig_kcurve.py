# Figure 4: the k-distance curve of one SIFT point and its 78-byte code. (a) exact r_k, k = 1..256, in log-log
# axes, with the decoded r^_k (k = 8..256), the stored tail knots (k = 62..256; head k = 8..64 stored for every k) and the line of
# slope 1/m through r_100 (m = the point's LID class centre). (b) relative error r^_k / r_k - 1 of the same point and, as a band,
# the 5th to 95th percentile over all points of the base. Point: the first row of the most frequent LID class (printed).
# Sources: data/cache/rd_sift_knn512.npy (exact r_k, column k - 1), data/cache/code_sift.npz (c2m48, P1, K_H 64, knot drop; the
# decoder of rankdomain/codepack.py, as rankdomain/arc_export.py builds it).
#   python -I rankdomain/fig_kcurve.py   -> paper/fig/kcurve.pdf
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
import figstyle as F, codepack as CP
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parents[1]
KH, KS = 64, np.arange(8, 257)


def main():
    T = np.load(ROOT / "data/cache/rd_sift_knn512.npy", mmap_mode="r"); z = np.load(ROOT / "data/cache/code_sift.npz")
    dec = CP.Code(z, "c2m48", head=KH, hic="_hic_d64"); cls = z["cls"]; c0 = int(np.bincount(cls).argmax()); i = int(np.flatnonzero(cls == c0)[0])
    m = float(z["cen"][c0]); ks = dec.ks; knots = ks[ks >= 62]
    r = np.asarray(T[i, :256]); rh = np.array([dec.hi(np.array([i]), int(k))[0] for k in KS])
    S = np.random.default_rng(0).choice(T.shape[0], 20000, replace=False); S.sort()
    E = np.stack([dec.hi(S, int(k)) / np.asarray(T[S, k - 1]) - 1 for k in KS], 1) * 100
    lo, hi = np.percentile(E, [5, 95], axis=0)
    print(f"point {i}, LID class {c0} (m = {m:.2f}, {np.bincount(cls)[c0]} points); r_1 {r[0]:.1f}, r_100 {r[99]:.1f}, r_256 {r[255]:.1f}")
    print(f"point error %: max |e| head {np.abs(rh[:KH - 7] / r[7:KH] - 1).max() * 100:.3f}, tail {np.abs(rh[KH - 7:] / r[KH:256] - 1).max() * 100:.3f}")
    print(f"band (5-95 % of {len(S)} points) %: head [{lo[:KH - 7].min():.3f}, {hi[:KH - 7].max():.3f}], tail [{lo[KH - 7:].min():.3f}, {hi[KH - 7:].max():.3f}]")

    fig, (a, b) = plt.subplots(2, 1, figsize=(F.COL, 2.05), sharex=True, gridspec_kw=dict(height_ratios=[1.2, 1]))
    blue, grey = F.METHOD["arc"]["color"], "#777777"
    a.axvspan(8, KH, color="#EEEEEE", lw=0)
    a.plot(np.arange(1, 257), r, color="black", lw=0.8, label="exact $r_k$")
    a.plot(KS, rh, color=blue, lw=1.0, ls="--", label=r"decoded $\hat r_k$")
    a.plot(knots, [dec.hi(np.array([i]), int(k))[0] for k in knots], "o", ms=3, mfc="white", mec=blue, mew=0.8, label="stored knots", ls="none")
    a.plot(KS, r[99] * (KS / 100) ** (1 / m), color=grey, lw=0.6, ls=":", label=f"slope $1/m$, $m$ = {m:.1f}")
    a.text(np.sqrt(8 * KH), 0.97, "head: every $k$", ha="center", va="top", fontsize=5.8, color=grey, transform=a.get_xaxis_transform())
    a.set_xscale("log"); a.set_yscale("log"); a.set_ylabel("$k$-distance"); a.legend(loc="lower right", fontsize=5.8)
    a.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0f}")); a.yaxis.set_minor_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0f}"))

    b.axvspan(8, KH, color="#EEEEEE", lw=0)
    b.fill_between(KS, lo, hi, color=blue, alpha=0.18, lw=0, label=f"5-95 % of {len(S):,} points")
    b.plot(KS, (rh / r[7:256] - 1) * 100, color=blue, lw=0.9, label="this point")
    b.axhline(0, color="black", lw=0.5)
    b.set_xscale("log"); b.set_xlabel("$k$"); b.set_ylabel(r"$\hat r_k / r_k - 1$ (%)"); b.legend(loc="lower left", fontsize=5.8, ncol=2)
    fig.get_layout_engine().set(w_pad=0.01, h_pad=0.01)
    for ax, t in ((a, "(a)"), (b, "(b)")):
        ax.text(0.015, 0.97, t, transform=ax.transAxes, ha="left", va="top", fontsize=7, fontweight="bold")
    for ax in (a, b):
        ax.set_xticks([1, 8, 16, 32, 64, 128, 256]); ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0f}")); ax.xaxis.set_minor_formatter(plt.NullFormatter())
    F.save(fig, "kcurve")


if __name__ == "__main__":
    main()
