# Readouts of the timed runs w18u_<set>, w18pk_<set>, w18m_msmarco (cells rankdomain/jobs/w18t_cells.py, launch rankdomain/jobs/w18t_launch.sh).
#   python -I rankdomain/w18t_table.py untuned [set ..]   results/w18u_<set>/out/u    -> rankdomain/out/w18t/untuned_timed.{md,csv}   (untuned k)
#   python -I rankdomain/w18t_table.py popkey [set ..]    results/w18pk_<set>/out/pk  -> rankdomain/out/w18t/popkey_timed.{md,csv}    (continuation order)
#   python -I rankdomain/w18t_table.py list500 [job]      results/<job>/out (default w18m_msmarco; same_node_job.sh TIER=list)
#                                                         -> rankdomain/out/w18t/list500_<job>.{md,csv}                             (Arc-512 vs K = 500)
#   a set given as <set>_r<n> (untuned, popkey) reads the rerun job w18u_<set>_r<n> / w18pk_<set>_r<n>; the outputs then end in _r<n>
# Conventions as stage1_table.py: arc ms = mean over the test queries of the best of 3 rounds; HRNN ms = median over 3 passes, warm-up cell dropped;
# recall macro over queries with a non-empty answer; precision macro over queries that returned something (per-query records); ratio = HRNN ms / arc ms.
import sys, re, csv, json, pathlib, statistics
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import stage1_table as S
import f1_cells as F1

ROOT = S.ROOT; RES = ROOT / "results"; OUT = ROOT / "rankdomain/out/w18t"; CELLD = ROOT / "rankdomain/jobs/w18t"; NAN = float("nan")
SETS = ["sift", "gist", "t2i", "msong", "dbpedia", "msmarco"]


def f(x, n=3):
    return S.f(x, n)


def hrnn_all(D, serve2=False):
    return {K: h for K in (10, 50, 100, 256, 500) if (h := S.load_hrnn(D, K, K < 500 or serve2))}


def host(D):
    n = D / "node.txt"
    return next((l for l in n.read_text().splitlines()[::-1] if l.strip() and ":" not in l), "?") if n.exists() else "?"


def write(name, L, rows):
    OUT.mkdir(parents=True, exist_ok=True); (OUT / f"{name}.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    with open(OUT / f"{name}.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)
    print("\n".join(L[:40])); print(f"wrote {OUT / name}.md, .csv ({len(rows)} rows)")


def summ(rows, key="ratio"):
    r = [x[key] for x in rows if x[key] == x[key]]
    return f"{sum(v > 1 for v in r)} of {len(r)} faster, median {statistics.median(r):.2f}" if r else "none"


def rsuf(sets):  # a set given as <set>_r<n> reads the rerun job w18u_<set>_r<n> / w18pk_<set>_r<n>; the output then gets the suffix
    m = [re.search(r"_r\d+$", j) for j in sets]; return next((x.group() for x in m if x), "")


