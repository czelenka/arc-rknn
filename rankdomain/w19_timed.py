# Timed readout: Arc with one configuration per recall target at
# every tuned k, timed next to Arc's per-k cell and HRNN's fastest cell in one job per set.
#   python rankdomain/w19_timed.py [set ..]    results/w19o_<set>/out/o -> rankdomain/out/w19/onecfg_timed.{md,csv}
#   python rankdomain/w19_timed.py --job sift=w19o_sift_r2b --name onecfg_timed_sift_r2b
#       reads the named job for that set (a rerun) and writes rankdomain/out/w19/<name>.{md,csv}; the default output keeps the first jobs
# Jobs w19o_<set> (rankdomain/jobs/n2f_decode.sh, cells rankdomain/jobs/w19/o_<set>, map.csv there; rankdomain/jobs/w19_cells.py).
# Conventions as stage1_table.py: Arc ms = mean over the test queries of the best of 3 rounds; HRNN ms = median over 3 passes, warm-up dropped;
# recall macro over the test queries with a non-empty answer. Speed-up = HRNN ms / Arc ms. Interval: 2,000 paired multinomial resamples of the
# test queries (seed and offsets of n2f_bootstrap.py), both cells fixed (no re-selection: the one configuration is the object), 95 % percentile
# interval; p_reach = share of resamples in which the cell's recall reaches the target.
import sys, csv, pathlib, statistics
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import stage1_table as S
import p4_bootstrap as PB
import n2f_bootstrap as NB

ROOT = S.ROOT; RES = ROOT / "results"; OUT = ROOT / "rankdomain/out/w19"; CELLD = ROOT / "rankdomain/jobs/w19"; NAN = float("nan")
SETS = ["sift", "gist", "t2i", "msong", "dbpedia", "msmarco"]
JOB = {}   # set -> job (--job), default w19o_<set>
med = statistics.median


def host(D):
    n = D / "node.txt"
    return next((l for l in n.read_text().splitlines()[::-1] if l.strip() and ":" not in l), "?") if n.exists() else "?"


def checks(D):
    c = (D / "check.txt").read_text().splitlines()
    return next((l for l in c if l.startswith("FAILED")), "all checks pass")


def boot(W, nq, a, h, t):
    """fixed-cell paired bootstrap: draws of HRNN ms / Arc ms, share of resamples in which a and h reach the target"""
    den = W @ a["q_ok"]; ams = (W @ a["q_ms"]) / nq; hms = np.median((W @ h["q_ms"]) / nq, axis=1)
    return hms / ams, float(np.mean((W @ a["q_rec"]) / den >= t)), float(np.mean((W @ h["q_rec"]) / den >= t))


def one(s):
    D = RES / JOB.get(s, f"w19o_{s}") / "out" / "o"
    M = list(csv.DictReader(open(CELLD / f"o_{s}/o/map.csv")))
    ac, nq, _ = NB.arc_cells(D, "_ft"); A = {(c["k"], c["cfg"]): c for c in ac}
    H = {}
    for p in D.glob("hrnn_time_K*.csv"):
        if "_cells" in p.name: continue
        K = int(p.stem.split("_K")[1])
        for c in PB.hrnn_records(D, K, K < 500, nq): H[(c["k"], c["cfg"])] = c
    W = NB.draw_weights(nq, NB.OFF[s]); rows = []
    for m in M:
        k, t = int(m["k"]), float(m["target"]); o = A[(k, m["one_cell"])]; a = A[(k, m["arc_cell"])]; h = H[(k, m["hrnn_cell"])]
        assert (o["q_ok"] == h["q_ok"]).all() and (a["q_ok"] == h["q_ok"]).all(), (s, k, t)
        r, po, ph = boot(W, nq, o, h, t); lo, hi = PB.ci(r)
        rt, pa, _ = boot(W, nq, a, h, t); tlo, thi = PB.ci(rt)
        rc = boot(W, nq, a, dict(o, q_ms=o["q_ms"][:, None]), t)[0]; clo, chi = PB.ci(rc)   # one ms / tuned ms
        n2f = float(m["n2f_ratio"]); nd = float(m["ndc_ratio_tune"])
        rows.append(dict(set=s, k=k, target=t, one_cell=m["one_cell"], arc_cell=m["arc_cell"], hrnn_cell=m["hrnn_cell"], same_cell=int(m["one_cell"] == m["arc_cell"]),
                         one_ms=o["ms"], tuned_ms=a["ms"], hrnn_ms=h["ms"], one_recall=o["recall"], tuned_recall=a["recall"], hrnn_recall=h["recall"],
                         one_reached=int(o["recall"] >= t), tuned_reached=int(a["recall"] >= t), hrnn_reached=int(h["recall"] >= t),
                         one_p_reach=po, tuned_p_reach=pa, hrnn_p_reach=ph, one_ndc=o["ndc"], tuned_ndc=a["ndc"],
                         speedup_one=h["ms"] / o["ms"], lo=lo, hi=hi, side=PB.side(lo, hi), speedup_tuned=h["ms"] / a["ms"], tuned_lo=tlo, tuned_hi=thi,
                         tuned_side=PB.side(tlo, thi), cost_ms=o["ms"] / a["ms"], cost_lo=clo, cost_hi=chi, cost_ndc_test=o["ndc"] / a["ndc"], cost_ndc_tune=nd,
                         n2f_ratio=n2f, predicted=n2f / nd, n2f_arc_ms=float(m["n2f_arc_ms"]), n2f_hrnn_ms=float(m["n2f_hrnn_ms"])))
    return D, rows


