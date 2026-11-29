# Paired-bootstrap intervals for the fast-tail-decode (ft) re-time of the compact tier against HRNN, per (k, recall target) cell.
#   python -I rankdomain/n2f_bootstrap.py original    -> acceptance 1: p4_bootstrap.csv byte for byte, n2_kprofile.csv S columns
#   python -I rankdomain/n2f_bootstrap.py ft [--force] [job[@group]=set:k,k[:t,t] ...]   -> rankdomain/out/n2f_boot/<job>.csv,
#                                                                       rankdomain/out/n2f_bootstrap.{csv,md}, acceptance 2 (anchor)
# Statistic: variant S of p4_bootstrap.py / n2_kprofile.py. 2,000 paired multinomial resamples of the test queries (seed PB.SEED + offset of the
# corresponding Stage-1 job: sift 0, gist 1, t2i 2, msmarco 3, msong 4, dbpedia 5, k = 500 jobs sift 100, msmarco 101, gist 102, sift10m 7, so
# the resampled query multiset is the one of p4_bootstrap.csv / n2_kprofile.csv); in every resample each side's fastest timed cell whose resampled
# macro recall reaches the target is chosen; ratio = HRNN ms / arc ms (arc missing the target: 0, HRNN missing it: inf); 95 % interval, side
# above / below / straddles 1, P(ratio >= 1). Two HRNN references: fast = fastest timed HRNN cell of the job at k over every K; dp6 = smallest
# served K >= 256 reaching the target, else the plain K = 500 file (p4_bootstrap.py order).
# ft mode: arc records from the job's arc_cpp_*_arc_kref100_dec_<variant>.json (+ _pq.bin, _cells.csv), HRNN records from the same job's
# hrnn_time_K<K>.csv / _cells.csv / _pqc.bin (K < 500 served, K = 500 plain: --max_k_serve in rankdomain/jobs/n2c_decode.sh). Restriction: re-selection runs
# over the cells timed in the job only (the n2c jobs time the Stage-1 arc cells and HRNN's reference cells, not the whole Stage-1 grid).
import sys, csv, json, math, pathlib, collections
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import stage1_table as S
import p4_memory as PM
import p4_bootstrap as PB
import n2_kprofile as NK

RES, OUT = PM.RES, PM.OUT
BOOT = OUT / "n2f_boot"
T4 = [0.9, 0.95, 0.98, 0.99]
OFF = dict(sift=0, gist=1, t2i=2, msmarco=3, msong=4, dbpedia=5, sift10m=7)
OFF500 = dict(sift=100, msmarco=101, gist=102)
KS4 = [10, 50, 100, 256]
DEFAULT_JOBS = ["n2c2_sift=sift:10,50,100,256", "n2c2_sift500=sift:500", "n2c2_t2i=t2i:10,50,100,256", "n2c2_msmarco=msmarco:10,50,100,256"]
COLS = ["set", "job", "k", "target", "variant", "reference", "arc_cell", "hrnn_cell", "arc_ms", "hrnn_ms", "ratio", "lo", "hi", "side", "p_ge1",
        "arc_recall", "hrnn_recall", "nq", "arc_miss", "hrnn_miss", "refK", "s1_ref_cell", "s1_ratio", "s1_lo", "s1_hi", "note"]
NAN = float("nan")


# ---------------------------------------------------------------- statistic (own implementation of variant S)
def prep(Wc, nq, ac, hc):
    """per-resample macro recall and ms of every cell: arc (B x cells), HRNN (B x cells; ms = median over passes of the resampled pass means)"""
    ok = hc[0]["q_ok"]
    for c in ac + hc: assert (c["q_ok"] == ok).all(), "truth of arc and HRNN records differ"
    den = Wc @ ok
    return dict(hrec=(Wc @ np.stack([c["q_rec"] for c in hc], 1)) / den[:, None],
                hms=np.stack([np.median((Wc @ c["q_ms"]) / nq, axis=1) for c in hc], 1), hK=np.array([c["K"] for c in hc]),
                arec=(Wc @ np.stack([c["q_rec"] for c in ac], 1)) / den[:, None], ams=(Wc @ np.stack([c["q_ms"] for c in ac], 1)) / nq)


