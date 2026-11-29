# Build-cost table: a readout of existing logs, no compute.
#   python -I rankdomain/build_cost.py  -> rankdomain/out/build_cost.{md,csv}
# Every number is read from the file named in its row; a stage without a time in any log is "not logged".
# "derived" marks a difference of two logged stamps (exit_codes end times of consecutive driver steps, or two cumulative
# [Ns] counters of one process), not an estimate.
import os, re, csv, json, datetime

AG1 = "rankdomain/out/build_cost_src/ag1"
NODE = "cluster node, 32 CPUs (AMD EPYC 7313)"
GPU, CPU = "local RTX 4090 GPU", "local CPU (Ryzen 7 5800X)"
GAP = "rankdomain/out/build_cost_src/gaps"   # local re-runs of the untimed GPU-path stages (outputs checked equal to the shipped caches)
SETS = ["sift", "gist", "t2i", "msmarco", "msong", "dbpedia"]
JOB = {"sift": "s1_sift", "gist": "s1_gist", "t2i": "s1_t2i", "msmarco": "s1_msmarco", "msong": "p21_msong", "dbpedia": "p21_dbpedia"}
KEY = {"sift": "sift", "gist": "gist", "t2i": "t2i_holdout2", "msmarco": "msmarco_holdout", "msong": "msong_holdout2", "dbpedia": "dbpedia_holdout"}


def txt(p):
    return open(p, encoding="utf-8", errors="replace").read().replace("\r", "\n") if os.path.exists(p) else None


def num(p, pat, i=-1):
    t = txt(p); ms = re.findall(pat, t) if t else []
    return float(ms[i]) if ms else None


def diff(p, pa, pb):
    a, b = num(p, pa), num(p, pb)
    return None if a is None or b is None else b - a


def host(job):
    t = txt(f"results/{job}/out/manifest_start.txt") or txt(f"results/{job}/out/a13.env") or ""
    m = re.search(r"(?:host|on) (n\d+)", t); return m.group(1) if m else "?"


def export_wall(job):
    """arc_export.log has no timing: end stamp of the export step minus the end stamp of the step before it (driver runs steps in sequence)."""
    t = txt(f"results/{job}/out/exit_codes.txt") or ""
    L = [l for l in t.splitlines() if l.startswith("exit ")]
    for i, l in enumerate(L):
        if "/arc_export.log:" in l and i:
            ts = lambda s: datetime.datetime.fromisoformat(s.split()[2])
            return (ts(l) - ts(L[i - 1])).total_seconds()


rows = []
def row(s, stage, sec, dev, src, note=""):
    rows.append({"set": s, "stage": stage, "wall_s": None if sec is None else round(sec, 1), "device": dev, "source": src, "note": note})


# ---- HRNN builds in the protocol jobs (s1_<set>, p21_<set>), hrnn_build M 16 efC 400 nn_iters 10 nn_sample 50, 32 threads
for s in SETS:
    j = JOB[s]
    for K in (50, 100, 256, 500):
        p = f"results/{j}/out/build_K{K}.time"
        if os.path.exists(p): row(s, f"HRNN build K={K}", num(p, r"elapsed_s ([0-9.]+)"), f"{NODE}, {host(j)}", p, f"peak RSS {num(p, r'max_rss_kb ([0-9]+)') / 2**20:.1f} GiB")
        else: row(s, f"HRNN build K={K}", None, NODE, f"results/{j}/out/exit_codes.txt", "not built in this job (prebuilt index loaded): not logged")
# secondary HRNN builds from other jobs (same binary family, not the protocol jobs above)
for s, K, p, note in [
        ("sift", 50, "results/hrnn_kcurve_50/out/build_K50.time", "job hrnn_kcurve_50 (C2 record); build flags not in out/"),
        ("sift", 100, "results/hrnn_kcurve_100/out/build_K100.time", "job hrnn_kcurve_100 (C2 record); build flags not in out/"),
        ("sift", 256, "results/a13_sift/out/build_K256.time", "job a13_sift (node17), driver flags, 32 threads"),
        ("sift", 256, "results/p010_hrnn_k256/out/build_K256.time", "job p010 (node04); p010.env THREADS=16"),
        ("msmarco", 500, "results/same_node_msmarco_holdout_c2m/out/build_K500.time", "older same-node job (node37), same msmarco_holdout base")]:
    row(s, f"HRNN build K={K} (other job)", num(p, r"elapsed_s ([0-9.]+)"), NODE, p, note)