def cnt(rows, key, sidek=None):
    r = [x[key] for x in rows]
    s = f"{sum(v > 1 for v in r)} of {len(r)}, median {med(r):.2f}, range {min(r):.2f} to {max(r):.2f}"
    if sidek:
        c = [x[sidek] for x in rows]; s += f"; intervals {c.count('above')} above 1, {c.count('below')} below, {c.count('straddles')} contain 1"
    return s


def main(sets, name="onecfg_timed"):
    f = S.f; rows, L, per = [], [], []
    for s in sets:
        D, R = one(s); rows += R
        anc_a = med([x["tuned_ms"] / x["n2f_arc_ms"] for x in R]); anc_h = med([x["hrnn_ms"] / x["n2f_hrnn_ms"] for x in R])
        miss = [x for x in R if not x["one_reached"]]
        per += [f"## {s} ({JOB.get(s, 'w19o_' + s)}, {host(D)}; {checks(D)})", "",
                f"One configuration against HRNN: faster in {cnt(R, 'speedup_one', 'side')}. Tuned per k, same job: {cnt(R, 'speedup_tuned', 'tuned_side')}. "
                f"Tuned per k, n2f (paper): {cnt(R, 'n2f_ratio')}. Predicted from the counts: {cnt(R, 'predicted')}.", "",
                f"Time of one configuration over tuned per k: median {med([x['cost_ms'] for x in R]):.3f}, largest {max(x['cost_ms'] for x in R):.2f} "
                f"(distance computations on the test queries: median {med([x['cost_ndc_test'] for x in R]):.3f}, largest {max(x['cost_ndc_test'] for x in R):.2f}; "
                f"same cell in {sum(x['same_cell'] for x in R)} of {len(R)}). Recall on the test queries: one configuration reaches the target in "
                f"{sum(x['one_reached'] for x in R)} of {len(R)}, tuned in {sum(x['tuned_reached'] for x in R)}, HRNN in {sum(x['hrnn_reached'] for x in R)}"
                + ("; one misses " + ", ".join(f"k {x['k']} / {x['target']} by {x['target'] - x['one_recall']:.4f}" for x in miss) if miss else "") + ". "
                f"Anchor against n2f: Arc tuned ms new / old median {anc_a:.3f}, HRNN {anc_h:.3f}.", "",
                "| k | target | one: cell | ms | recall | tuned: cell | ms | recall | HRNN cell | ms | recall | speed-up one (95 %) | speed-up tuned (95 %) | n2f | predicted | "
                "one / tuned ms (95 %) | ndc test | ndc tune |", "|" + "---|" * 18]
        b = lambda v, ok: f(v, 4) if ok else f"**{f(v, 4)}**"
        for x in R:
            per.append(f"| {x['k']} | {x['target']} | {x['one_cell']} | {f(x['one_ms'])} | {b(x['one_recall'], x['one_reached'])} | "
                       f"{'same' if x['same_cell'] else x['arc_cell']} | {f(x['tuned_ms'])} | {b(x['tuned_recall'], x['tuned_reached'])} | {x['hrnn_cell']} | {f(x['hrnn_ms'])} | "
                       f"{b(x['hrnn_recall'], x['hrnn_reached'])} | {f(x['speedup_one'], 2)} ({f(x['lo'], 2)}-{f(x['hi'], 2)}) | "
                       f"{f(x['speedup_tuned'], 2)} ({f(x['tuned_lo'], 2)}-{f(x['tuned_hi'], 2)}) | {f(x['n2f_ratio'], 2)} | {f(x['predicted'], 2)} | "
                       f"{f(x['cost_ms'], 2)} ({f(x['cost_lo'], 2)}-{f(x['cost_hi'], 2)}) | {f(x['cost_ndc_test'], 2)} | {f(x['cost_ndc_tune'], 2)} |")
        per.append("")
    five = [x for x in rows if x["set"] != "msmarco"]
    L = ["# One Arc configuration per recall target at every tuned k, timed (W-19, D25)", "",
         "Source `rankdomain/w19_timed.py`; jobs " + ", ".join(JOB.get(s, f"w19o_{s}") for s in sets) + " (rankdomain/jobs/n2f_decode.sh group o, cells rankdomain/jobs/w19/o_<set>): per tuned k (10, 50, 100, 256) and "
         "target, Arc with the one configuration of the target (rankdomain/out/w19/onecfg.csv, chosen on the tuning queries), Arc's cell tuned per k and HRNN's fastest "
         "index and cell (both from n2f, re-timed), all in one job on one node, test queries. Speed-up = HRNN ms / Arc ms; interval from 2,000 paired resamples "
         "of the test queries with both cells fixed. `n2f`: speed-up of the tuned cells in the n2f jobs (the paper's numbers, fastest index). `predicted`: n2f "
         "speed-up divided by the ratio of distance computations one / tuned on the tuning queries. Bold recall: target missed on the test queries.", "",
         "## Summary", "",
         "| set | one faster than HRNN | median | range | intervals above / below / contain 1 | tuned, same job | median | n2f (paper) | median | one / tuned ms: median | largest | "
         "one reaches the target | tuned |", "|" + "---|" * 13]
    for s in sets + (["five sets", "all"] if len(sets) == 6 else []):
        R = five if s == "five sets" else rows if s == "all" else [x for x in rows if x["set"] == s]
        v = [x["speedup_one"] for x in R]; c = [x["side"] for x in R]; tv = [x["speedup_tuned"] for x in R]; nv = [x["n2f_ratio"] for x in R]; cm = [x["cost_ms"] for x in R]
        L.append(f"| {s} | {sum(q > 1 for q in v)} of {len(v)} | {med(v):.2f} | {min(v):.2f}-{max(v):.2f} | {c.count('above')} / {c.count('below')} / {c.count('straddles')} | "
                 f"{sum(q > 1 for q in tv)} | {med(tv):.2f} | {sum(q > 1 for q in nv)} | {med(nv):.2f} | {med(cm):.3f} | {max(cm):.2f} | "
                 f"{sum(x['one_reached'] for x in R)} of {len(R)} | {sum(x['tuned_reached'] for x in R)} |")
    L += [""] + per
    OUT.mkdir(parents=True, exist_ok=True); (OUT / f"{name}.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    with open(OUT / f"{name}.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)
    print("\n".join(L[:6 + len(sets) + 4])); print(f"wrote {OUT / name}.md, .csv ({len(rows)} rows)")
    print("record deviations:", {k: max(v for n, v in PB.CHK if n == k) for k in dict.fromkeys(n for n, _ in PB.CHK)})


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); a = sys.argv[1:]; name = "onecfg_timed"
    while a and a[0] in ("--job", "--name"):
        if a[0] == "--job": JOB.update([a[1].split("=", 1)])
        else: name = a[1]
        a = a[2:]
    main(a or SETS, name)
