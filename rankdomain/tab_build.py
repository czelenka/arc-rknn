# Build cost table. Wall seconds of the arc index (compact tier, shipped variant) and the ratio to HRNN's build at
# K = 256 and K = 500, on the GPU path (table, id cache, code, edges, arc graph; workstation GPU plus cluster-node graph build) and on the
# CPU-only path (rows '<set> (A13)' / '<set> (A13x)': one cluster node, HRNN's NN-descent graph as stage 1, extract, code, edges, arc graph).
# Read from rankdomain/out/build_cost.csv with the grouping of rankdomain/build_cost.py (its summary block and CPU block).
#   python -I rankdomain/tab_build.py -> rankdomain/paper/tab/build.tex
import csv, pathlib, re

SETS = ["sift", "gist", "t2i", "msong", "dbpedia", "msmarco"]
NM = dict(sift="SIFT", gist="GIST", t2i="T2I", msong="Msong", dbpedia="DBpedia", msmarco="MSMARCO")
R = list(csv.DictReader(open("rankdomain/out/build_cost.csv")))


def get(s, stage, prefix=False, first=True):
    v = [r for r in R if r["set"] == s and (r["stage"].startswith(stage) if prefix else r["stage"] == stage)]
    v = [float(r["wall_s"]) for r in v if r["wall_s"] != ""]
    return v[0] if v else None


# ---- GPU path
gpu = {}
for s in SETS:
    parts = dict(table=get(s, "exact kNN table"), ids=get(s, "kNN id cache (edges input)") if s in ("sift", "gist", "msmarco") else 0.0,
                 code=get(s, "code encode (c2m48)") + get(s, "code pack (head, P1 constraint, rows)"),
                 edges=get(s, "edges (k_pd 100, W 128 lists)") + get(s, "edges cut to W 64 (edges_cap.py)"), graph=get(s, "arc graph (k_ref 100, M 16, efC 200)"))
    assert all(v is not None for v in parts.values()), (s, parts)
    tot = sum(parts.values())
    h256, h500, star = get(s, "HRNN build K=256"), get(s, "HRNN build K=500"), ["", ""]
    if h256 is None:
        h256 = get(s, "HRNN build K=256 (other job)"); star[0] = "*"
    if h500 is None:
        h500 = get(s, "HRNN build K=500 (other job)"); star[1] = "*"
    if h500 is None:
        h500 = get(f"{s} (A13x)", "HRNN build K=500 (same-node pair)"); star[1] = "*"
    gpu[s] = dict(tot=tot, h256=h256, h500=h500, star=star, r256=tot / h256, r500=tot / h500)
# unserved all-knot pack step on the MSMARCO GPU path: the csv note says "P1 all-knot constraint 1263 s of it"
mm = next(r for r in R if r["set"] == "msmarco" and r["stage"].startswith("code pack"))
unserved_gpu = float(re.search(r"constraint ([0-9]+) s of it", mm["note"]).group(1))
gpu_served_msmarco = ((gpu["msmarco"]["tot"] - unserved_gpu) / gpu["msmarco"]["h256"], (gpu["msmarco"]["tot"] - unserved_gpu) / gpu["msmarco"]["h500"])

# ---- CPU path
cpu = {}
for s in SETS:
    A = f"{s} (A13)" if s == "sift" else f"{s} (A13x)"
    knn, ext = get(A, "HRNN build K=256 (NN-descent graph", True), get(A, "extract kNN lists from hrnn index")
    code, edges = get(A, "code from NN-descent lists (CPU)"), get(A, "edges from NN-descent lists (CPU", True)
    graph = get(A, "arc graph (simulator build", True)
    h500 = get(f"{s} (A13x)", "HRNN build K=500 (same-node pair)")
    parts = [knn, ext, code, edges, graph]
    assert all(v is not None for v in parts) and h500, (s, parts, h500)
    tot = sum(parts)
    cpu[s] = dict(tot=tot, knn=knn, h500=h500, r256=tot / knn, r500=tot / h500)
UNSERVED_CPU = 8197.0   # 8,197 s of the MSMARCO CPU pack phase are the all-knot constraint (log stamps; not in build_cost.csv)
cpu_served_msmarco = ((cpu["msmarco"]["tot"] - UNSERVED_CPU) / cpu["msmarco"]["knn"], (cpu["msmarco"]["tot"] - UNSERVED_CPU) / cpu["msmarco"]["h500"])

