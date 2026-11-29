# Lift ablation of Table 7 ("no lift" rows) on all six sets. Reads the simulator units of the arms
# raw / plain / arc (sim_search.py topo files; SIFT, GIST, MSMARCO from rankdomain/out/dp0, Msong, T2I, DBpedia from
# rankdomain/out/w16, run by w16_job.sh) and prints, per set, arm and tier, the count ratio arm / arc at k 10, 100, 256 and
# recall 0.95, 0.99, with the highest recall where a target is not reached. Tiers: graph (W = 0, "ARC-0"); compact as dp2
# reads it (best over kpd 100/256 and W 16/32/64; this is what Table 7 holds); compact at the paper's setting kpd 100, W 64.
# Also R / median r and theta_max = min(pi/4, 3.5 median / R) of the decoded radius at kref 256 (code c2m48:64:drop).
#   python rankdomain/w16_lift_table.py --radii    -> rankdomain/out/w16/radius_stats.json (loads the six codes, once)
#   python rankdomain/w16_lift_table.py            -> rankdomain/out/w16/lift_ablation.md, .csv (checks the dp0.json dp2 cells)
import sys, os, json, numpy as np
OUT = "rankdomain/out/w16"
SETS = [("sift", "SIFT", "rankdomain/out/dp0"), ("gist", "GIST", "rankdomain/out/dp0"), ("msmarco_holdout", "MSMARCO", "rankdomain/out/dp0"),
        ("msong_holdout2", "Msong", OUT), ("t2i_holdout2", "T2I", OUT), ("dbpedia_holdout", "DBpedia", OUT)]
KS, TS = (10, 100, 256), (0.95, 0.99)
TIERS = [("graph", "graph tier (ARC-0)", lambda k: [f"graph|kpd0|W0|k{k}"]),
         ("compact", "compact tier, best over kpd 100/256, W 16/32/64 (dp2, Table 7)", lambda k: [f"compact|kpd{kp}|W{W}|k{k}" for kp in (100, 256) for W in (16, 32, 64)]),
         ("compact64", "compact tier, kpd 100, W 64 (ARC-64)", lambda k: [f"compact|kpd100|W64|k{k}"])]


def radii():
    os.environ["SIM_CODE"] = "c2m48:64:drop"; sys.path.insert(0, "rankdomain")
    from sim_graph import radius, code_tag
    res = {}
    for ds, name, _ in SETS:
        fI = f"data/cache/rd_{ds}_knnI256.i32"; n = os.path.getsize(fI) // (4 * 256)
        r = radius(ds, n, [256])[256]; R, med = float(r.max()), float(np.median(r)); q = np.quantile(r, [0.01, 0.25, 0.75, 0.99, 0.999])
        res[ds] = dict(n=n, code=code_tag(ds), R=R, median=med, R_over_median=R / med, theta_max=min(np.pi / 4, 3.5 * med / R),
                       q01=float(q[0]), q25=float(q[1]), q75=float(q[2]), q99=float(q[3]), q999=float(q[4]),
                       frac_below_half_R=float((r < R / 2).mean()), frac_below_quarter_R=float((r < R / 4).mean()))
        print(ds, res[ds], flush=True)
    json.dump(res, open(f"{OUT}/radius_stats.json", "w"), indent=1)


def units(d, ds, arm):
    f = f"{d}/topo_{ds}_{arm}_M16_kref256.json"
    return json.load(open(f)) if os.path.exists(f) else None


def best(J, keys, t):
    c = [J["units"][k]["best"][str(t)]["ndc"] for k in keys if k in J["units"] and J["units"][k]["best"][str(t)]]
    return min(c) if c else None


def maxrec(J, keys): return max((g[2] for k in keys if k in J["units"] for g in J["units"][k]["grid"]), default=None)


def have(J, keys): return J is not None and all(k in J["units"] for k in keys)


