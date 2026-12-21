# Overall comparison of all methods (Table 3 and Figure 1 of the paper): single-thread time per query and structure bytes per point
# (beyond the float32 vectors) at k in {10, 100} and recall targets 0.95 / 0.99 on the six 1M sets.
#   python -I rankdomain/overall_table.py   -> rankdomain/out/overall.csv, rankdomain/paper/tab/overall.tex
# Sources (one per method; every number of Table 3 and Figure 1 comes from out/overall.csv):
#   ARC, HRNN fastest: out/n2f_bootstrap.csv (variant ft, reference fast; the same cells as speed.tex of n2f_summary.py), test half (nq of the job).
#   HRNN per index K: results/n2f_<set>/out/s1 hrnn_time_K*.csv (n2f_table.hrnn_cells), fastest timed configuration of that K reaching the target.
#   HNSW-SFT, HNSW-RDT, HAMG: out/p22_table.csv (base_ms; first 1,000 (SIFT) / 500 test queries, HAMG 100; 30-minute cap per (method, k));
#     HAMG on GIST / T2I / MSMARCO / DBpedia from results/p22h_<set>. Missing: the method does not reach the target.
#   brute force: results/bf_scan/out/bf_scan.csv (first 200 test queries; exact).
#   Bytes: ARC out/p4_memory.csv (tier rows); HRNN served 140 + 8K + 8 at every K (hrnn_a_used at K < 500; the formula at K = 500, where the
#     timed file is the plain layout of about 6,160 B);
#     HNSW 148.6 and HAMG 4 x avg_degree (links in use; the reimplementation allocates 32 KB per point of capacity) from
#     results/p22*_<set>/out/index_bytes_*.csv; brute force 4 x 256 (one float per point and supported k).
import csv, re, sys, pathlib, math
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "rankdomain"))
import n2f_table as NT
OUT, RES, TAB = ROOT / "rankdomain/out", ROOT / "results", ROOT / "rankdomain/paper/tab"
SETS = ["sift", "gist", "t2i", "msong", "dbpedia", "msmarco"]
NAME = dict(sift="SIFT", gist="GIST", t2i="T2I", msong="Msong", dbpedia="DBpedia", msmarco="MSMARCO")
KEY = dict(sift="sift-128-euclidean", gist="gist-960-euclidean", t2i="t2i_holdout2", msong="msong_holdout2", dbpedia="dbpedia_holdout", msmarco="msmarco_holdout")
KS, TS = (10, 100), (0.95, 0.99)
NAN = float("nan")