# ---- arc graph (k_ref 100, M 16, efC 200, 32 threads) and the export on the node
for s in SETS:
    j = JOB[s]; p = f"results/{j}/out/arc_build_arc_kref100_dec.json"; t = txt(p)
    row(s, "arc graph (k_ref 100, M 16, efC 200)", json.loads(t)["meta"]["arc_kref100_dec"]["build_s"] if t else None, f"{NODE}, {host(j)}", p)
    row(s, "arc_export (node)", export_wall(j), f"{NODE}, {host(j)}", f"results/{j}/out/exit_codes.txt", "derived: arc_export.log has no time; end stamp minus previous step's end stamp")

# ---- local exact kNN tables (the table the shipped c2m48 code was encoded from)
T = {
    "sift": (num(f"{GAP}/sift_table_K256.log", r"stage wall_s ([0-9.]+)"), f"{GAP}/sift_table_K256.log", "K = 256 table (knn_graph_gpu, float64): re-run 2026-10-12 (AG-P26g), GPU alone, output byte-equal to sift_knn256_f64.npy (2026-09-08 build untimed)"),
    "gist": (num("rankdomain/out/pre_j2/tables_gist1m.log", r"gist: built \(1000000, 400\) in ([0-9]+)s"), "rankdomain/out/pre_j2/tables_gist1m.log", "K = 400 table rd_gist_knn400.npy (codepack reads it), 2026-09-18"),
    "t2i": (num("data/hrnn/split_prep_table_t2i.log", r"\[ *([0-9]+)s\] data/cache/rd_t2i_holdout2_knn257"), "data/hrnn/split_prep_table_t2i.log", "K = 257 + kNN id cache; restart after a killed first run (data/hrnn/split_prep_table.log, 1353 s lost at row 896064)"),
    "msmarco": (num("rankdomain/out/pre_j2/holdout_cols_msmarco.log", r"knn256\.npy: \(999000, 256\) in ([0-9]+)s"), "rankdomain/out/pre_j2/holdout_cols_msmarco.log", "K = 256 (knn_graph_gpu via codepack.base_table), 2026-09-23"),
    "msong": (num("data/hrnn/split_prep_table.log", r"\[ *([0-9]+)s\] data/cache/rd_msong_holdout2_knn257"), "data/hrnn/split_prep_table.log", "K = 257 + kNN id cache"),
    "dbpedia": (num("data/hrnn/dbpedia_holdout/table.log", r"\[ *([0-9]+)s\] data/cache/rd_dbpedia_holdout_knn257"), "data/hrnn/dbpedia_holdout/table.log", "K = 257 float64 streamed + kNN id cache"),
}
for s in SETS: row(s, "exact kNN table", T[s][0], GPU, T[s][1], T[s][2])
row("sift", "exact kNN table K=512 (P2.5 rebuild)", num("rankdomain/jobs/p25_prep.log", r"\[ *([0-9]+)s\] table done", 0), GPU, "rankdomain/jobs/p25_prep.log", "columns 1..256 bitwise equal to sift_knn256_f64.npy; GPU shared")
row("msmarco", "exact kNN table K=512 (P2.5 rebuild)", num("rankdomain/jobs/p25_prep.log", r"\[ *([0-9]+)s\] table done", 1), GPU, "rankdomain/jobs/p25_prep.log", "columns 1..256 bitwise equal; GPU shared (AG-15 budget incident)")
# kNN id cache (float32 ids / d^2 of 256 neighbours that pd_lists reads); inside the table run for the re-split sets
p = "data/hrnn/split_prep_truth_b.log"
row("sift", "kNN id cache (edges input)", num(p, r"\[ *([0-9]+)s\] data/cache/rd_sift_knnI256"), GPU, p, "split_prep.py knncache")
row("gist", "kNN id cache (edges input)", diff(p, r"\[ *([0-9]+)s\] data/cache/rd_sift_knnI256", r"\[ *([0-9]+)s\] data/cache/rd_gist_knnI256"), GPU, p, "derived: cumulative counter minus the sift stamp")
row("msmarco", "kNN id cache (edges input)", num(f"{GAP}/msmarco_knncache.log", r"stage wall_s ([0-9.]+)"), GPU, f"{GAP}/msmarco_knncache.log",
    "policy_probe.py kNN block re-run 2026-10-12 (AG-P26g), GPU alone, load + GPU pass + writes; byte-equal to the shipped cache (2026-10-06 build untimed)")

