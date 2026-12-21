# Table 5 (rankdomain/paper/tab/speed.tex) recomputed with the same timing statistic for Arc and HRNN.
#   python rankdomain/tab5_stat.py [--noboot]
# run from the repo root. Variants: P = Arc lowest round mean, HRNN median pass, A = median both, B = lowest both
# (the pipeline's rule: the fastest of the three timed repetitions). The pipeline check (asserts against out/n2f_bootstrap.csv) runs on the variant of the
# pipeline's current rule: B, or P under HRNN_STAT=median (stage1_table.HSTAT).
# Cells, selection rules and references as rankdomain/n2f_bootstrap.py (ft mode) + rankdomain/n2f_summary.py (s1 groups, k <= 256).
# Bootstrap for A: Arc per-query ms (one round only in _pq.bin) scaled by median/kept round mean of the cell (approximation).
import sys, csv, re, pathlib, statistics
import numpy as np
ROOT = pathlib.Path(".")
sys.path.insert(0, str(ROOT / "rankdomain"))
import stage1_table as S
import p4_bootstrap as PB
import n2f_bootstrap as NB

BOOT = "--noboot" not in sys.argv
SRC = dict(sift="n2f_sift@s1", gist="n2f_gist@s1", t2i="n2f_t2i@s1", msong="n2f_msong@s1", dbpedia="n2f_dbpedia@s1", msmarco="n2f_msmarco@s1", sift10m="n2f_sift10m@s1")
NAME = dict(sift="SIFT", gist="GIST", t2i="T2I", msong="Msong", dbpedia="DBpedia", msmarco="MSMARCO", sift10m="SIFT-10M")
paper = [r for r in csv.DictReader(open(ROOT / "rankdomain/out/n2f_bootstrap.csv")) if r["variant"] == "ft" and r["side"] != "no_cell" and int(r["k"]) < 500]
STATS = dict(P=(min, statistics.median), A=(statistics.median, statistics.median), B=(min, min))
CUR = "P" if S.HSTAT is statistics.median else "B"   # variant equal to the pipeline's rule


def hrnn_passes(D, K):
    rows = list(csv.DictReader(open(D / f"hrnn_time_K{K}.csv"))); seen, grp = set(), {}
    for r in rows:
        if r["pass"] not in seen: seen.add(r["pass"]); continue
        grp.setdefault((int(r["k"]), f"K{K} ef{r['ef']} th{r['theta']} m{r['m']}"), []).append(float(r["ms_mean"]))
    return grp


res = {}   # (set, k, t, ref, var) -> dict
for s, job in SRC.items():
    D = NB.jdir(job)
    ac_all, nq, _ = NB.arc_cells(D, "_ft")
    HKs = sorted(int(p.stem.split("_K")[1]) for p in D.glob("hrnn_time_K*.csv") if "_cells" not in p.name)
    H = {K: PB.hrnn_records(D, K, K < 500, nq) for K in HKs}
    PP = {}
    for K in HKs: PP.update(hrnn_passes(D, K))
    chk = []
    for c in ac_all:
        rr = c["o"]["rounds_ms"]; chk.append(abs(min(rr) / c["ms"] - 1)); c["rounds"] = rr
    for K in H:
        for c in H[K]:
            p = PP[(c["k"], c["cfg"])]; assert len(p) == 3, (job, c["cfg"], p); chk.append(abs(S.HSTAT(p) / c["ms"] - 1)); c["passes"] = p
    print(f"{job}: {len(ac_all)} arc cells, {sum(len(v) for v in H.values())} HRNN cells; pipeline-stat ({CUR}) check max rel dev {max(chk):.2e}; rounds per arc cell {sorted({len(c['rounds']) for c in ac_all})}")
    rows = [r for r in paper if r["job"] == job]
    ks = sorted({int(r["k"]) for r in rows}); W = NB.draw_weights(nq, NB.OFF[s]) if BOOT else None
    for k in ks:
        for var, (fa, fh) in STATS.items():
            ac = [dict(c, ms=fa(c["rounds"])) for c in ac_all if c["k"] == k]
            Hv = {K: [dict(c, ms=fh(c["passes"])) for c in H[K]] for K in H}
            hc = [c for K in Hv for c in Hv[K] if c["k"] == k]
            Hd = {K: dict(served=Hv[K][0]["served"], cells=Hv[K]) for K in Hv if Hv[K]}
            P = None
            if BOOT:
                Wc = W; ok = hc[0]["q_ok"]; den = Wc @ ok
                hred = np.median if fh is statistics.median else np.min
                P = dict(hrec=(Wc @ np.stack([c["q_rec"] for c in hc], 1)) / den[:, None],
                         hms=np.stack([hred((Wc @ c["q_ms"]) / nq, axis=1) for c in hc], 1), hK=np.array([c["K"] for c in hc]),
                         arec=(Wc @ np.stack([c["q_rec"] for c in ac], 1)) / den[:, None],
                         ams=(Wc @ np.stack([c["q_ms"] * (c["ms"] / min(c["rounds"])) for c in ac], 1)) / nq)
            for r in [r for r in rows if int(r["k"]) == k]:
                t, ref = float(r["target"]), r["reference"]
                a0 = S.best(ac, t); h0 = S.best(hc, t) if ref == "fast" else S.hrnn_ref(Hd, k, t)
                d = dict(ratio=h0["ms"] / a0["ms"], arc=a0["cfg"], hrnn=h0["cfg"])
                if BOOT:
                    rr, *_ = NB.sel(P, t, ref, NB.dp6_order(H)); lo, hi = PB.ci(rr); d["side"] = PB.side(lo, hi)
                res[(s, k, t, ref, var)] = d
                if var == CUR:
                    pr = float(r["ratio"]); assert abs(d["ratio"] / pr - 1) < 1e-12 and d["arc"] == r["arc_cell"] and d["hrnn"] == r["hrnn_cell"], (s, k, t, ref, d, pr)
                    if BOOT: assert d["side"] == r["side"], (s, k, t, ref, d, r["side"], r["lo"], r["hi"])