def mem():
    M = {}
    for r in csv.DictReader(open(OUT / "p4_memory.csv")):
        s = r["set"]; K = int(r["K"])
        if r["arc_source"].startswith("format-derived"): continue   # rows of k_max = K indexes (bytes_kmax figure), not the served index
        if K == 256: M[(s, {"compact": "arc", "list": "arc512", "graph": "arc0"}[r["tier"]])] = float(r["arc_B_pt"])   # the k_max 256 index
        if r["tier"] == "compact":
            M[(s, f"hrnn{K}")] = 140 + 8 * K + 8 if K == 500 else float(r["hrnn_a_used"])   # served layout at every K (Table 5 convention)
    for s in SETS:
        for j in (f"p22_{s}", f"p22h_{s}"):
            for f in (RES / j / "out").glob("index_bytes_*.csv"):
                for r in csv.DictReader(open(f)):
                    if r["method"] == "hnsw": M[(s, "sft")] = M[(s, "rdt")] = float(r["struct_bytes_per_pt"])
                    if r["method"] == "hamg":
                        m = re.search(r"avg_degree=([\d.]+)", r["note"])
                        if m: M[(s, "hamg")] = 4 * float(m[1])
        M[(s, "bf")] = 4 * 256
    return M


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    M, rows = mem(), []
    add = lambda **r: rows.append(dict(dict(K="", n_queries="", note=""), **r))
    boot = {(r["set"], int(r["k"]), float(r["target"])): r for r in csv.DictReader(open(OUT / "n2f_bootstrap.csv"))
            if r["variant"] == "ft" and r["reference"] == "fast" and r["job"] == f"n2f_{r['set']}@s1"}
    p22 = {(r["set"], r["method"], int(r["k"]), float(r["target"])): r for r in csv.DictReader(open(OUT / "p22_table.csv"))}
    for s in SETS:  # HAMG of the p22h_<set> jobs: same csv layout as p22 (hamg_<ds>.csv), fastest ok cell reaching the target
        f = RES / f"p22h_{s}" / "out" / f"hamg_{KEY[s]}.csv"
        if f.exists():
            for k in KS:
                for t in TS:
                    rows_k = [r for r in csv.DictReader(open(f)) if int(r["k"]) == k]
                    run = [r for r in rows_k if r["status"] == "ok"]
                    warm = [r for r in rows_k if r["status"] == "warmup" and r["ms_per_q"]]
                    ok = [r for r in run if float(r["recall"]) >= t]
                    if ok: p22[(s, "hamg", k, t)] = dict(base_ms=min(float(r["ms_per_q"]) for r in ok), nq=ok[0]["nq"])
                    elif run: p22[(s, "hamg", k, t)] = dict(base_ms="", nq=run[0]["nq"], maxrec=max(float(r["recall"]) for r in run))
                    elif warm: p22[(s, "hamg", k, t)] = dict(base_ms="", nq=warm[0]["nq"],
                                                         capnote=f"cap hit before a timed pass (warm-up {float(warm[0]['ms_per_q']):.0f} ms per query, recall {float(warm[0]['recall']):.3f})")
    bf = {r["label"]: r for r in csv.DictReader(open(RES / "bf_scan" / "out" / "bf_scan.csv"))} if (RES / "bf_scan/out/bf_scan.csv").exists() else {}
    for s in SETS:
        H = NT.hrnn_cells(NT.S.n2f_dir(f"n2f_{s}", "s1"), None, "1")
        for k in KS:
            for t in TS:
                b = boot.get((s, k, t))
                if b:
                    add(set=s, k=k, target=t, method="arc", ms=float(b["arc_ms"]), bytes_pt=M[(s, "arc")], n_queries=b["nq"], note=b["arc_cell"])
                    Kf = int(re.match(r"K(\d+)", b["hrnn_cell"])[1])
                    add(set=s, k=k, target=t, method="hrnn", K=Kf, ms=float(b["hrnn_ms"]), bytes_pt=M[(s, f"hrnn{Kf}")], n_queries=b["nq"], note="fastest index " + b["hrnn_cell"])
                for K in sorted({h["K"] for h in H.values() if h["K"] >= k}):
                    h = NT.ref_fast({x: y for x, y in H.items() if y["K"] == K}, k, t)
                    add(set=s, k=k, target=t, method=f"hrnn_K{K}", K=K, ms=h["ms"] if h else NAN, bytes_pt=M.get((s, f"hrnn{K}"), NAN),
                        n_queries=b["nq"] if b else "", note=h["cfg"] if h else "target not reached")
                for m in ("sft", "rdt", "hamg"):
                    r = p22.get((s, m, k, t))
                    ms = float(r["base_ms"]) if r and r["base_ms"] not in ("", "nan") else NAN
                    nq = r.get("nq", "") if r else ""
                    nq = nq or ({"hamg": 100}.get(m) or (1000 if s == "sift" else 500))
                    add(set=s, k=k, target=t, method=m, ms=ms, bytes_pt=M.get((s, m), NAN), n_queries=nq,
                        note="" if math.isfinite(ms) else ("not run" if r is None else r["capnote"] if "capnote" in r else "target not reached"
                                                           + (f" (max recall {r['maxrec']:.3f} within the cap)" if "maxrec" in r else "")))
                r = bf.get(f"{KEY[s]}_k{k}")
                add(set=s, k=k, target=t, method="bf", ms=float(r["ms_min_pass"]) if r else NAN, bytes_pt=M[(s, "bf")], n_queries=r["nq"] if r else "",
                    note=f"exact, recall {r['recall_macro']}" if r else "pending")
    with open(OUT / "overall.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, ["set", "k", "target", "method", "K", "ms", "bytes_pt", "n_queries", "note"]); w.writeheader(); w.writerows(rows)
    # consistency: HRNN fastest = minimum over its per-K rows
    for s in SETS:
        for k in KS:
            for t in TS:
                f = [r["ms"] for r in rows if (r["set"], r["k"], r["target"], r["method"]) == (s, k, t, "hrnn")]
                pk = [r["ms"] for r in rows if (r["set"], r["k"], r["target"]) == (s, k, t) and r["method"].startswith("hrnn_K") and math.isfinite(r["ms"])]
                if f and pk and abs(min(pk) - f[0]) > 1e-9: print(f"CHECK {s} k={k} t={t}: fastest {f[0]} vs per-K min {min(pk)}")
    # Table 3: per set and k at target 0.95: ms per query (ratio to ARC), bytes per point
    # HRNN in Table 3: the index with K = 256 (time and bytes of one index, as in Figure 1). The fastest index at each k and the index
    # fastest at k = 100 can differ (on GIST they do); overall.csv keeps both the per-K rows and the fastest index.
    meth = [("arc", "\\sys"), ("hrnn_K256", "HRNN"), ("hamg", "HAMG"), ("sft", "HNSW-SFT"), ("rdt", "HNSW-RDT"), ("bf", "linear scan")]
    get = lambda s, k, t, m: next((r for r in rows if (r["set"], r["k"], r["target"], r["method"]) == (s, k, t, m)), None)
    # Table 3 (from rankdomain/out/overall.csv): ms per query, single thread, at recall 0.95; -- = target not reached within the 30-minute cap or
    # not run (see overall.csv note); bytes = structure bytes per point beyond the vectors. HRNN: the index with K = 256.
    # No comment header in the .tex file.
    # The bytes per point are one column with the range over the sets; the values per set stay in overall.csv.
    L = ["\\begin{tabular}{l" + "rr" * len(SETS) + "r}", "\\toprule",
         " & " + " & ".join(f"\\multicolumn{{2}}{{c}}{{{NAME[s]}}}" for s in SETS) + " & \\\\",
         " & " + " & ".join("$k{=}10$ & $k{=}100$" for _ in SETS) + " & B/pt \\\\", "\\midrule"]
    fm = lambda x: "--" if not math.isfinite(x) else (f"{x:.2f}" if x < 10 else f"{x:,.0f}".replace(",", "{,}"))
    fb = lambda x: f"{x:,.0f}".replace(",", "{,}")

    def cell(r):
        # A method that reaches the target but whose time budget ended before a timed pass shows the
        # time of its warm-up pass, rounded to thousands and marked as approximate; every other missing time stays a dash
        if r is None: return "--"
        w = re.match(r"cap hit before a timed pass \(warm-up (\d+) ms per query", str(r.get("note", "")))
        if w and not math.isfinite(r["ms"]): return "$\\approx$" + f"{round(int(w.group(1)), -3):,}".replace(",", "{,}")
        return fm(r["ms"])
    for m, lab in meth:
        b = [get(s, 100, 0.95, m)["bytes_pt"] for s in SETS if get(s, 100, 0.95, m)]; lo, hi = fb(min(b)), fb(max(b))
        L.append(lab + " & " + " & ".join(cell(get(s, k, 0.95, m)) for s in SETS for k in KS)
                 + " & " + (lo if lo == hi else f"{lo}--{hi}") + " \\\\")
    L += ["\\bottomrule", "\\end{tabular}"]
    TAB.mkdir(parents=True, exist_ok=True); (TAB / "overall.tex").write_text("\n".join(L) + "\n", encoding="utf-8")
    for s in SETS:
        print(NAME[s], " | ".join(f"{m}: " + "/".join(fm(get(s, k, 0.95, m)["ms"]) for k in KS) for m, _ in meth if get(s, 10, 0.95, m)))
    print("wrote", OUT / "overall.csv", TAB / "overall.tex")


if __name__ == "__main__":
    main()
