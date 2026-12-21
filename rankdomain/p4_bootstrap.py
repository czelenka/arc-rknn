# Paired bootstrap intervals over the test queries for every cell (k in {10, 50, 100, 256} x recall targets 0.9 / 0.95 / 0.98 / 0.99).
#   python -I rankdomain/p4_bootstrap.py   -> rankdomain/out/p4_bootstrap.{md,csv}
# Per-query records: arc `arc_cpp_*_pq.bin` (16 B: f32 ms of the best round, u32 ndc, f32 recall (-1: empty truth), u32 returned; cells in the
# json's `selected` order per k, arc_search.cpp 1218 and 1529-1540); HRNN `hrnn_time_K<K>_pqc.bin` (48 B per-query records, one block of nq per row
# of hrnn_time_K<K>.csv, i.e. per cell and pass, f32 ms per query; hrnn_search.cpp 118, 528-536). One multinomial resample of the query
# indices is applied to both methods (paired); 2,000 resamples, fixed seed. Statistics per resample, mirroring stage1_table.py:
#   arc cell ms = mean of the resampled per-query best-round ms; HRNN cell ms = fastest of its resampled pass means (S.HSTAT / S.HRED);
#   macro recall = mean over resampled queries with a non-empty truth.
# Three intervals per cell: F = the readout's fixed cell pair (chosen on the full test half); S = cells re-selected in every resample
# (fastest arc cell with resampled recall >= target; HRNN reference by the matched-index rule on resampled recalls); I = S's reference K with the
# ratio at equal recall on the resampled Pareto fronts (stage1_table.ms_at).
import sys, csv, json, statistics, pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import stage1_table as S
import p4_memory as PM

B, SEED = 2000, 20261013
DP6_T = [0.9, 0.95, 0.98, 0.99]
JOBS = [("sift", "s1_sift", ["compact"]), ("gist", "s1_gistm", ["compact"]), ("t2i", "s1_t2i", ["compact"]), ("msmarco", "s1_msmarco", ["compact"]),
        ("msong", "p21_msong", ["compact", "list"]), ("dbpedia", "p21_dbpedia", ["compact", "list"]),
        ("msmarco (p21 node)", "p21_msmarco_list2", ["compact", "list"]), ("sift10m", "p23_sift10m_hm", ["compact"])]
PQ = np.dtype([("ms", "<f4"), ("ndc", "<u4"), ("rec", "<f4"), ("ret", "<u4")])
CHK = []   # largest deviations of the record means from the readout values


def arc_records(D, tier):
    """timed arc cells of one tier with their per-query ms / recall from _pq.bin; checked against the json's ms_mean and macro_recall"""
    sfx = "" if tier == "compact" else "_" + tier
    A = S.load_arc(D, 100, 100, sfx); js = A["js"]; nq = js["env"]["nq"]
    pq = np.fromfile(A["f"].with_name(A["f"].stem + "_pq.bin"), PQ)
    blocks, i = {}, 0
    for k, lst in js["selected"].items():
        for e in lst:
            key, g = e.rsplit("|", 1); blocks[(int(k), key, str(int(float(g))))] = pq[i * nq:(i + 1) * nq]; i += 1
    assert i * nq == len(pq), (D, tier, i, len(pq))
    cells = []
    for c in A["cells"]:
        if c["tier"] != tier: continue
        r = blocks.get((c["k"], c["key"], str(int(float(c["knob"])))))
        if r is None: continue
        rec = r["rec"].astype(np.float64); ok = rec >= 0
        CHK.append(("arc ms", abs(r["ms"].astype(np.float64).mean() / c["ms"] - 1))); CHK.append(("arc recall", abs(rec[ok].mean() - c["recall"])))
        cells.append(dict(c, q_ms=r["ms"].astype(np.float64), q_rec=np.where(ok, rec, 0.0), q_ok=ok))
    return cells, nq


