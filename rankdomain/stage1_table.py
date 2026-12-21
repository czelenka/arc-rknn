# Readout of one same_node_job.sh output directory (first batch of cluster runs), results/<job>/out (fetched with rc fetch):
#   python rankdomain/stage1_table.py --job s1_t2i [--out rankdomain/out/stage1_t2i.md]
# Reads: <job>_<id>.env (the job's variables), arc_cpp_*_arc_kref<K>_dec.json (+ _cells.csv, _pqc.bin; timed, test half),
# arc_count_*_dec.json (counting, tuning half), hrnn_time_K<K>.csv (+ _cells.csv, _pqc.bin, _warmup.txt, .log),
# hrnn_count_K<K>.csv, index_bytes.txt, build_K<K>.time, check.txt.
# Writes the markdown and a csv of the (k, target, kref) cells. Conventions: HRNN reference = the smallest served
# K >= 256 that reaches the target, else the plain K = 500 file; HRNN ms = fastest pass of a cell (HSTAT) after dropping the
# warm-up cell of every pass; speed ratio = HRNN ms / arc ms of the fastest cell reaching the target (best cell) and at equal
# recall by linear interpolation on the Pareto fronts (interp). The 16 headline cells: k in {10, 50, 100, 256} x targets 0.9, 0.95, 0.98, 0.99.
import math, sys, re, csv, json, argparse, pathlib, statistics, os
import numpy as np

HSTAT = statistics.median if os.environ.get("HRNN_STAT") == "median" else min   # fastest pass for HRNN as for Arc; HRNN_STAT=median gives the median over the passes
HRED = np.median if HSTAT is statistics.median else np.min                       # the same over a pass axis (bootstrap)
HSTAT_TXT = "median over the passes" if HSTAT is statistics.median else "fastest pass"
ROOT = pathlib.Path(__file__).resolve().parents[1]
NAN = float("nan")
# Group s1 of GIST was re-timed in one job with patience 96 / 128 added (job n2fp_gist, rankdomain/jobs/n2fp_cells.py; the 63 old arc
# cells and the HRNN cells within 1 % median of n2f_gist). The readouts keep the label n2f_gist@s1 and read its records from n2fp_gist.
RETIMED = {("n2f_gist", "s1"): "n2fp_gist"}


def n2f_dir(job, group):
    """results dir of group <group> of an n2f job (rankdomain/jobs/n2f_decode.sh layout), after RETIMED"""
    return ROOT / "results" / RETIMED.get((job, group), job) / "out" / group
PQC = np.dtype([("cell", "<u4"), ("q", "<u4"), ("rec", "<f4"), ("prec", "<f4"), ("ret", "<u4"), ("truth", "<u4"), ("ndc", "<u4"),
                ("ndc_nav", "<u4"), ("ndc_list", "<u4"), ("ndc_cont", "<u4"), ("pops", "<u4"), ("ms", "<f4")])
DP6_KS, DP6_T = [10, 50, 100, 256], [0.9, 0.95, 0.98, 0.99]
DP3_T = [0.95, 0.99]


def f(x, n=3):
    return "-" if x is None or x != x else f"{x:.{n}f}"


def md(L, head, rows):
    L.append("| " + " | ".join(head) + " |"); L.append("|" + "---|" * len(head))
    for r in rows: L.append("| " + " | ".join(str(x) for x in r) + " |")
    L.append("")


def best(pts, t):
    ok = [p for p in pts if p["recall"] >= t]
    return min(ok, key=lambda p: p["ms"]) if ok else None


def pareto(pts):
    out, top = [], -1
    for p in sorted(pts, key=lambda p: (p["ms"], -p["recall"])):
        if p["recall"] > top: out.append(p); top = p["recall"]
    return out


def ms_at(pts, t):
    fr = pareto(pts)
    if not fr or fr[-1]["recall"] < t: return None
    for a, b in zip(fr, fr[1:]):
        if a["recall"] >= t: return a["ms"]
        if b["recall"] >= t: return a["ms"] + (t - a["recall"]) / (b["recall"] - a["recall"]) * (b["ms"] - a["ms"])
    return fr[0]["ms"]


