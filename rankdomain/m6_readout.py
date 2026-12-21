# Readout of the jobs m6_<set> (rankdomain/jobs/m6_eqmem.sh), HRNN at equal memory: Arc (compact tier, code c2m48, table
# decode) against HRNN at K = 32, 50, 100, 256 at k = 10, 32, 50, 100, both on one node; HRNN counted with theta from 10 at every k.
#   python rankdomain/m6_readout.py [set ...]     (default: every results/m6_<set>/out present)  -> rankdomain/out/m6/readout.md, cells.csv
# Reads results/m6_<set>/out with the loaders of stage1_table.py.
#   time    fastest timed cell that reaches the target (macro recall) on the test half
#   count   fewest distance computations of a grid cell that reaches the target on the tuning half (counting pass, every cell)
# HRNN's bytes per point in our count of the served index: 140 + 4 K + 4 theta_cut + 8, theta_cut = K for the full lists.
# Forms: K32 (404 B, k <= 32); K50 with the lists cut at theta = 10 (388 B) and K100 cut at 10 (588 B) or 50 (748 B), the form of HRNN's
# Exp-5: only cells with theta up to the cut; K100 (948 B) and K256 (2,196 B) with the full lists.
import csv, sys, statistics as st
import stage1_table as S

SETS = [s for s in (sys.argv[1:] or ["sift", "gist", "msmarco", "msong", "t2i", "dbpedia"]) if (S.ROOT / "results" / f"m6_{s}" / "out" / "check.txt").exists()]
KS, T, HK = [10, 32, 50, 100], [0.9, 0.95, 0.98, 0.99], [32, 50, 100, 256]
FORMS = [("K32", 32, 32), ("K50 cut 10", 50, 10), ("K100 cut 10", 100, 10), ("K100 cut 50", 100, 50), ("K100", 100, 100), ("K256", 256, 256)]
BYTES = lambda K, cut: 140 + 4 * K + 4 * cut + 8
OUT = S.ROOT / "rankdomain" / "out" / "m6"; OUT.mkdir(parents=True, exist_ok=True)
md = ["# Arc against HRNN at equal memory and at K = 100 (rankdomain/m6_readout.py)\n",
      "Ratio = HRNN / Arc, above 1 = Arc ahead. time: fastest timed cell reaching the target on the test half; count: fewest distance "
      "computations of a grid cell reaching the target on the tuning half. '-' = no cell of this form reaches the target (count) or none "
      "was timed (time; ten cells per index, k and target are timed, chosen by the count over every theta).\n"]
rows = []
for s in SETS:
    D = S.ROOT / "results" / f"m6_{s}" / "out"
    A = S.load_arc(D, 100, 100); H = {K: S.load_hrnn(D, K, True) for K in HK}
    hc = {K: [r for r in csv.DictReader(open(D / f"hrnn_count_K{K}.csv")) if r["count_mode"] == "1"] for K in HK}
    md.append(f"\n## {s} (check: {open(D / 'check.txt').read().strip().splitlines()[-1][:60]})\n")
    md.append("| k | target | Arc ms | Arc count | " + " | ".join(f"{n} ({BYTES(K, c)} B): time, count" for n, K, c in FORMS) + " | fastest HRNN index | theta < k: count lo / hi (K256) | timed |")
    md.append("|---|---|---|---|" + "---|" * (len(FORMS) + 3))
    for k in KS:
        for t in T:
            ac = [c for c in A["cells"] if c["k"] == k and c["recall"] >= t]; a = min(ac, key=lambda c: c["ms"]) if ac else None
            an = min((o["ndc"] for key in A["cnt"]["explore"].get(str(k), {}).values() for o in key.values() if o["r"] >= t), default=None)
            line = [str(k), str(t), f"{a['ms']:.4f}" if a else "-", f"{an:.0f}" if an else "-"]; full = {}
            for n, K, cut in FORMS:
                if k > K: line.append("n/a"); continue
                tc = [c for c in H[K]["cells"] if c["k"] == k and c["recall"] >= t and c["th"] <= cut]
                h = min(tc, key=lambda c: c["ms"]) if tc else None
                hn = min((float(r["ndc"]) for r in hc[K] if int(r["k"]) == k and float(r["macro_recall"]) >= t and int(r["theta"]) <= cut), default=None)
                rt = h["ms"] / a["ms"] if h and a else None; rn = hn / an if hn and an else None
                line.append(f"{rt:.2f}" if rt else "-"); line[-1] += ", " + (f"{rn:.2f}" if rn else "-")
                rows.append(dict(set=s, k=k, target=t, form=n, bytes=BYTES(K, cut), arc_ms=a["ms"] if a else "", hrnn_ms=h["ms"] if h else "", time_ratio=rt or "",
                                 arc_ndc=an or "", hrnn_ndc=hn or "", count_ratio=rn or "", hrnn_cfg=h["cfg"] if h else ""))
                if cut == K and h: full[n] = h
            best = min(full.items(), key=lambda x: x[1]["ms"]) if full else None
            line.append(f"{best[0]} {best[1]['ms'] / a['ms']:.2f} ({best[1]['cfg']})" if best and a else "-")
            g = {x: min((float(r["ndc"]) for r in hc[256] if int(r["k"]) == k and float(r["macro_recall"]) >= t and ((int(r["theta"]) < k) == (x == "lo"))), default=None) for x in ("lo", "hi")}
            line.append(f"{g['lo'] / g['hi']:.2f}" if g["lo"] and g["hi"] else "-")
            tl = {x: min((c["ms"] for K in HK if k <= K for c in H[K]["cells"] if c["k"] == k and c["recall"] >= t and ((c["th"] < k) == (x == "lo"))), default=None) for x in ("lo", "hi")}
            line.append(f"{tl['lo'] / tl['hi']:.2f}" if tl["lo"] and tl["hi"] else ("none timed" if not tl["lo"] else "-"))
            md.append("| " + " | ".join(line) + " |")
    for n, K, cut in FORMS:
        q = [r["time_ratio"] for r in rows if r["set"] == s and r["form"] == n and r["time_ratio"] != ""]
        qn = [r["count_ratio"] for r in rows if r["set"] == s and r["form"] == n and r["count_ratio"] != ""]
        tot = sum(1 for r in rows if r["set"] == s and r["form"] == n)
        md.append(f"\n{s}, {n} ({BYTES(K, cut)} B): reaches the target in {len(qn)} of {tot} combinations (count); time ratio above 1 in {sum(x >= 1 for x in q)} of {len(q)} timed"
                  + (f", median {st.median(q):.2f}" if q else "") + (f"; count ratio median {st.median(qn):.2f}" if qn else "") + ".")
(OUT / "readout.md").write_text("\n".join(md) + "\n", encoding="utf-8")
if rows:
    with open(OUT / "cells.csv", "w", newline="") as fh: w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
print("\n".join(md))
