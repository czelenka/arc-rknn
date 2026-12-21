# Readout of the six jobs m2a_<set> (rankdomain/jobs/m2a_lowk.sh): the search at
# k = 1, 2, 4 with exact radii as the membership test, k = 8 as the anchor, HRNN at K = 10, 100, 256 with theta from 1 and m up to 400.
#   python rankdomain/m2a_readout.py        -> rankdomain/out/m2a/readout.md, cells.csv
# Reads results/m2a_<set>/out with the loaders of stage1_table.py. Conventions:
#   ours    macro recall over the queries with a non-empty exact answer (the selection rule of the jobs)
#   HRNN's  mean over all queries; a query with an empty exact answer counts 1 if nothing is returned, else 0 (PVLDB 20(4))
#   time    fastest timed cell that reaches the target on the test half; HRNN = its fastest index over K = 10, 100, 256
#   count   fewest distance computations of any grid cell that reaches the target on the tuning half (counting pass, all cells)
# Under HRNN's convention the timed cells are still those selected under ours, so cheaper cells may exist that were not timed; the
# counting pass covers the whole grid and has no such limit; the recall of a counted cell under HRNN's convention is computed from
# its per-query records (Arc with exact radii has precision 1; HRNN's radii come from its approximate k-NN lists, precision below 1).
import csv, sys, pathlib, statistics as st
import numpy as np
import stage1_table as S

SETS = ["sift", "gist", "t2i", "msmarco", "msong", "dbpedia"]
NAME = dict(sift="SIFT", gist="GIST", t2i="T2I", msmarco="MSMARCO", msong="Msong", dbpedia="DBpedia")
KS, T, HK = [1, 2, 4, 8], [0.9, 0.95, 0.98, 0.99], [10, 100, 256]
OUT = S.ROOT / "rankdomain" / "out" / "m2a"
f = S.f


def rec_h(c):
    """recall of a timed cell under HRNN's convention, from its per-query records"""
    r = c.get("pq")
    if r is None: return S.NAN
    return float((r["rec"][r["rec"] >= 0].sum() + ((r["truth"] == 0) & (r["ret"] == 0)).sum()) / len(r))


def rec_h_cells(pqf, nq):
    """recall under HRNN's convention of every cell of a per-query record file (cells in file order)"""
    r = np.memmap(pqf, S.PQC, "r").reshape(-1, nq)
    return (np.where(r["rec"] >= 0, r["rec"], 0).sum(1, dtype=np.float64) + ((r["truth"] == 0) & (r["ret"] == 0)).sum(1)) / nq


def fastest(cells, t, key="recall"):
    ok = [c for c in cells if c[key] == c[key] and c[key] >= t]
    return min(ok, key=lambda c: c["ms"]) if ok else None


