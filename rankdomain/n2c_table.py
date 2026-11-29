# Readout of the cost-ratio jobs (rankdomain/jobs/n2c_decode.sh): the Stage-1 compact cells re-timed on one node in
# three decode variants (code = c2m48 as timed in Stage 1, col = exact r_k column, ft = c2m48 with --fast_tail) and HRNN's fastest
# cell of every (k, target).
#   python -I rankdomain/n2c_table.py n2c_sift [n2c_t2i n2c_msmarco]   -> rankdomain/out/n2c_table.{md,csv}
# Per variant: ns per distance computation (ms_mean / ndc of each timed cell, ndc of the counting pass on the test half) by k and
# continuation order; a per-query least-squares split of the time over the phases (beam, lists, continuation, pops; records _pq.bin
# for ms, _pqc.bin for the counts); per (k, target) the fastest cell reaching the target in each variant and HRNN's timed cell,
# speed ratio HRNN ms / arc ms and its split into count ratio x cost ratio (HRNN ndc from the Stage-1 count csv, tuning half, as
# n2_kprofile.py). Checks: code vs Stage-1 ms of the same cells (anchor); ft vs code per-query records equal in every field but ms.
import sys, csv, json, pathlib, statistics
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import stage1_table as S

ROOT = pathlib.Path(__file__).resolve().parents[1]
RES, OUT = ROOT / "results", ROOT / "rankdomain" / "out"
S1 = {"n2c_sift": "s1_sift", "n2c_t2i": "s1_t2i", "n2c_msmarco": "s1_msmarco", "n2c2_sift": "s1_sift", "n2c2_t2i": "s1_t2i", "n2c2_msmarco": "s1_msmarco", "n2c2_sift500": "p4m2_sift"}
VARS = ["code", "ft", "col"]
T = [0.9, 0.95, 0.98, 0.99]
PQ = np.dtype([("ms", "<f4"), ("ndc", "<u4"), ("rec", "<f4"), ("ret", "<u4")])
NAN = float("nan")


def arc(D, v):
    """timed cells of one variant: key -> dict(k, cfg, fam, ms, ndc, recall, ph, q_ms, pqc)"""
    f = next(D.glob(f"arc_cpp_*_arc_kref100_dec_{v}.json")); js = json.load(open(f)); nq = js["env"]["nq"]
    pq = np.fromfile(f.with_name(f.stem + "_pq.bin"), PQ); pqc = np.fromfile(f.with_name(f.stem + "_pqc.bin"), S.PQC)
    cidx = {(int(r["k"]), r["key"], r["g"]): int(r["cell"]) for r in csv.DictReader(open(f.with_name(f.stem + "_cells.csv")))}
    # _pq.bin blocks follow the order of _cells.csv (the timing order); it equals the order of js["selected"] only when the cell list is sorted by k
    # (the case for the jobs before n2fp_gist)
    blocks, i = {}, 0
    for (k, key, g), c in sorted(cidx.items(), key=lambda x: x[1]):
        assert c == i, (f, c, i); blocks[(k, key, str(int(float(g))))] = pq[i * nq:(i + 1) * nq]; i += 1
    assert i * nq == len(pq)
    out = {}
    for k, per in js["runs"].items():
        for key, mm in per.items():
            for g, o in mm.items():
                cfg = key.split(":")[-2]; fam = "kk" if cfg.endswith("kk") else "D" if cfg.endswith("D") else "none"
                c = cidx[(int(k), key, g)]; rec = pqc[c * nq:(c + 1) * nq]; assert (rec["cell"] == c).all()
                out[(int(k), cfg, g)] = dict(k=int(k), cfg=cfg, g=g, fam=fam, ms=o["ms_mean"], ndc=o["ndc"], recall=o["macro_recall"], ph=o["ph_ndc"],
                                             q_ms=blocks[(int(k), key, str(int(float(g))))]["ms"].astype(float), pqc=rec)
    return out, js["env"]