def quant(rec):
    """Recall and precision quantiles over one cell's per-query records: recall over queries with a truth, precision over queries that returned something"""
    r = rec["rec"][rec["rec"] >= 0].astype(np.float64); p = rec["prec"][rec["prec"] >= 0].astype(np.float64)
    q = lambda a, x: float(np.quantile(a, x / 100, method="lower")) if len(a) else NAN
    return dict(rec_p1=q(r, 1), rec_p5=q(r, 5), rec_p10=q(r, 10), rec_p50=q(r, 50), rec_full=float(np.mean(r >= 1 - 1e-6)) if len(r) else NAN,
                rec_macro=float(r.mean()) if len(r) else NAN, prec_p1=q(p, 1), prec_p5=q(p, 5), prec_p10=q(p, 10), prec_p50=q(p, 50),
                prec_macro=float(p.mean()) if len(p) else NAN, ret0=float(np.mean(rec["ret"] == 0)), ms_p50=float(np.median(rec["ms"])) if (rec["ms"] >= 0).all() else NAN,
                ms_p99=float(np.quantile(rec["ms"], 0.99)) if (rec["ms"] >= 0).all() else NAN)


# ---------------------------------------------------------------- loaders
def load_env(D):
    envf = next(D.glob("s1_*.env"), None) or next(D.glob("*.env"))
    env = {}
    for l in envf.read_text().splitlines():
        if "=" in l and not l.startswith("#"): k, v = l.split("=", 1); env[k.strip()] = v.strip().strip('"')
    return env


def load_arc(D, kref, kpd, sfx=""):
    f = next(D.glob(f"arc_cpp_*_arc_kref{kref}_dec{sfx}.json")); js = json.load(open(f))
    fam = js["families"]
    cf = f.with_name(f.stem + "_cells.csv"); pqf = f.with_name(f.stem + "_pqc.bin")
    cidx = {(int(r["k"]), r["key"], r["g"]): int(r["cell"]) for r in csv.DictReader(open(cf))} if cf.exists() else {}
    pqc = np.memmap(pqf, PQC, "r") if pqf.exists() else None
    nq = js["env"]["nq"]
    def tier(key):
        p = key.split(":")   # <index>:<filter>:<cfg>[:kk|:pl]; the filter col has no part of its own (arc_search key_of; m2a jobs)
        cfg = p[1] if len(p) >= 2 and p[1].startswith("sl_k") else p[2] if len(p) >= 3 else key
        return "compact" if cfg.startswith(f"sl_k{kpd}_") or cfg == f"sl_k{kpd}" else "list" if cfg.startswith("sl_k") else "graph"
    cells = []
    for k, per in js["runs"].items():
        for key, mm in per.items():
            for g, o in mm.items():
                c = dict(kref=kref, k=int(k), key=key, knob=g, fam=fam.get(key, "?"), tier=tier(key), cfg=key.split(":", 2)[-1] + f" g{g}",
                         recall=o["macro_recall"], micro=o["micro_recall"], ms=o["ms_mean"], ndc=o["ndc"], ret=o["returned"], ph=o.get("ph_ndc"), o=o)
                i = cidx.get((int(k), key, str(g)))
                if pqc is not None and i is not None:
                    rec = pqc[i * nq:(i + 1) * nq]
                    if len(rec) == nq and (rec["cell"] == i).all(): c["pq"] = rec
                cells.append(c)
    cnt_f = next(D.glob(f"arc_count_*_arc_kref{kref}_dec{sfx}.json"), None)
    cnt = json.load(open(cnt_f)) if cnt_f else None
    m = js["meta"]; ix = next(n for n, v in m.items() if isinstance(v, dict) and "index_B_pt" in v)
    by = dict(index=m[ix]["index_B_pt"], graph=m[ix]["index_B_pt"] - 4 * js["env"]["d"], pd=m.get("pd_B_pt", {}), code_in_block=m.get("code_in_index_B_pt"),
              codes=m.get("codes_B_pt", {}), layout=m.get("code_layout", {}), build_s=m[ix].get("build_s"), M=m.get("M"), efC=m.get("efC"))
    return dict(f=f, js=js, env=js["env"], cells=cells, cnt=cnt, by=by)