print(f"\npipeline statistic (variant {CUR}): every point ratio, selected cell and bootstrap side equal to n2f_bootstrap.csv (asserted)\n")
cells = sorted({x[:4] for x in res})
summ = {}
for var in STATS:
    print(f"## variant {var}")
    print("| set | fast: faster | median | CI a/b/s | matched: faster | median | CI a/b/s |")
    for s in SRC:
        line = [NAME[s]]
        for ref in ("fast", "dp6"):
            C = [res[c + (var,)] for c in cells if c[0] == s and c[3] == ref]
            rat = [x["ratio"] for x in C]; won = sum(x >= 1 for x in rat); med = statistics.median(rat)
            summ[(var, s, ref)] = (won, len(rat), med, rat)
            ab = "/".join(str(sum(x.get("side") == y for x in C)) for y in ("above", "below", "straddles")) if BOOT else "-"
            line += [f"{won}/{len(rat)}", f"{med:.4f}", ab]
        print("| " + " | ".join(line) + " |")
    for ref in ("fast", "dp6"):
        five = ["sift", "gist", "t2i", "msong", "dbpedia"]
        w = sum(summ[(var, s, ref)][0] for s in five); n = sum(summ[(var, s, ref)][1] for s in five)
        meds = {s: summ[(var, s, ref)][2] for s in five}
        lo = min(meds, key=meds.get); hi = max(meds, key=meds.get)
        print(f"- totals {ref}, five sets without MSMARCO: at least as fast {w}/{n}; per-set medians {meds[lo]:.3f} ({lo}) to {meds[hi]:.3f} ({hi})")
    print()
print("## per-combination changes against P, the earlier rule (|rel change| > 3 % or crossing 1, or other cell selected)")
mx = {}
for c in cells:
    p = res[c + ("P",)]
    for var in ("A", "B"):
        x = res[c + (var,)]; rel = x["ratio"] / p["ratio"] - 1
        mx[var] = max(mx.get(var, (0, None)), (abs(rel), c))
        cross = (x["ratio"] >= 1) != (p["ratio"] >= 1)
        sel = (x["arc"] != p["arc"]) or (x["hrnn"] != p["hrnn"])
        sd = BOOT and x["side"] != p["side"]
        if abs(rel) > 0.03 or cross or sel or sd:
            print(f"- {var} {NAME[c[0]]} k {c[1]} t {c[2]} {c[3]}: {p['ratio']:.3f} -> {x['ratio']:.3f} ({100 * rel:+.1f} %)" + (" CROSSES 1" if cross else "")
                  + (f" cell changed (arc {p['arc']} -> {x['arc']}; hrnn {p['hrnn']} -> {x['hrnn']})" if sel else "") + (f" side {p['side']} -> {x['side']}" if sd else ""))
for var in ("A", "B"): print(f"largest |relative change| {var}: {100 * mx[var][0]:.2f} % at {mx[var][1]}")