def stage1(job):
    A = S.load_arc(RES / job / "out", 100, 100)
    return {(c["k"], c["key"].split(":")[-2], str(c["knob"])): c for c in A["cells"]}


def hrnn(D, s1job):
    """HRNN timed cells of the n2c job (median over passes, warm-up dropped) with ndc from the Stage-1 count csv"""
    out = {}
    for tf in D.glob("hrnn_time_K*.csv"):
        if "_cells" in tf.name: continue
        K = int(tf.stem.split("_K")[1]); rows = list(csv.DictReader(open(tf))); seen, grp = set(), {}
        for r in rows:
            if r["pass"] not in seen: seen.add(r["pass"]); continue
            grp.setdefault((int(r["k"]), int(r["ef"]), int(r["theta"]), int(r["m"])), []).append((float(r["ms_mean"]), float(r["macro_recall"])))
        cnt = {}
        for r in csv.DictReader(open(RES / s1job / "out" / f"hrnn_count_K{K}.csv")):
            if r["count_mode"] == "1": cnt[(int(r["k"]), int(r["ef"]), int(r["theta"]), int(r["m"]))] = float(r["ndc"])
        for (k, ef, th, m), l in grp.items():
            out[(k, f"K{K} ef{ef} th{th} m{m}")] = dict(ms=statistics.median(x[0] for x in l), recall=l[0][1], ndc=cnt.get((k, ef, th, m), NAN))
    return out


def split(cells, nq):
    """least squares of per-query ns on (1, ndc_nav, ndc_list, ndc_cont, pops) over the given cells"""
    X = np.concatenate([np.stack([np.ones(nq), c["pqc"]["ndc_nav"], c["pqc"]["ndc_list"], c["pqc"]["ndc_cont"], c["pqc"]["pops"]], 1).astype(float) for c in cells])
    y = np.concatenate([c["q_ms"] * 1e6 for c in cells])
    b, *_ = np.linalg.lstsq(X, y, rcond=None); return b, 1 - (y - X @ b).var() / y.var()