def hrnn_records(D, K, served, nq):
    """HRNN timed cells at K: per pass per-query ms, per-query recall (identical over passes), the readout's warm-up drop"""
    rows = list(csv.DictReader(open(D / f"hrnn_time_K{K}.csv"))); crow = list(csv.DictReader(open(D / f"hrnn_time_K{K}_cells.csv")))
    pqc = np.memmap(D / f"hrnn_time_K{K}_pqc.bin", S.PQC, "r")
    seen, grp = set(), {}
    for i, r in enumerate(rows):
        if r["pass"] not in seen: seen.add(r["pass"]); continue
        assert int(crow[i]["cell"]) == i and int(r["nq"]) == nq
        grp.setdefault((int(r["k"]), int(r["ef"]), int(r["theta"]), int(r["m"])), []).append((i, float(r["ms_mean"]), float(r["macro_recall"])))
    cells = []
    for (k, ef, th, m), lst in grp.items():
        recs = [pqc[i * nq:(i + 1) * nq] for i, _, _ in lst]
        assert all((x["cell"] == i).all() for x, (i, _, _) in zip(recs, lst))
        rec = recs[0]["rec"].astype(np.float64); ok = rec >= 0
        CHK.append(("hrnn recall across passes", max(float(np.abs(x["rec"].astype(np.float64) - rec).max()) for x in recs)))
        for x, (_, msm, _) in zip(recs, lst): CHK.append(("hrnn pass ms", abs(x["ms"].astype(np.float64).mean() / msm - 1)))
        CHK.append(("hrnn recall", abs(rec[ok].mean() - lst[0][2])))
        cells.append(dict(K=K, served=served, k=k, cfg=f"K{K} ef{ef} th{th} m{m}", ms=S.HSTAT([x[1] for x in lst]), recall=lst[0][2],
                          q_ms=np.stack([x["ms"].astype(np.float64) for x in recs], 1), q_rec=np.where(ok, rec, 0.0), q_ok=ok))
    return cells


def front_ms(rec, ms, t):
    """stage1_table.ms_at on arrays: ms at recall t on the Pareto front (sorted by ms, then -recall; strictly rising recall)"""
    o = np.lexsort((-rec, ms)); r, m = rec[o], ms[o]
    keep = r > np.maximum.accumulate(np.concatenate(([-1.0], r[:-1])))
    r, m = r[keep], m[keep]
    if not len(r) or r[-1] < t: return None
    j = int(np.argmax(r >= t))
    if j == 0: return float(m[0])
    return float(m[j - 1] + (t - r[j - 1]) / (r[j] - r[j - 1]) * (m[j] - m[j - 1]))


def ci(x):
    x = np.sort(x); return float(x[int(0.025 * len(x))]), float(x[int(np.ceil(0.975 * len(x))) - 1])


def side(lo, hi):
    return "above" if lo > 1 else "below" if hi < 1 else "straddles"


def f(x, n=3):
    return "-" if x is None or x != x else ("inf" if x == float("inf") else f"{x:.{n}f}")