# ---- code: c2m48 encode (GPU, codec.py) + head / P1 constraint / pack (CPU), `codepack.py <ds> c2m48 --pack`
for s in SETS:
    p = f"{AG1}/pack48_{KEY[s]}.log"
    enc = num(p, r"c2m48: 48 knots .*?B/pt +\[([0-9]+)s\]"); pk = num(p, r"wrote data/cache/code_\S+ \([0-9.]+ MB\) \[([0-9]+)s\]")
    row(s, "code encode (c2m48)", enc, GPU, p.replace(AG1, "<AG-1 scratchpad>/ag1"))
    row(s, "code pack (head, P1 constraint, rows)", pk, CPU, p.replace(AG1, "<AG-1 scratchpad>/ag1"),
        "P1 all-knot constraint 1263 s of it" if s == "msmarco" else "")

# ---- edges: power-distance lists k_pd 100 at W 128 (pd_lists.py / split_prep.py pdc, CPU sort on the kNN id cache), then cut to W 64 (edges_cap.py, untimed)
E = {
    "sift": (num("data/hrnn/edges_cap_b.log", r"\[ *([0-9]+)s\] sift k_pd=100"), "data/hrnn/edges_cap_b.log", "pd_lists.py from rd_sift_knnI256 (process counter)"),
    "gist": (num("data/hrnn/edges_cap_b.log", r"\[ *([0-9]+)s\] gist k_pd=100"), "data/hrnn/edges_cap_b.log", "pd_lists.py from rd_gist_knnI256 (process counter)"),
    "t2i": (diff("data/hrnn/split_prep_pdc_t2i.log", r"\[ *([0-9]+)s\] \S+pdc256_W512", r"\[ *([0-9]+)s\] \S+pdc100_W128"), "data/hrnn/split_prep_pdc_t2i.log", "derived: pdc100 stamp minus the pdc256 stamp of the same process"),
    "msmarco": (num(f"{GAP}/msmarco_edges_W128.log", r"stage wall_s ([0-9.]+)"), f"{GAP}/msmarco_edges_W128.log", "pd_lists.py from rd_msmarco_holdout_knnI256 (process counter), re-run 2026-10-12 (AG-P26g), md5-equal to the shipped lists"),
    "msong": (diff("data/hrnn/split_prep_pdc_msong.log", r"\[ *([0-9]+)s\] \S+pdc256_W512", r"\[ *([0-9]+)s\] \S+pdc100_W128"), "data/hrnn/split_prep_pdc_msong.log", "derived: pdc100 stamp minus the pdc256 stamp of the same process"),
    "dbpedia": (diff("data/hrnn/dbpedia_holdout/pdc_cap.log", r"\[ *([0-9]+)s\] \S+pdc256_W512", r"\[ *([0-9]+)s\] \S+pdc100_W128"), "data/hrnn/dbpedia_holdout/pdc_cap.log", "derived: pdc100 stamp minus the pdc256 stamp of the same process"),
}
for s in SETS:
    row(s, "edges (k_pd 100, W 128 lists)", E[s][0], CPU, E[s][1], E[s][2])
    row(s, "edges cut to W 64 (edges_cap.py)", num(f"{GAP}/edges_cap_W64_{KEY[s]}.log", r"stage wall_s ([0-9.]+)"), CPU, f"{GAP}/edges_cap_W64_{KEY[s]}.log",
        "re-run 2026-10-12 (AG-P26g), process wall, md5-equal to the shipped W 64 files (original lines carry no stamp)")

