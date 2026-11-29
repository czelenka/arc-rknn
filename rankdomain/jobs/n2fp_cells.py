# GIST re-time with patience 96 / 128.
#   python rankdomain/jobs/n2fp_cells.py   -> rankdomain/jobs/n2fp/gist/{job.env, s1/{group.env, arc_sel.txt, hrnn_cells_K<K>.txt}}
#   rc run cluster --name n2fp_gist --time 05:00:00 --cpus 32 --mem 160000 --env OMP_NUM_THREADS=32 \
#     --env N2F_CELLS=rankdomain/jobs/n2fp/gist -- 'bash rankdomain/jobs/n2f_decode.sh gist'
# Why: in n2f_gist the three cells selected for target 0.95 at k = 100 (patience 64) reach 0.943 to 0.946 on the test queries, and the next
# timed patience is 192 (recall 0.985). The fastest cell reaching 0.95 at k = 100 is therefore the 0.98 cell (4.85 ms), slower than the one
# at k = 256 (4.06 ms): the step in Figure 6 (GIST, recall 0.95) and the understated speed-up of that combination.
# Group s1 as rankdomain/jobs/n2f/gist/s1: the same HRNN cells (K 256 and 500) and the same 63 arc cells, variant ft only, plus arc cells with
# patience 96 and 128 at the k where n2f_gist timed none (k = 50: 128; k = 100 and 256: 96 and 128), for every (E, L, order) of the cells
# selected at the neighbouring patience 64 and 192 of that k. Both methods are timed in one job on one node, so the job can replace
# n2f_gist@s1 as a whole; its 63 old arc cells and its HRNN cells are also the anchors against n2f_gist.
import re, shutil, pathlib
J = pathlib.Path(__file__).resolve().parent; SRC = J / "n2f/gist/s1"; D = J / "n2fp/gist"
PRE, ADD = "arc_kref100_dec:c2m48:sl_k100_", (96, 128)

if __name__ == "__main__":
    shutil.rmtree(D, ignore_errors=True); (D / "s1").mkdir(parents=True)
    w = lambda p, lines: p.write_text("".join(f"{l}\n" for l in lines), newline="\n")
    w(D / "job.env", ["DS=gist-960-euclidean", "SETGROUPS=s1"])
    w(D / "s1/group.env", ["MODE=time", "KS=10,50,100,256", "CODE_NAME=c2m48", "KTAB=", "VARIANTS=ft", "HRNN_SERVE=1", "SRC=n2f_gist@s1"])
    for f in SRC.glob("hrnn_cells_K*.txt"): w(D / "s1" / f.name, f.read_text().split("\n")[:-1])
    old = (SRC / "arc_sel.txt").read_text().split("\n")[:-1]
    cells = {}   # k -> [(E, L, patience, order)]
    for l in old:
        m = re.fullmatch(rf"(\d+) {PRE}e(\d+)_l(\d+)_o64p(\d+)(D|kk):pl 64", l)
        if m: cells.setdefault(int(m[1]), []).append((int(m[2]), int(m[3]), int(m[4]), m[5]))
    new = []
    for k in sorted(cells):
        have = {c[2] for c in cells[k]}
        combos = sorted({(E, L, o) for E, L, p, o in cells[k] if p in (64, 192)})
        for p in ADD:
            if p not in have: new += [f"{k} {PRE}e{E}_l{L}_o64p{p}{o}:pl 64" for E, L, o in combos]
    w(D / "s1/arc_sel.txt", old + new)
    print(f"{D}: {len(old)} old + {len(new)} new arc cells (ft), HRNN " + ", ".join(f"{f.stem[11:]} {len(f.read_text().split())//4}" for f in sorted((D / 's1').glob('hrnn_cells_K*.txt'))))
    print("\n".join(new))
