"""Readout of the constant-memory baselines (HNSW-SFT, HNSW-RDT, HAMG) against the compact tier.
Per set, method, k, target: the fastest measured cell reaching the target (ms per query, single thread), the best recall reached,
and the ratio baseline / arc against the compact tier's cell (k_ref 100) of the same set, k and target.
Decision rule: a baseline within 3x of the compact tier at k = 10 on any set gets its full grid there and enters the main figure.
Writes rankdomain/out/p22_table.md and .csv."""
import csv, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
SETS = [("sift", "sift-128-euclidean", "stage1_s1_sift.csv"), ("gist", "gist-960-euclidean", "stage1_s1_gistm.csv"),
        ("t2i", "t2i_holdout2", "stage1_s1_t2i.csv"), ("msmarco", "msmarco_holdout", "stage1_s1_msmarco.csv"),
        ("msong", "msong_holdout2", "stage2_p21_msong_compact.csv"), ("dbpedia", "dbpedia_holdout", "stage2_p21_dbpedia_compact.csv")]
T = [0.9, 0.95, 0.98, 0.99]
sys.stdout.reconfigure(encoding="utf-8")
rows, L = [], ["# P2.2 constant-memory baselines against the compact tier (DP-9)", "",
               "Baselines: first NQ test queries (SIFT 1,000, others 500; HAMG 100), single thread, numactl, same node type (AMD EPYC 7313) as the arc jobs, "
               "30 min search budget per (set, method, k). Recall = the binary's macro recall; precision not measured (the dump patch is not applied). "
               "Arc: the DP-6 cell of the compact tier (k_ref 100), mean ms per query on the full test half. ratio = baseline ms / arc ms (> 1: the arc is faster). "
               "'-' = the target is not reached within the budget (best recall in brackets).", ""]
for key, ds, arcf in SETS:
    D = ROOT / "results" / f"p22_{key}" / "out"
    arc = {}
    for r in csv.DictReader(open(ROOT / "rankdomain" / "out" / arcf, encoding="utf-8")):
        if r.get("kref", "100") == "100" and r["arc_reaches"] == "True": arc[(int(r["k"]), float(r["target"]))] = float(r["arc_ms"])
    caps = {(r["method"], int(r["k"])): r for r in csv.DictReader(open(D / f"caps_{ds}.csv"))}
    mem = {r["method"]: r for r in csv.DictReader(open(D / f"index_bytes_{ds}.csv"))}
    L += [f"## {key} ({ds})", "", "| method | k | budget | " + " | ".join(f"ms @ {t}" for t in T) + " | " + " | ".join(f"ratio @ {t}" for t in T) + " | best recall |",
          "|---" * (4 + 2 * len(T)) + "|"]
    for m in ("sft", "rdt", "hamg"):
        f = D / f"{m}_{ds}.csv"
        if not f.exists(): continue
        C = [r for r in csv.DictReader(open(f)) if r["status"] == "ok" and r["recall"]]
        for k in sorted({int(r["k"]) for r in C}):
            Ck = [r for r in C if int(r["k"]) == k]; best = max(float(r["recall"]) for r in Ck)
            ms, rat = [], []
            for t in T:
                ok = [float(r["ms_per_q"]) for r in Ck if float(r["recall"]) >= t]
                b = min(ok) if ok else None; a = arc.get((k, t))
                ms.append(f"{b:.3f}" if b is not None else "-"); rat.append(f"{b / a:.1f}" if b is not None and a else "-")
                rows.append(dict(set=key, method=m, k=k, target=t, base_ms=b, arc_ms=a, ratio=(b / a if b is not None and a else None), best_recall=best,
                                 budget=caps[(m, k)]["status"], cells=f'{caps[(m, k)]["cells_done"]}/{caps[(m, k)]["cells_total"]}'))
            c = caps[(m, k)]
            L.append(f"| {m} | {k} | {c['status']} {c['cells_done']}/{c['cells_total']} | " + " | ".join(ms) + " | " + " | ".join(rat) + f" | {best:.4f} |")
    L += ["", "Arc ms (compact tier, k_ref 100): " + "; ".join(f"k {k} @ {t}: {arc[(k, t)]:.3f}" for k in (10, 100) for t in T if (k, t) in arc), "",
          "Memory (structure without vectors): " + "; ".join(f"{mm} {r['struct_bytes_per_pt']} B/pt (build {r['build_s']} s; {r['note']})" for mm, r in mem.items()), ""]
k10 = [r for r in rows if r["k"] == 10 and r["ratio"] is not None]
close = [r for r in k10 if r["ratio"] <= 3]
L += ["## DP-9", "", f"Smallest ratio at k = 10 over all sets, methods and targets: "
      + (f"{min(r['ratio'] for r in k10):.1f} ({min(k10, key=lambda r: r['ratio'])['set']}, {min(k10, key=lambda r: r['ratio'])['method']}, "
         f"target {min(k10, key=lambda r: r['ratio'])['target']})" if k10 else "none reached"),
      "Cells within 3x at k = 10: " + (", ".join(f"{r['set']} {r['method']} {r['target']} ({r['ratio']:.1f})" for r in close) if close else "none"), ""]
out = ROOT / "rankdomain" / "out" / "p22_table"
out.with_suffix(".md").write_text("\n".join(L), encoding="utf-8")
with open(out.with_suffix(".csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print("\n".join(L))
