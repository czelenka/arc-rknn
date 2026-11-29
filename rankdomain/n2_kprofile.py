# Speed ratio HRNN ms / arc ms against k per set, with paired bootstrap intervals, for the
# compact tier (k_ref 100) at k = 10, 50, 100, 256 (Stage-1 jobs s1_*, p21_*) and k = 500 (p4m2 jobs, HRNN's plain K = 500 file).
#   python -I rankdomain/n2_kprofile.py   -> rankdomain/out/n2_kprofile.{md,csv}, rankdomain/paper/fig/n2_ratio_k.pdf
#   ... n2_kprofile.py --fig   redraws the figure from n2_kprofile.csv. The figure also draws the --fast_tail re-time (out/n2c_table.csv,
#   rankdomain/n2c_table.py) and MSMARCO with out-of-document queries (out/a4od_table.csv, rankdomain/a4od_table.py), so run those first.
# Two HRNN comparators per cell: dp6 = HRNN's matched index (smallest served K >= 256 reaching the target, else plain K = 500; at k = 500 the plain
# file) and fast = HRNN's fastest timed cell reaching the target over every K the job timed (served 50 / 100 / 256 and plain 500 at k <= 256).
# Interval S as p4_bootstrap.py (both cells re-selected in every resample, same seeds, so the dp6 rows reproduce p4_bootstrap.csv); trend =
# paired over the same resampled queries, P(ratio at k = 256 < ratio at k = 10) within one job. Decomposition of the point ratio of the fast
# comparator: count ratio (HRNN ndc / arc ndc) times cost ratio per distance computation ((HRNN ms / ndc) / (arc ms / ndc)); HRNN ndc from the
# counting pass on the tuning half (timed passes do not count), arc ndc from the timed pass on the test half, as stage1_table.py.
import sys, csv, math, pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import stage1_table as S
import p4_memory as PM
import p4_bootstrap as PB
import f1_cells as F1

T = [0.9, 0.95, 0.98, 0.99]
# label, job, bootstrap seed offset (p4_bootstrap.py's job index for the jobs it covers)
JOBS = [("sift", "s1_sift", 0), ("gist", "s1_gistm", 1), ("t2i", "s1_t2i", 2), ("msmarco", "s1_msmarco", 3), ("msong", "p21_msong", 4),
        ("dbpedia", "p21_dbpedia", 5), ("sift", "p4m2_sift", 100), ("msmarco", "p4m2_msmarco", 101), ("gist", "p4m2_gist", 102)]
SETS = ["sift", "gist", "t2i", "msong", "dbpedia", "msmarco"]
NAN = float("nan")


