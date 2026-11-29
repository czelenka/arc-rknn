# Structure and total bytes per point of the arc tiers and of HRNN
# at K = 50 / 100 / 256 / 500 under three accountings, from outputs already on disk (no runs).
#   python -I rankdomain/p4_memory.py   -> rankdomain/out/p4_memory.{md,csv}
# (a) full served: HRNN = 140 + 4K (compacted element + float32 kdist matrix)
#     + e K + 8 (RkNN graph CSR kept by compactForServing: e = 4 B per entry, 8 B when node_bits + rank_bits > 32, hrnn.h 1875-1880;
#     8 B offsets per point); (b) Table 5 convention of HRNN's paper: 140 + 4K; (c) total = (a) or (b) plus the float32 base vectors 4d.
import sys, json, re, csv, math, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import stage1_table as S

ROOT = S.ROOT; RES = ROOT / "results"; OUT = ROOT / "rankdomain" / "out"
KS = [50, 100, 256, 500]
# set, job of the compact tier (and of HRNN's timed K), jobs holding further tiers, job with HRNN served K = 500 and the k_max 500 arc
SETS = [("sift", "s1_sift", {"list": "lg_sift", "graph": "lg_sift"}, "p25_sift"), ("gist", "s1_gistm", {"list": "lg_gist", "graph": "lg_gist"}, None), ("t2i", "s1_t2i", {"list": "lg_t2i", "graph": "lg_t2i"}, None),
        ("msmarco", "s1_msmarco", {"list": "p21_msmarco_list2", "graph": "lg_msmarco"}, "p25_msmarco"),
        ("msong", "p21_msong", {"list": "p21_msong", "graph": "p21_msong"}, None),
        ("dbpedia", "p21_dbpedia", {"list": "p21_dbpedia", "graph": "p21_dbpedia"}, None), ("sift10m", "p23_sift10m_hm", {}, None)]
SFX = {"compact": "", "list": "_list", "graph": "_graph"}
LISTKEY = {"compact": "sl_k100", "list": "sl_k256", "graph": None}


def arc_tier(job, tier):
    D = RES / job / "out"
    fs = list(D.glob(f"arc_cpp_*_arc_kref100_dec{SFX[tier]}.json"))
    if not fs: return None
    js = json.load(open(fs[0])); m = js["meta"]; n, d = js["env"]["n"], js["env"]["d"]
    ix = next(v for v in m.values() if isinstance(v, dict) and "index_B_pt" in v)
    block = ix["index_B_pt"] - 4 * d; lists = m.get("pd_B_pt", {}).get(LISTKEY[tier], 0.0) if LISTKEY[tier] else 0.0
    rss = [int(x) for x in re.findall(r"arc_search[^\n]*Rss:\s+(\d+) kB", fs[0].with_suffix(".log").read_text(errors="replace"))]
    return dict(job=job, file=fs[0].name, n=n, d=d, block=block, lists=lists, total=block + lists, code=m.get("code_in_index_B_pt"),
                rss_load=rss[0] * 1024 / n - 4 * d if rss else math.nan, rss_end=rss[-1] * 1024 / n - 4 * d if rss else math.nan)


def entry_bytes(n, K):
    return 8 if math.ceil(math.log2(n)) + math.ceil(math.log2(K)) > 32 else 4


def hrnn_formula(n, K):
    e = entry_bytes(n, K)
    return dict(a=140 + 4 * K + e * K + 8, b=140 + 4 * K, plain=144 + 12 * K, e=e)


def hrnn_measured(job, K, n, d):
    """served structure from hrnn_time_K<K>.log (compacted element minus 4d plus kdist matrix bytes per point), timed RSS minus 4d,
    plain file size per point minus 4d (index_bytes.txt); None where the job did not time that K"""
    D = RES / job / "out"; env = S.load_env(D); sv = env.get("HRNN_SERVE", "1")
    served = sv in ("1", "2") and (K < 500 or sv == "2")
    out = dict(job=job, served=served, log=math.nan, rss=math.nan, file=math.nan)
    lf = D / f"hrnn_time_K{K}.log"
    if lf.exists():
        lg = lf.read_text(errors="replace")
        mt = re.search(r"elem_size: (\d+) .*? (\d+) \(([\d.]+)x\).*?kdist_matrix: ([\d.]+) ([MG]B)", lg)
        if mt: out["log"] = int(mt[2]) - 4 * d + float(mt[4]) * (2 ** 20 if mt[5] == "MB" else 2 ** 30) / n
        mr = re.findall(r"hrnn_search Rss:\s+(\d+) kB", lg)
        if mr: out["rss"] = int(mr[-1]) * 1024 / n - 4 * d
    ib = D / "index_bytes.txt"
    if ib.exists():
        for l in ib.read_text().splitlines():
            p = l.split()
            if len(p) == 2 and (p[1].endswith(f"hrnn_K{K}.idx") or (K == 500 and p[1].endswith("/hrnn.idx"))): out["file"] = int(p[0]) / n - 4 * d
    return out if lf.exists() or out["file"] == out["file"] else None