def g(x, n=1): return "-" if x is None or x != x else f"{x:.{n}f}"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    L = ["# N2 cost ratio: decode variants on one node", "",
         "Source `rankdomain/n2c_table.py`, jobs `rankdomain/jobs/n2c_decode.sh`. code = c2m48 as in Stage 1; ft = c2m48 with `arc_search --fast_tail 1` "
         "(P1 tail decode by a per-k table and one exp, same results); col = exact r_k column (float64 array lookup, no decode, no ratio gate). "
         "ns/ndc = ms_mean / ndc per timed cell (3 rounds, best round per query; ndc of the counting pass on the test half). HRNN: its fastest cell "
         "of every (k, target) from n2_kprofile.csv, timed in the same job (3 passes, warm-up dropped), ndc from the Stage-1 count csv (tuning half).", ""]
    rows = []
    for job in sys.argv[1:]:
        D = RES / job / "out"; V = {}; env = None
        for v in VARS:
            if next(D.glob(f"arc_cpp_*_arc_kref100_dec_{v}.json"), None): V[v], env = arc(D, v)
        H = hrnn(D, S1[job]); s1 = stage1(S1[job]); nq = env["nq"]
        node = (D / "node.txt").read_text().split("\n")
        L += [f"## {job} ({env['n']:,} x {env['d']}, {nq} test queries; node {node[1] if len(node) > 1 else '?'}, {node[0].split(':')[-1].strip()})", ""]
        # checks
        if "code" in V:
            r = [V["code"][c]["ms"] / s1[(c[0], c[1], c[2])]["ms"] for c in V["code"] if (c[0], c[1], c[2]) in s1]
            L.append(f"- Anchor: code / Stage-1 ms over {len(r)} common cells: median {np.median(r):.3f}, range {min(r):.3f}-{max(r):.3f}.")
        if "code" in V and "ft" in V:
            ne = sum(int(sum((V['code'][c]['pqc'][f] != V['ft'][c]['pqc'][f]).sum() for f in S.PQC.names if f != 'ms')) for c in V["code"])
            L.append(f"- ft vs code per-query records (every field but ms, {len(V['code'])} cells x {nq} queries): {ne} differences.")
        L.append(f"- dist_ns of the job (lifted d+2 hot / cold): {g(env['dist_ns']['lifted_hot'])} / {g(env['dist_ns']['lifted_cold'])}.")
        L.append("")
        # ns per ndc by k and family
        hd = ["k", "continuation order", "cells"] + [f"{v} ns/ndc" for v in V] + ["ft / code", "col / code"]
        tb = []
        for k in sorted({c[0] for c in V["code"]}):
            for fam in ("none", "D", "kk"):
                ks = [c for c in V["code"] if c[0] == k and V["code"][c]["fam"] == fam]
                if not ks: continue
                med = {v: float(np.median([V[v][c]["ms"] * 1e6 / V[v][c]["ndc"] for c in ks if c in V[v]])) for v in V}
                tb.append([k, fam, len(ks)] + [g(med[v]) for v in V] + [g(med.get("ft", NAN) / med["code"], 3), g(med.get("col", NAN) / med["code"], 3)])
                for v in V: rows.append(dict(job=job, table="ns_per_ndc", k=k, fam=fam, variant=v, value=med[v], cells=len(ks)))
        L += ["### ns per distance computation (median over the timed cells)", ""]; S.md(L, hd, tb)
        # per-phase split
        tb = []
        for v in V:
            for k in sorted({c[0] for c in V[v]}):
                for fam in ("D", "kk"):
                    cs = [V[v][c] for c in V[v] if c[0] == k and V[v][c]["fam"] == fam]
                    if len(cs) < 2: continue
                    b, r2 = split(cs, nq)
                    tb.append([v, k, fam, len(cs), g(b[1]), g(b[2]), g(b[3]), g(b[4], 0), g(r2, 3)])
                    rows.append(dict(job=job, table="split", k=k, fam=fam, variant=v, value=b[3], cells=len(cs)))
        L += ["### Per-query split of the time (ns per distance computation by phase, ns per pop)", ""]
        S.md(L, ["variant", "k", "order", "cells", "beam", "lists", "continuation", "pop", "R2"], tb)
        # ratios at the (k, target) cells
        tb = []
        for k in sorted({c[0] for c in V["code"]}):
            for t in T:
                hc = [h for (kk, cfg), h in H.items() if kk == k and h["recall"] >= t]
                if not hc: continue
                h = min(hc, key=lambda x: x["ms"]); line = [k, t, g(h["ms"], 3), g(h["ms"] * 1e6 / h["ndc"])]
                for v in V:
                    ok = [c for c in V[v].values() if c["k"] == k and c["recall"] >= t]
                    if not ok: line += ["-"] * 3; continue
                    a = min(ok, key=lambda x: x["ms"]); line += [g(h["ms"] / a["ms"], 2), g(h["ndc"] / a["ndc"], 2), g((h["ms"] / h["ndc"]) / (a["ms"] / a["ndc"]), 2)]
                    rows.append(dict(job=job, table="ratio", k=k, fam=t, variant=v, value=h["ms"] / a["ms"], cells=(h["ms"] / h["ndc"]) / (a["ms"] / a["ndc"])))
                tb.append(line)
        L += ["### Speed ratio HRNN ms / arc ms at each (k, target), count ratio, cost ratio (fastest cell of each side reaching the target)", ""]
        S.md(L, ["k", "target", "HRNN ms", "HRNN ns/ndc"] + [f"{v} {x}" for v in V for x in ("ratio", "count", "cost")], tb)
    (OUT / "n2c_table.md").write_text("\n".join(L), encoding="utf-8")
    with open(OUT / "n2c_table.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, ["job", "table", "k", "fam", "variant", "value", "cells"]); w.writeheader(); w.writerows(rows)
    print("\n".join(L))


if __name__ == "__main__":
    main()
