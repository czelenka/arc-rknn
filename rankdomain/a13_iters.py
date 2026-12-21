# The CPU-only build of Arc from HRNN's NN-descent graph with 20 iterations (jobs a13_<set>_it20, tag <key>_nd20)
# against the run with 10 (jobs a13_<set>, tag <key>_nd), GIST and DBpedia. Readout of the stage files, no compute.
#   python rankdomain/a13_iters.py     -> rankdomain/out/a13_iters.md
# Quantities as rankdomain/build_cost.py (a13x): CPU path total = HRNN K = 256 build + extract + code + edges + arc graph;
# held-out precision and recall, micro, test half, code from the NN-descent lists (nd) against the code from the exact table (ex).
import re, json, pathlib
import stage1_table as S

KEY = dict(gist="gist", dbpedia="dbpedia_holdout")
RUNS = [("10", "a13_{s}", "{key}_nd"), ("20", "a13_{s}_it20", "{key}_nd20")]
QK = ("10", "100", "256")
f = S.f


def load(s, job, tag):
    A = S.ROOT / "results" / job.format(s=s) / "out"; tag = tag.format(key=KEY[s])
    js = lambda n: json.load(open(A / f"a13_{tag}_{n}.json"))
    num = lambda p, pat: float(re.findall(pat, (A / p).read_text())[-1])
    st = lambda n: num(f"stage_{n}.time", r"wall_s ([0-9.]+)")
    sim, ho, ed, ra = js("sim"), js("heldout"), js("edges"), js("radii")
    r = dict(node=re.search(r"on (\w+)", (A / "a13.env").read_text())[1], knn=num("build_K256.time", r"elapsed_s ([0-9.]+)"), extract=st("extract"), code=st("code"),
             edges=st("edges"), graph=sim["units"][tag]["graph_wall_s"], ho=ho["results"], ed=ed, ra=ra["per_k"], bn=sim["units"][tag]["best"], bx=sim["units"][f"{tag}_ex"]["best"])
    r["total"] = r["knn"] + r["extract"] + r["code"] + r["edges"] + r["graph"]
    return r


L = ["# NN-descent with 20 iterations against 10 (CPU path of the build, GIST and DBpedia)", "",
     "Written by `rankdomain/a13_iters.py` from `results/a13_<set>/out` (10 iterations) and `results/a13_<set>_it20/out` (20). One run each, wall seconds on one 32-core node.", ""]
for s in ("gist", "dbpedia"):
    R = {it: load(s, job, tag) for it, job, tag in RUNS}
    L += [f"## {s}", ""]
    S.md(L, ["iterations", "node", "HRNN K = 256 build", "extract", "code", "edges", "arc graph", "CPU path total", "total / HRNN build"],
         [[it, r["node"]] + [f(r[k], 0) for k in ("knn", "extract", "code", "edges", "graph", "total")] + [f(r["total"] / r["knn"], 2)] for it, r in R.items()])
    S.md(L, ["iterations", "k"] + ["list recall", "radii exact (share)", "precision nd", "precision ex", "recall nd", "recall ex", "fp per query nd", "fp per query ex"],
         [[it, k, f(r["ra"][k]["list_recall"], 4), f(r["ra"][k]["frac_exact"], 4), f(r["ho"]["code_nd"][k]["precision_micro"], 4), f(r["ho"]["code_ex"][k]["precision_micro"], 4),
           f(r["ho"]["code_nd"][k]["recall_micro"], 4), f(r["ho"]["code_ex"][k]["recall_micro"], 4), f(r["ho"]["code_nd"][k]["fp_per_query"], 2), f(r["ho"]["code_ex"][k]["fp_per_query"], 2)]
          for it, r in R.items() for k in QK])
    rows = []
    for it, r in R.items():
        rr = [r["bn"][k][t]["ndc"] / r["bx"][k][t]["ndc"] for k in r["bx"] for t in r["bx"][k] if r["bn"].get(k, {}).get(t) and r["bx"][k][t]]
        miss = [f"k {k} at {t}" for k in r["bx"] for t in r["bx"][k] if r["bx"][k][t] and not r["bn"].get(k, {}).get(t)]
        rows.append([it, f(r["ed"]["entry_recall"], 4), f(r["ed"]["entry_precision"], 4), f(r["ed"]["bytes_per_pt_nd"], 1), f"{min(rr):.3f} to {max(rr):.3f} ({len(rr)} cells)", ", ".join(miss) or "none"])
    S.md(L, ["iterations", "edge recall", "edge precision", "edge bytes per point", "simulator distance computations nd / ex", "targets reached by ex only"], rows)
out = S.ROOT / "rankdomain" / "out" / "a13_iters.md"; out.write_text("\n".join(L), encoding="utf-8")
import sys; sys.stdout.reconfigure(encoding="utf-8"); print("\n".join(L)); print(f"wrote {out}")