def run_job(label, job, off):
    D = PM.RES / job / "out"; env = S.load_env(D)
    HK = [int(x) for x in env.get("HRNN_K", "50,100,256,500").split(",")]; sv = env.get("HRNN_SERVE", "1"); serve = sv in ("1", "2")
    srv = lambda K: serve and (K < 500 or sv == "2")
    KS = [int(x) for x in env.get("KS_TIMED", "10,50,100,256").split(",")]
    TT = [t for t in [float(x) for x in env.get("TARGETS", "0.9").split(",")] if t in T]
    ac_all, nq = PB.arc_records(D, "compact")
    H = {K: PB.hrnn_records(D, K, srv(K), nq) for K in HK if (D / f"hrnn_time_K{K}.csv").exists()}
    A = [c for c in S.load_arc(D, 100, 100)["cells"] if c["tier"] == "compact"]
    HH = {K: h for K in HK if (h := S.load_hrnn(D, K, srv(K)))}
    Wc = np.random.default_rng(PB.SEED + off).multinomial(nq, np.full(nq, 1.0 / nq), size=PB.B).astype(np.float64)
    rows, draws = [], {}
    for k in KS:
        hc = [c for K in H for c in H[K] if c["k"] == k]; ok = hc[0]["q_ok"]; den = Wc @ ok
        hrec = (Wc @ np.stack([c["q_rec"] for c in hc], 1)) / den[:, None]
        hms = np.stack([np.median((Wc @ c["q_ms"]) / nq, axis=1) for c in hc], 1); hK = np.array([c["K"] for c in hc])
        ac = [c for c in ac_all if c["k"] == k]
        arec = (Wc @ np.stack([c["q_rec"] for c in ac], 1)) / den[:, None]; ams = (Wc @ np.stack([c["q_ms"] for c in ac], 1)) / nq
        hcells = [c for K in HH for c in HH[K]["cells"] if c["k"] == k]; ak = [c for c in A if c["k"] == k]
        for t in TT:
            aS = np.where(arec >= t, ams, np.inf).min(1)
            hD = np.full(PB.B, np.inf)
            for K in [K for K in sorted(H) if H[K] and H[K][0]["served"] and K >= 256] + [K for K in sorted(H) if H[K] and not H[K][0]["served"]]:
                v = np.where(hrec[:, hK == K] >= t, hms[:, hK == K], np.inf).min(1); take = np.isinf(hD) & np.isfinite(v); hD[take] = v[take]
            hF = np.where(hrec >= t, hms, np.inf).min(1)
            a0 = S.best(ak, t); d0 = S.hrnn_ref(HH, k, t); f0 = S.best(hcells, t)
            row = dict(set=label, job=job, k=k, target=t, nq=nq, arc_cfg=a0["cfg"] if a0 else "", arc_ms=a0["ms"] if a0 else NAN,
                       arc_ndc=a0["ndc"] if a0 else NAN, dp6_cfg=d0["cfg"] if d0 else "", dp6_ms=d0["ms"] if d0 else NAN,
                       fast_cfg=f0["cfg"] if f0 else "", fast_ms=f0["ms"] if f0 else NAN, fast_ndc=f0["ndc"] if f0 else NAN)
            for nm, c in (("arc", a0), ("dp6", d0), ("fast", f0)):   # macro recall / precision / F1 of the compared cells, from their per-query records
                row.update(zip((f"{nm}_rec", f"{nm}_prec", f"{nm}_f1"), F1.macro(c)))
            for rule, h, p in (("dp6", hD, d0), ("fast", hF, f0)):
                r = np.where(np.isfinite(aS), h / np.where(np.isfinite(aS), aS, 1.0), 0.0); lo, hi = PB.ci(r)
                row.update(**{f"{rule}_ratio": p["ms"] / a0["ms"] if a0 and p else NAN, f"{rule}_lo": lo, f"{rule}_hi": hi,
                              f"{rule}_side": PB.side(lo, hi), f"{rule}_p_ge1": float(np.mean(r >= 1))})
                draws[(k, t, rule)] = r
            if a0 and f0:
                row["count_ratio"] = f0["ndc"] / a0["ndc"]; row["cost_ratio"] = (f0["ms"] / f0["ndc"]) / (a0["ms"] / a0["ndc"])
            rows.append(row)
    for r in rows:   # paired trend inside the job: ratio at this k against k = 10 over the same resamples
        if r["k"] != 10 and (10, r["target"], "fast") in draws:
            for rule in ("dp6", "fast"):
                a, b = draws[(r["k"], r["target"], rule)], draws[(10, r["target"], rule)]
                r[f"{rule}_p_below_k10"] = float(np.mean(a < b))
    return rows


def g(x, n=2):
    return "-" if x is None or x == "" or x != x else ("inf" if x == float("inf") else f"{x:.{n}f}")


FT_JOBS = dict(n2c2_sift="sift", n2c2_sift500="sift", n2c2_t2i="t2i", n2c2_msmarco="msmarco")   # n2c_table.csv jobs -> set
YMAX = 5


def num(r):   # csv row of n2_kprofile.csv / a4od_table.csv -> the types run_job returns for the fields the figure reads
    return dict(r, k=int(r["k"]), target=float(r["target"]), **{f: float(r[f]) if r[f] != "" else NAN for f in ("fast_ratio", "fast_lo", "fast_hi")})


def load_rows():
    return [num(r) for r in csv.DictReader(open(PM.OUT / "n2_kprofile.csv"))]


def overlays():
    """the compact cells re-timed with --fast_tail (n2c_table.csv, variant ft; point ratios, same node as HRNN,
    no interval) and MSMARCO with queries from documents outside the base (a4od_table.csv, job a4od_msmarco; intervals as above)"""
    ft = {}
    for r in csv.DictReader(open(PM.OUT / "n2c_table.csv")):
        if r["table"] == "ratio" and r["variant"] == "ft":
            ft.setdefault((FT_JOBS[r["job"]], float(r["fam"])), []).append((int(r["k"]), float(r["value"])))
    od = [num(r) for r in csv.DictReader(open(PM.OUT / "a4od_table.csv")) if r["job"] == "a4od_msmarco"]
    return ft, od


