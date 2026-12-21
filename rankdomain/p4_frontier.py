# Memory-latency frontier per set from the timed outputs on disk.
#   python -I rankdomain/p4_frontier.py   -> rankdomain/out/p4_frontier.{md,csv}
# Per set, timed k and recall target (0.9 / 0.95 / 0.98 / 0.99): HRNN's fastest timed cell reaching the target at every timed K (served / plain as the job ran it),
# the fastest K, the arc tiers' fastest cell (k_ref 100), and the ratio HRNN ms / arc ms against (i) HRNN's matched index (smallest served
# K >= 256 reaching the target, else plain K = 500; stage1_table.hrnn_ref), (ii) HRNN's fastest timed cell over every K, (iii) HRNN's fastest
# cell over the K whose bytes per point under accounting (a) (p4_memory.hrnn_a) are at most the arc tier's, (iii-b) the same under (b).
import sys, csv, statistics, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import stage1_table as S
import p4_memory as PM

NAN = float("nan")
DP6_KS, DP6_T = [10, 50, 100, 256], [0.9, 0.95, 0.98, 0.99]
# label, job, tiers timed in the job, p4_memory set name
JOBS = [("sift", "s1_sift", ["compact"], "sift"), ("gist", "s1_gistm", ["compact"], "gist"), ("t2i", "s1_t2i", ["compact"], "t2i"),
        ("msmarco", "s1_msmarco", ["compact"], "msmarco"), ("msong", "p21_msong", ["compact", "list", "graph"], "msong"),
        ("dbpedia", "p21_dbpedia", ["compact", "list", "graph"], "dbpedia"), ("msmarco (p21 node)", "p21_msmarco_list2", ["compact", "list"], "msmarco"),
        ("sift10m", "p23_sift10m_hm", ["compact"], "sift10m")]


def load(job):
    D = PM.RES / job / "out"; env = S.load_env(D)
    HK = [int(x) for x in env.get("HRNN_K", "50,100,256,500").split(",")]; sv = env.get("HRNN_SERVE", "1"); serve = sv in ("1", "2")
    H = {K: h for K in HK if (h := S.load_hrnn(D, K, serve and (K < 500 or sv == "2")))}
    KS = [int(x) for x in env.get("KS_TIMED", "10,50,100,256").split(",")]
    T = [t for t in [float(x) for x in env.get("TARGETS", "0.9,0.95,0.98,0.99").split(",")] if t in DP6_T]
    return D, env, H, KS, T


def arc_cells(D, tier):
    return [c for c in S.load_arc(D, 100, 100, "" if tier == "compact" else "_" + tier)["cells"] if c["tier"] == tier]


def f(x, n=2):
    return "-" if x is None or x != x else f"{x:.{n}f}"


