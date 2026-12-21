# Multi-thread throughput: cells for rankdomain/jobs/p33_throughput.sh and the readout.
#   python rankdomain/p33_table.py cells <set> <dir> [--ks 10,100,256]   writes hrnn_cells.txt, arc_cells.txt, arc_slcfg.txt, cells_map.csv
#                                                                         (stdlib only: runs on the node, also under the job's DRY=1)
#   python rankdomain/p33_table.py [--sets sift,gist,...] [--job p33_smoke --ref]   readout of results/p33_<set>/out
#                                                                         -> rankdomain/out/p33_throughput.{md,csv}
# Cells: per (k, target) the configuration the single-thread readout chose as fastest reaching the target, HRNN at its matched index
# (served K = 256 on every set and cell used here) and the arc compact tier at k_ref 100, from rankdomain/out/stage1_s1_<set>.csv
# (stage2_p21_<set>_compact.csv for msong, dbpedia). Readout per set, k, target, method and thread count: QPS = reps x nq / wall of a
# timed pass, fastest pass (highest QPS, both methods; HRNN_STAT=median: median over the passes; csv column qps_median keeps its name); speedup over one thread (same placement: first T CPUs, memory interleaved over all NUMA nodes);
# QPS ratio arc / HRNN; the bridge run (one thread, CPU 0, memory on node 0 = the s1 placement) against 1000 / s1 ms.
# Determinism: every throughput line's macro recall, micro recall, macro precision and mean returned equal the s1 timed run of the
# same cell (HRNN: hrnn_time_K256.csv; arc: arc_cpp_*_kref100 JSON, precision from its per-query records), and the result hash is equal
# across thread counts and placements; for HRNN the hash also equals the FNV hash of the s1 result dump of pass 0.
import sys, re, csv, argparse, pathlib, statistics, os

QSTAT = statistics.median if os.environ.get("HRNN_STAT") == "median" else max   # QPS of the fastest pass for both methods; HRNN_STAT=median gives the median over the passes
ROOT = pathlib.Path(__file__).resolve().parents[1]
SETS = ["sift", "gist", "t2i", "msmarco", "msong", "dbpedia"]
READOUT = dict(sift="stage1_s1_sift", gist="stage1_s1_gistm", t2i="stage1_s1_t2i", msmarco="stage1_s1_msmarco",
               msong="stage2_p21_msong_compact", dbpedia="stage2_p21_dbpedia_compact")
STAGE1 = dict(sift="s1_sift", gist="s1_gistm", t2i="s1_t2i", msmarco="s1_msmarco", msong="p21_msong", dbpedia="p21_dbpedia")
KS, TARGETS, KREF, NAME, CODE = [10, 100, 256], [0.95, 0.99], 100, "arc_kref100_dec", "c2m48"
SL = re.compile(r"sl_k(\d+)_e(\d+)_l(\d+)(?:_o(\d+)p(\d+)(kk|D))?:pl$")
TOL = 1e-6


def cells(st, ks=KS):
    """(k, target) -> dict(hrnn=(k, ef, theta, m), arc=(k, key, g), slcfg, hrnn_ms, arc_ms) from the single-thread readout csv"""
    out = {}
    for r in csv.DictReader(open(ROOT / "rankdomain/out" / f"{READOUT[st]}.csv")):
        k, t = int(r["k"]), float(r["target"])
        if int(r["kref"]) != KREF or k not in ks or t not in TARGETS: continue
        if r["arc_reaches"] != "True" or r["hrnn_reaches"] != "True": sys.exit(f"{st} k {k} target {t}: a method does not reach the target")
        K, ef, th, m = (int(x) for x in re.fullmatch(r"K(\d+) ef(\d+) th(\d+) m(\d+)", r["hrnn_cfg"]).groups())
        if K != 256: sys.exit(f"{st} k {k} target {t}: HRNN reference K = {K}, the job loads K = 256 only")
        cfg, g = r["arc_cfg"].rsplit(" g", 1)
        kpd, E, L, P2, pat, kk = SL.fullmatch(cfg).groups()
        sl = f"{kpd}e{E}l{L}" + (f"o{P2}p{pat}" + ("kk" if kk == "kk" else "") if P2 else "")
        out[(k, t)] = dict(hrnn=(k, ef, th, m), arc=(k, f"{NAME}:{CODE}:{cfg}", int(g)), slcfg=sl, hrnn_cfg=r["hrnn_cfg"], arc_cfg=r["arc_cfg"],
                           hrnn_ms=float(r["hrnn_ms"]), arc_ms=float(r["arc_ms"]))
    missing = [(k, t) for k in ks for t in TARGETS if (k, t) not in out]
    if missing: sys.exit(f"{st}: no readout row for {missing}")
    return out