rows, info = [], {}
for s in SETS:
    D = S.ROOT / "results" / f"m2a_{s}" / "out"
    A = S.load_arc(D, 100, 100); H = {K: S.load_hrnn(D, K, True) for K in HK}
    for c in A["cells"]: c["rh"] = rec_h(c)
    for K in HK:
        for c in H[K]["cells"]: c["rh"] = rec_h(c)
    tr, trc = A["env"]["truth"], A["cnt"]["env"]["truth"]
    nqc = A["cnt"]["env"]["nq"]
    cf = next(D.glob("arc_count_*_dec_cells.csv")); rh = rec_h_cells(str(cf).replace("_cells.csv", "_pqc.bin"), nqc)
    acnt = {}                                                             # k -> [(macro recall, recall HRNN's convention, ndc)]
    for r in csv.DictReader(open(cf)):
        o = A["cnt"]["explore"][r["k"]][r["key"]][r["g"]]; acnt.setdefault(int(r["k"]), []).append((o["r"], rh[int(r["cell"])], o["ndc"]))
    hcnt = {}                                                             # k -> [(macro recall, recall HRNN's convention, ndc, K, macro precision)]
    for K in HK:
        nd = {(int(r["k"]), int(r["ef"]), int(r["theta"]), int(r["m"])): r for r in csv.DictReader(open(D / f"hrnn_count_K{K}.csv")) if r["count_mode"] == "1"}
        for k in KS:
            rh = rec_h_cells(D / f"hrnn_count_K{K}_k{k}_pqc.bin", nqc)
            for r in csv.DictReader(open(D / f"hrnn_count_K{K}_k{k}_cells.csv")):
                x = nd[k, int(r["ef"]), int(r["theta"]), int(r["m"])]
                hcnt.setdefault(k, []).append((float(x["macro_recall"]), rh[int(r["cell"])], float(x["ndc"]), K, float(x["macro_precision"])))
    info[s] = dict(tr=tr, nq=A["env"]["nq"], check=[l for l in (D / "check.txt").read_text(errors="replace").splitlines() if l.startswith(("FAIL", "FAILED", "all"))])
    for k in KS:
        e, ec = tr[str(k)]["empty"], trc[str(k)]["empty"]
        ac = [c for c in A["cells"] if c["k"] == k]; hc = [c for K in HK for c in H[K]["cells"] if c["k"] == k]
        ex, hx = acnt[k], hcnt[k]
        for t in T + [0.995]:
            a, h = fastest(ac, t), fastest(hc, t)
            ah, hh = fastest(ac, t, "rh"), fastest(hc, t, "rh")
            perK = {K: fastest([c for c in H[K]["cells"] if c["k"] == k], t) for K in HK}
            na = min((x[2] for x in ex if x[0] >= t), default=S.NAN); nh = min((x[2] for x in hx if x[0] >= t), default=S.NAN)
            nah = min((x[2] for x in ex if x[1] >= t), default=S.NAN); nhh = min((x[2] for x in hx if x[1] >= t), default=S.NAN)
            rows.append(dict(set=s, k=k, target=t, empty_test=e, empty_tune=ec, mean_answer=tr[str(k)]["mean"],
                             arc_cfg=a["cfg"] if a else "", arc_ms=a["ms"] if a else S.NAN, arc_ndc=a["ndc"] if a else S.NAN, arc_recall=a["recall"] if a else S.NAN,
                             arc_recall_h=a["rh"] if a else S.NAN, hrnn_cfg=h["cfg"] if h else "", hrnn_K=h["K"] if h else "", hrnn_ms=h["ms"] if h else S.NAN,
                             hrnn_recall=h["recall"] if h else S.NAN, hrnn_prec=h["macro_prec"] if h else S.NAN, hrnn_recall_h=h["rh"] if h else S.NAN, ratio=h["ms"] / a["ms"] if a and h else S.NAN,
                             **{f"hrnn_ms_K{K}": perK[K]["ms"] if perK[K] else S.NAN for K in HK},
                             arc_ms_h=ah["ms"] if ah else S.NAN, hrnn_ms_h=hh["ms"] if hh else S.NAN, ratio_h=hh["ms"] / ah["ms"] if ah and hh else S.NAN,
                             arc_cnt=na, hrnn_cnt=nh, cnt_ratio=nh / na, arc_cnt_h=nah, hrnn_cnt_h=nhh, cnt_ratio_h=nhh / nah))