def untuned(sets):
    rows, L = [], ["# Untuned k timed: each method at k' with its configuration of the next larger tuned k (W-18 item 5)", "",
                   "Source `rankdomain/w18t_table.py untuned`; jobs `w18u_<set>` (rankdomain/jobs/n2f_decode.sh, cells rankdomain/jobs/w18t/u_<set>, "
                   "map.csv there); Arc and HRNN timed in the same job on one node. Arc: its selected cell (n2f, variant ft) at the next larger tuned k and the "
                   "target; HRNN: its fastest index and cell there (n2_kprofile_ft.csv fast_cfg); both unchanged at k'. `reached`: recall at k' >= target. "
                   "`tuned ratio`: the n2f ratio of the same two cells at their tuned k.", ""]
    for j in sets:
        s = re.sub(r"_r\d+$", "", j); D = RES / f"w18u_{j}" / "out" / "u"
        if not D.exists(): print(f"{s}: {D} missing"); continue
        M = list(csv.DictReader(open(CELLD / f"u_{s}/u/map.csv")))
        A = {(c["k"], c["cfg"]): c for c in S.load_arc(D, 100, 100, "_ft")["cells"]}; H = hrnn_all(D)
        Hc = {(c["k"], c["cfg"]): c for K in H for c in H[K]["cells"]}
        T = []
        for m in M:
            k, t = int(m["k"]), float(m["target"]); a = A.get((k, m["arc_cell"])); h = Hc.get((k, m["hrnn_cell"]))
            ar, ap, _ = F1.macro(a); hr, hp, _ = F1.macro(h)
            x = dict(set=s, k=k, target=t, tuned_k=int(m["tuned_k"]), arc_cell=m["arc_cell"], hrnn_cell=m["hrnn_cell"], arc_ms=a["ms"] if a else NAN,
                     arc_recall=a["recall"] if a else NAN, arc_precision=ap, arc_ndc=a["ndc"] if a else NAN, hrnn_ms=h["ms"] if h else NAN,
                     hrnn_recall=h["recall"] if h else NAN, hrnn_precision=h.get("macro_prec", hp) if h else NAN,
                     arc_reached=int(bool(a) and a["recall"] >= t), hrnn_reached=int(bool(h) and h["recall"] >= t),
                     ratio=h["ms"] / a["ms"] if a and h else NAN, tuned_ratio=float(m["tuned_ratio"]))
            rows.append(x); T.append(x)
        L += [f"## {s} ({host(D)})", "", "| k' | target | tuned k | Arc cell | Arc ms | Arc recall | Arc precision | HRNN cell | HRNN ms | HRNN recall | ratio | tuned ratio |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for x in T:
            b = lambda v, ok: f(v, 4) if ok else f"**{f(v, 4)}**"
            L.append(f"| {x['k']} | {x['target']} | {x['tuned_k']} | {x['arc_cell']} | {f(x['arc_ms'])} | {b(x['arc_recall'], x['arc_reached'])} | {f(x['arc_precision'], 4)} | "
                     f"{x['hrnn_cell']} | {f(x['hrnn_ms'])} | {b(x['hrnn_recall'], x['hrnn_reached'])} | {f(x['ratio'], 2)} | {f(x['tuned_ratio'], 2)} |")
        L += ["", f"{s}: {summ(T)}; Arc reaches the target in {sum(x['arc_reached'] for x in T)} of {len(T)}, HRNN in {sum(x['hrnn_reached'] for x in T)}; "
              f"tuned cells {summ(T, 'tuned_ratio')}.", ""]
    both = [x for x in rows if x["arc_reached"] and x["hrnn_reached"]]
    L[4:4] = ["## Summary", "", f"All sets: {summ(rows)} (tuned k, same cells: {summ(rows, 'tuned_ratio')}). Both reach the target: {summ(both)}. "
              f"Arc reaches it in {sum(x['arc_reached'] for x in rows)} of {len(rows)}, HRNN in {sum(x['hrnn_reached'] for x in rows)}. Bold recall: target missed.", ""]
    write("untuned_timed" + rsuf(sets), L, rows)


def popkey(sets):
    PW, PL = {"sl pl", "sl pl +o"}, {"sl pl", "sl pl +opl"}
    rows, L = [], ["# Order of the continuation, timed: power distance (D / kk) against plain distance (pl) (W-18 item 7)", "",
                   "Source `rankdomain/w18t_table.py popkey`; jobs `w18pk_<set>` (n2f_decode.sh count group, cells rankdomain/jobs/w18t/pk_<set>): Stage-1 grid "
                   "(W 64, k_pd 100, E 8-24, L 2-5, patience 0-384) counted on the tuning half with the continuation in D, kk and pl order, SELECT 3 per family "
                   "and target, the selection timed on the test half (ft). Power arm: families `sl pl` (no continuation) and `sl pl +o`; plain arm: `sl pl` "
                   "and `sl pl +opl`. Timed: the fastest timed cell of the arm reaching the target on the test half; count: the lowest ndc of the arm reaching "
                   "the target on the tuning half (every counted cell, the quantity of Table 7). Ratios plain / power.", ""]
    for j in sets:
        s = re.sub(r"_r\d+$", "", j); D = RES / f"w18pk_{j}" / "out" / "pk"
        if not D.exists(): print(f"{s}: {D} missing"); continue
        Ar = S.load_arc(D, 100, 100, "_ft"); C = json.load(open(next(D.glob("arc_count_*_arc_kref100_dec.json")))); fam = C["families"]
        L += [f"## {s} ({host(D)})", "", "| k | target | power: cell | ms | ndc | recall | plain: cell | ms | ndc | recall | ms plain / power | ndc plain / power | "
              "count (tuning): power ndc | plain ndc | ratio |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for k in sorted({c["k"] for c in Ar["cells"]}):
            ex = C["explore"][str(k)]
            for t in (0.95, 0.99):
                bw = S.best([c for c in Ar["cells"] if c["k"] == k and c["fam"] in PW], t); bl = S.best([c for c in Ar["cells"] if c["k"] == k and c["fam"] in PL], t)
                cnt = lambda F: min((o["ndc"] for key, mm in ex.items() if fam[key] in F for o in mm.values() if o["r"] >= t), default=NAN)
                top = lambda F: max((o["r"] for key, mm in ex.items() if fam[key] in F for o in mm.values()), default=NAN)
                cw, cl = cnt(PW), cnt(PL)
                x = dict(set=s, k=k, target=t, power_cell=bw["cfg"] if bw else "", power_ms=bw["ms"] if bw else NAN, power_ndc=bw["ndc"] if bw else NAN,
                         power_recall=bw["recall"] if bw else NAN, plain_cell=bl["cfg"] if bl else "", plain_ms=bl["ms"] if bl else NAN,
                         plain_ndc=bl["ndc"] if bl else NAN, plain_recall=bl["recall"] if bl else NAN,
                         ms_ratio=bl["ms"] / bw["ms"] if bw and bl else NAN, ndc_ratio=bl["ndc"] / bw["ndc"] if bw and bl else NAN,
                         count_power_ndc=cw, count_plain_ndc=cl, count_ratio=cl / cw if cl == cl and cw == cw else NAN,
                         count_plain_max_recall=top(PL), count_power_max_recall=top(PW))
                rows.append(x)
                nr = lambda c, F: f"not reached (max timed recall {f(max((y['recall'] for y in Ar['cells'] if y['k'] == k and y['fam'] in F), default=NAN), 4)})"
                L.append(f"| {k} | {t} | {x['power_cell'] or nr(bw, PW)} | {f(x['power_ms'])} | {f(x['power_ndc'], 0)} | {f(x['power_recall'], 4)} | "
                         f"{x['plain_cell'] or nr(bl, PL)} | {f(x['plain_ms'])} | {f(x['plain_ndc'], 0)} | {f(x['plain_recall'], 4)} | {f(x['ms_ratio'], 2)} | "
                         f"{f(x['ndc_ratio'], 2)} | {f(cw, 0)} | {f(cl, 0) if cl == cl else 'not reached (max ' + f(x['count_plain_max_recall'], 4) + ')'} | {f(x['count_ratio'], 2)} |")
        L.append("")
    write("popkey_timed" + rsuf(sets), L, rows)


def list500(job="w18m_msmarco"):
    D = RES / job / "out"; env = S.load_env(D); sv2 = env.get("HRNN_SERVE", "1") == "2"
    Ar = S.load_arc(D, 100, 100, "_list"); A = [c for c in Ar["cells"] if c["tier"] == "list"]; H = hrnn_all(D, sv2)
    ft = Ar["env"].get("fast_tail", 0); rows = []
    L = [f"# Arc-512 (list tier) against HRNN K = 500 on MSMARCO, one job ({job}, W-18 item 6)", "",
         f"Source `rankdomain/w18t_table.py list500 {job}`; Arc list tier (k_pd 256, up to 512 entries, continuation 64 from the --pd list), "
         f"arc_search fast_tail {ft}; HRNN K timed {sorted(H)} ({'served at every K' if sv2 else 'served below 500, plain K = 500 file'}). "
         "Arc: fastest timed list cell reaching the target; K500: fastest timed K = 500 cell; ref: DP-6 (smallest served K >= 256 reaching the target, "
         "the matched index of the paper); fast: fastest over every timed K. Ratios HRNN ms / Arc ms.", "",
         "| k | target | Arc cell | Arc ms | Arc recall | K500 cell | K500 ms | ratio K500 | ref cell | ratio ref | fast cell | ratio fast |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for k in sorted({c["k"] for c in A}):
        for t in (0.9, 0.95, 0.98, 0.99):
            a = S.best([c for c in A if c["k"] == k], t)
            h5 = S.best([c for c in H[500]["cells"] if c["k"] == k], t) if 500 in H else None
            hr = S.hrnn_ref(H, k, t); hf = S.best([c for K in H for c in H[K]["cells"] if c["k"] == k], t)
            r = lambda h: h["ms"] / a["ms"] if a and h else NAN
            x = dict(job=job, k=k, target=t, arc_cell=a["cfg"] if a else "", arc_ms=a["ms"] if a else NAN, arc_recall=a["recall"] if a else NAN,
                     k500_cell=h5["cfg"] if h5 else "", k500_ms=h5["ms"] if h5 else NAN, ratio_k500=r(h5), ref_cell=hr["cfg"] if hr else "",
                     ref_ms=hr["ms"] if hr else NAN, ratio_ref=r(hr), fast_cell=hf["cfg"] if hf else "", fast_ms=hf["ms"] if hf else NAN, ratio_fast=r(hf))
            rows.append(x)
            L.append(f"| {k} | {t} | {x['arc_cell'] or '-'} | {f(x['arc_ms'])} | {f(x['arc_recall'], 4)} | {x['k500_cell'] or '-'} | {f(x['k500_ms'])} | "
                     f"{f(x['ratio_k500'], 2)} | {x['ref_cell'] or '-'} | {f(x['ratio_ref'], 2)} | {x['fast_cell'] or '-'} | {f(x['ratio_fast'], 2)} |")
    L += ["", f"Arc-512 against K500: {summ(rows, 'ratio_k500')}; against the matched index (ref): {summ(rows, 'ratio_ref')}; "
          f"against the fastest index: {summ(rows, 'ratio_fast')}. Host: {host(D)}.", ""]
    write(f"list500_{job}", L, rows)


if __name__ == "__main__":
    a = sys.argv[1:]; sys.stdout.reconfigure(encoding="utf-8")
    if a[:1] == ["untuned"]: untuned(a[1:] or SETS)
    elif a[:1] == ["popkey"]: popkey(a[1:] or ["sift", "gist"])
    elif a[:1] == ["list500"]: list500(*(a[1:2] or []))
    else: sys.exit("usage: w18t_table.py untuned [set ..] | popkey [set ..] | list500 [job]")
