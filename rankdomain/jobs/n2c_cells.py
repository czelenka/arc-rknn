# Cell lists of the cost-ratio jobs (n2c_decode.sh): the timed compact cells of one s1 job (its json's
# "selected", k in KS_TIMED) and HRNN's fastest cell of every (k, target) from rankdomain/out/n2_kprofile.csv, grouped by K, the
# first line written twice (warm-up, as select_cells.py).
#   python rankdomain/jobs/n2c_cells.py   -> rankdomain/jobs/n2c/<short>/{arc_sel.txt, hrnn_cells_K<K>.txt}
import csv, json, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
JOBS = {"sift": ("s1_sift", "sift", ["10", "50", "100", "256"]), "t2i_holdout2": ("s1_t2i", "t2i", ["10", "50", "100", "256"]),
        "msmarco_holdout": ("s1_msmarco", "msmarco", ["10", "50", "100", "256"]), "sift_k500": ("p4m2_sift", "sift", ["500"])}
rows = list(csv.DictReader(open(ROOT / "rankdomain/out/n2_kprofile.csv")))
for short, (job, label, KS) in JOBS.items():
    D = ROOT / "results" / job / "out"; f = next(D.glob("arc_cpp_*_arc_kref100_dec.json")); js = json.load(open(f))
    out = ROOT / "rankdomain/jobs/n2c" / short; out.mkdir(parents=True, exist_ok=True)
    lines = [f"{k} {e.rsplit('|', 1)[0]} {int(float(e.rsplit('|', 1)[1]))}" for k in KS for e in js["selected"][k]]
    (out / "arc_sel.txt").write_text("\n".join(lines) + "\n", newline="\n")
    byK = {}
    for r in rows:
        if r["job"] != job or not r["fast_cfg"] or r["k"] not in KS: continue
        K, ef, th, m = [int(x.lstrip("Kefthm")) for x in r["fast_cfg"].split()]
        c = f"{r['k']} {ef} {th} {m}"
        if c not in byK.setdefault(K, []): byK[K].append(c)
    for K, cs in byK.items():
        (out / f"hrnn_cells_K{K}.txt").write_text("\n".join([cs[0]] + cs) + "\n", newline="\n")
    print(short, len(lines), "arc cells;", {K: len(v) for K, v in byK.items()}, "HRNN cells")
