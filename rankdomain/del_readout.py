# Readout of the deletion runs (rankdomain/jobs/del_cluster.sh), on the model of ins_readout.py: per split the one-thread
# time of a deletion in the arc index (phases, recall of the self-query's affected rows, re-encodes, compaction amortised, buffer bytes)
# against HRNN's deleteBatch (time per deleted point at three batch sizes; offline batch, no refill, full layout only), then per k and recall
# target the query time of the index after the deletions against the index built fresh on the 90 % (fastest timed cell with test-half macro
# recall >= target; then the cells timed in both groups: time and ndc ratio, recall difference), then HRNN's K = 500 index before and after
# deleteBatch on the s1 cells.
# With arc_delete --lowk (del_cluster.sh LOWK=1): its checks of the stored first radii; the query tables then hold k = 1, 2, 4 as well.
#   python rankdomain/del_readout.py <out dir of the job>          -> markdown on stdout
import sys, re, json, csv, pathlib

O = pathlib.Path(sys.argv[1]); TG = (0.9, 0.95, 0.98, 0.99, 0.995); NAN = float("nan")
jl = lambda f: json.load(open(f)) if pathlib.Path(f).exists() else {}

print(f"# Deletion runs {O}\n\n## Deletions (one thread, CPU 0; start: the full index, code to k = 500)\n")
print("| split | arc ms/deletion (p95) | search / rows / mark / re-encode | compaction ms/deletion | affected rows | recall at KQ / within r_K | re-encodes (rows) | "
      "ms per re-encode | buffer B/pt | export |")
print("|---|---|---|---|---|---|---|---|---|---|")
SP = []
for f in sorted((O / "del").glob("arc_delete_*.json")):
    sp = f.stem.split("_")[-1]; SP.append(sp); a = jl(f); p = a["phase_ms"]
    print(f"| {sp} | {a['ms_mean']:.2f} ({a['ms_p95']:.2f}) | {p['search']:.2f} / {p['rows']:.2f} / {p['mark']:.2f} / {p['reenc']:.2f} | {a.get('compact_ms_per_deletion_1t', 0):.2f} | "
          f"{a['affected']:.0f} | {a.get('affected_recall_kq', NAN):.4f} / {a.get('affected_recall_k', NAN):.4f} | {a['reenc']} ({a['reenc_rows']}) | {a['reenc_ms_row']:.2f} | "
          f"{a['buf_bytes_per_point']:.1f} | {a.get('export_fmt')}, delta range {a.get('export_delta_range')} |")
print("\nSettings: " + "; ".join(f"{sp}: kq {a['kq']}, E {a['E']}, pat {a['pat']}, buf {a['buf']}, ef_re {a['ef_re']}" for sp in SP for a in [jl(O / 'del' / f'arc_delete_{sp}.json')]))
LK = [(sp, a) for sp in SP for a in [jl(O / "del" / f"arc_delete_{sp}.json")] if a.get("lowk")]
if LK:   # del_cluster.sh LOWK=1: arc_delete --lowk with --exact_every (untimed brute-force checks)
    print("\n## Stored first radii r_1..r_7 (arc_delete --lowk; brute-force checks)\n")
    print("| split | rows holding p within their served r_7, per checked deletion | share found by the query | re-encodes whose r_1..r_7 are exact |")
    print("|---|---|---|---|")
    for sp, a in LK: print(f"| {sp} | {a.get('affected_true_low', NAN):.1f} | {a.get('affected_recall_low', NAN):.5f} | {a.get('reenc_low_exact', NAN):.4f} ({a.get('reenc_checked', 0):.0f} checked) |")
    print("\nEvery 997th present row against the brute force over the remaining points (served below true: count of rows; mean served / true):\n")
    print("| split | state | rows (with a buffered rank below 8) | served below true at k = 1..10 | served / true at k = 1, 2, 4, 8, 10 |"); print("|---|---|---|---|---|")
    for sp, a in LK:
        for st, nm in (("del", "after the deletions"), ("cmp", "after the compaction")):
            c = a.get(f"lowchk_{st}")
            if not c: continue
            rt = " / ".join("%.4f" % c["ratio"][k - 1] for k in (1, 2, 4, 8, 10)); us = " ".join(str(u) for u in c["unsafe"])
            print(f"| {sp} | {nm} | {c['rows']} ({c['rows_low_buffer']}) | {us} | {rt} |")
print("\n## HRNN deleteBatch (offline batch on the full layout, no refill; ms per deleted point)\n")
print("| split | index K | k | one call with all of B, 1 thread | calls of 1000, 1 thread | calls of 1, 1 thread | one call, all threads | rows with fewer than k entries left | arc / HRNN (one call) | arc / HRNN (calls of 1) |")
print("|---|---|---|---|---|---|---|---|---|---|")
for sp in SP:
    a = jl(O / "del" / f"arc_delete_{sp}.json"); tot = a["ms_mean"] + a.get("compact_ms_per_deletion_1t", 0)
    h = {b: jl(O / "del" / f"hrnn_delete_{sp}_{b}.json") for b in ("all", "b1000", "b1", "mt")}; m = lambda b: h[b].get("ms_per_deletion", NAN)
    print(f"| {sp} | {h['all'].get('K_knng')} | {h['all'].get('k')} | {m('all'):.4f} | {m('b1000'):.3f} | {m('b1'):.1f} | {m('mt'):.4f} ({h['mt'].get('threads')}) | "
          f"{h['all'].get('unservable_rows_at_k')} | {tot / m('all'):.1f} | {tot / m('b1'):.4f} |")