# ---- SIFT-10M local pipeline (big_prep.py); cluster stages (arc graph, HRNN) not read here
D = "data/sift10m"
row("sift10m", "exact kNN table K=257 + kNN ids", num(f"{D}/table_10m.log", r"\[ *([0-9]+)s\] done"), GPU, f"{D}/table_10m.log", "GPU shared with other agents for the first part (AG-9 20:30)")
row("sift10m", "table check (1,000 rows brute force)", num(f"{D}/checktable_10m.log", r"\[ *([0-9]+)s\] done"), GPU, f"{D}/checktable_10m.log", "check, not a build stage")
row("sift10m", "code (c2m48 encode + pack)", num(f"{D}/code_10m.log", r"\[ *([0-9]+)s\] done"), f"{GPU} + {CPU}", f"{D}/code_10m.log", "encode 584 s (AG-9.md), pack phase 1037 s (log), rest load / check")
row("sift10m", "edges (k_pd 100, W 64)", num(f"{D}/edges_10m.log", r"\[ *([0-9]+)s\] done"), CPU, f"{D}/edges_10m.log", "big_prep.py edges, bucketed sort")
row("sift10m", "arc_export (local)", num(f"{D}/export_10m.log", r"\[ *([0-9]+)s\] done"), GPU, f"{D}/export_10m.log")
row("sift10m", "truth k 10/100/256 (both halves)", num(f"{D}/truth_10m.log", r"\[ *([0-9]+)s\] done"), GPU, f"{D}/truth_10m.log", "evaluation input, not a build stage")
row("sift10m", "arc graph / HRNN build (cluster)", None, NODE, "review/J2_progress.md (SIFT-10M submitted)", "not returned yet")

# ---- CPU-only path from HRNN's NN-descent graph (SIFT), job a13_sift
A = "results/a13_sift/out"
for st, name, note in [("build", "HRNN build K=256 (NN-descent graph)", "hrnn_build, driver flags"),
                       ("extract", "extract kNN lists from hrnn index", ""),
                       ("code", "code from NN-descent lists (CPU)", f"encode {num(f'{A}/codepack_sift_nd.log', r'B/pt +\[([0-9]+)s\]'):.0f} s + pack {num(f'{A}/codepack_sift_nd.log', r'MB\) \[([0-9]+)s\]'):.0f} s (codepack_sift_nd.log)"),
                       ("edges", "edges from NN-descent lists (CPU)", "pd_lists wall 51.5 s inside (a13_sift_nd_edges.json)"),
                       ("code_exact", "code from the exact table (CPU, comparison)", "reproduces the shipped 78 B rows and integer arrays byte for byte; the float64 class centres differ (K_stage2 A13)")]:
    row("sift (A13)", name, num(f"{A}/stage_{st}.time", r"wall_s ([0-9.]+)"), f"{NODE}, {host('a13_sift')}", f"{A}/stage_{st}.time", note)
row("sift (A13)", "arc graph (simulator build, k_ref 100, M 16)", json.loads(txt(f"{A}/a13_sift_nd_sim.json"))["units"]["sift_nd"]["graph_wall_s"], f"{NODE}, {host('a13_sift')}",
    f"{A}/a13_sift_nd_sim.json", "units.sift_nd.graph_wall_s; sim_graph.py, 32 threads, 'built in 41s' in a13_sim_graph_sift_nd.log")

# ---- CPU-only path and HRNN K = 256 / 500 in one job per set (rankdomain/jobs/a13_set.sh, jobs a13_<set>);
# SIFT: arc stages from job a13_sift, HRNN K = 256 / 500 from a13_sift_hrnn. BUILD_COST_RESULTS=<dir> reads another results root.
RES = os.environ.get("BUILD_COST_RESULTS", "results")
QK = (10, 100, 256)


