"""Readout of the simulator jobs w18sim_<ds> (rankdomain/jobs/w18_sim.sh): Table 7 on graphs with k_ref 100, six sets.

Input: results/w18sim_<ds>/out/topo_<ds>_<arm>_M<M>_kref100.json and sim_graph_*.log (rc fetch w18sim_<ds>). Simulator counts on the
tuning queries, code c2m48:64:drop. Cells: distance computations of the variant / of the default (Arc-64 = compact tier, k_pd 100,
W 64, continuation in power-distance order, arc graph), at targets 0.95 / 0.99; (x) = variant does not reach the target, its highest
recall; arc- (x) = the default does not reach it (its highest recall x).
  top block: stored edges only (no continuation: highest recall), plain-distance order (best plain key pl / bf_pl against the best
             power key D / kk / bf_D / bf_kk, tier a14pk on the arc graph)
  lower block: raw / plain graph against the arc graph, compact tier (Arc-64) and graph tier (Arc-0)
  degree control: raw graphs with M 20 / 24 (GIST also 32 / 48, job w18deg_gist) against the arc graph (M 16), with the
               bottom-layer degree of each graph
  python rankdomain/w18_sim_table.py   -> rankdomain/out/w18/sim_table.md, .csv
"""
import os, re, json, glob
import numpy as np

SETS = [("sift", "SIFT"), ("gist", "GIST"), ("msmarco_holdout", "MSMARCO"), ("msong_holdout2", "Msong"), ("t2i_holdout2", "T2I"),
        ("dbpedia_holdout", "DBpedia")]
KS, TS = (10, 100, 256), (0.95, 0.99)
OUT = "rankdomain/out/w18"
POWER, PLAIN = ("D", "kk", "bf_D", "bf_kk"), ("pl", "bf_pl")


def topo(ds, arm, M=16):
    for d in ("w18sim", "w18deg"):     # w18deg_gist: raw M 32 / 48 (degree control)
        f = f"results/{d}_{ds}/out/topo_{ds}_{arm}_M{M}_kref100.json"
        if os.path.exists(f): return json.load(open(f))
    return None


def degree(ds, arm, M):
    for f in glob.glob(f"results/w18*_{ds}/out/sim_graph_{ds}_{arm}_kref*_M{M}.log"):
        m = re.search(r"level-0 degree mean ([0-9.]+)", open(f, encoding="utf-8", errors="replace").read())
        if m: return float(m.group(1))
    return None


def best(u, t, fams=None):
    """lowest count reaching target t over the families fams (None: the unit's overall best)."""
    if u is None: return None
    if fams is None: b = u["best"][str(t)]; return b["ndc"] if b else None
    c = [u["fam"][f][str(t)]["ndc"] for f in fams if f in u["fam"] and u["fam"][f][str(t)]]
    return min(c) if c else None


def maxrec(u, fams=None):
    if u is None: return None
    return max((g[2] for g in u["grid"] if fams is None or g[0] in fams), default=None)


def cell(v, d, uv, ud, fv=None, fd=None):
    if v and d: return f"{v / d:.2f}", v / d
    if d: return f"({maxrec(uv, fv):.3f})", None
    if v: return f"arc- ({maxrec(ud, fd):.3f})", None
    return "-", None


def unit(J, key): return J["units"].get(key) if J else None


def main():
    os.makedirs(OUT, exist_ok=True)
    hdr = "| set | variant | " + " | ".join(f"k {k}, {t}" for k in KS for t in TS) + " |"
    sep = "|---" * (2 + len(KS) * len(TS)) + "|"
    md = ["# Table 7 on k_ref 100 graphs (rankdomain/w18_sim_table.py, W-18 items 1, 2, 9)", "", __doc__.split("\n\n")[0], "",
          "## Top block: search of Arc-64 on the arc graph", "", hdr, sep]
    rows = []
    for ds, name in SETS:
        A = topo(ds, "arc")
        if A is None: md.append(f"| {name} | (no results) |"); continue
        c = []
        for k in KS:
            u = unit(A, f"compact|kpd100|W64|k{k}"); mr = maxrec(u, ("nocont",))
            c += [f"(<= {mr:.3f})" if mr is not None else "n/a", ""]
        md.append(f"| {name} | stored edges only | " + " | ".join(c) + " |")
        c = []
        for k in KS:
            u = unit(A, f"a14pk|kpd100|W64|k{k}")
            for t in TS:
                s, r = cell(best(u, t, PLAIN), best(u, t, POWER), u, u, PLAIN, POWER) if u else ("n/a", None)
                c.append(s); rows.append((name, "plain order", k, t, r))
        md.append(f"| {name} | plain-distance order | " + " | ".join(c) + " |")
    for tier, title in (("compact", "Arc-64 (compact, k_pd 100, W 64)"), ("graph", "Arc-0 (graph tier)")):
        md += ["", f"## Lower block, {title}: graph without the arc against the arc graph", "", hdr, sep]
        key = (lambda k: f"compact|kpd100|W64|k{k}") if tier == "compact" else (lambda k: f"graph|kpd0|W0|k{k}")
        for ds, name in SETS:
            A = topo(ds, "arc")
            for arm, M in (("raw", 16), ("plain", 16), ("raw", 20), ("raw", 24), ("raw", 32), ("raw", 48)):
                J = topo(ds, arm, M)
                if J is None: continue
                c = []
                for k in KS:
                    ua, uj = unit(A, key(k)), unit(J, key(k))
                    for t in TS:
                        s, r = cell(best(uj, t), best(ua, t), uj, ua) if ua and uj else ("n/a", None)
                        c.append(s); rows.append((name, f"{tier} {arm} M{M}", k, t, r))
                md.append(f"| {name} | {arm} M {M} | " + " | ".join(c) + " |")
    md += ["", "## Bottom-layer degree and highest recall at k = 100 (graph tier / compact tier)", "",
           "| set | graph | degree | max recall Arc-0 | max recall Arc-64 |", "|---|---|---|---|---|"]
    for ds, name in SETS:
        for arm, M in (("arc", 16), ("raw", 16), ("plain", 16), ("raw", 20), ("raw", 24), ("raw", 32), ("raw", 48)):
            J = topo(ds, arm, M)
            if J is None: continue
            g, cpt = maxrec(unit(J, "graph|kpd0|W0|k100")), maxrec(unit(J, "compact|kpd100|W64|k100"))
            d = degree(ds, arm, M)
            md.append(f"| {name} | {arm} M {M} | {d if d is not None else 'n/a'} | {g if g is not None else 'n/a'} | {cpt if cpt is not None else 'n/a'} |")
    md += ["", "## Absolute counts of the default (Arc-64 on the arc graph)", "", hdr, sep]
    for ds, name in SETS:
        A = topo(ds, "arc")
        if A is None: continue
        md.append(f"| {name} | Arc-64 | " + " | ".join((f"{best(unit(A, f'compact|kpd100|W64|k{k}'), t):,.0f}" if best(unit(A, f'compact|kpd100|W64|k{k}'), t) else "-")
                                                 for k in KS for t in TS) + " |")
    open(f"{OUT}/sim_table.md", "w", encoding="utf-8", newline="\n").write("\n".join(md) + "\n")
    with open(f"{OUT}/sim_table.csv", "w", encoding="utf-8", newline="\n") as f:
        f.write("set,variant,k,target,ratio\n")
        for r in rows: f.write(",".join("" if x is None else str(x) for x in r) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
