# Selection of the timed HRNN cells: from a counting csv of hrnn_search --count (one line per cell) keep, per (k, target), the
# --select cells with the fewest distance computations whose macro recall reaches the target; plus per k the cell of highest recall
# (so the frontier ends in a timed cell). Writes the cells file of hrnn_search --cells ('k ef theta m' per line, the first cell
# repeated once as a warm-up; hrnn_search repeats the file in every pass, so the readout drops the first cell of every pass,
# listed in same_node_job.sh's hrnn_time_K<K>_warmup.txt) and prints the choice.
#   python rankdomain/jobs/select_cells.py <count.csv> <cells.txt> --select 10 --ks 10,50,100,256 --targets 0.9,0.95,0.98,0.99,0.995
import sys, csv, argparse
ap = argparse.ArgumentParser()
ap.add_argument("csv"); ap.add_argument("out"); ap.add_argument("--select", type=int, default=10)
ap.add_argument("--ks", default="10,50,100,256"); ap.add_argument("--targets", default="0.9,0.95,0.98,0.99,0.995")
a = ap.parse_args()
rows = [r for r in csv.DictReader(open(a.csv)) if r["count_mode"] == "1"]
cells, lines = [], []
for k in [int(x) for x in a.ks.split(",")]:
    rk = sorted((r for r in rows if int(r["k"]) == k), key=lambda r: float(r["ndc"]))
    if not rk: print(f"k={k}: no counted cells"); continue
    chosen = {}
    for t in [float(x) for x in a.targets.split(",")]:
        hit = [r for r in rk if float(r["macro_recall"]) >= t][:a.select]
        for r in hit: chosen.setdefault((r["ef"], r["theta"], r["m"]), r)
        print(f"k={k} target {t}: {len(hit)} cells, lowest ndc {hit[0]['ndc'] if hit else '-'} (recall {hit[0]['macro_recall'] if hit else '-'})")
    top = max(rk, key=lambda r: float(r["macro_recall"])); chosen.setdefault((top["ef"], top["theta"], top["m"]), top)
    for (ef, th, m), r in chosen.items(): lines.append(f"{k} {ef} {th} {m}")
    print(f"k={k}: {len(chosen)} cells to time")
with open(a.out, "w") as f:
    f.write("\n".join(lines[:1] + lines) + "\n")
print(f"{a.out}: {len(lines)} cells (+1 warm-up)")
