# Readout of job a4od_msmarco (MSMARCO analysis, measured counterfactual): MSMARCO with queries from documents outside the base
# (rankdomain/a4_outdoc_prep.py, same_node_job.sh QSUF=_od) against the job s1_msmarco (queries whose sibling segments
# are in the base). Per (k, target): speed ratio of the fastest cells with 95 % paired-bootstrap interval, against HRNN's fastest
# timed index and against HRNN's matched index (built and served with K = 256), split into count ratio x cost ratio (n2_kprofile.run_job, unchanged), and the
# per-phase work of both sides at those cells (arc ph_ndc / ph_mem, HRNN ndc_nav / candidates of the job's count csv).
#   python -I rankdomain/a4od_table.py   -> rankdomain/out/a4od_table.{md,csv}
#   ... a4od_table.py a4odf_msmarco a4odf_table   -> the out-of-document job given, written to rankdomain/out/a4odf_table.{md,csv}
import sys, csv, json, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import n2_kprofile as N, p4_memory as PM, stage1_table as S

OUT = PM.OUT
OD, NAME = (sys.argv[1], sys.argv[2]) if len(sys.argv) > 2 else ("a4od_msmarco", "a4od_table")
JOBS = [("msmarco (Stage-1 queries)", "s1_msmarco", 3), ("msmarco (out-of-document queries)", OD, 200)]


def phases(job, rows):
    D = PM.RES / job / "out"; js = json.load(open(next(D.glob("arc_cpp_*_arc_kref100_dec.json")))); hc = {}
    for r in rows:
        if not r["arc_cfg"] or not r["fast_cfg"]: continue
        key, g = r["arc_cfg"].rsplit(" g", 1); k = str(r["k"])
        o = js["runs"][k][next(x for x in js["runs"][k] if x.endswith(key))][g]
        K, ef, th, m = [int(x.lstrip("Kefthm")) for x in r["fast_cfg"].split()]
        if K not in hc:
            hc[K] = {(int(c["k"]), int(c["ef"]), int(c["theta"]), int(c["m"])): c for c in csv.DictReader(open(D / f"hrnn_count_K{K}.csv")) if c["count_mode"] == "1"}
        h = hc[K][(r["k"], ef, th, m)]; tr = js["env"]["truth"][k]["mean"]
        r.update(arc_ph=o["ph_ndc"], arc_mem=o["ph_mem"], hrnn_nav=float(h["ndc_nav"]), hrnn_cand=float(h["candidates"]),
                 hrnn_yield=float(h["macro_recall"]) * tr / max(float(h["candidates"]), 1), truth=tr)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    allr = []
    for label, job, off in JOBS:
        rows = N.run_job(label, job, off); phases(job, rows); allr += rows
    g = N.g
    L = ["# A4 measured counterfactual: MSMARCO queries with and without same-document segments in the base", "",
         "Source `rankdomain/a4od_table.py`; jobs s1_msmarco (Stage 1) and a4od_msmarco (queries `rankdomain/a4_outdoc_prep.py`, same base, "
         "indexes, lists and settings, KREF 100, compact tier). Ratio = HRNN ms / arc ms of the fastest cells reaching the target (test half), "
         "'fast' against HRNN's fastest timed index, 'dp6' against the DP-6 reference; 95 % paired bootstrap as n2_kprofile.py. "
         "count = HRNN ndc / arc ndc, cost = HRNN ns per ndc / arc ns per ndc. Arc phases: beam / lists / continuation evaluations "
         "(members found); HRNN: navigation / candidates (yield = members / candidates).", ""]
    for t in N.T:
        L += [f"## Target {t}", ""]
        S.md(L, ["queries", "k", "mean answer", "fast ratio (95 %)", "dp6 ratio (95 %)", "count x cost", "arc phases (members)", "HRNN cell", "HRNN nav / cand (yield)"],
             [[r["set"], r["k"], g(r.get("truth", float("nan")), 1), f"{g(r['fast_ratio'])} ({g(r['fast_lo'])}-{g(r['fast_hi'])})",
               f"{g(r['dp6_ratio'])} ({g(r['dp6_lo'])}-{g(r['dp6_hi'])})", f"{g(r.get('count_ratio', ''))} x {g(r.get('cost_ratio', ''))}",
               (f"{r['arc_ph'][0]:.0f} / {r['arc_ph'][1]:.0f} / {r['arc_ph'][2]:.0f} ({r['arc_mem'][0]:.0f} / {r['arc_mem'][1]:.0f} / {r['arc_mem'][2]:.0f})" if "arc_ph" in r else "-"),
               r["fast_cfg"] or "none", (f"{r['hrnn_nav']:.0f} / {r['hrnn_cand']:.0f} ({r['hrnn_yield']:.3f})" if "hrnn_nav" in r else "-")]
              for r in sorted((r for r in allr if r["target"] == t), key=lambda r: (r["k"], r["job"]))])
    L += ["## DP-6 cells (k 10 / 50 / 100 / 256 x 0.9-0.99): cells where the arc reaches the target, cells at least as fast, median ratio, 95 % sides", ""]
    rows = []
    for label, job, _ in JOBS:
        for rule in ("fast", "dp6"):
            R = [r for r in allr if r["job"] == job]; ok = [r for r in R if r[f"{rule}_ratio"] == r[f"{rule}_ratio"]]
            v = sorted(r[f"{rule}_ratio"] for r in ok); sd = [r[f"{rule}_side"] for r in ok]
            rows.append([label, rule, f"{len(ok)} / {len(R)}", f"{sum(x >= 1 for x in v)} / {len(ok)}", g(v[len(v) // 2] if v else float('nan')),
                         f"{sd.count('above')} / {sd.count('below')} / {len(sd) - sd.count('above') - sd.count('below')}"])
    S.md(L, ["queries", "HRNN comparator", "arc reaches target", "ratio >= 1", "median", "95 % above / below / straddle (reached cells)"], rows)
    keys = list(dict.fromkeys(k for r in allr for k in r if k not in ("arc_ph", "arc_mem")))
    with open(OUT / f"{NAME}.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, keys, extrasaction="ignore"); w.writeheader(); w.writerows(allr)
    (OUT / f"{NAME}.md").write_text("\n".join(L), encoding="utf-8"); print("\n".join(L))


if __name__ == "__main__":
    main()