def sel(P, t, rule, order):
    """variant S for one target: returns ratio draws, arc-miss share, HRNN-miss share (arc reached), reference-K shares"""
    aS = np.where(P["arec"] >= t, P["ams"], np.inf).min(1)
    hS = np.full(len(aS), np.inf); refK = np.zeros(len(aS), int)
    if rule == "fast":
        hS = np.where(P["hrec"] >= t, P["hms"], np.inf).min(1)
    else:
        for K in order:
            m = P["hK"] == K
            if not m.any(): continue   # index K has no timed cell at this k
            v = np.where(P["hrec"][:, m] >= t, P["hms"][:, m], np.inf).min(1)
            take = np.isinf(hS) & np.isfinite(v); hS[take] = v[take]; refK[take] = K
    r = np.where(np.isfinite(aS), hS / np.where(np.isfinite(aS), aS, 1.0), 0.0)
    return r, float(np.mean(~np.isfinite(aS))), float(np.mean(np.isinf(hS) & np.isfinite(aS))), refK


def dp6_order(H):
    return [K for K in sorted(H) if H[K] and H[K][0]["served"] and K >= 256] + [K for K in sorted(H) if H[K] and not H[K][0]["served"]]


def draw_weights(nq, off):
    return np.random.default_rng(PB.SEED + off).multinomial(nq, np.full(nq, 1.0 / nq), size=PB.B).astype(np.float64)