def write_cells(st, d, ks):
    d = pathlib.Path(d); d.mkdir(parents=True, exist_ok=True); C = cells(st, ks)
    uniq = lambda xs: list(dict.fromkeys(xs))
    (d / "hrnn_cells.txt").write_text("".join(" ".join(map(str, c)) + "\n" for c in uniq(C[x]["hrnn"] for x in sorted(C))), newline="\n")
    (d / "arc_cells.txt").write_text("".join(f"{k} {key} {g}\n" for k, key, g in uniq(C[x]["arc"] for x in sorted(C))), newline="\n")
    (d / "arc_slcfg.txt").write_text(",".join(uniq(C[x]["slcfg"] for x in sorted(C))))
    with open(d / "cells_map.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["set", "k", "target", "hrnn_cfg", "arc_cfg", "slcfg", "stage1_hrnn_ms", "stage1_arc_ms"])
        for (k, t), c in sorted(C.items()): w.writerow([st, k, t, c["hrnn_cfg"], c["arc_cfg"], c["slcfg"], c["hrnn_ms"], c["arc_ms"]])
    print(f"{st}: {len(C)} (k, target) cells -> {d}")


# ---------------------------------------------------------------- readout
def fnv_dump(f):
    import numpy as np
    a = np.fromfile(f, "<u4"); nq = int(a[0]); off = a[1:nq + 2]; ids = a[nq + 2:]; M, P = (1 << 64) - 1, 1099511628211
    h = 1469598103934665603
    for q in range(nq):
        v = sorted(ids[off[q]:off[q + 1]].tolist())
        for x in v: h = ((h ^ x) * P) & M
        h = ((h ^ len(v)) * P) & M
    return format(h, "x")


def tag_of(f, method):
    m = re.fullmatch(rf"{method}_tp_T(\d+)_(inter|local)(_sentinel)?(?:_tp)?\.csv", f.name)
    return (int(m[1]), m[2] + (m[3] or "")) if m else None


def load_tp(D):
    """rows per (method, cell id) -> list of dicts with T, placement and the csv fields"""
    rows = {}
    for method in ("hrnn", "arc"):
        for f in sorted(D.glob(f"{method}_tp_T*.csv")):
            tg = tag_of(f, method)
            if not tg: continue
            for r in csv.DictReader(open(f)):
                cid = (int(r["k"]), int(r["ef"]), int(r["theta"]), int(r["m"])) if method == "hrnn" else (int(r["k"]), r["key"], int(r["g"]))
                rows.setdefault((method, cid), []).append(dict(T=tg[0], pl=tg[1], qps=float(r["qps"]), reps=int(r["reps"]), wall=float(r["wall_ms"]),
                    rec=float(r["macro_recall"]), micro=float(r["micro_recall"]), prec=float(r["macro_precision"]), ret=float(r["returned"]), h=r["res_hash"]))
    return rows


def numa_lines(D):
    f = D / "numa.txt"
    return f.read_text().splitlines() if f.exists() else []


def rss_gb(D):
    out = {}
    for f in D.glob("*_tp_T*.time"):
        m = re.search(r"max_rss_kb (\d+)", f.read_text())
        if m: out[f.stem] = int(m[1]) / 2 ** 20
    return out


def refs(st, D, use_ref):
    """s1 (or in-job ref/) values per cell: recall, micro, precision, returned (+ HRNN dump hash)"""
    sys.path.insert(0, str(ROOT / "rankdomain")); import stage1_table as s1
    R = D / "ref" if use_ref else ROOT / "results" / STAGE1[st] / "out"
    out = {}
    h = s1.load_hrnn(R, 256, True)
    for c in h["cells"] if h else []:
        cid = (c["k"], c["ef"], c["th"], c["m"]); dump = R / "hrnn_res_time_K256" / f"res_k{c['k']}_ef{c['ef']}_t{c['th']}_m{c['m']}_p0.bin"
        out[("hrnn", cid)] = dict(rec=c["recall"], micro=c["micro"], prec=c["macro_prec"], ret=c["ret"], ms=c["ms"], dump=dump)
    a = s1.load_arc(R, KREF, 100)
    for c in a["cells"]:
        q = s1.quant(c["pq"]) if "pq" in c else {}
        out[("arc", (c["k"], c["key"], int(c["knob"])))] = dict(rec=c["recall"], micro=c["micro"], prec=q.get("prec_macro", float("nan")), ret=c["ret"], ms=c["ms"])
    return R, out


def fmt(x, n=0):
    return "-" if x is None or x != x else f"{x:,.{n}f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sets", default=",".join(SETS)); ap.add_argument("--suffix", default="", help="job dirs p33_<set><suffix>, e.g. _r2 for the re-runs"); ap.add_argument("--prefix", default="p33_", help="job dirs <prefix><set><suffix>, e.g. p33f_ for the table-decode re-time"); ap.add_argument("--job", default="", help="one job dir (results/<job>/out), e.g. p33_smoke")
    ap.add_argument("--ref", action="store_true", help="compare against the job's own ref/ runs instead of the s1 dirs")
    ap.add_argument("--out", default=str(ROOT / "rankdomain/out/p33_throughput"))
    ap.add_argument("--results", default=str(ROOT / "results"), help="where the fetched p33 job dirs are (<results>/<job>/out)")
    a = ap.parse_args()
    jobs = [("sift" if a.job == "p33_smoke" else a.job.removeprefix("p33_"), a.job)] if a.job else [(s, f"{a.prefix}{s}{a.suffix}") for s in a.sets.split(",")]
    L = ["# Multi-thread throughput (inter-query parallelism, one node per set)", "",
         "QPS = reps x nq / wall time of one timed pass over the test half (each thread answers whole queries; dynamic schedule, one query per "
         "iteration), " + ("median over the passes" if QSTAT is statistics.median else "fastest pass (highest QPS; column qps_median of the csv)") + ". Placement: T threads on the first T CPUs (numactl --physcpubind, OMP_PROC_BIND=close, "
         "OMP_PLACES=threads), memory interleaved over all NUMA nodes; speedup = QPS(T) / QPS(1) in that placement. Bridge = one thread on "
         "CPU 0 with memory on node 0 (the s1 placement), shown as QPS x s1 ms / 1000 (1.00: the throughput mode at one thread "
         "matches the s1 latency). ratio = QPS arc / QPS HRNN at equal thread count. HRNN: served K = 256 (matched HRNN index); arc: compact "
         "tier k_ref 100, W 64, k_pd 100, c2m48. Configurations: the single-thread readout's fastest cell reaching the target.", ""]
    rows_csv = []
    for st, job in jobs:
        D = pathlib.Path(a.results) / job / "out"
        if not D.exists(): L += [f"## {st}: {D} missing (not fetched yet)", ""]; continue
        C = cells(st, [10, 256] if job == "p33_smoke" else KS)
        tp = load_tp(D); R, ref = refs(st, D, a.ref); rss = rss_gb(D)
        Ts = sorted({r["T"] for v in tp.values() for r in v if r["pl"] == "inter"})
        L += [f"## {st} ({job}; reference {R.relative_to(ROOT) if R.is_relative_to(ROOT) else R})", ""]
        head = ["k", "target", "method", "cfg"] + [f"QPS T{T}" for T in Ts] + [f"x T{T}" for T in Ts if T > 1] + ["bridge", "det"]
        L.append("| " + " | ".join(head) + " |"); L.append("|" + "---|" * len(head))
        ratio_rows, det_bad = [], []
        sel = lambda v, T, pl: [r for r in v if r["T"] == T and r["pl"] == pl]
        for (k, t), c in sorted(C.items()):
            q = {}
            for method in ("hrnn", "arc"):
                cid = c[method]; v = tp.get((method, cid), []); rf = ref.get((method, cid))
                ms1 = rf["ms"] if rf else c[f"{method}_ms"]
                med = {T: QSTAT(r["qps"] for r in sel(v, T, "inter")) for T in Ts if sel(v, T, "inter")}
                br = sel(v, 1, "local"); brq = QSTAT(r["qps"] for r in br) if br else None
                hs = {r["h"] for r in v}
                ok = bool(v) and len(hs) == 1 and rf is not None and all(abs(r[x] - rf[x]) <= TOL * max(1, abs(rf[x])) for r in v for x in ("rec", "micro", "prec", "ret"))
                if method == "hrnn" and rf is not None and rf["dump"].exists(): ok = ok and fnv_dump(rf["dump"]) in hs
                if not ok: det_bad.append(f"{method} k {k} target {t}: hashes {sorted(hs)}, ref {rf and {x: rf[x] for x in ('rec', 'micro', 'prec', 'ret')}}, "
                                          f"tp {sorted({(r['rec'], r['micro'], r['prec'], r['ret']) for r in v})}")
                q[method] = med
                L.append("| " + " | ".join([str(k), str(t), method, c[f"{method}_cfg"]] + [fmt(med.get(T)) for T in Ts]
                                            + [fmt(med[T] / med[1], 2) if T in med and 1 in med else "-" for T in Ts if T > 1]
                                            + [fmt(brq * ms1 / 1000, 2) if brq else "-", "same" if ok else "DIFF"]) + " |")
                for T, pl in [(T, "inter") for T in Ts] + ([(1, "local")] if br else []):
                    w = sel(v, T, pl); m = QSTAT(r["qps"] for r in w) if w else None
                    rows_csv.append(dict(set=st, k=k, target=t, method=method, cfg=c[f"{method}_cfg"], threads=T, placement="interleave" if pl == "inter" else "local_node0",
                                         qps_median=m, qps_min=min((r["qps"] for r in w), default=None), qps_max=max((r["qps"] for r in w), default=None),
                                         reps=w[0]["reps"] if w else None, speedup=m / med[1] if m and pl == "inter" and 1 in med else None,
                                         qps_x_stage1_ms=m * ms1 / 1000 if m and T == 1 else None, stage1_ms=ms1, det_same=ok,
                                         rss_gb=rss.get(f"{method}_tp_T{T}_{pl}")))
            ratio_rows.append([str(k), str(t)] + [fmt(q["arc"][T] / q["hrnn"][T], 2) if T in q["arc"] and T in q["hrnn"] else "-" for T in Ts])
            for r in rows_csv:
                if r["set"] == st and (r["k"], r["target"]) == (k, t) and r["method"] == "arc" and r["placement"] == "interleave" and r["threads"] in q["arc"] and r["threads"] in q["hrnn"]:
                    r["ratio_arc_hrnn"] = q["arc"][r["threads"]] / q["hrnn"][r["threads"]]
        L.append("")
        L += ["QPS ratio arc / HRNN:", "", "| k | target | " + " | ".join(f"T{T}" for T in Ts) + " |", "|" + "---|" * (2 + len(Ts))]
        L += ["| " + " | ".join(r) + " |" for r in ratio_rows]; L.append("")
        drift = []
        for (m_, cid), v in tp.items():
            s = [r["qps"] for r in v if r["pl"] == "inter_sentinel"]; b = [r["qps"] for r in sel(v, Ts[-1], "inter")]
            if m_ == "hrnn" and s and b: drift.append(s[0] / QSTAT(b) - 1)
        if drift: L += [f"Sentinel (HRNN T{Ts[-1]} once more at the end of the job): QPS change {min(drift):+.1%} to {max(drift):+.1%} over {len(drift)} cells.", ""]
        L += ["Determinism: " + ("every cell same (recall, micro recall, precision, returned within 1e-6 of the reference; one result hash across "
                                 "thread counts and placements; HRNN hash = s1 dump hash)" if not det_bad else "DIFF:"), ""]
        L += [f"- {x}" for x in det_bad] + ([""] if det_bad else [])
        nl = numa_lines(D)
        L += ["Placement ([numa] lines of the job):", ""] + [f"- `{x[:220]}`" for x in nl] + [""] if nl else ["Placement: numa.txt missing", ""]
        if rss: L += ["Peak RSS (GB): " + ", ".join(f"{k} {v:.1f}" for k, v in sorted(rss.items())), ""]
    pathlib.Path(a.out + ".md").write_text("\n".join(L) + "\n")
    keys = ["set", "k", "target", "method", "cfg", "threads", "placement", "qps_median", "qps_min", "qps_max", "reps", "speedup", "ratio_arc_hrnn",
            "qps_x_stage1_ms", "stage1_ms", "det_same", "rss_gb"]
    with open(a.out + ".csv", "w", newline="") as f:
        w = csv.DictWriter(f, keys); w.writeheader(); [w.writerow({k: r.get(k) for k in keys}) for r in rows_csv]
    print(f"wrote {a.out}.md / .csv ({len(rows_csv)} rows)")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "cells":
        ap = argparse.ArgumentParser(); ap.add_argument("cmd"); ap.add_argument("set"); ap.add_argument("dir"); ap.add_argument("--ks", default="10,100,256")
        x = ap.parse_args(); write_cells(x.set, x.dir, [int(k) for k in x.ks.split(",")])
    else:
        main()