def ft_rows():
    """the table-decode re-time, one row per (set, k, target) from out/n2f_bootstrap.csv (variant ft, both
    references, interval S), source job per (set, group) as rankdomain/n2f_summary.py SRC; SIFT-10M kept in the csv, not in the figure"""
    import n2f_summary as NS
    pick = {j: s for (s, g), j in NS.SRC.items()}
    R = {}
    for r in csv.DictReader(open(PM.OUT / "n2f_bootstrap.csv")):
        if r["variant"] != "ft" or r["job"] not in pick or r["side"] == "no_cell": continue
        if (int(r["k"]) == 500) != r["job"].endswith(("@k500", "sift500")): continue
        x = R.setdefault((pick[r["job"]], int(r["k"]), float(r["target"])), dict(set=pick[r["job"]], k=int(r["k"]), target=float(r["target"]), job=r["job"]))
        p = r["reference"]
        x.update({f"{p}_ratio": float(r["ratio"]), f"{p}_lo": float(r["lo"]), f"{p}_hi": float(r["hi"]), f"{p}_side": r["side"], f"{p}_p_ge1": float(r["p_ge1"]),
                  f"{p}_cfg": r["hrnn_cell"], "arc_cfg": r["arc_cell"], "arc_ms": float(r["arc_ms"]), f"{p}_ms": float(r["hrnn_ms"])})
    rows = sorted(R.values(), key=lambda r: (r["set"], r["k"], r["target"]))
    for r in rows:
        for p in ("fast", "dp6"):
            for f in ("ratio", "lo", "hi"): r.setdefault(f"{p}_{f}", NAN)
    return rows


