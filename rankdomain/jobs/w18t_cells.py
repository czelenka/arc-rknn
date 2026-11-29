# Timed runs at untuned k and of the continuation order: cell dirs for rankdomain/jobs/n2f_decode.sh, run with
# --env N2F_CELLS=rankdomain/jobs/w18t/<dir> (launch lines: rankdomain/jobs/w18t_launch.sh; readout: rankdomain/w18t_table.py).
#   python rankdomain/jobs/w18t_cells.py    -> rankdomain/jobs/w18t/{u_<set>, pk_<set>}/...; prints cell counts and time estimates
# u_<set> (untuned k): group u, k' in 20, 30, 75, 150, 200, targets 0.9-0.99. Each method runs at k' the configuration it uses at
#   the next larger tuned k (50, 50, 100, 256, 256) and the same target: Arc its selected cell (n2_kprofile_ft.csv arc_cfg, job n2f_<set>@s1,
#   variant ft), HRNN its fastest index and cell (fast_cfg, timed in the same n2f job). No tuning at k'. u/map.csv: k', target, tuned k, both cells.
#   Estimate: the n2f call durations of the same cells at the tuned k (exit_codes.txt of results/n2f_<set>).
# pk_<set> (order of the continuation, SIFT and GIST): count group as n2f's k65 group: every cell of the s1 grid (W 64, k_pd 100)
#   with the continuation in D / kk order (power distance, the default) and in pl order (plain d^2, arc_search --slcfg suffix pl) counted on the
#   tuning half at k 10, 100, 256, SELECT 3 per family ("sl pl" without continuation, "sl pl +o" power distance, "sl pl +opl" plain) and target
#   (0.95, 0.99), the selection timed on the test half. Estimate: n2f's selected ms at these k, x 2 for the plain family.
import csv, re, pathlib, collections, datetime, json, glob
ROOT = pathlib.Path(__file__).resolve().parents[2]; RES = ROOT / "results"; OUTD = ROOT / "rankdomain/out"; CELLD = ROOT / "rankdomain/jobs/w18t"
DS = {"sift": "sift-128-euclidean", "gist": "gist-960-euclidean", "t2i": "t2i_holdout2", "msong": "msong_holdout2", "dbpedia": "dbpedia_holdout",
      "msmarco": "msmarco_holdout"}
SRC1 = {"sift": "s1_sift", "gist": "s1_gistm"}   # s1 source jobs of the pk groups (information only)
MEM = {"gist": 160000, "msong": 160000, "dbpedia": 200000, "msmarco": 160000, "sift": 120000, "t2i": 120000}   # n2f_cells.py MEM
TUNED = [10, 50, 100, 256]; KNEW = [20, 30, 75, 150, 200]; T = ["0.9", "0.95", "0.98", "0.99"]
PK_KS = [10, 100, 256]; PK_T = "0.95,0.99"; OVH = {"sift": 6, "t2i": 9, "msmarco": 22, "gist": 10, "msong": 20, "dbpedia": 30}
PRE = "arc_kref100_dec:c2m48:"


def up(k):
    return min(t for t in TUNED if t > k)


def durations(s):
    """{cell log basename: seconds} of the n2f_<s> run (exit_codes.txt: a call's duration = its end time - the previous call's end time)"""
    f = next((RES / f"n2f_{s}" / "out").glob("run_*/exit_codes.txt")); d, prev = {}, None
    for l in f.read_text().splitlines():
        m = re.match(r"exit \d+ (\S+) (\S+): ", l)
        if not m: continue
        t = datetime.datetime.fromisoformat(m[1])
        if prev is not None: d[pathlib.Path(m[2]).name] = (t - prev).total_seconds()
        prev = t
    return d


def write(p, lines):
    p.parent.mkdir(parents=True, exist_ok=True); p.write_text("".join(f"{l}\n" for l in lines), newline="\n")


