# GIST tier re-time with patience 96 / 128, the analogue of
# rankdomain/jobs/n2fp_cells.py for Figure 7 (rankdomain/fig_tiers.py, source job lgf_gist).
#   python rankdomain/jobs/lgfp_cells.py   -> rankdomain/jobs/lgfp/gist/{hrnn_cells_K256.txt, hrnn_cells_K10.txt, arc_count_gist_arc_kref100_dec{,_list,_graph}_sel.txt}
#   launch: the lgf_gist line of rankdomain/jobs/d12_launch.sh with --name lgfp_gist and CELLS_FROM=rankdomain/jobs/lgfp/gist (rankdomain/same_node_job.sh:
#   RESUME_FROM copies the counting results of lgf_gist, CELLS_FROM replaces its selection; all timed stages run anew on one node).
# Why: in lgf_gist the cells of ARC-64 selected for target 0.95 at k = 100 (patience 64) miss the target on the test queries and the next timed
# patience is 192, so k = 100 is slower than k = 256 (the step of Figure 7, as in Figure 6 before n2fp_gist); ARC-512 has a similar dip at k = 50.
# Cells: the timed cells of lgf_gist unchanged (HRNN K 256 and 10, the three tiers), plus for ARC-64 and ARC-512 at k = 50, 100 and 256 the
# patience values 96 and 128 not timed there, for every (E, L, order, list width) selected at the neighbouring patience 64 or 192 of that k
# (the rule of n2fp_cells.py). ARC-0 (bf families) is re-timed unchanged.
import re, pathlib
J = pathlib.Path(__file__).resolve().parent; ROOT = J.parents[1]
SRC = ROOT / "results/lgf_gist/out"; D = J / "lgfp/gist"
KS_ADD, ADD = (50, 100, 256), (96, 128)
RX = re.compile(r"(\d+) (arc_kref100_dec:c2m48:sl_k\d+_e\d+_l\d+_[oc]64)p(\d+)(D|kk):pl (\d+)")

if __name__ == "__main__":
    D.mkdir(parents=True, exist_ok=True)
    for f in D.glob("*.txt"): f.unlink()
    w = lambda p, lines: p.write_text("".join(f"{l}\n" for l in lines), newline="\n")
    for K in (256, 10):
        f = SRC / f"hrnn_cells_K{K}.txt"; w(D / f.name, f.read_text().replace("\r", "").split("\n")[:-1])
    for t in ("", "_list", "_graph"):
        f = SRC / f"arc_count_gist_arc_kref100_dec{t}_sel.txt"; old = f.read_text().replace("\r", "").split("\n")[:-1]
        cells = {}   # k -> [(prefix, patience, order, g)]
        for l in old:
            m = RX.fullmatch(l)
            if m: cells.setdefault(int(m[1]), []).append((m[2], int(m[3]), m[4], m[5]))
        new = []
        for k in KS_ADD:
            have = {(pre, p, o, g) for pre, p, o, g in cells.get(k, [])}
            combos = sorted({(pre, o, g) for pre, p, o, g in cells.get(k, []) if p in (64, 192)})
            new += [f"{k} {pre}p{p}{o}:pl {g}" for pre, o, g in combos for p in ADD if (pre, p, o, g) not in have]
        w(D / f.name, old + new)
        print(f"{f.name}: {len(old)} old + {len(new)} new cells"); print("".join(f"  {l}\n" for l in new), end="")