def a13x(s):
    key = KEY[s]; tag = key + "_nd"; aj = "a13_sift" if s == "sift" else f"a13_{s}"; hj = "a13_sift_hrnn" if s == "sift" else aj
    A, H = f"{RES}/{aj}/out", f"{RES}/{hj}/out"
    hostof = lambda d: (re.search(r"(?:host|on) (n\d+)", txt(f"{d}/a13.env") or "") or [None, "?"])[1]
    st = lambda d, n: num(f"{d}/stage_{n}.time", r"wall_s ([0-9.]+)")
    js = lambda n: json.loads(txt(f"{A}/a13_{tag}_{n}.json")) if os.path.exists(f"{A}/a13_{tag}_{n}.json") else None
    sim, ho, ed = js("sim"), js("heldout"), js("edges")
    r = {"set": s, "arc_job": aj, "arc_node": hostof(A), "hrnn_job": hj, "hrnn_node": hostof(H),
         "knn_s": num(f"{A}/build_K256.time", r"elapsed_s ([0-9.]+)"), "extract_s": st(A, "extract"), "code_s": st(A, "code"),
         "edges_s": st(A, "edges"), "graph_s": sim["units"][tag]["graph_wall_s"] if sim else None,
         "hrnn256_s": num(f"{H}/build_K256.time", r"elapsed_s ([0-9.]+)"), "hrnn500_s": num(f"{H}/build_K500.time", r"elapsed_s ([0-9.]+)"),
         "hrnn256_rss_gib": (num(f"{H}/build_K256.time", r"max_rss_kb ([0-9]+)") or 0) / 2**20 or None,
         "hrnn500_rss_gib": (num(f"{H}/build_K500.time", r"max_rss_kb ([0-9]+)") or 0) / 2**20 or None,
         "encode_s": num(f"{A}/codepack_{tag}.log", r"B/pt +\[([0-9]+)s\]"), "pack_s": num(f"{A}/codepack_{tag}.log", r"MB\) \[([0-9]+)s\]")}
    parts = [r[k] for k in ("knn_s", "extract_s", "code_s", "edges_s", "graph_s")]
    r["arc_total_s"] = round(sum(parts), 1) if all(v is not None for v in parts) else None
    r["ratio_K256"] = round(r["arc_total_s"] / r["knn_s"], 2) if r["arc_total_s"] and r["knn_s"] else None   # the arc job's own K = 256 build (same node)
    r["ratio_K500"] = round(r["arc_total_s"] / r["hrnn500_s"], 2) if r["arc_total_s"] and r["hrnn500_s"] else None
    q = {}
    if ho:
        for k in QK:
            for arm in ("code_nd", "code_ex"):
                v = ho["results"][arm].get(str(k), {}); q[f"{arm}_R{k}"] = v.get("recall_micro"); q[f"{arm}_P{k}"] = v.get("precision_micro")
        q["heldout_nq"] = ho["nq"]
    if ed: q["edge_recall"], q["edge_precision"] = ed["entry_recall"], ed["entry_precision"]
    if sim:
        bx, bn = sim["units"][f"{tag}_ex"]["best"], sim["units"][tag]["best"]
        rr = [bn[k][t]["ndc"] / bx[k][t]["ndc"] for k in bx for t in bx[k] if bn.get(k, {}).get(t) and bx[k][t]]
        q["ndc_ratio_min"], q["ndc_ratio_max"], q["ndc_cells"] = (min(rr), max(rr), len(rr)) if rr else (None, None, 0)
    r["q"] = q
    for name, v, d, src in [("HRNN build K=256 (NN-descent graph, arc path stage 1)", r["knn_s"], A, f"{A}/build_K256.time"),
                            ("extract kNN lists from hrnn index", r["extract_s"], A, f"{A}/stage_extract.time"),
                            ("code from NN-descent lists (CPU)", r["code_s"], A, f"{A}/stage_code.time"),
                            ("edges from NN-descent lists (CPU, k_pd 100, W 64)", r["edges_s"], A, f"{A}/stage_edges.time"),
                            ("arc graph (simulator build, k_ref 100, M 16, efC 200)", r["graph_s"], A, f"{A}/a13_{tag}_sim.json"),
                            ("HRNN build K=256 (same-node pair)", r["hrnn256_s"], H, f"{H}/build_K256.time"),
                            ("HRNN build K=500 (same-node pair)", r["hrnn500_s"], H, f"{H}/build_K500.time")]:
        if s == "sift" and d == A: continue   # SIFT's arc stages are the "sift (A13)" rows above
        if s != "sift" and name.startswith("HRNN build K=256 (same"): continue   # one job: the same build as stage 1
        row(f"{s} (A13x)", name, v, f"{NODE}, {hostof(d)}", src, "not fetched yet" if v is None else "")
    return r