def untuned(s):
    P = {(int(r["k"]), r["target"]): r for r in csv.DictReader(open(OUTD / "n2_kprofile_ft.csv")) if r["job"] == f"n2f_{s}@s1"}
    dur = durations(s); arc, hr, rows, est, miss = [], collections.defaultdict(list), [], 0.0, []
    for kn in KNEW:
        k = up(kn)
        for t in T:
            r = P[k, t]; key, g = r["arc_cfg"].split(" g"); K, ef, th, m = [int(x.lstrip("Kefthm")) for x in r["fast_cfg"].split()]
            a = f"{kn} {PRE}{key} {g}"; h = f"{kn} {ef} {th} {m}"
            rows.append(dict(k=kn, target=t, tuned_k=k, arc_cell=r["arc_cfg"], hrnn_cell=r["fast_cfg"], tuned_arc_ms=r["arc_ms"], tuned_hrnn_ms=r["fast_ms"],
                             tuned_ratio=r["fast_ratio"]))
            if a not in arc:
                arc.append(a); n = f"arc_ft_k{k}_{key.replace(':', '-')}_g{g}.log"
                if n in dur: est += dur[n]
                else: miss.append(n)
            if h not in hr[K]:
                hr[K].append(h); n = f"hrnn_K{K}_k{k}_ef{ef}_th{th}_m{m}.log"
                if n in dur: est += dur[n]
                else: miss.append(n)
    d = CELLD / f"u_{s}"
    write(d / "job.env", [f"DS={DS[s]}", "SETGROUPS=u"])
    write(d / "u/group.env", ["MODE=time", "KS=" + ",".join(map(str, KNEW)), "CODE_NAME=c2m48", "KTAB=", "VARIANTS=ft", "HRNN_SERVE=1", f"SRC=n2f_{s}@s1"])
    write(d / "u/arc_sel.txt", arc)
    for K, ls in sorted(hr.items()): write(d / f"u/hrnn_cells_K{K}.txt", ls)
    with open(d / "u/map.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)
    print(f"u_{s}: {len(arc)} arc cells, HRNN " + ", ".join(f"K{K} {len(v)}" for K, v in sorted(hr.items())) +
          f"; timed estimate {est / 60:.0f} min (n2f durations of the same cells at the tuned k{'; no duration for ' + ' '.join(miss) if miss else ''}); --mem {MEM[s]}")


def popkey(s):
    js = json.load(open(next((RES / f"n2f_{s}" / "out" / "s1").glob("arc_cpp_*_ft.json")))); nq = js["env"]["nq"]; est = 0.0
    for k in map(str, PK_KS):
        ms = [o["ms_mean"] for e in js["selected"][k] for key, g in [e.rsplit("|", 1)] for o in [js["runs"][k][key][str(int(float(g)))]]]
        n = 14   # cells per k after the selection (3 families x 2 targets x 3 + the families' highest recall, with overlaps; the k65 groups held 17)
        est += n * OVH[s] + n / 2 * 4 * nq * (sum(ms) / len(ms)) / 1000 * (1 + 2)   # half default, half plain at 2x
    d = CELLD / f"pk_{s}"
    write(d / "job.env", [f"DS={DS[s]}", "SETGROUPS=pk", "CONT=D,kk,pl", f"TARGETS={PK_T}"])
    write(d / "pk/group.env", ["MODE=count", "KS=" + ",".join(map(str, PK_KS)), "CODE_NAME=c2m48", "KTAB=", "VARIANTS=ft", "HRNN_SERVE=1", f"SRC={SRC1[s]}"])
    print(f"pk_{s}: count of 4 x 3 x (1 + 10 x 3) = 372 cells x {len(PK_KS)} k on the tuning half, about {3 * 14} timed cells; "
          f"timed estimate {est / 60:.0f} min + counting about 10-20 min; --mem {MEM[s]}")


if __name__ == "__main__":
    for s in ["sift", "gist", "t2i", "msong", "dbpedia", "msmarco"]: untuned(s)
    for s in ["sift", "gist"]: popkey(s)