def collect():
    """per set: arc tiers (k_max 256 and, where built, k_max 500), HRNN per K (formula and measured)"""
    R = []
    for name, job, extra, p25 in SETS:
        tiers = {"compact": arc_tier(job, "compact")}
        for t, j in extra.items(): tiers[t] = arc_tier(j, t)
        a0 = tiers["compact"]; n, d = a0["n"], a0["d"]
        a500 = arc_tier(p25, "compact") if p25 else None
        H = {}
        for K in KS:
            fm = hrnn_formula(n, K); ms = hrnn_measured(job, K, n, d)
            if K == 500 and p25: ms500 = hrnn_measured(p25, K, n, d)
            else: ms500 = None
            if K == 500 and ms and not ms["served"] and ms500 and ms500["served"]:   # served K = 500 measured in the k = 500 job (p25_*), plain in Stage 1
                ms = dict(ms500, plain_job=job, file=ms["file"] if ms["file"] == ms["file"] else ms500["file"], rss_plain=ms["rss"])
            H[K] = dict(formula=fm, meas=ms)
        R.append(dict(set=name, n=n, d=d, tiers=tiers, a500=a500, H=H))
    return R


def arc_at(r, tier, K):
    """arc structure B/pt for HRNN's K: the k_max 256 index for K <= 256; at K = 500 the k_max 500 code (82 B row) where built,
    else the k_max 256 bytes + 4 (four more knots; measured +4.0 B/pt at k_max 500 on SIFT and MSMARCO) -- formula"""
    t = r["tiers"][tier]
    if K <= 256: return t["total"], "measured"
    if r["a500"] is not None: return t["total"] + (r["a500"]["total"] - r["tiers"]["compact"]["total"]), "measured (k_max 500 code)" if tier == "compact" else "k_max 500 delta measured on compact"
    return t["total"] + 4.0, "k_max 256 + 4 B (formula)"


def hrnn_a(r, K):
    """accounting (a) for HRNN at K: measured served log value + RkNN graph formula where HRNN was timed served, else the formula"""
    fm, ms = r["H"][K]["formula"], r["H"][K]["meas"]
    if ms and ms["served"] and ms["log"] == ms["log"]: return ms["log"] + fm["e"] * K + 8, "log + RkNN formula"
    return fm["a"], "formula"


def mkrow(r, tier, K, arc, asrc, fm, ms, ha, hsrc):
    fd = 4 * r["d"]
    return dict(set=r["set"], n=r["n"], d=r["d"], tier=tier, K=K, arc_B_pt=round(arc, 2), arc_source=asrc,
                hrnn_a_formula=fm["a"], hrnn_a_used=round(ha, 2), hrnn_a_source=hsrc, rknn_entry_B=fm["e"],
                hrnn_a_rss=round(ms["rss"], 1) if ms and ms["served"] and ms["rss"] == ms["rss"] else "",
                hrnn_b=fm["b"], hrnn_b_log=round(ms["log"], 2) if ms and ms["served"] and ms["log"] == ms["log"] else "",
                hrnn_plain_formula=fm["plain"], hrnn_plain_file=round(ms["file"], 1) if ms and ms["file"] == ms["file"] else "",
                vec_B_pt=fd, ratio_a=round(arc / ha, 6),
                ratio_a_rss=round(arc / ms["rss"], 6) if ms and ms["served"] and ms["rss"] == ms["rss"] else "",
                ratio_b=round(arc / fm["b"], 6), ratio_c_a=round((fd + arc) / (fd + ha), 6), ratio_c_b=round((fd + arc) / (fd + fm["b"]), 6),
                hrnn_timed_served=bool(ms and ms["served"]), hrnn_measured_job=ms["job"] if ms else "")