A13X = [a13x(s) for s in SETS]

# ---- summary
def get(s, stage):
    v = [r["wall_s"] for r in rows if r["set"] == s and r["stage"] == stage]
    return v[0] if v else None

summ = []
for s in SETS:
    parts = {"table": get(s, "exact kNN table"), "ids": get(s, "kNN id cache (edges input)") if s in ("sift", "gist", "msmarco") else 0.0,
             "code": None if get(s, "code encode (c2m48)") is None else get(s, "code encode (c2m48)") + get(s, "code pack (head, P1 constraint, rows)"),
             "edges": None if None in (get(s, "edges (k_pd 100, W 128 lists)"), get(s, "edges cut to W 64 (edges_cap.py)")) else
                      get(s, "edges (k_pd 100, W 128 lists)") + get(s, "edges cut to W 64 (edges_cap.py)"), "graph": get(s, "arc graph (k_ref 100, M 16, efC 200)")}
    known = {k: v for k, v in parts.items() if v is not None}; missing = [k for k, v in parts.items() if v is None]
    tot = sum(known.values())
    alt = ""
    if s == "sift":
        k512 = get(s, "exact kNN table K=512 (P2.5 rebuild)"); alt = f"with the K=512 table instead: {tot - (parts['table'] or 0) + k512:.0f} s"
    h256 = get(s, "HRNN build K=256"); h500 = get(s, "HRNN build K=500"); star = ["", ""]
    if h256 is None and get(s, "HRNN build K=256 (other job)") is not None: h256 = get(s, "HRNN build K=256 (other job)"); star[0] = "*"
    if h500 is None and get(s, "HRNN build K=500 (other job)") is not None: h500 = get(s, "HRNN build K=500 (other job)"); star[1] = "*"
    x = next(r for r in A13X if r["set"] == s)   # a13_<set> jobs (same node type) fill the remaining K = 500 gaps
    if h500 is None and x["hrnn500_s"] is not None: h500 = x["hrnn500_s"]; star[1] = "*"
    summ.append({"set": s, "table_s": parts["table"], "id_cache_s": parts["ids"], "code_s": parts["code"], "edges_s": parts["edges"], "graph_s": parts["graph"],
                 "arc_total_s": round(tot, 1), "missing": "+".join(missing), "alt": alt, "hrnn_K256_s": h256, "hrnn_K500_s": h500, "star": star,
                 "ratio_K256": round(tot / h256, 2) if h256 else None, "ratio_K500": round(tot / h500, 2) if h500 else None})
a13 = sum(get("sift (A13)", st) for st in ("HRNN build K=256 (NN-descent graph)", "extract kNN lists from hrnn index", "code from NN-descent lists (CPU)",
                                            "edges from NN-descent lists (CPU)", "arc graph (simulator build, k_ref 100, M 16)"))

