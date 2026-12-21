# Readout of the insert runs (rankdomain/jobs/ins_cluster.sh; Section 5.8 of the paper): per split the one-thread
# insert time of the arc index (inserts, compaction amortised) against HRNN's dynamic insert at K = 256, and per k and recall target the query
# time of the index after the inserts against each rebuild group (fastest timed cell with test-half macro recall >= target, as the s1 tables;
# then the cells timed in both groups, same configuration: time and ndc ratio, recall difference).
# Gates: insert time within 2x HRNN; query time within 5 % of the rebuild; every target the rebuild reaches is reached.
# Jobs with LOWK=1 time k = 1, 2, 4 too: per group and k the macro precision of the timed cells (per-query
# records of the counting pass, queries that return a point) and the largest recall, and the precision next to the recall difference in the
# same-configuration table. The row k = 10 is the comparison behind the paper's sentence on the precision after clustered insertions.
#   python rankdomain/ins_readout.py <out dir of the job>          -> markdown on stdout
import sys, re, json, csv, pathlib, numpy as np

O = pathlib.Path(sys.argv[1]); TG = (0.9, 0.95, 0.98, 0.99, 0.995)


def best(g):
    f = next((O / g).glob("arc_cpp_*_arc_kref100_dec_*.json"), None)
    if f is None: return {}
    j = json.load(open(f)); out = {}
    for k, r in j["runs"].items():
        cells = [(c["ms_mean"], c["macro_recall"], c["ndc"], key) for key, gs in r.items() for c in gs.values()]
        out[int(k)] = {t: min((c for c in cells if c[1] >= t), default=None) for t in TG}
    return out


print(f"# Insert runs {O}\n\n## Inserts (one thread, CPU 0)\n")
print("| split | arc ms/insert (p95) | compaction ms/insert | arc total | members recall | HRNN K=256 ms/insert (p95) | ratio | gate 2x |")
print("|---|---|---|---|---|---|---|---|")
for f in sorted((O / "ins").glob("arc_insert_*.json")):
    sp = f.stem.split("_")[-1]; a = json.load(open(f)); tot = a["ms_mean"] + a.get("compact_ms_per_insert_1t", 0)
    h = (O / "ins" / f"hrnn_insert_{sp}.log").read_text(errors="replace")
    m = re.search(r"mean=([\d.]+)\s+p50=(\d+)\s+p95=(\d+)", h); hm, hp = (float(m.group(1)) / 1e3, float(m.group(3)) / 1e3) if m else (float("nan"),) * 2
    print(f"| {sp} | {a['ms_mean']:.2f} ({a['ms_p95']:.2f}) | {a.get('compact_ms_per_insert_1t', 0):.2f} | {tot:.2f} | {a.get('members_recall', float('nan')):.4f} | "
          f"{hm:.2f} ({hp:.2f}) | {tot / hm:.2f} | {'pass' if tot <= 2 * hm else 'FAIL'} |")
    print(f"|  | export tail {a.get('export_fmt')}, delta range {a.get('export_delta_range')}; buffers {a['buf_entries']} in {a['buf_rows']} rows; "
          f"lowb rows/insert {a.get('lowb_rows_per_insert', 0):.1f}; stored r_1..r_7 (--lowk) {'yes' if a.get('lowk') else 'no'} | | | | | | |")
var = lambda g: next((l.split("=", 1)[1] for l in (O / g / "group.env").read_text().split() if l.startswith("VARIANTS=")), "?")
for rg, g in [(rg, g) for rg in sorted(p.name for p in O.glob("rebuild*") if p.is_dir()) for g in sorted(p.name for p in O.glob("ins_*") if p.is_dir())]:
    R, B = best(rg), best(g); print(f"\n## Query time, {g} ({var(g)}) vs {rg} ({var(rg)}) (test half, ms/query; recall)\n")
    print(f"| k | target | {rg} | {g} | ratio | gate 5 % |"); print("|---|---|---|---|---|---|")
    for k in sorted(R):
        for t in TG:
            r, b = R[k][t], B.get(k, {}).get(t)
            if r is None and b is None: continue
            fr = f"{r[0]:.4f} ({r[1]:.4f})" if r else "-"; fb = f"{b[0]:.4f} ({b[1]:.4f})" if b else "-"
            ok = "pass" if (r is None or (b and b[0] <= 1.05 * r[0])) else ("FAIL" if b else "FAIL (not reached)")
            print(f"| {k} | {t} | {fr} | {fb} | {b[0] / r[0]:.3f} | {ok} |" if r and b else f"| {k} | {t} | {fr} | {fb} | - | {ok} |")