# Arc at k_max = K for K = 10 / 50 / 100, derived from the row format (no index built). HRNN K = 10 from the
# k = 10 jobs of Stage 2 (served, hrnn_time_K10.log); K = 50 / 100 columns are those of the base rows.
DSRC = "format-derived (k_max = K index)"
K10JOB = {"sift": "lg_sift", "gist": "lg_gist", "t2i": "lg_t2i", "msmarco": "lg_msmarco", "msong": "k10_msong", "dbpedia": "k10_dbpedia"}
KD = [10, 50, 100]


def code_row_bytes(kmax, code256=78):
    """Block code row bytes of the k_max = kmax index: format + class + tail + head (block layout: see arc_export.py / arc_search.cpp). Head K_H = 64: int16 offset +
    (K_H - 8) uint8 increments; below K_H the head stops at kmax and there is no tail; above it the tail stores the knots of c2m48 from
    the last knot <= K_H (62) on, up to kmax (knots below kmax, then kmax as end knot, as knots_of does for KMAX > 256): int32 + (n - 1) uint8."""
    import numpy as np
    import codepack as cp
    KH = 64
    if kmax <= KH: return 2 + 2 + (kmax - 8), 0
    ks = cp.knots_of("c2m48", 64); j0 = cp.j0_of(ks, KH, True)
    st = [int(k) for k in ks[j0:] if k < kmax] + [kmax]
    row = 2 + (4 + len(st) - 1) + (2 + KH - 8)
    if kmax == 256: assert row == code256, row
    return row, len(st)


def derived_rows(R):
    out = []
    for r in R:
        for tier, t in r["tiers"].items():
            if not t: continue
            c256 = t["code"] if t["code"] else 78
            for K in KD:
                cb, _ = code_row_bytes(K, 78)
                arc = t["total"] - c256 + cb
                if K == 10:
                    n, d = r["n"], r["d"]; fm = hrnn_formula(n, K); job = K10JOB.get(r["set"])
                    ms = hrnn_measured(job, K, n, d) if job else None
                    if ms and ms["served"] and ms["log"] == ms["log"]: ha, hsrc = ms["log"] + fm["e"] * K + 8, "log + RkNN formula"
                    else: ha, hsrc = fm["a"], "formula"
                else:
                    fm, ms = r["H"][K]["formula"], r["H"][K]["meas"]; ha, hsrc = hrnn_a(r, K)
                out.append(mkrow(r, tier, K, arc, DSRC, fm, ms, ha, hsrc))
    return out