def run_job(label, job, tiers, rng_seed):
    D = PM.RES / job / "out"; env = S.load_env(D)
    HK = [int(x) for x in env.get("HRNN_K", "50,100,256,500").split(",")]; sv = env.get("HRNN_SERVE", "1"); serve = sv in ("1", "2")
    KS = [int(x) for x in env.get("KS_TIMED", "10,50,100,256").split(",")]
    T = [t for t in [float(x) for x in env.get("TARGETS", "0.9").split(",")] if t in DP6_T]
    arcs = {t: arc_records(D, t) for t in tiers}; nq = arcs[tiers[0]][1]
    H = {K: hrnn_records(D, K, serve and (K < 500 or sv == "2"), nq) for K in HK if (D / f"hrnn_time_K{K}.csv").exists()}
    rng = np.random.default_rng(rng_seed)
    Wc = rng.multinomial(nq, np.full(nq, 1.0 / nq), size=B).astype(np.float64)   # paired: one draw per job, used for every k, tier and method
    out = []
    for k in KS:
        hc = [c for K in H for c in H[K] if c["k"] == k]
        ok = hc[0]["q_ok"]
        for c in hc: assert (c["q_ok"] == ok).all()
        den = Wc @ ok
        hrec = (Wc @ np.stack([c["q_rec"] for c in hc], 1)) / den[:, None]                         # B x cells
        hms = np.stack([S.HRED((Wc @ c["q_ms"]) / nq, axis=1) for c in hc], 1)                     # B x cells, reduced over passes (S.HRED)
        hK = np.array([c["K"] for c in hc]); hsv = np.array([c["served"] for c in hc])
        for tier in tiers:
            ac = [c for c in arcs[tier][0] if c["k"] == k]
            for c in ac: assert (c["q_ok"] == ok).all(), "truth of arc and HRNN records differ"
            arec = (Wc @ np.stack([c["q_rec"] for c in ac], 1)) / den[:, None]; ams = (Wc @ np.stack([c["q_ms"] for c in ac], 1)) / nq
            for t in T:
                # F: the readout's pair on the full test half
                a0 = S.best(ac, t); h0 = S.hrnn_ref({K: dict(served=H[K][0]["served"] if H[K] else False, cells=H[K]) for K in H}, k, t)
                ia = ac.index(a0) if a0 else None; ih = hc.index(h0) if h0 else None
                rF = hms[:, ih] / ams[:, ia] if ia is not None and ih is not None else None
                # S: re-selection in every resample
                aS = np.where(arec >= t, ams, np.inf).min(1)
                hS = np.full(B, np.inf); refK = np.zeros(B, int)
                order = [K for K in sorted(H) if H[K] and H[K][0]["served"] and K >= 256] + [K for K in sorted(H) if H[K] and not H[K][0]["served"]]
                for K in order:
                    m = (hK == K)
                    v = np.where((hrec[:, m] >= t), hms[:, m], np.inf).min(1)
                    take = np.isinf(hS) & np.isfinite(v); hS[take] = v[take]; refK[take] = K
                rS = np.where(np.isfinite(aS), hS / np.where(np.isfinite(aS), aS, 1.0), 0.0)
                # I: interpolated ratio on the resampled fronts, HRNN on the resampled reference K
                rI = np.zeros(B)
                for b in range(B):
                    am = front_ms(arec[b], ams[b], t)
                    if am is None: rI[b] = 0.0; continue
                    if refK[b] == 0: rI[b] = np.inf; continue
                    m = hK == refK[b]; hm = front_ms(hrec[b, m], hms[b, m], t); rI[b] = hm / am
                pt_ri = (S.ms_at([c for c in H[h0["K"]] if c["k"] == k], t) / S.ms_at(ac, t)) if a0 and h0 else float("nan")
                row = dict(set=label, job=job, tier=tier, k=k, target=t, nq=nq, arc_cfg=a0["cfg"] if a0 else "", hrnn_cfg=h0["cfg"] if h0 else "",
                           arc_ms=a0["ms"] if a0 else float("nan"), hrnn_ms=h0["ms"] if h0 else float("nan"),
                           ratio=(h0["ms"] / a0["ms"]) if a0 and h0 else float("nan"), ratio_interp=pt_ri)
                if rF is not None:
                    lo, hi = ci(rF); row.update(F_lo=lo, F_hi=hi, F_side=side(lo, hi), F_p_ge1=float(np.mean(rF >= 1)))
                    for nm, rec in (("arc", arec[:, ia]), ("hrnn", hrec[:, ih])):
                        lo, hi = ci(rec); row.update(**{f"{nm}_recall": (a0 if nm == "arc" else h0)["recall"], f"{nm}_rec_lo": lo, f"{nm}_rec_hi": hi,
                                                        f"{nm}_rec_p_below_t": float(np.mean(rec < t))})
                lo, hi = ci(rS); row.update(S_lo=lo, S_hi=hi, S_side=side(lo, hi), S_p_ge1=float(np.mean(rS >= 1)), S_arc_miss=float(np.mean(~np.isfinite(aS))),
                                            S_hrnn_miss=float(np.mean(np.isinf(hS) & np.isfinite(aS))),
                                            S_refK=" ".join(f"{K}:{np.mean(refK == K):.3f}" for K in sorted(set(refK.tolist()))))
                lo, hi = ci(rI); row.update(I_lo=lo, I_hi=hi, I_side=side(lo, hi), I_p_ge1=float(np.mean(rI >= 1)))
                row["_wS"] = rS >= 1; row["_wF"] = rF >= 1 if rF is not None else np.isfinite(aS); row["_wI"] = rI >= 1
                out.append(row)
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rows = []
    for j, (label, job, tiers) in enumerate(JOBS):
        rows += run_job(label, job, tiers, SEED + j); print(f"done {label}", flush=True)
    keys = [k for k in rows[0] if not k.startswith("_")]
    for r in rows:
        for k in keys: r.setdefault(k, "")
    with open(PM.OUT / "p4_bootstrap.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, keys, extrasaction="ignore"); w.writeheader(); w.writerows(rows)
    chk = {}
    for nm, v in CHK: chk[nm] = max(chk.get(nm, 0.0), v)
    L = ["# Bootstrap intervals: speed ratio HRNN ms / arc ms and recall per cell", "",
         f"Methods. Paired bootstrap over the test-half queries, {B:,} resamples, seed {SEED} + job index (numpy default_rng, multinomial counts), "
         "the same resampled query multiset for both methods and for every k, tier and target of a job. Arc per-query records: "
         "`results/<job>/out/arc_cpp_*_arc_kref100_dec{,_list}_pq.bin` (f32 ms of the best of 3 rounds, u32 ndc, f32 recall, u32 returned; record "
         "field of the json, `rskip/third_party/hrnn/src/arc_search.cpp` lines 1218, 1529-1540); HRNN per-query records: `hrnn_time_K<K>_pqc.bin` "
         "(48 B records with f32 ms per query, one block per row of `hrnn_time_K<K>.csv`, i.e. per cell and pass; `hrnn_search.cpp` lines 118, 528-536), "
         "rows matched through `hrnn_time_K<K>_cells.csv`, the first cell of every pass dropped as the readout does. Statistics per resample as in "
         "`rankdomain/stage1_table.py`: arc ms = mean of the per-query best-round ms; HRNN ms = " + ("median over its 3 passes of the pass means" if S.HSTAT is statistics.median else "fastest of its 3 pass means") + "; macro recall "
         "over queries with a non-empty truth. Jobs: s1_sift, s1_gistm, s1_t2i, s1_msmarco, p21_msong, p21_dbpedia (compact and list tiers), "
         "p21_msmarco_list2 (compact and list), p23_sift10m_hm (6 cells); arc graph k_ref 100. Three intervals (2.5 / 97.5 % percentiles): "
         "F = the readout's fixed cell pair (arc fastest cell reaching the target, HRNN matched index), only the timing and recall noise of those two cells; "
         "S = both cells re-selected in every resample by the readout's rules on the resampled recalls and times (arc missing the target = ratio 0, HRNN "
         "reference missing it = ratio inf), so the step sensitivity of the 'fastest cell reaching the target' rule is inside the interval; "
         "I = S's reference K with the ratio at equal recall on the resampled Pareto fronts (the interpolated ratio). 'above' = lower bound > 1, "
         "'below' = upper bound < 1, else 'straddles'. Sanity check of the record reader against the readout values (largest deviation over all cells): "
         + ", ".join(f"{k} {v:.2e}" for k, v in chk.items()) + ".", "",
         "Selection caveat, stated: the cell pair of F and the readout's ratio are chosen on the same test-half queries that the interval resamples "
         "(fastest cell reaching the target on the test half), so F is conditional on that choice and is too narrow where the choice is close; S repeats "
         "the choice in every resample and is the interval to quote. Neither accounts for the timed cells themselves having been picked from the "
         "counting pass on the tuning half, nor for node-to-node or build-to-build variance (build variance: arc times within 3.2 % across builds in 28 of 32 "
         "SIFT cells; MSMARCO re-timed on a second node, the 'msmarco (p21 node)' rows). Pass-to-pass timing noise is inside the HRNN statistic (" + ("median" if S.HSTAT is statistics.median else "fastest") + " of 3 resampled passes); "
         "the arc's per-query best-of-3-rounds is a fixed per-query value.", ""]
    L += ["## Per set and tier: cells whose interval lies above 1 / below 1 / straddles 1", ""]
    summ = []
    for label, job, tiers in JOBS:
        for tier in tiers:
            cs = [r for r in rows if r["set"] == label and r["tier"] == tier]
            cnt = lambda key: "/".join(str(sum(1 for r in cs if r.get(key) == s)) for s in ("above", "below", "straddles"))
            won = lambda key: np.sum(np.stack([r[key] for r in cs], 1), 1)
            wl = {key: ci(won(key).astype(float)) for key in ("_wF", "_wS", "_wI")}
            pt = sum(1 for r in cs if r["arc_ms"] == r["arc_ms"] and (r["hrnn_ms"] != r["hrnn_ms"] or r["ratio"] >= 1))
            arc_margin = sum(1 for r in cs if r.get("arc_rec_lo", "") != "" and r["arc_rec_lo"] < r["target"])
            h_margin = sum(1 for r in cs if r.get("hrnn_rec_lo", "") != "" and r["hrnn_rec_lo"] < r["target"])
            summ.append([label, tier, len(cs), pt, cnt("F_side"), f"{wl['_wF'][0]:.0f}-{wl['_wF'][1]:.0f}", cnt("S_side"), f"{wl['_wS'][0]:.0f}-{wl['_wS'][1]:.0f}",
                         cnt("I_side"), f"{wl['_wI'][0]:.0f}-{wl['_wI'][1]:.0f}", arc_margin, h_margin])
    S.md(L, ["set", "tier", "cells", "cells won (readout)", "F above/below/straddles", "F cells won, 95 %", "S above/below/straddles", "S cells won, 95 %",
             "I above/below/straddles", "I cells won, 95 %", "arc recall CI lower bound < target", "HRNN recall CI lower bound < target"], summ)
    L += ["'cells won, 95 %' = the 2.5-97.5 % range over resamples of the number of cells with ratio >= 1 (arc reaching, HRNN not reaching counts as won). "
          "The recall columns count cells whose 95 % recall interval reaches below the target, i.e. cells where the target is not met with margin "
          "(expected for the fastest cell reaching a target, which sits just above it by construction).", "", "## Cells not above 1 under S (re-selected), with the interval", ""]
    for label, job, tiers in JOBS:
        for tier in tiers:
            cs = [r for r in rows if r["set"] == label and r["tier"] == tier and r["S_side"] != "above"]
            L.append(f"- {label} {tier}: " + ("; ".join(f"k {r['k']} / {r['target']} {r['S_side']} {f(r['S_lo'], 2)}-{f(r['S_hi'], 2)} (readout {f(r['ratio'], 2)}, P(ratio >= 1) {r['S_p_ge1']:.2f})" for r in cs) or "none"))
    L.append("")
    L += ["## Per cell", ""]
    for label, job, tiers in JOBS:
        for tier in tiers:
            cs = [r for r in rows if r["set"] == label and r["tier"] == tier]
            L += [f"### {label}, {tier} tier (job {job}, {cs[0]['nq']} test queries)", ""]
            S.md(L, ["k", "target", "ratio [interp]", "F 95 %", "S 95 % (P ratio >= 1)", "I 95 %", "S ref K shares", "arc recall (95 %)", "HRNN recall (95 %)"],
                 [[r["k"], r["target"], f"{f(r['ratio'], 2)} [{f(r['ratio_interp'], 2)}]",
                   f"{f(r.get('F_lo') or float('nan'), 2)}-{f(r.get('F_hi') or float('nan'), 2)} {r.get('F_side', '')}",
                   f"{f(r['S_lo'], 2)}-{f(r['S_hi'], 2)} {r['S_side']} ({r['S_p_ge1']:.2f})", f"{f(r['I_lo'], 2)}-{f(r['I_hi'], 2)} {r['I_side']}", r["S_refK"],
                   f"{f(r.get('arc_recall') or float('nan'), 4)} ({f(r.get('arc_rec_lo') or float('nan'), 4)}-{f(r.get('arc_rec_hi') or float('nan'), 4)})",
                   f"{f(r.get('hrnn_recall') or float('nan'), 4)} ({f(r.get('hrnn_rec_lo') or float('nan'), 4)}-{f(r.get('hrnn_rec_hi') or float('nan'), 4)})"] for r in cs])
    (PM.OUT / "p4_bootstrap.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L)); print(f"wrote {PM.OUT / 'p4_bootstrap.md'} and .csv ({len(rows)} cells)")


if __name__ == "__main__":
    main()