def main():
    rs = json.load(open(f"{OUT}/radius_stats.json")) if os.path.exists(f"{OUT}/radius_stats.json") else {}
    dp2 = json.load(open("rankdomain/out/dp0/dp0.json"))["dp2"]
    rows, md = [], ["# Lift ablation on six sets (AG-W16a, 2026-11-12)", "",
        "Simulator counts (`rankdomain/sim_search.py`), tuning queries, HNSW M 16, k_ref 256, code c2m48:64:drop. Arms: `raw` = HNSW over the",
        "original points (\"no lift\"), `plain` = lift [x, sqrt(R^2 - r^2), 0] without the arc, `arc` = the arc lift. Query distances and the",
        "filter are the same in every arm; only the graph differs. Cell = distance computations of the arm / of `arc` at the recall target;",
        "`(0.912)` = the arm does not reach the target, its highest recall in brackets (arc reaches it); `- (a / b)` = neither reaches it,",
        "highest recall of the arm / of arc; `arc- (b)` = the arm reaches it and arc does not (arc's highest recall b).",
        "SIFT, GIST, MSMARCO: existing files in `rankdomain/out/dp0/` (no new run); Msong, T2I, DBpedia: `rankdomain/out/w16/` (`rankdomain/w16_job.sh`).", ""]
    hdr = "| set | arm | " + " | ".join(f"k {k}, {t}" for k in KS for t in TS) + " | median (finite) |"
    for tier, title, keys in TIERS:
        md += [f"## {title}", "", hdr, "|---" * 9 + "|"]
        for ds, name, d in SETS:
            A = units(d, ds, "arc")
            for arm in ("raw", "plain"):
                J = units(d, ds, arm); cells, fin = [], []
                for k in KS:
                    if not (have(A, keys(k)) and have(J, keys(k))): cells += ["n/a", "n/a"]; continue
                    ma, mj = maxrec(A, keys(k)), maxrec(J, keys(k))
                    for t in TS:
                        a, j = best(A, keys(k), t), best(J, keys(k), t)
                        ratio = j / a if a and j else None
                        rows.append((name, arm, tier, k, t, j, a, ratio, mj, ma))
                        if ratio: cells.append(f"{ratio:.2f}"); fin.append(ratio)
                        elif a: cells.append(f"({mj:.4f})")
                        elif j: cells.append(f"arc- ({ma:.4f})")
                        else: cells.append(f"- ({mj:.3f} / {ma:.3f})")
                md.append(f"| {name} | {arm} | " + " | ".join(cells) + f" | {np.median(fin):.3f} ({len(fin)}) |" if fin else f"| {name} | {arm} | " + " | ".join(cells) + " | - |")
                if arm == "raw" and tier in ("graph", "compact") and f"{ds}|{tier}" in dp2:      # the reader reproduces dp0.json
                    ref = dp2[f"{ds}|{tier}"]["cells"]; mine = [r[7] for r in rows if r[:3] == (name, arm, tier)]
                    for x, y, r in zip(ref, mine, [r for r in rows if r[:3] == (name, arm, tier)]):
                        if x is None: assert r[5] is None and r[6] is None, (ds, tier, r)
                        elif x == float("inf"): assert r[5] is None and r[6] is not None, (ds, tier, r)
                        else: assert abs(x - y) < 1e-9, (ds, tier, x, y)
        md.append("")
    md += ["## Highest recall per arm (graph tier | compact tier over kpd 100/256, W 16/32/64), and the code's recall ceiling", "",
           "| set | arm | graph k 10 | k 100 | k 256 | compact k 10 | k 100 | k 256 | ceiling k 10 / 100 / 256 | tuning queries |", "|---" * 10 + "|"]
    for ds, name, d in SETS:
        for arm in ("arc", "raw", "plain"):
            J = units(d, ds, arm)
            if J is None: continue
            f = lambda keys: " | ".join(f"{maxrec(J, keys(k)):.4f}" if have(J, keys(k)) else "n/a" for k in KS)
            c = J["meta"]["ceiling"]
            md.append(f"| {name} | {arm} | {f(TIERS[0][2])} | {f(TIERS[1][2])} | " + " / ".join(f"{c[str(k)]:.4f}" for k in KS if str(k) in c) + f" | {J['meta']['nq']} |")
    md += ["", "## Absolute counts of the arc arm (distance computations per query; `-` = target not reached)", "",
           "| set | tier | " + " | ".join(f"k {k}, {t}" for k in KS for t in TS) + " |", "|---" * 8 + "|"]
    for ds, name, d in SETS:
        A = units(d, ds, "arc")
        if A is None: continue
        for tier, title, keys in TIERS:
            md.append(f"| {name} | {tier} | " + " | ".join((f"{best(A, keys(k), t):,.0f}" if best(A, keys(k), t) else "-") if have(A, keys(k)) else "n/a" for k in KS for t in TS) + " |")
    md += ["", "## Radius spread (decoded r at k_ref 256, code c2m48:64:drop; R = max r)", "",
           "| set | n | R | median r | R / median | theta_max = min(pi/4, 3.5 median / R) | in pi | capped at pi/4 | share r < R/2 | share r < R/4 | r_99% / median | theta in the graph file |",
           "|---" * 12 + "|"]
    for ds, name, d in SETS:
        if ds not in rs: continue
        s = rs[ds]; A = units(d, ds, "arc"); th = A["meta"].get("theta") if A else None
        md.append(f"| {name} | {s['n']:,} | {s['R']:.4g} | {s['median']:.4g} | {s['R_over_median']:.2f} | {s['theta_max']:.4f} | {s['theta_max'] / np.pi:.4f} | "
                  f"{'yes' if s['R_over_median'] <= 3.5 * 4 / np.pi else 'no'} | {s['frac_below_half_R']:.4f} | {s['frac_below_quarter_R']:.4f} | {s['q99'] / s['median']:.2f} | "
                  + (f"{th:.4f}" if th is not None else "n/a") + " |")
        if th is not None: assert abs(th - s["theta_max"]) < 1e-6 and abs(A["meta"]["R"] - s["R"]) < 1e-6 * s["R"], (ds, th, s)
    open(f"{OUT}/lift_ablation.md", "w", encoding="utf-8").write("\n".join(md) + "\n")
    with open(f"{OUT}/lift_ablation.csv", "w", encoding="utf-8") as f:
        f.write("set,arm,tier,k,target,ndc_arm,ndc_arc,ratio,max_recall_arm,max_recall_arc\n")
        for r in rows: f.write(",".join("" if x is None else (f"{x:.6g}" if isinstance(x, float) else str(x)) for x in r) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    radii() if "--radii" in sys.argv else main()
