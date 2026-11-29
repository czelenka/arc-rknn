# Timed run of one Arc configuration per recall target at the four tuned k, timed on the
# test queries next to Arc's per-k cells and HRNN's fastest cells. Cell dirs for rankdomain/jobs/n2f_decode.sh, run with
# --env N2F_CELLS=rankdomain/jobs/w19/o_<set> (launch lines: rankdomain/jobs/w19_launch.sh).
#   python rankdomain/jobs/w19_cells.py    -> rankdomain/jobs/w19/o_<set>/{job.env, o/{group.env, arc_sel.txt, hrnn_cells_K<K>.txt, map.csv}}
# Group o, k in 10, 50, 100, 256, targets 0.9-0.99, variant ft. Per (k, target) three cells in one job:
#   one   Arc with the configuration of rankdomain/out/w19/onecfg.csv for this target (rankdomain/w19_onecfg.py: chosen on the tuning queries
#         of the s1 / p21 counting passes, the same configuration at every k);
#   tuned Arc's selected cell at this k (rankdomain/out/n2_kprofile_ft.csv arc_cfg, job n2f_<set>@s1), re-timed;
#   hrnn  HRNN's fastest index and cell at this k (fast_cfg), re-timed.
# o/map.csv: k, target, the three cells, the n2f times of tuned and hrnn, and the ratio of distance computations one / best per k on the tuning
# queries (onecfg.csv). Estimate: the n2f call durations of tuned (x (1 + that ratio) for one) and hrnn (exit_codes.txt of results/n2f_<set>).
import csv, re, pathlib, collections, datetime
ROOT = pathlib.Path(__file__).resolve().parents[2]; RES = ROOT / "results"; OUTD = ROOT / "rankdomain/out"; CELLD = ROOT / "rankdomain/jobs/w19"
DS = {"sift": "sift-128-euclidean", "gist": "gist-960-euclidean", "t2i": "t2i_holdout2", "msong": "msong_holdout2", "dbpedia": "dbpedia_holdout",
      "msmarco": "msmarco_holdout"}
NAME = {"sift": "SIFT", "gist": "GIST", "t2i": "T2I", "msong": "Msong", "dbpedia": "DBpedia", "msmarco": "MSMARCO"}
MEM = {"gist": 160000, "msong": 160000, "dbpedia": 200000, "msmarco": 160000, "sift": 120000, "t2i": 120000}   # n2f_cells.py MEM
TUNED = [10, 50, 100, 256]; T = ["0.9", "0.95", "0.98", "0.99"]; G = "64"
PRE = "arc_kref100_dec:c2m48:"


def durations(s):
    """{cell log basename: seconds} of the n2f_<s> run (w18t_cells.py durations)"""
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


def onecfg(s):
    P = {(int(r["k"]), r["target"]): r for r in csv.DictReader(open(OUTD / "n2_kprofile_ft.csv")) if r["job"] == f"n2f_{s}@s1"}
    O = {str(float(r["target"])): r for r in csv.DictReader(open(OUTD / "w19/onecfg.csv")) if r["set"] == NAME[s]}
    dur = durations(s); arc, hr, rows, est, miss = [], collections.defaultdict(list), [], 0.0, []
    for k in TUNED:
        for t in T:
            r = P[k, t]; o = O[str(float(t))]; nr = float(o[f"ratio_k{k}"])
            key, g = r["arc_cfg"].split(" g"); K, ef, th, m = [int(x.lstrip("Kefthm")) for x in r["fast_cfg"].split()]
            one = f"{o['config']}:pl"; a1 = f"{k} {PRE}{one} {G}"; a2 = f"{k} {PRE}{key} {g}"; h = f"{k} {ef} {th} {m}"
            rows.append(dict(k=k, target=t, one_cell=f"{one} g{G}", arc_cell=r["arc_cfg"], hrnn_cell=r["fast_cfg"], n2f_arc_ms=r["arc_ms"],
                             n2f_hrnn_ms=r["fast_ms"], n2f_ratio=r["fast_ratio"], ndc_ratio_tune=o[f"ratio_k{k}"]))
            n = f"arc_ft_k{k}_{key.replace(':', '-')}_g{g}.log"
            if n not in dur: miss.append(n)
            if a2 not in arc: arc.append(a2); est += dur.get(n, 0)
            if a1 not in arc: arc.append(a1); est += dur.get(n, 0) * nr
            if h not in hr[K]:
                hr[K].append(h); n = f"hrnn_K{K}_k{k}_ef{ef}_th{th}_m{m}.log"
                if n in dur: est += dur[n]
                else: miss.append(n)
    d = CELLD / f"o_{s}"
    write(d / "job.env", [f"DS={DS[s]}", "SETGROUPS=o"])
    write(d / "o/group.env", ["MODE=time", "KS=" + ",".join(map(str, TUNED)), "CODE_NAME=c2m48", "KTAB=", "VARIANTS=ft", "HRNN_SERVE=1", f"SRC=n2f_{s}@s1"])
    write(d / "o/arc_sel.txt", arc)
    for K, ls in sorted(hr.items()): write(d / f"o/hrnn_cells_K{K}.txt", ls)
    with open(d / "o/map.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)
    same = sum(r["one_cell"] == r["arc_cell"] for r in rows)
    print(f"o_{s}: {len(arc)} arc cells ({same} of 16 combinations use the same cell tuned and one), HRNN " +
          ", ".join(f"K{K} {len(v)}" for K, v in sorted(hr.items())) +
          f"; timed estimate {est / 60:.0f} min (n2f durations{'; none for ' + ' '.join(sorted(set(miss))) if miss else ''}); --mem {MEM[s]}")


if __name__ == "__main__":
    for s in ["sift", "gist", "t2i", "msong", "dbpedia", "msmarco"]: onecfg(s)