# ---------------------------------------------------------------- acceptance 1: original mode
def original():
    sys.stdout.reconfigure(encoding="utf-8")
    BOOT.mkdir(exist_ok=True)
    msg = []
    # (a) p4_bootstrap.csv: PB.run_job rows, the full csv written with p4_bootstrap.py's writer; the S columns also recomputed with this file's statistic
    rows = []
    for j, (label, job, tiers) in enumerate(PB.JOBS):
        rows += PB.run_job(label, job, tiers, PB.SEED + j)
    keys = [k for k in rows[0] if not k.startswith("_")]
    for r in rows:
        for k in keys: r.setdefault(k, "")
    with open(BOOT / "original_p4_bootstrap.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, keys, extrasaction="ignore"); w.writeheader(); w.writerows(rows)
    dev = 0.0; n = 0
    for j, (label, job, tiers) in enumerate(PB.JOBS):
        D = RES / job / "out"; env = S.load_env(D)
        HK = [int(x) for x in env.get("HRNN_K", "50,100,256,500").split(",")]; sv = env.get("HRNN_SERVE", "1"); serve = sv in ("1", "2")
        KS = [int(x) for x in env.get("KS_TIMED", "10,50,100,256").split(",")]
        TT = [t for t in [float(x) for x in env.get("TARGETS", "0.9").split(",")] if t in PB.DP6_T]
        arcs = {t: PB.arc_records(D, t) for t in tiers}; nq = arcs[tiers[0]][1]
        H = {K: PB.hrnn_records(D, K, serve and (K < 500 or sv == "2"), nq) for K in HK if (D / f"hrnn_time_K{K}.csv").exists()}
        Wc = draw_weights(nq, j)
        for k in KS:
            hc = [c for K in H for c in H[K] if c["k"] == k]
            for tier in tiers:
                ac = [c for c in arcs[tier][0] if c["k"] == k]; P = prep(Wc, nq, ac, hc)
                for t in TT:
                    r, am, hm, refK = sel(P, t, "dp6", dp6_order(H)); lo, hi = PB.ci(r)
                    src = next(x for x in rows if x["set"] == label and x["tier"] == tier and x["k"] == k and x["target"] == t)
                    mine = (lo, hi, float(np.mean(r >= 1)), am, hm, " ".join(f"{K}:{np.mean(refK == K):.3f}" for K in sorted(set(refK.tolist()))))
                    ref = (src["S_lo"], src["S_hi"], src["S_p_ge1"], src["S_arc_miss"], src["S_hrnn_miss"], src["S_refK"])
                    assert mine == ref, (label, tier, k, t, mine, ref)
                    n += 1
    msg.append(f"p4_bootstrap: {len(rows)} rows rewritten to {BOOT / 'original_p4_bootstrap.csv'}; S columns (lo, hi, P>=1, arc miss, HRNN miss, ref K shares) of {n} rows recomputed with n2f_bootstrap.sel: identical")
    # (b) n2_kprofile.csv dp6 / fast intervals
    kp = {(r["job"], int(r["k"]), float(r["target"])): r for r in csv.DictReader(open(OUT / "n2_kprofile.csv"))}
    n = 0; bad = []
    for label, job, off in NK.JOBS:
        D = RES / job / "out"; env = S.load_env(D)
        HK = [int(x) for x in env.get("HRNN_K", "50,100,256,500").split(",")]; sv = env.get("HRNN_SERVE", "1"); serve = sv in ("1", "2")
        KS = [int(x) for x in env.get("KS_TIMED", "10,50,100,256").split(",")]
        TT = [t for t in [float(x) for x in env.get("TARGETS", "0.9").split(",")] if t in NK.T]
        ac_all, nq = PB.arc_records(D, "compact")
        H = {K: PB.hrnn_records(D, K, serve and (K < 500 or sv == "2"), nq) for K in HK if (D / f"hrnn_time_K{K}.csv").exists()}
        Wc = draw_weights(nq, off)
        for k in KS:
            hc = [c for K in H for c in H[K] if c["k"] == k]; ac = [c for c in ac_all if c["k"] == k]; P = prep(Wc, nq, ac, hc)
            for t in TT:
                row = kp[(job, k, t)]
                for rule in ("dp6", "fast"):
                    r, *_ = sel(P, t, rule, dp6_order(H)); lo, hi = PB.ci(r)
                    n += 1
                    if (lo, hi) != (float(row[f"{rule}_lo"]), float(row[f"{rule}_hi"])): bad.append((job, k, t, rule, lo, hi, row[f"{rule}_lo"], row[f"{rule}_hi"]))
    msg.append(f"n2_kprofile: dp6_lo / dp6_hi / fast_lo / fast_hi of {n} (job, k, target, rule) intervals recomputed: {len(bad)} differences" + ("".join(f"\n  {b}" for b in bad)))
    (BOOT / "original_check.txt").write_text("\n".join(msg) + "\n")
    print("\n".join(msg))


# ---------------------------------------------------------------- ft mode
def arc_cells(D, sfx):
    """timed arc cells of one decode variant (json arc_cpp_*_arc_kref100_dec_<variant>.json) with per-query ms / recall; as PB.arc_records"""
    A = S.load_arc(D, 100, 100, sfx); js = A["js"]; nq = js["env"]["nq"]
    pq = np.fromfile(A["f"].with_name(A["f"].stem + "_pq.bin"), PB.PQ)
    blocks, i = {}, 0   # _pq.bin blocks in the order of _cells.csv (see n2c_table.arc)
    for r in csv.DictReader(open(A["f"].with_name(A["f"].stem + "_cells.csv"))):
        assert int(r["cell"]) == i, (D, sfx, r["cell"], i); blocks[(int(r["k"]), r["key"], str(int(float(r["g"]))))] = pq[i * nq:(i + 1) * nq]; i += 1
    assert i * nq == len(pq), (D, sfx, i, len(pq))
    cells = []
    for c in A["cells"]:
        r = blocks.get((c["k"], c["key"], str(int(float(c["knob"])))))
        if r is None: continue
        assert c["tier"] == "compact", c["cfg"]
        rec = r["rec"].astype(np.float64); ok = rec >= 0
        PB.CHK.append(("arc ms", abs(r["ms"].astype(np.float64).mean() / c["ms"] - 1))); PB.CHK.append(("arc recall", abs(rec[ok].mean() - c["recall"])))
        cells.append(dict(c, q_ms=r["ms"].astype(np.float64), q_rec=np.where(ok, rec, 0.0), q_ok=ok))
    return cells, nq, js["env"].get("fast_tail")


def reftab():
    """(set, k, target) -> n2_kprofile row, with k = 500 rows from the p4m2 jobs; SIFT-10M from the stage-2 csv (matched-index cell only)"""
    t = {}
    for r in csv.DictReader(open(OUT / "n2_kprofile.csv")): t[(r["set"], int(r["k"]), float(r["target"]))] = r
    for r in csv.DictReader(open(OUT / "stage2_p23_sift10m_hm.csv")):
        t[("sift10m", int(r["k"]), float(r["target"]))] = dict(dp6_cfg=r["hrnn_cfg"], fast_cfg="", dp6_ratio=r["ratio"], fast_ratio="", dp6_lo="", dp6_hi="", fast_lo="", fast_hi="")
    return t


def jdir(job):
    """results dir of a job; 'n2f_<set>@<group>' is the group subdir of the n2f layout (rankdomain/jobs/n2f_decode.sh)"""
    j, _, g = job.partition("@")
    return S.n2f_dir(j, g) if g else RES / j / "out"


def run_job(job, label, ks, targets, force):
    """rows of one job; written to BOOT/<job>.csv (skipped when present)"""
    f = BOOT / f"{job}.csv"
    if f.exists() and not force:
        print(f"skip {job} (exists: {f.name})"); return list(csv.DictReader(open(f)))
    D = jdir(job)
    HKs = sorted(int(p.stem.split("_K")[1]) for p in D.glob("hrnn_time_K*.csv") if "_cells" not in p.name)
    variants = [v for v in ("ft", "code") if next(D.glob(f"arc_cpp_*_arc_kref100_dec_{v}.json"), None)]
    assert "ft" in variants, job
    A = {v: arc_cells(D, "_" + v) for v in variants}; nq = A["ft"][1]
    H = {K: PB.hrnn_records(D, K, K < 500, nq) for K in HKs}
    timed = {(c["k"], c["cfg"]) for K in H for c in H[K]}
    ref = reftab(); rows = []
    for kgrp in sorted({k >= 500 for k in ks}):
        kg = [k for k in ks if (k >= 500) == kgrp]
        off = OFF500[label] if kgrp else OFF[label]
        Wc = draw_weights(nq, off)
        for k in kg:
            hc = [c for K in H for c in H[K] if c["k"] == k]
            if not hc: print(f"  {job}: no HRNN cells at k={k}"); continue
            Hd = {K: dict(served=H[K][0]["served"], cells=H[K]) for K in H if H[K]}
            for v in variants:
                ac = [c for c in A[v][0] if c["k"] == k]
                if not ac: print(f"  {job}: no arc {v} cells at k={k}"); continue
                P = prep(Wc, nq, ac, hc)
                for t in targets:
                    a0 = S.best(ac, t)
                    if a0 is None: continue
                    rt = ref.get((label, k, t), {})
                    for rule in ("fast", "dp6"):
                        h0 = S.best(hc, t) if rule == "fast" else S.hrnn_ref(Hd, k, t)
                        row = dict(set=label, job=job, k=k, target=t, variant=v, reference=rule, arc_cell=a0["cfg"], nq=nq, arc_recall=a0["recall"], arc_ms=a0["ms"],
                                   s1_ref_cell=rt.get(f"{rule}_cfg", ""), s1_ratio=rt.get(f"{rule}_ratio", ""), s1_lo=rt.get(f"{rule}_lo", ""), s1_hi=rt.get(f"{rule}_hi", ""))
                        s1cfg = rt.get(f"{rule}_cfg", "")
                        if h0 is None: row["note"] = "no HRNN cell reaches the target in the job"
                        elif rule == "dp6" and s1cfg and (k, s1cfg) not in timed: row["note"] = "no DP-6 cell in job (Stage-1 DP-6 cell not timed)"; h0 = None
                        if h0 is None:
                            row["side"] = "no_cell"; rows.append(row); continue
                        r, am, hm, refK = sel(P, t, rule, dp6_order(H)); lo, hi = PB.ci(r)
                        row.update(hrnn_cell=h0["cfg"], hrnn_ms=h0["ms"], hrnn_recall=h0["recall"], ratio=h0["ms"] / a0["ms"], lo=lo, hi=hi, side=PB.side(lo, hi),
                                   p_ge1=float(np.mean(r >= 1)), arc_miss=am, hrnn_miss=hm,
                                   refK=" ".join(f"{K}:{np.mean(refK == K):.3f}" for K in sorted(set(refK.tolist()))) if rule == "dp6" else "")
                        if s1cfg and s1cfg != h0["cfg"]: row["note"] = f"job's {rule} cell differs from the Stage-1 {rule} cell {s1cfg}"
                        rows.append(row)
    BOOT.mkdir(exist_ok=True)
    for r in rows:
        for k in COLS: r.setdefault(k, "")
    with open(f, "w", newline="") as fh:
        w = csv.DictWriter(fh, COLS); w.writeheader(); w.writerows(rows)
    print(f"{job}: {len(rows)} rows -> {f.name}")
    return list(csv.DictReader(open(f)))


def parse_spec(s):
    job, spec = s.split("=", 1); p = spec.split(":")
    ks = [int(x) for x in p[1].split(",")]; ts = [float(x) for x in p[2].split(",")] if len(p) > 2 else ([0.95, 0.99] if p[0] == "sift10m" else T4)
    return job, p[0], ks, ts


def anchor(rows_by_job):
    """acceptance 2: point ratios (fast reference) of the code and ft variants against rankdomain/out/n2c_table.csv, table ratio"""
    n2c = {(r["job"], int(r["k"]), float(r["fam"]), r["variant"]): float(r["value"]) for r in csv.DictReader(open(OUT / "n2c_table.csv")) if r["table"] == "ratio"}
    L = []; worst = 0.0; n = 0; miss = []
    for job, rows in rows_by_job.items():
        if "@" in job: continue
        for r in rows:
            if r["reference"] != "fast" or r["variant"] not in ("code", "ft") or r["side"] == "no_cell": continue
            key = (job, int(r["k"]), float(r["target"]), r["variant"])
            if key not in n2c: miss.append(key); continue
            d = abs(float(r["ratio"]) / n2c[key] - 1); worst = max(worst, d); n += 1
            if d > 1e-9: L.append(f"MISMATCH {key}: n2f {float(r['ratio'])!r} vs n2c_table {n2c[key]!r}")
        have = {(int(r["k"]), float(r["target"]), r["variant"]) for r in rows if r["reference"] == "fast" and r["side"] != "no_cell"}
        for (j, k, t, v) in n2c:
            if j == job and v in ("code", "ft") and (k, t, v) not in have: L.append(f"n2c_table row without n2f row: {(j, k, t, v)}")
    L.insert(0, f"acceptance 2: {n} (job, k, target, variant) fast-reference point ratios compared with n2c_table.csv (variants code and ft): largest relative deviation {worst:.2e}; "
                f"{len([x for x in L if x.startswith('MISMATCH')])} mismatches; {len(miss)} n2f rows without an n2c_table row")
    # n2f jobs ('job@group'): point ratios of both references against rankdomain/out/n2f_table.csv (rankdomain/n2f_table.py)
    tf = OUT / "n2f_table.csv"
    if tf.exists():
        t2 = {(r["job"] + "@" + r["group"], int(r["k"]), float(r["target"]), r["variant"], r["reference"]): float(r["value"])
              for r in csv.DictReader(open(tf)) if r["table"] == "ratio" and r["metric"] == "ratio"}
        w2 = 0.0; n2 = 0; bad = []
        for job, rows in rows_by_job.items():
            if "@" not in job: continue
            for r in rows:
                if r["variant"] not in ("code", "ft") or r["side"] == "no_cell": continue
                key = (job, int(r["k"]), float(r["target"]), r["variant"], r["reference"])
                if key not in t2: bad.append(key); continue
                d = abs(float(r["ratio"]) / t2[key] - 1); w2 = max(w2, d); n2 += 1
                if d > 1e-9: L.append(f"MISMATCH n2f {key}: bootstrap {float(r['ratio'])!r} vs n2f_table {t2[key]!r}")
        L.insert(1, f"acceptance 3: {n2} (job@group, k, target, variant, reference) point ratios compared with n2f_table.csv: largest relative deviation {w2:.2e}; "
                    f"{len(bad)} bootstrap rows without an n2f_table row" + (f" (first {bad[:3]})" if bad else ""))
    return L


def fmt(x, n=3):
    try: return f"{float(x):.{n}f}"
    except (TypeError, ValueError): return "-"


def write_md(allrows, anc, jobspec, skipped):
    L = ["# N2 fast-tail re-time: bootstrap intervals (W-8)", "",
         "Source `rankdomain/n2f_bootstrap.py` (ft mode), per-job partials in `rankdomain/out/n2f_boot/<job>.csv`, merged `rankdomain/out/n2f_bootstrap.csv`. "
         f"Statistic = variant S of `p4_bootstrap.py`: {PB.B:,} paired multinomial resamples of the test queries (seed {PB.SEED} + offset of the Stage-1 job of the set, so the resampled "
         "query multiset equals the one of `p4_bootstrap.csv` / `n2_kprofile.csv`), both cells re-selected in every resample (each side's fastest timed cell whose resampled macro "
         "recall reaches the target), ratio = HRNN ms / arc ms, 95 % percentile interval; side = above / below / straddles 1. Variant `ft` = arc timed with `--fast_tail 1`, variant "
         "`code` = original decode, same job and node (anchor). References: `fast` = HRNN's fastest timed cell at k over every K of the job; `dp6` = DP-6 reference (served K = 256, "
         "else plain K = 500; at k = 500 the plain file, so fast = dp6). HRNN times are the job's own (3 passes, warm-up dropped, median of the resampled pass means).", "",
         "Restriction. The n2c2 jobs time the Stage-1 arc cells and the Stage-1 reference cells of HRNN, not the whole Stage-1 grid, so the re-selection in a resample runs over the "
         "cells timed in the job. Where a resample would pick a cell that was not timed, a slower timed cell (or none: ratio inf) takes its place; the interval can differ from "
         "one over the full grid (larger HRNN ms in those resamples, so ratios shifted up; or a wider spread). Column `s1_*` in the csv holds the point ratio and interval of the same reference "
         "from the Stage-1 timing (`n2_kprofile.csv`) for comparison; the `code` rows of this file are the like-for-like control.", ""]
    L += ["## Acceptance checks", ""] + [f"- {x}" for x in anc] + [""]
    sd = lambda lo, hi: "above" if lo > 1 else "below" if hi < 1 else "straddles"
    cc = [r for r in allrows if r["variant"] == "code" and r["side"] != "no_cell" and r["s1_lo"] != ""]
    diff = [r for r in cc if sd(float(r["s1_lo"]), float(r["s1_hi"])) != r["side"]]
    L += ["## Control: code variant of the job against the Stage-1 interval of the same reference", "",
          f"Of {len(cc)} cells with a Stage-1 interval, {len(diff)} change side (job code-variant side against Stage-1 side): "
          + ("; ".join(f"{r['set']} k {r['k']} / {r['target']} {r['reference']} {sd(float(r['s1_lo']), float(r['s1_hi']))} -> {r['side']}" for r in diff) or "none")
          + ". Differences come from the other node's timings, the HRNN and arc cells timed once more, and the restriction above.", ""]
    if skipped: L += ["Skipped jobs (not on disk): " + ", ".join(skipped), ""]
    for var in ("ft", "code"):
        vr = [r for r in allrows if r["variant"] == var]
        if not vr: continue
        L += [f"## Variant {var}: cells above / below / straddling 1", ""]
        tb = []
        for (s, ref), _ in sorted({(r["set"], r["reference"]): 1 for r in vr}.items(), key=lambda x: (x[0][0], x[0][1] != "fast")):
            cs = [r for r in vr if r["set"] == s and r["reference"] == ref]
            c = collections.Counter(r["side"] for r in cs)
            tb.append([s, ref, len(cs), c["above"], c["below"], c["straddles"], c["no_cell"], sum(1 for r in cs if r["side"] != "no_cell" and float(r["ratio"]) < 1),
                       sum(1 for r in cs if r["side"] != "no_cell" and float(r["p_ge1"]) < 0.5)])
        S.md(L, ["set", "reference", "cells", "above", "below", "straddles", "no cell", "point ratio < 1", "P(ratio >= 1) < 0.5"], tb)
    L += ["## Cells without a DP-6 HRNN cell in the job (reference `dp6`, side `no_cell`; to come from the n2f jobs)", ""]
    for s in dict.fromkeys(r["set"] for r in allrows):
        nc = sorted({(int(r["k"]), float(r["target"])) for r in allrows if r["set"] == s and r["reference"] == "dp6" and r["side"] == "no_cell" and r["variant"] == "ft"})
        L.append(f"- {s}: {len(nc)} cells" + (": " + ", ".join(f"k {k} / {t}" for k, t in nc) if nc else ""))
    L.append("")
    L += ["## Per cell (ft variant)", ""]
    for s in dict.fromkeys(r["set"] for r in allrows):
        L += [f"### {s}", ""]
        tb = []
        for r in sorted((r for r in allrows if r["set"] == s and r["variant"] == "ft"), key=lambda r: (int(r["k"]), float(r["target"]), r["reference"] != "fast")):
            code = next((x for x in allrows if x["variant"] == "code" and (x["set"], x["k"], x["target"], x["reference"]) == (r["set"], r["k"], r["target"], r["reference"])), None)
            fm = lambda q: f"{fmt(q['ratio'], 2)} ({fmt(q['lo'], 2)}-{fmt(q['hi'], 2)}) {q['side']} P {fmt(q['p_ge1'], 2)}" if q and q["side"] != "no_cell" else "-"
            tb.append([r["k"], r["target"], r["reference"], fm(r), fm(code), f"{fmt(r['s1_ratio'], 2)} ({fmt(r['s1_lo'], 2)}-{fmt(r['s1_hi'], 2)})" if r["s1_ratio"] != "" else "-",
                       r["hrnn_cell"] or "-", fmt(r["arc_ms"], 4), fmt(r["hrnn_ms"], 4)])
        S.md(L, ["k", "target", "ref", "ft ratio (95 %) side P(>=1)", "code ratio (95 %)", "Stage-1 (95 %)", "HRNN cell", "arc ms", "HRNN ms"], tb)
    (OUT / "n2f_bootstrap.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def ft(args):
    sys.stdout.reconfigure(encoding="utf-8")
    force = "--force" in args; specs = [a for a in args if not a.startswith("--")] or DEFAULT_JOBS
    by, skipped, allrows = {}, [], []
    for s in specs:
        job, label, ks, ts = parse_spec(s)
        if not jdir(job).exists(): print(f"skip {job}: not on disk"); skipped.append(job); continue
        by[job] = run_job(job, label, ks, ts, force); allrows += by[job]
    for f in sorted(BOOT.glob("*.csv")):   # merged files hold every job with a partial on disk, not only the ones of this call
        if f.stem.startswith("original_") or f.stem in by: continue
        by[f.stem] = list(csv.DictReader(open(f))); allrows += by[f.stem]
    anc = anchor(by)
    print("\n".join(anc))
    keys = COLS
    with open(OUT / "n2f_bootstrap.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, keys); w.writeheader(); w.writerows(allrows)
    write_md(allrows, anc, specs, skipped)
    print(f"wrote {OUT / 'n2f_bootstrap.csv'} ({len(allrows)} rows) and .md")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "original": original()
    elif len(sys.argv) > 1 and sys.argv[1] == "ft": ft(sys.argv[2:])
    else: sys.exit(__doc__)
