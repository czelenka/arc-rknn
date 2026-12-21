# Readout of rankdomain/jobs/m1c_cause.sh. Per HRNN cell the time of four builds in one job on one node:
# a = the code of the paper's runs, b = upstream 7145a98 with our patches, c = b without the deleted-flag test on every scanned
# reverse-list entry, d = b without the three deleted-flag tests of searchRknn_impl.
#   python rankdomain/m1c_readout.py results/m1c_<set>/out [--group s1]        -> markdown on stdout
# ms of a run = fastest pass (lowest ms_mean; HRNN_STAT=median: median over the passes), warm-up row of every pass dropped (as rankdomain/m1_readout.py).
# ratio of a cell = geometric mean over the repetitions of ms_x / ms_a.
import re, csv, glob, math, pathlib, argparse, os, statistics as st
HSTAT = st.median if os.environ.get("HRNN_STAT") == "median" else min   # fastest pass for HRNN as for Arc; HRNN_STAT=median: median over the passes

ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--group", default="s1"); a = ap.parse_args()
D = pathlib.Path(a.out) / a.group / "cells"
ANS = ["macro_recall", "micro_recall", "macro_precision", "returned"]
NAME = re.compile(r"hrnn_K(\d+)_k(\d+)_ef(\d+)_th(\d+)_m(\d+)_([a-d])(\d+)\.csv$")

runs = {}   # (K, k, ef, th, m) -> {(v, rep): (ms, answers)}
for f in sorted(glob.glob(str(D / "hrnn_K*.csv"))):
    m = NAME.search(f)
    if not m: continue
    cell = list(csv.DictReader(open(f)))[1::2]   # per pass: warm-up row, then the cell
    if not cell: continue
    runs.setdefault(tuple(int(x) for x in m.groups()[:5]), {})[m[6], int(m[7])] = (HSTAT(float(r["ms_mean"]) for r in cell), tuple(cell[0][c] for c in ANS))

V = "bcd"; rows = []; bad = []
for key, r in sorted(runs.items()):
    reps = [p for p in sorted({rep for _, rep in r}) if all((v, p) in r for v in "a" + V)]
    if not reps: continue
    if len({r[v, p][1] for v in "a" + V for p in reps}) != 1: bad.append(key)
    rows.append(dict(key=key, ms={v: st.mean(r[v, p][0] for p in reps) for v in "a" + V},
                     ratio={v: math.exp(sum(math.log(r[v, p][0] / r["a", p][0]) for p in reps) / len(reps)) for v in V},
                     rep={v: r[v, reps[-1]][0] / r[v, reps[0]][0] for v in "a" + V} if len(reps) > 1 else None))

print(f"# Cause of the slower upstream code: four builds of HRNN, {a.out}\n")
print(f"cells with all four builds: {len(rows)} of {len(runs)}; answers identical in all builds: {len(rows) - len(bad)} of {len(rows)}"
      + (f"; DIFFERENT in {bad[:5]}" if bad else "") + "\n")
print("| build / a | median | min | max | within 0.97-1.03 |\n|---|---|---|---|---|")
for v in V:
    q = [x["ratio"][v] for x in rows]
    print(f"| {v} | {st.median(q):.3f} | {min(q):.3f} | {max(q):.3f} | {sum(0.97 <= x <= 1.03 for x in q)} of {len(q)} |")
sp = [x["rep"]["a"] for x in rows if x["rep"]]
if sp: print(f"\nrepeat of a (last / first repetition): median {st.median(sp):.3f} ({min(sp):.3f} .. {max(sp):.3f})")
# extra time of b over a and what remains of it in c and d, per scanned reverse-list entry (upper bound m * min(theta, K))
ent = [x["key"][4] * min(x["key"][3], x["key"][0]) for x in rows]
print("\nextra time over a in ns per scanned reverse-list entry (m * theta), median over the cells: "
      + ", ".join(f"{v} {st.median((x['ms'][v] - x['ms']['a']) * 1e6 / e for x, e in zip(rows, ent)):.1f}" for v in V))
print("\n| K | k | ef | theta | m | ms a | ms b | ms c | ms d | b / a | c / a | d / a |\n|---|---|---|---|---|---|---|---|---|---|---|---|")
for x in sorted(rows, key=lambda x: -x["ratio"]["b"]):
    print("| " + " | ".join(map(str, x["key"])) + " | " + " | ".join(f"{x['ms'][v]:.4f}" for v in "a" + V) + " | "
          + " | ".join(f"{x['ratio'][v]:.3f}" for v in V) + " |")