def load_hrnn(D, K, served):
    tf = D / f"hrnn_time_K{K}.csv"
    if not tf.exists(): return None
    rows = list(csv.DictReader(open(tf)))
    cf = D / f"hrnn_time_K{K}_cells.csv"; crow = list(csv.DictReader(open(cf))) if cf.exists() else []
    pqf = D / f"hrnn_time_K{K}_pqc.bin"; pqc = np.memmap(pqf, PQC, "r") if pqf.exists() else None
    seen, keep = set(), []
    for i, r in enumerate(rows):                      # the first cell of every pass is the warm-up (select_cells.py, _warmup.txt)
        if r["pass"] not in seen: seen.add(r["pass"]); continue
        keep.append((i, r))
    count = {}
    cfk = D / f"hrnn_count_K{K}.csv"
    if cfk.exists():
        for r in csv.DictReader(open(cfk)):
            if r["count_mode"] == "1": count[(int(r["k"]), int(r["ef"]), int(r["theta"]), int(r["m"]))] = float(r["ndc"])
    grp = {}
    for i, r in keep:
        key = (int(r["k"]), int(r["ef"]), int(r["theta"]), int(r["m"]))
        grp.setdefault(key, []).append((float(r["ms_mean"]), i, r))
    cells = []
    for (k, ef, th, m), lst in grp.items():
        lst.sort(); med = lst[len(lst) // 2] if HSTAT is statistics.median else lst[0]; r = med[2]; nq = int(r["nq"])   # representative pass (records, quantiles)
        c = dict(K=K, served=served, k=k, ef=ef, th=th, m=m, cfg=f"K{K} ef{ef} th{th} m{m}", ms=HSTAT([x[0] for x in lst]), passes=[x[0] for x in lst],
                 recall=float(r["macro_recall"]), micro=float(r["micro_recall"]), macro_prec=float(r["macro_precision"]), ret=float(r["returned"]),
                 ndc=count.get((k, ef, th, m), NAN))
        i = med[1]
        if pqc is not None and i < len(crow) and int(crow[i]["cell"]) == i:
            rec = pqc[i * nq:(i + 1) * nq]
            if len(rec) == nq and (rec["cell"] == i).all(): c["pq"] = rec
        cells.append(c)
    log = (D / f"hrnn_time_K{K}.log").read_text(errors="replace") if (D / f"hrnn_time_K{K}.log").exists() else ""
    mem = {}
    mt = re.search(r"elem_size: (\d+) .*? (\d+) \(([\d.]+)x\).*?kdist_matrix: ([\d.]+) ([MG]B)", log)
    if mt: mem = dict(elem_plain=int(mt[1]), elem_served=int(mt[2]), kdist_bytes=float(mt[4]) * (2 ** 20 if mt[5] == "MB" else 2 ** 30))
    mr = re.findall(r"hrnn_search Rss:\s+(\d+) kB", log)
    if mr: mem["rss_kb"] = int(mr[-1])
    return dict(K=K, served=served, cells=cells, mem=mem)


def hrnn_ref(H, k, t, kmax=256):
    for K in sorted(K for K in H if H[K]["served"] and K >= kmax):
        b = best([c for c in H[K]["cells"] if c["k"] == k], t)
        if b: return b
    for K in sorted(K for K in H if not H[K]["served"]):
        b = best([c for c in H[K]["cells"] if c["k"] == k], t)
        if b: return b
    return None


# ---------------------------------------------------------------- main
TIER = "compact"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", required=True); ap.add_argument("--out"); ap.add_argument("--targets", nargs="*", type=float)
    ap.add_argument("--tier", default="compact")   # list / graph read the _list / _graph files of a multi-tier job (TIER list)
    a = ap.parse_args(); sys.stdout.reconfigure(encoding="utf-8")
    D = ROOT / "results" / a.job / "out"; env = load_env(D)
    W, KPD = int(env.get("W", 32)), int(env.get("KPD", 100))
    krefs = [int(x) for x in env.get("KREF", "32,100,256").split(",")]
    HK = [int(x) for x in env.get("HRNN_K", "50,100,256,500").split(",")]; sv = env.get("HRNN_SERVE", "1"); serve = sv in ("1", "2")   # 2: served at every K incl. 500 (k = 500 runs)
    T = a.targets or [float(x) for x in env.get("TARGETS", "0.9,0.95,0.98,0.99,0.995").split(",")]
    KS = [int(x) for x in env.get("KS_TIMED", "10,50,100,256").split(",")]
    global TIER; TIER = a.tier
    A = {K: load_arc(D, K, KPD, "" if TIER == "compact" else "_" + TIER) for K in krefs}
    H = {K: h for K in HK if (h := load_hrnn(D, K, serve and (K < 500 or sv == "2")))}
    e0 = A[krefs[-1]]["env"]; n, d, nq = e0["n"], e0["d"], e0["nq"]; truth = e0["truth"]
    ds = env.get("DS", a.job)
    L = [f"# Readout {a.job} ({ds}; n = {n:,}, d = {d}, test queries {nq}; W = {W}, k_pd = {KPD}, k_ref {krefs}, HRNN K {HK}{(', served at every K' if sv == '2' else ', served below 500') if serve else ''})", "",
         f"HRNN ms: {HSTAT_TXT} of a cell, warm-up cell of every pass dropped; HRNN reference per (k, target): the smallest served K >= 256 that reaches the target, "
         "else the plain K = 500 file. Arc: compact tier only (the job's TIER), fastest timed cell reaching the target (3 rounds, best round per query, mean). "
         "ratio = HRNN ms / arc ms (best cells); [interp] = at equal recall on the two Pareto fronts. ndc = distance computations per query on the test half.", ""]
    # ---- build and memory
    L += ["## Builds and memory (structure bytes per point beyond the raw vectors)", ""]
    rows = []
    for K in krefs:
        b = A[K]["by"]; pd = b["pd"].get(f"sl_k{KPD}", NAN)
        rows.append([f"arc k_ref {K} (M {b['M']}, efC {b['efC']})", f(b["build_s"], 0), f(b["graph"], 1), f(pd, 1), f(b["graph"] + pd, 1), b["code_in_block"],
                     ", ".join(f"{k} {v:.1f}" for k, v in b["codes"].items())])
    md(L, ["index", "build s (32 thr)", "graph tier B/pt (block incl. code)", f"compact lists sl_k{KPD} W{W}", "compact tier total", "code in block B", "packed code B/pt"], rows)
    ib = {}
    if (D / "index_bytes.txt").exists():
        for l in (D / "index_bytes.txt").read_text().split("\n"):
            p = l.split()
            if len(p) == 2: ib[p[1]] = int(p[0])
    rows = []
    for K in HK:
        h = H.get(K); m = h["mem"] if h else {}
        bt = (D / f"build_K{K}.time").read_text() if (D / f"build_K{K}.time").exists() else ""
        bs = re.search(r"elapsed_s ([\d.]+)", bt); brss = re.search(r"max_rss_kb (\d+)", bt)
        fn = next((v for kk, v in ib.items() if kk.endswith(f"hrnn_K{K}.idx") or (K == 500 and kk.endswith("/hrnn.idx"))), None)
        plain = fn / n - 4 * d if fn else NAN
        served = (m["elem_served"] - 4 * d + m["kdist_bytes"] / n) if "elem_served" in m else NAN
        # RkNN graph (CSR, n K_knng entries, kept by compactForServing and read by every query): 4 B per entry,
        # 8 B when node bits + rank bits > 32 (hrnn.h buildRKNNG), plus 8 B offsets per point
        eb = 8 if math.ceil(math.log2(n)) + math.ceil(math.log2(K)) > 32 else 4; rg = eb * K + 8
        rows.append([K, f(float(bs[1]), 0) if bs else "-", f(int(brss[1]) / 2 ** 20, 1) if brss else "-", f(plain, 0), f(144 + 12 * K, 0),
                     f(served, 0) if h and h["served"] else "(plain)", f(served + rg, 0) if h and h["served"] else "(plain)", f(140 + 8 * K, 0), f(140 + 4 * K, 0), f(m["rss_kb"] * 1024 / n - 4 * d, 0) if "rss_kb" in m else "-"])
    md(L, ["K", "build s", "build RSS GB", "plain file B/pt", "plain formula 144+12K", "served measured B/pt (compacted block + float32 kdist)", "served incl. RkNN graph B/pt", "served formula 140+8K", "Table 5 140+4K", "timed RSS B/pt - 4d"], rows)
    L += ["Served measured = `[compactForServing] elem_size` after compaction minus 4d, plus the `kdist_matrix` bytes per point (from `hrnn_time_K<K>.log`); the kdist matrix is float32 x K, so that column equals the Table 5 convention 140 + 4K. It leaves out the RkNN graph (CSR of n K_knng entries, 4 B each, plus 8 B offsets per point), which compactForServing keeps and every query reads; 'served incl. RkNN graph' adds it and equals the served formula 140 + 8K plus 8.", ""]
    # ---- cells
    cells_out = []
    L += ["## Speed per k and target: HRNN reference and the compact tier per k_ref", ""]
    for k in KS:
        tot = truth[str(k)]["total"]
        head = ["target", "HRNN ref (K, cfg)", "HRNN ms", "HRNN ndc", "HRNN recall"] + sum(([f"k_ref {K} ms (ndc)", f"ratio [interp] k_ref {K}"] for K in krefs), [])
        rows = []
        for t in T:
            h = hrnn_ref(H, k, t)
            r = [t, f"{h['cfg']}" if h else "none reaches", f(h["ms"]) if h else "-", f(h["ndc"], 0) if h else "-", f(h["recall"], 4) if h else "-"]
            for K in krefs:
                ac = [c for c in A[K]["cells"] if c["k"] == k and c["tier"] == TIER]; b = best(ac, t)
                hc = [c for c in H[h["K"]]["cells"] if c["k"] == k] if h else []
                ha, aa = (ms_at(hc, t) if h else None), ms_at(ac, t)
                ratio = h["ms"] / b["ms"] if h and b else NAN; ri = ha / aa if ha and aa else NAN
                hb = best([c for K2 in H for c in H[K2]["cells"] if c["k"] == k], t)      # information: HRNN's fastest cell over every K (incl. plain 500)
                rb = hb["ms"] / b["ms"] if hb and b else NAN
                r += [f"{f(b['ms'])} ({f(b['ndc'], 0)}) r {f(b['recall'], 4)}" if b else "none reaches", f"{f(ratio, 2)} [{f(ri, 2)}]"]
                cells_out.append(dict(set=ds, k=k, target=t, kref=K, hrnn_K=h["K"] if h else None, hrnn_cfg=h["cfg"] if h else None, hrnn_ms=h["ms"] if h else NAN,
                                      hrnn_ndc=h["ndc"] if h else NAN, hrnn_recall=h["recall"] if h else NAN, arc_cfg=b["cfg"] if b else None, arc_ms=b["ms"] if b else NAN,
                                      arc_ndc=b["ndc"] if b else NAN, arc_recall=b["recall"] if b else NAN, ratio=ratio, ratio_interp=ri,
                                      hrnn_bestK=hb["K"] if hb else None, hrnn_bestK_ms=hb["ms"] if hb else NAN, ratio_bestK=rb,
                                      arc_reaches=bool(b), hrnn_reaches=bool(h)))
            rows.append(r)
        L += [f"### k = {k} (truth {tot:,} members over {nq} queries, mean {tot / nq:.1f})", ""]; md(L, head, rows)
    # ---- count of the 16 headline cells per kref
    L += ["## Cells (k in {10, 50, 100, 256} x targets 0.9, 0.95, 0.98, 0.99): compact tier at least as fast as the HRNN reference", ""]
    rows = []
    for K in krefs:
        cs = [c for c in cells_out if c["kref"] == K and c["k"] in DP6_KS and c["target"] in DP6_T]
        dec = [c for c in cs if c["arc_reaches"] or c["hrnn_reaches"]]
        win = sum(1 for c in dec if c["arc_reaches"] and (not c["hrnn_reaches"] or c["ratio"] >= 1.0))
        wini = sum(1 for c in dec if c["arc_reaches"] and (not c["hrnn_reaches"] or (c["ratio_interp"] == c["ratio_interp"] and c["ratio_interp"] >= 1.0)))
        both = [c for c in dec if c["arc_reaches"] and c["hrnn_reaches"]]
        winb = sum(1 for c in dec if c["arc_reaches"] and (c["ratio_bestK"] != c["ratio_bestK"] or c["ratio_bestK"] >= 1.0))
        rows.append([K, len(dec), f"{win} ({100 * win / max(len(dec), 1):.0f} %)", f"{wini} ({100 * wini / max(len(dec), 1):.0f} %)",
                     sum(1 for c in dec if not c["hrnn_reaches"]), sum(1 for c in dec if not c["arc_reaches"]),
                     f(min(c["ratio"] for c in both), 2) if both else "-", f(statistics.median(c["ratio"] for c in both), 2) if both else "-", f(max(c["ratio"] for c in both), 2) if both else "-",
                     f"{winb} ({100 * winb / max(len(dec), 1):.0f} %), median {f(statistics.median(c['ratio_bestK'] for c in both), 2) if both else '-'}"])
    md(L, ["k_ref", "cells decided", "arc at least as fast (best cell)", "same [interp]", "HRNN does not reach", "arc does not reach", "min ratio", "median ratio", "max ratio",
           "information: vs HRNN's fastest over every K incl. plain 500"], rows)
    # ---- compact-tier time per k_ref relative to the best k_ref
    L += ["## Compact-tier time per k_ref relative to the best k_ref at the cell (k in {10, 50, 100, 256} x targets 0.95, 0.99)", ""]
    head = ["k_ref"] + [f"k{k} t{t}" for k in DP6_KS for t in DP3_T] + ["worst"]; rows = []
    for K in krefs:
        r = [K]; worst = 0
        for k in DP6_KS:
            for t in DP3_T:
                mine = next((c for c in cells_out if c["kref"] == K and c["k"] == k and c["target"] == t), None)
                bst = min((c["arc_ms"] for c in cells_out if c["k"] == k and c["target"] == t and c["arc_reaches"]), default=NAN)
                v = mine["arc_ms"] / bst if mine and mine["arc_reaches"] and bst == bst else NAN
                worst = max(worst, v) if v == v else (worst if mine and mine["arc_reaches"] else float("inf"))
                r.append(f(v, 2))
        r.append(f(worst, 2) if worst != float("inf") else "does not reach a cell"); rows.append(r)
    md(L, head, rows)
    # ---- precision and per-query quantiles at the best kref per cell
    L += [f"## Precision, F1 and per-query quantiles (best k_ref per cell; arc from `_pqc.bin` of the timed run, HRNN from its {'median' if HSTAT is statistics.median else 'fastest'} pass)", ""]
    for k in KS:
        tot = truth[str(k)]["total"]; rows = []
        for t in T:
            cs = [c for c in cells_out if c["k"] == k and c["target"] == t and c["arc_reaches"]]
            if not cs: continue
            cb = min(cs, key=lambda c: c["arc_ms"]); K = cb["kref"]
            b = next(c for c in A[K]["cells"] if c["k"] == k and c["cfg"] == cb["arc_cfg"]); h = hrnn_ref(H, k, t)
            ap_ = b["micro"] * tot / (b["ret"] * nq); af = 2 * ap_ * b["micro"] / (ap_ + b["micro"])
            hp = h["micro"] * tot / (h["ret"] * nq) if h else NAN; hf = 2 * hp * h["micro"] / (hp + h["micro"]) if h else NAN
            qa = quant(b["pq"]) if "pq" in b else {}; qh = quant(h["pq"]) if h and "pq" in h else {}
            ph = b["ph"] or [NAN] * 3
            rows.append([t, K, f(b["recall"], 4), f(h["recall"], 4) if h else "-", f(ap_), f(hp), f(af), f(hf), f(qa.get("prec_macro")), f(h["macro_prec"]) if h else "-",
                         f(qa.get("rec_p1")), f(qa.get("rec_p5")), f(qa.get("rec_p10")), f(qa.get("rec_p50")), f(qa.get("rec_full")),
                         f(qa.get("prec_p1")), f(qa.get("prec_p5")), f(qa.get("prec_p50")), f(qh.get("rec_p1")), f(qh.get("rec_p5")), f(qh.get("prec_p1")),
                         f"{f(ph[0], 0)}/{f(ph[1], 0)}/{f(ph[2], 0)}", f"{f(qa.get('ms_p50'))}/{f(qa.get('ms_p99'))}", f"{f(qh.get('ms_p50'))}/{f(qh.get('ms_p99'))}"])
        L += [f"### k = {k}", ""]
        md(L, ["target", "k_ref", "arc R", "HRNN R", "arc P", "HRNN P", "arc F1", "HRNN F1", "arc macro P", "HRNN macro P", "arc R p1", "R p5", "R p10", "R p50", "R=1 frac",
               "arc P p1", "P p5", "P p50", "HRNN R p1", "HRNN R p5", "HRNN P p1", "arc ndc nav/list/cont", "arc ms p50/p99", "HRNN ms p50/p99"], rows)
    # ---- counting pass (tuning half): compact count at 0.99 per k and kref; rank of the fastest HRNN cell by counting-pass ndc
    L += ["## Counting pass on the tuning half: fewest distance computations of a compact cell reaching the target, per k_ref", ""]
    kk = sorted({int(x) for K in krefs if A[K]["cnt"] for x in A[K]["cnt"]["explore"]})
    rows = []
    for t in (0.95, 0.99):
        for K in krefs:
            ex = A[K]["cnt"]["explore"] if A[K]["cnt"] else {}
            r = [t, K]
            for k in kk:
                v = [o["ndc"] for key, mm in ex.get(str(k), {}).items() for g, o in mm.items() if o["r"] >= t]
                r.append(f(min(v), 0) if v else "-")
            rows.append(r)
    md(L, ["target", "k_ref"] + [f"k{k}" for k in kk], rows)
    L += ["HRNN: rank of the fastest timed cell among the timed cells reaching the target, ordered by the counting-pass ndc (1 = fewest); per (k, target) at the reference K:", ""]
    rows = []
    for k in KS:
        r = [k]
        for t in T:
            h = hrnn_ref(H, k, t)
            if not h: r.append("-"); continue
            ok = [c for c in H[h["K"]]["cells"] if c["k"] == k and c["recall"] >= t and c["ndc"] == c["ndc"]]
            order = sorted(ok, key=lambda c: (c["ndc"], c["ms"])); r.append(f"{order.index(h) + 1}/{len(ok)} (K{h['K']})" if h in order else f"-/{len(ok)}")
        rows.append(r)
    md(L, ["k"] + [str(t) for t in T], rows)
    # ---- HRNN per K at the timed cells (information: smaller K for k <= K)
    L += ["## HRNN at every K (served below 500): fastest cell reaching the target, ms (ndc); '-' = not reached or k > K", ""]
    for k in KS:
        rows = []
        for K in HK:
            if K not in H: continue
            r = [f"K {K}{' served' if H[K]['served'] else ' plain'}"]
            for t in T:
                b = best([c for c in H[K]["cells"] if c["k"] == k], t); r.append(f"{f(b['ms'])} ({f(b['ndc'], 0)})" if b else "-")
            rows.append(r)
        L += [f"### k = {k}", ""]; md(L, ["index"] + [str(t) for t in T], rows)
    # ---- timing check summary
    if (D / "check.txt").exists():
        ck = (D / "check.txt").read_text(errors="replace").splitlines()
        L += ["## check_timing.py", ""] + [f"- {l[:200]}" for l in ck if l.startswith(("PASS", "WARN", "FAIL", "all"))] + [""]
    out = pathlib.Path(a.out) if a.out else ROOT / "rankdomain" / "out" / f"stage1_{a.job}.md"
    out.parent.mkdir(parents=True, exist_ok=True); out.write_text("\n".join(L), encoding="utf-8")
    with open(out.with_suffix(".csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, list(cells_out[0])); w.writeheader(); w.writerows(cells_out)
    print("\n".join(L)); print(f"wrote {out} and {out.with_suffix('.csv')} ({len(cells_out)} cells)")


if __name__ == "__main__":
    main()