def f(x, n=1):
    return "-" if x is None or x != x else f"{x:,.{n}f}"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    R = collect(); rows = []
    for r in R:
        for tier in r["tiers"]:
            if r["tiers"][tier] is None: continue
            for K in KS:
                arc, asrc = arc_at(r, tier, K); fm, ms = r["H"][K]["formula"], r["H"][K]["meas"]
                ha, hsrc = hrnn_a(r, K)
                rows.append(mkrow(r, tier, K, arc, asrc, fm, ms, ha, hsrc))
    n_base = len(rows)
    derived = derived_rows(R); allrows = rows + derived
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "p4_memory.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(allrows)
    L = ["# P4 memory re-analysis (reviewer M1): arc tiers vs HRNN at K = 50 / 100 / 256 / 500 under three accountings", "",
         "Methods. No new runs. Arc structure bytes per point = `index_B_pt` minus 4d (HNSW block incl. the 78 B code row, the two lift coordinates and the links) "
         "plus the stored lists `pd_B_pt` (`sl_k100` for the compact tier, `sl_k256` for the list tier, none for the graph tier), from `meta` of "
         "`results/<job>/out/arc_cpp_*_arc_kref100_dec{,_list,_graph}.json` (jobs s1_sift, s1_gistm, s1_t2i, s1_msmarco, p21_msong, p21_dbpedia, "
         "p21_msmarco_list2, p23_sift10m_hm), at K = 500 the k_max 500 code (82 B row) from `results/p25_{sift,msmarco}/out/arc_cpp_*.json`, else "
         "the k_max 256 bytes + 4 (formula). Arc bytes at K = 50 / 100 are those of the k_max 256 index (no smaller arc was built; this favours HRNN). "
         "HRNN: (a) full served = 140 + 4K + eK + 8 (J2_progress DP-5 row, K_stage2 line 43; e = 4 B per RkNN entry, 8 B when node_bits + rank_bits > 32, "
         "`rskip/third_party/hrnn/include/hnswlib/hrnn.h` lines 1875-1880, which applies to SIFT-10M at K = 500 only); where HRNN was timed in serve mode "
         "the first two terms are read from `hrnn_time_K<K>.log` (`[compactForServing] elem_size` after compaction minus 4d, plus `kdist_matrix` bytes / n; "
         "equal to 140 + 4K on every set to 0.03 B) and the RkNN graph term is the formula (the CSR is loaded from the index file and not logged); "
         "'RSS' = the timed process's last `hrnn_search Rss` minus 4d (includes driver buffers: queries, truth, results). Served K = 500 was timed only in "
         "p25_sift, p25_msmarco and p23_sift10m_hm (Stage 1 timed the plain K = 500 file). (b) Table 5 convention of HRNN's paper = 140 + 4K "
         "(K_stage1 line 11, K_related_thesis line 71). (c) total footprint = 4d (float32 base vectors) + structure, for both methods, under (a) and under (b). "
         "Plain file = index file size / n minus 4d (`index_bytes.txt`), formula 144 + 12K, information only. Source script `rankdomain/p4_memory.py`, "
         "readers imported from `rankdomain/stage1_table.py`.", ""]
    L += ["## HRNN bytes per point beyond the vectors", ""]
    S.md(L, ["set", "n", "d", "K", "(a) formula", "(a) used (source)", "(a) timed RSS - 4d", "(b) 140+4K", "(b) from log", "plain file (formula 144+12K)", "RkNN entry B"],
         [[r["set"], f"{r['n']:,}", r["d"], K, f(r["H"][K]["formula"]["a"], 0), f"{f(hrnn_a(r, K)[0], 1)} ({hrnn_a(r, K)[1]})",
           f(r["H"][K]["meas"]["rss"], 0) if r["H"][K]["meas"] and r["H"][K]["meas"]["served"] else "-", r["H"][K]["formula"]["b"],
           f(r["H"][K]["meas"]["log"], 1) if r["H"][K]["meas"] and r["H"][K]["meas"]["served"] else "-",
           f"{f(r['H'][K]['meas']['file'], 0) if r['H'][K]['meas'] else '-'} ({r['H'][K]['formula']['plain']})", r["H"][K]["formula"]["e"]] for r in R for K in KS])
    L += ["Formula vs measured: the logged served bytes (compacted element + kdist) equal 140 + 4K on every set and K where they exist; the timed RSS minus 4d "
          "is 100-115 B/pt above (a) wherever HRNN was timed in serve mode (driver buffers), so RSS confirms (a) and not (b). Plain files are within 17 B/pt of 144 + 12K except SIFT-10M at K = 500, whose file holds 8 B RkNN entries (8,160 B/pt).", ""]
    L += ["## Arc tiers, bytes per point", ""]
    S.md(L, ["set", "tier", "source json", "block - 4d (incl. code row)", "lists", "structure", "total with 4d", "timed RSS - 4d after load / at end (information)"],
         [[r["set"], t, v["file"], f(v["block"]), f(v["lists"]), f(v["total"]), f(v["total"] + 4 * r["d"]), f"{f(v['rss_load'], 0)} / {f(v['rss_end'], 0)}"]
          for r in R for t, v in r["tiers"].items() if v] +
         [[r["set"], "compact k_max 500", r["a500"]["file"] + " (p25)", f(r["a500"]["block"]), f(r["a500"]["lists"]), f(r["a500"]["total"]), f(r["a500"]["total"] + 4 * r["d"]), "-"]
          for r in R if r["a500"]])
    L += ["The arc's RSS is not a structure measure: after the graph load it exceeds the index file by about 530 B/pt on every 1M set, independent of d "
          "(driver-side data next to the index, not decomposed here); it is listed so that nobody mistakes the arc's process size for its structure bytes.", ""]
    for acc, key, title in [("a", "ratio_a", "(a) full served"), ("b", "ratio_b", "(b) Table 5 convention"), ("ca", "ratio_c_a", "(c) total footprint incl. vectors, HRNN under (a)"),
                            ("cb", "ratio_c_b", "(c) total footprint incl. vectors, HRNN under (b)")]:
        L += [f"## Ratio arc / HRNN, {title}", ""]
        S.md(L, ["set", "tier"] + [f"K = {K}" for K in KS],
             [[x["set"], x["tier"]] + [f(next(y[key] for y in rows if y["set"] == x["set"] and y["tier"] == x["tier"] and y["K"] == K), 3) for K in KS]
              for x in rows if x["K"] == 50])
    L += ["## Ratio arc / HRNN timed RSS - 4d (served runs only; information, HRNN RSS includes driver buffers)", ""]
    S.md(L, ["set", "tier", "K", "arc", "HRNN RSS - 4d", "ratio"], [[x["set"], x["tier"], x["K"], f(x["arc_B_pt"]), f(x["hrnn_a_rss"], 0), f(x["ratio_a_rss"], 3)] for x in rows if x["ratio_a_rss"] != ""])
    # headline lines
    c256 = [x for x in rows if x["tier"] == "compact" and x["K"] == 256]; c500 = [x for x in rows if x["tier"] == "compact" and x["K"] == 500]
    rng = lambda xs, k: f"{min(x[k] for x in xs):.3f}-{max(x[k] for x in xs):.3f}"
    six = lambda xs: [x for x in xs if x["set"] != "sift10m"]
    L += ["## Headline", "",
          f"- Compact tier / HRNN at K = 256, six 1M sets: (a) {rng(six(c256), 'ratio_a')}, (b) {rng(six(c256), 'ratio_b')}, (c) total under (a) {rng(six(c256), 'ratio_c_a')}, under (b) {rng(six(c256), 'ratio_c_b')}; "
          f"SIFT-10M (a) {c256[-1]['ratio_a']:.3f}, (b) {c256[-1]['ratio_b']:.3f}, (c) {c256[-1]['ratio_c_a']:.3f} / {c256[-1]['ratio_c_b']:.3f}.",
          f"- At K = 500: (a) {rng(six(c500), 'ratio_a')}, (b) {rng(six(c500), 'ratio_b')}, (c) {rng(six(c500), 'ratio_c_a')} / {rng(six(c500), 'ratio_c_b')}; SIFT-10M (a) {c500[-1]['ratio_a']:.3f} (8 B RkNN entries), (b) {c500[-1]['ratio_b']:.3f}.",
          "- DP-5 row check (K_stage2 line 43, compact / (140 + 8K + 8) at K = 256: T2I 0.213, MSMARCO 0.212, SIFT 0.205, GIST 0.177, Msong 0.198, DBpedia 0.213): "
          + ", ".join(f"{x['set']} {x['ratio_a']:.3f}" for x in six(c256)) + ".", ""]
    L += ["## W-4 (AG-W4, reviewer N1): arc at k_max = K, bytes per point beyond the vectors", "",
          "Rows with `arc_source` = `" + DSRC + "` (K = 10, 50, 100): the arc index built for k_max = K, derived from the row format, not built or measured. "
          "Graph and lists as in the k_max 256 index; only the code row changes: k_max <= 64 = format 1 + class 1 + int16 offset 2 + (k_max - 8) head increments "
          "(6 B at k_max 10, 46 B at 50; the offset is taken relative to an absolute base, which a tail-less row has to carry: if it needs an int32 base, +2 B); "
          "k_max = 100: head 58 B as now plus a tail of the stored knots 62, 67, 72, 78, 85, 92 and the end knot 100 (7 knots: int32 + 6 uint8 = 10 B; "
          "taking instead the first grid knot >= 100, 101, gives the same count), row 70 B (78 B at k_max 256, 82 B at 500, both measured). "
          "arc(k_max) = arc(256) - 78 + row. HRNN columns: K = 10 from the k = 10 jobs of Stage 2 (`hrnn_time_K10.log`, served), K = 50 / 100 as in the base rows. "
          "The K = 50 / 100 rows above (measured) are the k_max 256 index served at that k; the rows below are the smaller index.", ""]
    S.md(L, ["set", "tier", "K", "arc code row B", "arc B/pt", "HRNN (a)", "HRNN (b)", "ratio (a)", "ratio (b)"],
         [[x["set"], x["tier"], x["K"], f(code_row_bytes(x["K"])[0], 0), f(x["arc_B_pt"], 2), f(x["hrnn_a_used"], 1), x["hrnn_b"], f(x["ratio_a"], 3), f(x["ratio_b"], 3)] for x in derived])
    (OUT / "p4_memory.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L)); print(f"wrote {OUT / 'p4_memory.md'} and .csv ({len(allrows)} rows)")


if __name__ == "__main__":
    main()