OUTD = os.environ.get("BUILD_COST_OUT", "rankdomain/out"); os.makedirs(OUTD, exist_ok=True)   # BUILD_COST_OUT: test runs write elsewhere
with open(f"{OUTD}/build_cost.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

fmt = lambda v: "not logged" if v is None else f"{v:.0f}" if v >= 10 else f"{v:.1f}"
L = ["# Build cost (J2 P2.6)", "",
     "Readout of existing logs by `rankdomain/build_cost.py` (no compute). Wall seconds per stage. Cluster stages ran on one node of "
     "32 CPUs (AMD EPYC 7313), multi-threaded and unpinned, and are untimed in the protocol's sense (one run each). Local stages ran on "
     "the workstation (RTX 4090 GPU, Ryzen 7 5800X CPU), several of them while other agents shared the GPU. GPU and CPU numbers come "
     "from different hardware and are not comparable one to one. 'derived' = difference of two logged stamps. Stages the original logs left "
     "untimed (SIFT K = 256 table, MSMARCO kNN id cache and W 128 lists, the W 64 cuts) were re-run alone on the workstation on 2026-10-12 "
     "with outputs byte-equal to the shipped caches (`" + GAP + "/`).", "",
     "## Summary per set (shipped compact tier: c2m48 code, 78 B row; edges k_pd 100, W 64; arc graph k_ref 100)", "",
     "| set | table | kNN id cache | code (encode + pack) | edges (W 128 lists + W 64 cut) | arc graph | arc total (GPU path) | not logged | HRNN K=256 | HRNN K=500 | total / HRNN 256 | total / HRNN 500 |",
     "|---|---|---|---|---|---|---|---|---|---|---|---|"]
for r in summ:
    L.append(f"| {r['set']} | {fmt(r['table_s'])} | {'in table' if r['id_cache_s'] == 0.0 else fmt(r['id_cache_s'])} | {fmt(r['code_s'])} | {fmt(r['edges_s'])} | {fmt(r['graph_s'])} | "
             f"{r['arc_total_s']:.0f}{' + not logged' if r['missing'] else ''} | {r['missing'] or '-'} | {fmt(r['hrnn_K256_s'])}{r['star'][0]} | {fmt(r['hrnn_K500_s'])}{r['star'][1]} | "
             f"{r['ratio_K256'] if r['ratio_K256'] and not r['missing'] else '-'} | {r['ratio_K500'] if r['ratio_K500'] and not r['missing'] else '-'} |")
L += ["", "(*) HRNN time from another job on the same node type (no build in the protocol job, which loaded a prebuilt index): SIFT K=256 = job a13_sift "
      "(driver flags, 32 threads; job p010 measured 175.5 s), MSMARCO K=500 = job same_node_msmarco_holdout_c2m (node37). GIST K=500 and SIFT K=500: job a13_gist / a13_sift_hrnn (A13x) when fetched, else no build time anywhere.",
      "", f"CPU-only path (A13, SIFT, cluster node17): HRNN build K=256 + extract + code + edges + arc graph = {a13:.0f} s "
      f"(the HRNN K=256 build alone {get('sift (A13)', 'HRNN build K=256 (NN-descent graph)'):.0f} s), against HRNN K=256 {get('sift (A13)', 'HRNN build K=256 (NN-descent graph)'):.0f} s on the same node "
      f"(ratio {a13 / get('sift (A13)', 'HRNN build K=256 (NN-descent graph)'):.1f}). Quality (review/K_stage2.md, A13): held-out recall 0.9997 / 0.9982 / 0.9972 vs 0.9998 / 0.9982 / 0.9967 (exact), "
      "precision 0.9970 / 0.9933 / 0.9942 vs 0.9971 / 0.9937 / 0.9952 at k = 10 / 100 / 256; edges entry recall 0.9993, precision 0.9995 against the exact lists; "
      "simulator distance computations NN-descent / exact 0.952-1.003.", ""]
for r in summ:
    if r["alt"]: L.append(f"- {r['set']}: {r['alt']} (that table is a K=512 rebuild, a superset of the K=256 table, so an upper bound).")
f2 = lambda v: "-" if v is None else f"{v:.2f}"
fx = lambda v: "-" if v is None else fmt(v)
f4 = lambda v: "-" if v is None else f"{v:.4f}"
L += ["", "## CPU-only path on one node (A13x)", "",
      "Jobs `a13_<set>` (`rankdomain/jobs/a13_set.sh`): HRNN's NN-descent kNN graph (hrnn_build K_knng 256, driver flags) -> extract -> "
      "code (codepack CLI on the CPU: c2m48, P1, K_H 64, knot drop) -> edges (pd_lists.py, k_pd 100, W 64) -> arc graph (simulator build, "
      "k_ref 100, M 16, efC 200), and HRNN's own builds at K = 256 and 500, all in one job on one cluster node (32 CPUs, AMD EPYC 7313), "
      "no GPU, untimed in the protocol's sense (one run each). The first arc stage is the K = 256 build itself, so the arc total contains "
      "HRNN's K = 256 build. SIFT: arc stages from A13 (job a13_sift), HRNN K = 256 / 500 from job a13_sift_hrnn (another node of the same type; its K = 256 time shows the node-to-node spread). "
      "total / HRNN 256 divides by the arc job's own K = 256 build (same node); total / HRNN 500 by the K = 500 column. "
      "Wall seconds; '-' = job not fetched yet.", "",
      "| set | kNN graph (HRNN K=256 build) | extract | code (encode + pack) | edges | arc graph | arc total (CPU) | HRNN K=256 | HRNN K=500 | total / HRNN 256 | total / HRNN 500 | nodes (arc / HRNN) |",
      "|---|---|---|---|---|---|---|---|---|---|---|---|"]
for r in A13X:
    cd = "-" if r["code_s"] is None else f"{r['code_s']:.0f} ({fx(r['encode_s'])} + {fx(r['pack_s'])})"
    L.append(f"| {r['set']} | {fx(r['knn_s'])} | {fx(r['extract_s'])} | {cd} | {fx(r['edges_s'])} | {fx(r['graph_s'])} | {fx(r['arc_total_s'])} | "
             f"{fx(r['hrnn256_s'])} | {fx(r['hrnn500_s'])} | {f2(r['ratio_K256'])} | {f2(r['ratio_K500'])} | {r['arc_node']} / {r['hrnn_node']} |")
L += ["", "Peak RSS of HRNN's builds (GiB, K = 256 / 500): " + "; ".join(f"{r['set']} {f2(r['hrnn256_rss_gib'])} / {f2(r['hrnn500_rss_gib'])}" for r in A13X) + ".",
      "", "Quality of the CPU path (held-out test half, arc_search's membership test, micro averages; code from NN-descent (nd) vs code from "
      "the exact table (ex); edges entry recall / precision against the exact lists; simulator distance computations nd / ex over k in "
      "{10, 100, 256} x targets):", "",
      "| set | queries | recall nd / ex k=10 | k=100 | k=256 | precision nd / ex k=10 | k=100 | k=256 | edges recall / precision | ndc nd / ex |",
      "|---|---|---|---|---|---|---|---|---|---|"]
for r in A13X:
    q = r["q"]; pr = lambda m, k: f"{f4(q.get(f'code_nd_{m}{k}'))} / {f4(q.get(f'code_ex_{m}{k}'))}"
    L.append(f"| {r['set']} | {q.get('heldout_nq', '-')} | {pr('R', 10)} | {pr('R', 100)} | {pr('R', 256)} | {pr('P', 10)} | {pr('P', 100)} | {pr('P', 256)} | "
             f"{f4(q.get('edge_recall'))} / {f4(q.get('edge_precision'))} | {f"{f2(q['ndc_ratio_min'])}-{f2(q['ndc_ratio_max'])} ({q['ndc_cells']} cells)" if q.get('ndc_cells') else '-'} |")
L += ["", "## All stages", "", "| set | stage | wall s | device | source | note |", "|---|---|---|---|---|---|"]
for r in rows: L.append(f"| {r['set']} | {r['stage']} | {fmt(r['wall_s'])} | {r['device']} | `{r['source']}` | {r['note']} |")
L += ["", "`<AG-1 scratchpad>` = " + AG1 + " (session scratchpad, not in the repository)."]
open(f"{OUTD}/build_cost.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
print("\n".join(L[:20 + len(summ)]))