OUT.mkdir(parents=True, exist_ok=True)
with open(OUT / "cells.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
R = {(r["set"], r["k"], r["target"]): r for r in rows}
med = lambda v: st.median(v) if v else S.NAN
L = ["# Readout: the search at k = 1, 2, 4 with exact radii (jobs m2a_<set>), k = 8 as the anchor", "",
     "Written by `rankdomain/m2a_readout.py` from `results/m2a_<set>/out`; conventions in the header of the script. Compact tier, k_ref 100, W 64, "
     "k_pd 100, M 16; membership from the exact r_k (filter col); HRNN served at K = 10, 100, 256, theta from 1, m up to 400; vendored build. "
     "Cells: k in {1, 2, 4, 8} x targets 0.9, 0.95, 0.98, 0.99; ratio = HRNN ms / Arc ms, above 1 = Arc faster.", ""]
L += ["## Exact answers on the test half", ""]
S.md(L, ["set", "queries"] + [f"k = {k}: mean size, empty" for k in KS],
     [[NAME[s], info[s]["nq"]] + [f"{info[s]['tr'][str(k)]['mean']:.2f}, {100 * info[s]['tr'][str(k)]['empty']:.1f} %" for k in KS] for s in SETS])
L += ["## Targets reached and time against HRNN's fastest index (our convention, test half)", ""]
tab = []
for s in SETS:
    for part, ks in (("k = 1, 2, 4", [1, 2, 4]), ("k = 8", [8])):
        cs = [R[s, k, t] for k in ks for t in T]; q = [c["ratio"] for c in cs if c["ratio"] == c["ratio"]]
        tab.append([NAME[s], part, len(cs), sum(c["arc_ms"] == c["arc_ms"] for c in cs), sum(c["hrnn_ms"] == c["hrnn_ms"] for c in cs),
                    sum(x >= 1 for x in q), f(med(q), 2), f(min(q), 2) if q else "-", f(max(q), 2) if q else "-"])
S.md(L, ["set", "k", "cells", "Arc reaches", "HRNN reaches", "Arc at least as fast", "median ratio", "min", "max"], tab)
for k in KS:
    L += [f"### k = {k}: ratio (Arc ms; HRNN ms at its fastest K)", ""]
    S.md(L, ["set"] + [str(t) for t in T + [0.995]],
         [[NAME[s]] + [f"{f(R[s, k, t]['ratio'], 2)} ({f(R[s, k, t]['arc_ms'])}; {f(R[s, k, t]['hrnn_ms'])} K{R[s, k, t]['hrnn_K']})" for t in T + [0.995]] for s in SETS])
L += ["## HRNN per index: fastest timed cell in ms at recall 0.95 and 0.99 ('-' = target not reached)", ""]
S.md(L, ["set", "k"] + [f"K {K} at {t}" for t in (0.95, 0.99) for K in HK],
     [[NAME[s], k] + [f(R[s, k, t][f"hrnn_ms_K{K}"]) for t in (0.95, 0.99) for K in HK] for s in SETS for k in KS])
L += ["## Distance computations, counting pass on the tuning half, whole grid: HRNN / Arc (Arc count; HRNN count)", ""]
for k in KS:
    L += [f"### k = {k}", ""]
    S.md(L, ["set"] + [str(t) for t in T],
         [[NAME[s]] + [f"{f(R[s, k, t]['cnt_ratio'], 2)} ({f(R[s, k, t]['arc_cnt'], 0)}; {f(R[s, k, t]['hrnn_cnt'], 0)})" for t in T] for s in SETS])
L += ["## HRNN's convention (queries with an empty exact answer count 1 when nothing is returned)", "",
      "Recall of the cells selected under our convention, and the comparison when the target is set under HRNN's convention: time over the timed "
      "cells (ratio_t), count over the whole grid on the tuning half (ratio_c).", ""]
for k in (1, 2, 4):
    L += [f"### k = {k}: recall under HRNN's convention of the cell selected for our target (Arc / HRNN); then ratio_t, ratio_c at the same nominal target", ""]
    S.md(L, ["set", "empty"] + [f"{t}: recall" for t in (0.9, 0.99)] + [f"{t}: ratio_t, ratio_c" for t in T],
         [[NAME[s], f"{100 * R[s, k, 0.9]['empty_test']:.1f} %"] + [f"{f(R[s, k, t]['arc_recall_h'], 4)} / {f(R[s, k, t]['hrnn_recall_h'], 4)}" for t in (0.9, 0.99)]
          + [f"{f(R[s, k, t]['ratio_h'], 2)}, {f(R[s, k, t]['cnt_ratio_h'], 2)}" for t in T] for s in SETS])
tab = []
for s in SETS:
    cs = [R[s, k, t] for k in (1, 2, 4) for t in T]
    qt = [c["ratio_h"] for c in cs if c["ratio_h"] == c["ratio_h"]]; qc = [c["cnt_ratio_h"] for c in cs if c["cnt_ratio_h"] == c["cnt_ratio_h"]]
    q0 = [c["cnt_ratio"] for c in cs if c["cnt_ratio"] == c["cnt_ratio"]]
    tab.append([NAME[s], f"{sum(x >= 1 for x in qt)} of {len(qt)}", f(med(qt), 2), f"{sum(x >= 1 for x in qc)} of {len(qc)}", f(med(qc), 2), f"{sum(x >= 1 for x in q0)} of {len(q0)}", f(med(q0), 2)])
S.md(L, ["set (k = 1, 2, 4)", "HRNN's conv., time: Arc at least as fast", "median", "HRNN's conv., count: Arc at most as many", "median", "our conv., count", "median"], tab)
# anchor: k = 8 here against k = 10 of the paper's timed cells (n2f, table decode, other node)
kp = {(r["set"], int(r["k"]), float(r["target"])): r for r in csv.DictReader(open(S.ROOT / "rankdomain" / "out" / "n2_kprofile_ft.csv"))}
L += ["## Anchor: k = 8 of these jobs against k = 10 of the paper's cells (`rankdomain/out/n2_kprofile_ft.csv`; code filter with the table decode, other node)", ""]
S.md(L, ["set"] + [f"{t}: Arc ms k8 / k10, HRNN ms k8 / k10, ratio k8 / k10" for t in T],
     [[NAME[s]] + [(lambda a, b: f"{f(a['arc_ms'])} / {f(float(b['arc_ms']))}, {f(a['hrnn_ms'])} / {f(float(b['fast_ms']))}, {f(a['ratio'], 2)} / {f(float(b['fast_ratio']), 2)}")(R[s, 8, t], kp[s, 10, t])
                   for t in T] for s in SETS])
L += ["## check_timing.py", ""] + [f"- {NAME[s]}: " + "; ".join(x[:160] for x in info[s]["check"]) for s in SETS] + [""]
(OUT / "readout.md").write_text("\n".join(L), encoding="utf-8")
sys.stdout.reconfigure(encoding="utf-8"); print("\n".join(L)); print(f"wrote {OUT / 'readout.md'} and cells.csv ({len(rows)} rows)")