def wins(cs, key):
    dec = [c for c in cs if c["arc_ms"] == c["arc_ms"] or c[key + "_ms"] == c[key + "_ms"]]
    w = sum(1 for c in dec if c["arc_ms"] == c["arc_ms"] and (c[key + "_ms"] != c[key + "_ms"] or c[key] >= 1.0))
    both = [c[key] for c in dec if c[key] == c[key]]
    nr = sum(1 for c in dec if c["arc_ms"] == c["arc_ms"] and c[key + "_ms"] != c[key + "_ms"])
    return w, len(dec), (statistics.median(both) if both else NAN), (min(both) if both else NAN), (max(both) if both else NAN), nr


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    MEM = {r["set"]: r for r in PM.collect()}
    rows = []; L_tab = []
    for label, job, tiers, mset in JOBS:
        D, env, H, KS, T = load(job); r = MEM[mset]
        hb = {K: PM.hrnn_a(r, K)[0] for K in H}; hb_b = {K: r["H"][K]["formula"]["b"] for K in H}
        A = {t: arc_cells(D, t) for t in tiers}
        abytes = {t: (r["tiers"][t]["total"] if t in r["tiers"] and r["tiers"][t] else PM.arc_tier(job, t)["total"]) for t in tiers}
        L_tab += [f"### {label} (job {job}; HRNN K timed: " + ", ".join(f"{K} {'served' if H[K]['served'] else 'plain'}" for K in H)
                  + "; arc tiers " + ", ".join(f"{t} {abytes[t]:.1f} B/pt" for t in tiers) + ")", ""]
        head = ["k", "target"] + [f"HRNN K{K} ms" for K in H] + ["fastest K", "dp6 ref K"] + sum(([f"{t} ms", f"{t} (i)", f"{t} (ii)", f"{t} (iii) [K]", f"{t} (iii-b) [K]"] for t in tiers), [])
        trows = []
        for k in KS:
            for t in T:
                per = {K: S.best([c for c in H[K]["cells"] if c["k"] == k], t) for K in H}
                ref = S.hrnn_ref(H, k, t)
                fast = min((c for c in per.values() if c), key=lambda c: c["ms"], default=None)
                tr = [k, t] + [f(per[K]["ms"], 3) if per[K] else "-" for K in H] + [f"{fast['K']}{'s' if fast['served'] else 'p'}" if fast else "-", ref["K"] if ref else "-"]
                for tier in tiers:
                    ac = [c for c in A[tier] if c["k"] == k]; b = S.best(ac, t)
                    elig = [K for K in H if hb[K] <= abytes[tier]]; elig_b = [K for K in H if hb_b[K] <= abytes[tier]]
                    e3 = min((per[K] for K in elig if per[K]), key=lambda c: c["ms"], default=None)
                    e3b = min((per[K] for K in elig_b if per[K]), key=lambda c: c["ms"], default=None)
                    am = b["ms"] if b else NAN
                    # interpolated ratios: (i) on the reference K's front, (ii) on the front of every HRNN cell of every K
                    ai = S.ms_at(ac, t)
                    hi_ref = S.ms_at([c for c in H[ref["K"]]["cells"] if c["k"] == k], t) if ref else None
                    hi_all = S.ms_at([c for K in H for c in H[K]["cells"] if c["k"] == k], t)
                    row = dict(set=label, job=job, tier=tier, arc_B_pt=round(abytes[tier], 1), k=k, target=t, arc_ms=am, arc_recall=b["recall"] if b else NAN, arc_cfg=b["cfg"] if b else "",
                               **{f"hrnn_K{K}_ms": per[K]["ms"] if per.get(K) else NAN for K in (50, 100, 256, 500)},
                               **{f"hrnn_K{K}_layout": ("served" if H[K]["served"] else "plain") if K in H else "" for K in (50, 100, 256, 500)},
                               ref_K=ref["K"] if ref else "", ref_ms=ref["ms"] if ref else NAN, ref=(ref["ms"] / am) if ref and b else NAN,
                               fast_K=fast["K"] if fast else "", fast_ms=fast["ms"] if fast else NAN, fast=(fast["ms"] / am) if fast and b else NAN,
                               eq_a_Ks=" ".join(map(str, elig)) or "none", eq_a_K=e3["K"] if e3 else "", eq_a_ms=e3["ms"] if e3 else NAN, eq_a=(e3["ms"] / am) if e3 and b else NAN,
                               eq_b_Ks=" ".join(map(str, elig_b)) or "none", eq_b_K=e3b["K"] if e3b else "", eq_b_ms=e3b["ms"] if e3b else NAN, eq_b=(e3b["ms"] / am) if e3b and b else NAN,
                               ref_interp=(hi_ref / ai) if hi_ref and ai else NAN, fast_interp=(hi_all / ai) if hi_all and ai else NAN)
                    rows.append(row)
                    tr += [f(am, 3) if b else "not reached", f(row["ref"]), f(row["fast"]),
                           f"{f(row['eq_a'])} [{row['eq_a_K']}]" if elig else "none", f"{f(row['eq_b'])} [{row['eq_b_K']}]" if elig_b else "none"]
                trows.append(tr)
        S.md(L_tab, head, trows)
    # summary
    summ = []
    for label, job, tiers, _ in JOBS:
        for tier in tiers:
            cs = [c for c in rows if c["set"] == label and c["tier"] == tier]
            line = [label, tier, f"{cs[0]['arc_B_pt']:.1f}", len(cs)]
            for key, Ks in (("ref", None), ("fast", None), ("eq_a", "eq_a_Ks"), ("eq_b", "eq_b_Ks")):
                if Ks and all(c[Ks] == "none" for c in cs): line.append("none (no timed HRNN K at or below the tier's bytes)"); continue
                w, n, med, lo, hi, nr = wins(cs, key)
                kk = f" [K {cs[0][Ks].replace(' ', ', ')}]" if Ks else ""
                line.append(f"{w}/{n}{f' ({nr} not reached by HRNN)' if nr else ''}, median {f(med)} ({f(lo)}-{f(hi)}){kk}")
            wi, ni, medi, _, _, _ = wins([dict(c, ref_interp_ms=c["ref_ms"]) for c in cs], "ref_interp")
            line.append(f"{wi}/{ni}, median {f(medi)}")
            summ.append(line)
    L = ["# Memory-latency frontier: every timed HRNN K against the arc tiers", "",
         "Methods. No new runs; the readers of `rankdomain/stage1_table.py` (HRNN ms = " + ("median over its passes" if S.HSTAT is S.statistics.median else "fastest of its passes") + " after dropping each pass's warm-up cell; arc ms = "
         "mean over queries of the best round, the driver's `ms_mean`; fastest timed cell with macro recall >= target; test half) applied to "
         "`results/{s1_sift,s1_gistm,s1_t2i,s1_msmarco,p21_msong,p21_dbpedia,p21_msmarco_list2,p23_sift10m_hm}/out/` "
         "(`hrnn_time_K<K>.csv`, `arc_cpp_*_arc_kref100_dec{,_list,_graph}.json`). Arc graph k_ref 100, compact tier W 64 / k_pd 100, list tier k_pd 256 / W 512, "
         "graph tier W 0. HRNN K timed: 50 / 100 / 256 served and 500 plain on the six 1M sets (layout of the s1 and p21 jobs); 256 and 500 served on SIFT-10M "
         "(highmem re-time, HRNN_SERVE=2). Bytes per point for (iii) from `rankdomain/p4_memory.py`: HRNN accounting (a) full served 140 + 4K + 4K + 8 "
         "(548 / 948 / 2,196 / 4,148 at K = 50 / 100 / 256 / 500; for the plain K = 500 file the served value is used, the file itself is 6,161), "
         "(iii-b) Table 5 140 + 4K (340 / 540 / 1,164 / 2,140); arc tier bytes at k_max 256. Ratios = HRNN ms / arc ms of the best cells; a cell counts for "
         "the arc if the arc reaches the target and the HRNN comparator does not, or the ratio is >= 1; medians over cells where both reach. "
         "'interp' = at equal recall by linear interpolation on the two Pareto fronts (stage1_table.ms_at). MSMARCO appears twice: the s1 job "
         "(s1_msmarco, node03, the dp6 reference) and the p21 job that re-timed HRNN and both tiers on node01.", "",
         "## Summary per set and tier (cells won / cells decided, median ratio (min-max))", ""]
    S.md(L, ["set", "tier", "arc B/pt", "cells", "(i) vs dp6 ref", "(ii) vs fastest HRNN K", "(iii) vs fastest HRNN K with (a) bytes <= arc", "(iii-b) same under Table 5 bytes",
             "(i) interp"], summ)
    chk = {r[0]: r[4] for r in summ if r[1] == "compact"}
    L += ["Check against the earlier dp6 counts under (i) (SIFT 14/16, GIST 16/16, T2I 15/16, Msong 16/16, DBpedia 15/16, MSMARCO median 0.99): "
          + "; ".join(f"{s} {chk[s]}" for s in ["sift", "gist", "t2i", "msong", "dbpedia", "msmarco"]) + ".", "",
          "Reading of (iii): under (a) the smallest HRNN index (K = 50, 548 B/pt) is larger than every compact tier (388-467 B/pt) and every graph tier "
          "(234.5 B/pt), so for these tiers no HRNN configuration with at most the arc's bytes exists ('none'). The list tiers (1,124-1,223 B/pt) are compared "
          "with HRNN K <= 100 (948 B/pt). A cell with k > K, or one where the eligible HRNN indexes miss the target, counts for the arc as 'not reached by HRNN' "
          "(the count in brackets); at that byte budget HRNN cannot answer the cell at all. Under Table 5 bytes (iii-b) the compact tier is compared with "
          "HRNN K = 50 (340 B/pt), which answers k <= 50 only, so half of the 16 cells are decided by k > K; the list tiers with K <= 100 on Msong (1,124 < 1,164) "
          "and K <= 256 on MSMARCO and DBpedia (1,214 / 1,223 >= 1,164). On SIFT-10M only K = 256 and 500 were timed, so (iii-b) has no timed comparator.", "",
          "## Per set: HRNN ms at every timed K, the arc tiers, and the four ratios", ""] + L_tab
    out = PM.OUT / "p4_frontier.md"; out.write_text("\n".join(L), encoding="utf-8")
    with open(out.with_suffix(".csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
    print("\n".join(L)); print(f"wrote {out} and .csv ({len(rows)} rows)")


if __name__ == "__main__":
    main()