def ft_main():
    sys.stdout.reconfigure(encoding="utf-8")
    rows = ft_rows()
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(PM.OUT / "n2_kprofile_ft.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, keys, restval=""); w.writeheader(); w.writerows(rows)
    L = ["# N2 restated with the table tail decode (Plan W W-8; `rankdomain/n2_kprofile.py --ft`)", "",
         "Source: `rankdomain/out/n2f_bootstrap.csv` (variant ft, interval S, 2,000 paired resamples, both cells re-selected), one job per set and group as "
         "`rankdomain/n2f_summary.py` (n2f jobs; SIFT k = 500 from n2c2_sift500). Same-job ratios HRNN ms / arc ms; 'fast' = HRNN's fastest timed index, "
         "'dp6' = the DP-6 reference. The original-decode values are in `n2_kprofile.md`.", ""]
    for t in T:
        L += [f"## Target {t}", ""]
        S.md(L, ["set", "k", "fast: ratio (95 %)", "dp6: ratio (95 %)", "job"],
             [[r["set"], r["k"], f"{g(r['fast_ratio'])} ({g(r['fast_lo'])}-{g(r['fast_hi'])})", f"{g(r['dp6_ratio'])} ({g(r['dp6_lo'])}-{g(r['dp6_hi'])})", r["job"]]
              for s in SETS + ["sift10m"] for r in rows if r["set"] == s and r["target"] == t])
    (PM.OUT / "n2_kprofile_ft.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    from figstyle import save
    for t in (0.95, 0.99):
        for s in SETS:
            P = [(r["k"], round(r["fast_ratio"], 3), round(r["fast_lo"], 3), round(r["fast_hi"], 3)) for r in rows if r["set"] == s and r["target"] == t]
            print(f"series ft {s} {t}: n {len(P)} {P}")
    save(draw([r for r in rows if r["set"] in SETS], orig=load_rows()), "n2_ratio_k")


def draw(rows, orig=None):
    from figstyle import plt, COL, MARK, NAMES
    from matplotlib.lines import Line2D
    col = dict(sift="#0072B2", gist="#009E73", t2i="#E69F00", msong="#CC79A7", dbpedia="#56B4E9", msmarco="#D55E00")
    mk = dict(MARK, dbpedia=MARK["sixth"]); nm = dict(NAMES, dbpedia="DBpedia")
    ft, od = overlays()
    if orig is not None:   # ft mode: the solid series are the table-decode rows; the dashed overlay is the original decode (point ratios)
        ft = {}
        for r in orig:
            if r["fast_ratio"] == r["fast_ratio"]: ft.setdefault((r["set"], r["target"]), []).append((r["k"], r["fast_ratio"]))
    fig, axs = plt.subplots(1, 2, figsize=(2 * COL, 0.62 * COL), sharey=True)

    def bars(ax, cs, label, **kw):
        cs = sorted([r for r in cs if r["fast_ratio"] == r["fast_ratio"]], key=lambda r: r["k"])
        if not cs: return
        x = np.array([r["k"] for r in cs], float); y = np.array([r["fast_ratio"] for r in cs])
        lo = np.array([min(r["fast_lo"], r["fast_ratio"]) for r in cs]); hi = np.minimum([max(r["fast_hi"], r["fast_ratio"]) for r in cs], YMAX)
        ax.errorbar(x, y, yerr=[y - lo, hi - y], ms=3.2, capsize=1.5, elinewidth=0.6, label=label, **kw)

    for ax, t in zip(axs, (0.95, 0.99)):
        ax.axhline(1, color="#444444", lw=0.6)
        for s in SETS:
            bars(ax, [r for r in rows if r["set"] == s and r["target"] == t], nm[s], color=col[s], marker=mk[s], lw=1.0)
        for s in SETS:
            P = sorted(ft.get((s, t), []))
            if P: ax.plot([p[0] for p in P], [p[1] for p in P], color=col[s], marker=mk[s], mfc="white", mew=0.7, ms=3.2, ls="--", lw=0.8)
        bars(ax, [r for r in od if r["target"] == t], "MSMARCO, queries from\ndocuments outside the base", color=col["msmarco"], marker="X", ls=":", lw=1.0)
        ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xticks([10, 50, 100, 256, 500]); ax.set_xticklabels(["10", "50", "100", "256", "500"])
        ax.set_yticks([0.5, 0.75, 1, 1.5, 2, 3, 4]); ax.set_yticklabels(["0.5", "0.75", "1", "1.5", "2", "3", "4"]); ax.minorticks_off()
        ax.set_ylim(0.3, YMAX); ax.set_xlabel("$k$"); ax.set_title(f"macro recall target {t}")
    axs[0].set_ylabel("HRNN ms / compact tier ms")
    h, l = axs[0].get_legend_handles_labels()
    h.append(Line2D([], [], color="#666666", marker="o", mfc="white", mew=0.7, ms=3.2, ls="--", lw=0.8))
    l.append("open, dashed: original\ntail decode" if orig is not None else "open, dashed: tail decoded\nby table (SIFT, T2I, MSMARCO)")
    fig.legend(h, l, ncol=1, loc="outside right center", handlelength=1.6)
    return fig


def figure(rows):
    from figstyle import save
    return save(draw(rows), "n2_ratio_k")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if "--ft" in sys.argv: return ft_main()
    if "--fig" in sys.argv: return figure(load_rows())
    rows = []
    for label, job, off in JOBS:
        rows += run_job(label, job, off); print("done", job, flush=True)
    # check: dp6 rows reproduce p4_bootstrap.csv (S interval)
    ref = {(r["job"], int(r["k"]), float(r["target"])): r for r in csv.DictReader(open(PM.OUT / "p4_bootstrap.csv")) if r["tier"] == "compact"}
    dev = max((abs(r["dp6_lo"] - float(ref[(r["job"], r["k"], r["target"])]["S_lo"])) + abs(r["dp6_hi"] - float(ref[(r["job"], r["k"], r["target"])]["S_hi"]))
               for r in rows if (r["job"], r["k"], r["target"]) in ref and math.isfinite(r["dp6_hi"])), default=NAN)
    fr = {(r["job"], int(r["k"]), float(r["target"])): r for r in csv.DictReader(open(PM.OUT / "p4_frontier.csv")) if r["tier"] == "compact"}
    dvf = max((abs(r["fast_ratio"] - float(fr[(r["job"], r["k"], r["target"])]["fast"])) for r in rows
               if (r["job"], r["k"], r["target"]) in fr and r["fast_ratio"] == r["fast_ratio"] and fr[(r["job"], r["k"], r["target"])]["fast"] not in ("", "nan")), default=NAN)
    keys = list(dict.fromkeys(k for r in rows for k in r))
    NEWC = [f"{nm}_{x}" for nm in ("arc", "dp6", "fast") for x in ("rec", "prec", "f1")]
    keys = [k for k in keys if k not in NEWC] + NEWC   # new columns last: the earlier columns keep their order and values
    with open(PM.OUT / "n2_kprofile.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, keys); w.writeheader(); w.writerows(rows)
    L = ["# N2: speed ratio against k (compact tier, k_ref 100), with paired bootstrap intervals", "",
         f"Source: `rankdomain/n2_kprofile.py`. Jobs {', '.join(j for _, j, _ in JOBS)}. Ratio = HRNN ms / arc ms of the fastest cell reaching the target "
         f"(test half). 'fast' = HRNN's fastest timed cell over every K of the job (k <= 256: served 50 / 100 / 256 and plain 500; k = 500: plain 500); "
         f"'dp6' = the DP-6 reference (served 256, else plain 500). Interval = 95 % of {PB.B:,} paired resamples with both cells re-selected per resample "
         f"(S of p4_bootstrap.py, same seeds). Checks: dp6 intervals against p4_bootstrap.csv, largest |lo| + |hi| deviation {dev:.2e}; fast point ratio "
         f"against p4_frontier.csv 'fast', largest deviation {dvf:.2e}. P(< k 10) = share of resamples in which the ratio at this k is below the ratio at "
         f"k = 10 of the same job (paired; k = 500 comes from another job and has no paired value). count = HRNN ndc / arc ndc, cost = HRNN ns per "
         f"ndc / arc ns per ndc; ratio = count x cost. W-2 (N7, 2026-10-19): the csv also gives macro recall (_rec), macro precision (_prec) and F1 (_f1) of the arc, dp6 and fast cells; "
         f"recall and precision from the cells' EN-8 per-query records (recall: mean over queries with a non-empty truth; precision: mean over queries that returned something), "
         f"F1 = harmonic mean of the cell's macro precision and macro recall (not the mean of per-query F1); last section of this file.", ""]
    for t in T:
        L += [f"## Target {t}", ""]
        S.md(L, ["set", "k", "fast: ratio (95 %, P >= 1)", "P(< k 10)", "HRNN fast cell", "count x cost", "dp6: ratio (95 %)"],
             [[r["set"], r["k"], f"{g(r['fast_ratio'])} ({g(r['fast_lo'])}-{g(r['fast_hi'])}, {r['fast_p_ge1']:.2f})", g(r.get("fast_p_below_k10", "")),
               r["fast_cfg"] or "none", f"{g(r.get('count_ratio', ''))} x {g(r.get('cost_ratio', ''))}",
               f"{g(r['dp6_ratio'])} ({g(r['dp6_lo'])}-{g(r['dp6_hi'])})"]
              for s in SETS for r in sorted((r for r in rows if r["set"] == s and r["target"] == t), key=lambda r: r["k"])])
    L += ["## k = 500 cells (plain K = 500 file), side of 1", ""]
    S.md(L, ["set", "target", "ratio [95 %]", "side", "P(ratio >= 1)"],
         [[r["set"], r["target"], f"{g(r['fast_ratio'])} [{g(r['fast_lo'])}-{g(r['fast_hi'])}]", r["fast_side"], f"{r['fast_p_ge1']:.2f}"]
          for r in rows if r["k"] == 500])
    L += ["## Macro recall R, precision P and F1 of the compared cells (arc / HRNN fastest timed cell / HRNN DP-6 reference)", ""]
    for t in T:
        L += [f"### Target {t}", ""]
        S.md(L, ["set", "k", "arc R / P / F1", "fast R / P / F1", "dp6 R / P / F1"],
             [[r["set"], r["k"]] + [" / ".join(g(r[f"{nm}_{x}"], 4) for x in ("rec", "prec", "f1")) for nm in ("arc", "fast", "dp6")]
              for s in SETS for r in sorted((r for r in rows if r["set"] == s and r["target"] == t), key=lambda r: r["k"])])
    (PM.OUT / "n2_kprofile.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L)); figure(rows)


if __name__ == "__main__":
    main()