def cells(g):  # (k, key, g) -> timed cell of the merged group file
    f = next((O / g).glob("arc_cpp_*_arc_kref100_dec_*.json"), None)
    return {} if f is None else {(int(k), key, gg): c for k, r in json.load(open(f))["runs"].items() for key, gs in r.items() for gg, c in gs.items()}


med = lambda v: sorted(v)[len(v) // 2] if len(v) % 2 else sum(sorted(v)[len(v) // 2 - 1:len(v) // 2 + 1]) / 2
var = lambda g: next((l.split("=", 1)[1] for l in (O / g / "group.env").read_text().split() if l.startswith("VARIANTS=")), "?")
for sp in sorted(set(SP) | {p.name[4:] for p in O.glob("del_*") if p.is_dir()}):
    rg, g = f"rebuild_{sp}", f"del_{sp}"
    if not (O / rg).is_dir() or not (O / g).is_dir(): continue
    R, D = cells(rg), cells(g); ks = sorted({x[0] for x in R} | {x[0] for x in D})
    best = lambda C, k, t: min(((c["ms_mean"], c["macro_recall"], c["ndc"]) for x, c in C.items() if x[0] == k and c["macro_recall"] >= t), default=None)
    print(f"\n## Query time, {g} ({var(g)}) vs {rg} ({var(rg)}) (test half, ms/query; recall)\n")
    print(f"| k | target | {rg} | {g} | ratio | within 5 % |"); print("|---|---|---|---|---|---|")
    for k in ks:
        for t in TG:
            r, b = best(R, k, t), best(D, k, t)
            if r is None and b is None: continue
            fr = f"{r[0]:.4f} ({r[1]:.4f})" if r else "-"; fb = f"{b[0]:.4f} ({b[1]:.4f})" if b else "-"
            ok = "yes" if (r is None or (b and b[0] <= 1.05 * r[0])) else ("no" if b else "no (not reached)")
            print(f"| {k} | {t} | {fr} | {fb} | {b[0] / r[0]:.3f} | {ok} |" if r and b else f"| {k} | {t} | {fr} | {fb} | - | {ok} |")
    com = sorted(set(R) & set(D))
    print(f"\nSame configuration in both groups ({len(com)} cells; {g} / {rg}):\n")
    print("| k | cells | ms ratio median [min, max] | ndc ratio median | recall diff mean [min, max] | max recall rebuild / deleted |"); print("|---|---|---|---|---|---|")
    for k in ks:
        c = [x for x in com if x[0] == k]
        if not c: continue
        t = [D[x]["ms_mean"] / R[x]["ms_mean"] for x in c]; n = [D[x]["ndc"] / R[x]["ndc"] for x in c]; d = [D[x]["macro_recall"] - R[x]["macro_recall"] for x in c]
        print(f"| {k} | {len(c)} | {med(t):.3f} [{min(t):.3f}, {max(t):.3f}] | {med(n):.3f} | {sum(d) / len(d):+.4f} [{min(d):+.4f}, {max(d):+.4f}] | "
              f"{max(R[x]['macro_recall'] for x in c):.4f} / {max(D[x]['macro_recall'] for x in c):.4f} |")


def hq(name):  # (k, ef, theta, m) -> (lowest ms over the passes, recall, precision)
    f = O / "hrnn_q" / f"{name}.csv"; out = {}
    if not f.exists(): return out
    for r in csv.DictReader(open(f)):
        key = (int(r["k"]), int(r["ef"]), r["theta"], int(r["m"])); v = (float(r["ms_mean"]), float(r["macro_recall"]), float(r["macro_precision"]))
        out[key] = min(out.get(key, v), v)
    return out


F = hq("full")
if F:
    print("\n## HRNN K = 500 before and after deleteBatch (full layout, s1 cells; ms/query, recall, precision)\n")
    print("| k | ef | theta | m | full set | " + " | ".join(f"after deleteBatch, {sp}" for sp in SP) + " |"); print("|---|---|---|---|---|" + "---|" * len(SP))
    H = {sp: hq(f"del_{sp}") for sp in SP}; f3 = lambda v: f"{v[0]:.4f} ({v[1]:.4f}, {v[2]:.4f})" if v else "-"
    for key in sorted(F): print(f"| {key[0]} | {key[1]} | {key[2]} | {key[3]} | {f3(F[key])} | " + " | ".join(f3(H[sp].get(key)) for sp in SP) + " |")