def cells(g):  # (k, key, g) -> timed cell
    f = next((O / g).glob("arc_cpp_*_arc_kref100_dec_*.json"), None)
    return {} if f is None else {(int(k), key, gg): c for k, r in json.load(open(f))["runs"].items() for key, gs in r.items() for gg, c in gs.items()}


PQC = np.dtype([("cell", "<u4"), ("q", "<u4"), ("rec", "<f4"), ("prec", "<f4"), ("ret", "<u4"), ("truth", "<u4"), ("ndc", "<u4"), ("nav", "<u4"),
                ("lst", "<u4"), ("cont", "<u4"), ("pops", "<u4"), ("ms", "<f4")])   # per-query records, as rankdomain/stage1_table.py


def prec(g):  # (k, key, g) -> macro precision of the timed cell over the queries that return a point
    f = next((O / g).glob("arc_cpp_*_arc_kref100_dec_*_cells.csv"), None)
    if f is None: return {}
    r = np.fromfile(str(f)[:-len("_cells.csv")] + "_pqc.bin", PQC); out = {}
    for c in csv.DictReader(open(f)):
        p = r["prec"][r["cell"] == int(c["cell"])]; p = p[p >= 0]
        if len(p): out[int(c["k"]), c["key"], c["g"]] = float(p.mean())
    return out


med = lambda v: sorted(v)[len(v) // 2] if len(v) % 2 else sum(sorted(v)[len(v) // 2 - 1:len(v) // 2 + 1]) / 2
GR = sorted(p.name for p in O.glob("rebuild*") if p.is_dir()) + sorted(p.name for p in O.glob("ins_*") if p.is_dir())
C, P = {g: cells(g) for g in GR}, {g: prec(g) for g in GR}
print("\n## Precision and recall of the timed cells per group (test half, macro; precision median [min, max] over the cells, largest recall)\n")
print("| k | " + " | ".join(f"{g} ({var(g)})" for g in GR) + " |"); print("|---|" + "---|" * len(GR))
for k in sorted({x[0] for g in GR for x in C[g]}):
    row = []
    for g in GR:
        p = [P[g][x] for x in C[g] if x[0] == k and x in P[g]]; rc = [c["macro_recall"] for x, c in C[g].items() if x[0] == k]
        row.append(f"{med(p):.4f} [{min(p):.4f}, {max(p):.4f}], recall to {max(rc):.4f}, {len(rc)} cells" if p else "-")
    print(f"| {k} | " + " | ".join(row) + " |")
print("\n## Same configuration in both groups (cells timed in both; median of ins / rebuild per k)\n")
print("| ins | rebuild | k | cells | ms ratio median [min, max] | ndc ratio median | recall diff mean [min, max] | precision ins, rebuild (medians) |"); print("|---|---|---|---|---|---|---|---|")
for rg in sorted(p.name for p in O.glob("rebuild*") if p.is_dir()):
    R = cells(rg)
    for g in sorted(p.name for p in O.glob("ins_*") if p.is_dir()):
        B = cells(g); com = sorted(set(R) & set(B))
        for k in sorted({x[0] for x in com}):
            t = [B[x]["ms_mean"] / R[x]["ms_mean"] for x in com if x[0] == k]; n = [B[x]["ndc"] / R[x]["ndc"] for x in com if x[0] == k]
            d = [B[x]["macro_recall"] - R[x]["macro_recall"] for x in com if x[0] == k]
            pb = [P[g][x] for x in com if x[0] == k and x in P[g] and x in P[rg]]; pr = [P[rg][x] for x in com if x[0] == k and x in P[g] and x in P[rg]]
            print(f"| {g} | {rg} | {k} | {len(t)} | {med(t):.3f} [{min(t):.3f}, {max(t):.3f}] | {med(n):.3f} | {sum(d) / len(d):+.4f} [{min(d):+.4f}, {max(d):+.4f}] | "
                  + (f"{med(pb):.4f}, {med(pr):.4f} |" if pb else "- |"))