fx = lambda v: f"{v:,.0f}".replace(",", "{,}")
L = [r"\begin{tabular}{lrrrrrr}", r"\toprule",
     r" & \multicolumn{3}{c}{GPU path} & \multicolumn{3}{c}{CPU path} \\", r"\cmidrule(lr){2-4}\cmidrule(lr){5-7}",
     r" & s & $\times$256 & $\times$500 & s & $\times$256 & $\times$500 \\", r"\midrule"]
pr = []
for s in SETS:
    g, c = gpu[s], cpu[s]
    mk = r"$^{\ddagger}$" if s == "msmarco" else ""
    gt, g256, g500, ct, c256, c500 = g["tot"], g["r256"], g["r500"], c["tot"], c["r256"], c["r500"]
    if s == "msmarco":   # served variant only: as run minus the unserved all-knot pack step (log stamps)
        gt, ct = gt - unserved_gpu, ct - UNSERVED_CPU; (g256, g500), (c256, c500) = gpu_served_msmarco, cpu_served_msmarco
    row = [NM[s], fx(gt) + mk, f"{g256:.1f}{g['star'][0]}", f"{g500:.1f}{g['star'][1]}", fx(ct) + mk, f"{c256:.1f}", f"{c500:.1f}" + ("*" if s == "sift" else "")]   # SIFT CPU-path K=500 from job a13_sift_hrnn
    L.append(" & ".join(row) + r" \\"); pr.append(row)
L += [r"\bottomrule", r"\end{tabular}"]
out = pathlib.Path("rankdomain/paper/tab"); out.mkdir(parents=True, exist_ok=True)
hdr = ("% T4 build cost (rankdomain/tab_build.py from rankdomain/out/build_cost.csv). Wall seconds of the shipped compact-tier variant; ratio = arc total / HRNN build at K = 256 / 500.\n"
       "% GPU path: workstation GPU (table, code, edges) plus cluster-node graph build, mixed hardware; CPU path: one cluster node (32 CPUs), HRNN's NN-descent graph is stage 1.\n"
       "% *: HRNN time from another job of the same node type (no HRNN build in the protocol job). \\ddagger: MSMARCO served variant only, i.e. as run minus the unserved\n"
       "% all-knot pack step (GPU path 1263 s, CPU path 8197 s, K2:167), estimated from log stamps, not re-run.\n")
(out / "build.tex").write_text(hdr + "\n".join(L) + "\n", encoding="utf-8")
print("wrote", out / "build.tex")
print(f"{'set':8s}{'GPU s':>8s}{'/256':>7s}{'/500':>7s}{'CPU s':>8s}{'/256':>7s}{'/500':>7s}   HRNN256/500 GPU path (s)  HRNN500 CPU path")
for s in SETS:
    g, c = gpu[s], cpu[s]
    print(f"{s:8s}{g['tot']:8.0f}{g['r256']:7.2f}{g['r500']:7.2f}{c['tot']:8.0f}{c['r256']:7.2f}{c['r500']:7.2f}   {g['h256']:.0f}{g['star'][0]} / {g['h500']:.0f}{g['star'][1]}   {c['h500']:.0f}")
r = lambda d, k: (min(d[s][k] for s in SETS), max(d[s][k] for s in SETS))
print("GPU path as run: /256 %.2f-%.2f (KW:115 as run 5.6-7.0), /500 %.2f-%.2f (as run 4.5-5.8)" % (*r(gpu, "r256"), *r(gpu, "r500")))
print("MSMARCO GPU path served variant only (as run minus the %.0f s all-knot step): /256 %.2f, /500 %.2f  (KW:115 low ends 4.5 / 3.7 over six sets)" % (unserved_gpu, *gpu_served_msmarco))
others = [s for s in SETS if s != "msmarco"]
lo256 = min(min(gpu[s]["r256"] for s in others), gpu_served_msmarco[0]); lo500 = min(min(gpu[s]["r500"] for s in others), gpu_served_msmarco[1])
print("GPU path with MSMARCO served: low end /256 %.2f, /500 %.2f" % (lo256, lo500))
print("CPU path as run: /256 %.2f-%.2f without MSMARCO, MSMARCO %.1f (KW:115 3.4-7.6, MSMARCO 19.0); /500 %.2f-%.2f without MSMARCO, MSMARCO %.1f (2.9-5.4; 16.2)" % (
    min(cpu[s]["r256"] for s in others), max(cpu[s]["r256"] for s in others), cpu["msmarco"]["r256"], min(cpu[s]["r500"] for s in others), max(cpu[s]["r500"] for s in others), cpu["msmarco"]["r500"]))
print("MSMARCO CPU path served variant (minus %.0f s from K2:167): /256 %.2f, /500 %.2f (KW:115 about 3.4 / 2.9)" % (UNSERVED_CPU, *cpu_served_msmarco))
