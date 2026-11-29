"""Distance computations of ARC and HRNN at the final timed cells (table decode, n2f jobs).

Same quantities as rankdomain/a4_table.py, but on the cells of rankdomain/out/n2_kprofile_ft.csv (jobs n2f_<set>@s1), i.e. the
configurations behind the paper's speed tables, and for all four recall targets.
  arc: ndc, ph_ndc (beam / lists / continuation) and ph_mem of the timed cell in results/n2f_<set>/out/s1/arc_cpp_*_dec_ft.json
       (test queries);
  HRNN: ndc, ndc_nav, candidates of the same (K, ef, theta, m) cell in the count csv of the first-batch job of the set (tuning queries).
Output: rankdomain/out/a4_table_ft.{md,csv}. Run from the repo root: python -I rankdomain/a4_table_ft.py
"""
import csv, json, sys, pathlib, statistics as st
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import stage1_table as S

ROOT = pathlib.Path(__file__).resolve().parents[1]
RES, OUT = ROOT / "results", ROOT / "rankdomain" / "out"
S1DIR = lambda ds: S.n2f_dir(f"n2f_{ds}", "s1")
SETS = ["sift", "gist", "t2i", "msong", "dbpedia", "msmarco"]
COUNT_JOBS = {"sift": ["s1_sift", "p25_sift"], "gist": ["s1_gistm", "s1_gist", "p4m2_gist"], "t2i": ["s1_t2i"],
              "msong": ["p21_msong"], "dbpedia": ["p21_dbpedia"], "msmarco": ["s1_msmarco", "p25_msmarco"]}


def hrnn_cell(ds, K, k, ef, th, m, cache={}):
    for job in COUNT_JOBS[ds]:
        p = RES / job / "out" / f"hrnn_count_K{K}.csv"
        if not p.exists():
            continue
        if p not in cache:
            cache[p] = {(int(c["k"]), int(c["ef"]), int(c["theta"]), int(c["m"])): c for c in csv.DictReader(open(p)) if c["count_mode"] == "1"}
        if (k, ef, th, m) in cache[p]:
            return cache[p][(k, ef, th, m)], job
    return None, None


def main():
    prof = [r for r in csv.DictReader(open(OUT / "n2_kprofile_ft.csv")) if r["job"].endswith("@s1") and r["set"] in SETS]
    js, rows, missing = {}, [], []
    for r in prof:
        ds, k, t = r["set"], r["k"], float(r["target"])
        if not r["arc_cfg"] or not r["fast_cfg"]:
            continue
        if ds not in js:
            js[ds] = json.load(open(next(S1DIR(ds).glob("arc_cpp_*_dec_ft.json"))))
        key, gg = r["arc_cfg"].rsplit(" g", 1)
        runs = js[ds]["runs"][k]
        o = runs[next(x for x in runs if x.endswith(key))][gg]
        K, ef, th, m = [int(x.lstrip("Kefthm")) for x in r["fast_cfg"].split()]
        h, job = hrnn_cell(ds, K, int(k), ef, th, m)
        if h is None:
            missing.append((ds, k, t, r["fast_cfg"]))
            continue
        truth = js[ds]["env"]["truth"][k]["mean"]
        pn, pm = o["ph_ndc"], o["ph_mem"]
        cand = float(h["candidates"])
        rows.append(dict(set=ds, k=int(k), target=t, speed=float(r["fast_ratio"]), count=float(h["ndc"]) / o["ndc"],
                         arc_ndc=o["ndc"], arc_beam=pn[0], arc_list=pn[1], arc_cont=pn[2], arc_m_beam=pm[0], arc_m_list=pm[1], arc_m_cont=pm[2],
                         arc_y_list=pm[1] / pn[1] if pn[1] else float("nan"), arc_y_cont=pm[2] / pn[2] if pn[2] else float("nan"),
                         hrnn_K=K, hrnn_m=m, hrnn_th=th, hrnn_ndc=float(h["ndc"]), hrnn_nav=float(h["ndc_nav"]), hrnn_cand=cand,
                         hrnn_y=float(h["macro_recall"]) * truth / cand if cand else float("nan"), count_job=job))
    with open(OUT / "a4_table_ft.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)

    f2 = lambda x: "-" if x != x else f"{x:.2f}"
    f3 = lambda x: "-" if x != x else f"{x:.3f}"
    L = ["# Distance computations at the final timed cells (rankdomain/a4_table_ft.py)", "",
         "Cells of `n2_kprofile_ft.csv` (jobs n2f_<set>@s1, table decode; HRNN = its fastest index). ARC counts on the test queries, HRNN counts "
         "on the tuning queries (count csv of the Stage-1 job). count ratio = HRNN ndc / ARC ndc. Yield = members found per evaluated point.", ""]
    if missing:
        L += [f"HRNN count cell not found for {len(missing)} cells: " + "; ".join(f"{a} k={b} t={c} ({d})" for a, b, c, d in missing), ""]
    for t in (0.9, 0.95, 0.98, 0.99):
        L += [f"## Target {t}", "", "| set | k | speed-up | count ratio | ARC ndc beam / lists / cont. | ARC members beam / lists / cont. | ARC yield lists | "
              "ARC yield cont. | HRNN cell | HRNN ndc nav / candidates | HRNN yield |", "|---|---|---|---|---|---|---|---|---|---|---|"]
        for s in SETS:
            for r in sorted((r for r in rows if r["set"] == s and r["target"] == t), key=lambda r: r["k"]):
                L.append(f"| {s} | {r['k']} | {f2(r['speed'])} | {f2(r['count'])} | {r['arc_beam']:.0f} / {r['arc_list']:.0f} / {r['arc_cont']:.0f} | "
                         f"{r['arc_m_beam']:.0f} / {r['arc_m_list']:.0f} / {r['arc_m_cont']:.0f} | {f2(r['arc_y_list'])} | {f3(r['arc_y_cont'])} | "
                         f"K{r['hrnn_K']} m{r['hrnn_m']} th{r['hrnn_th']} | {r['hrnn_nav']:.0f} / {r['hrnn_cand']:.0f} | {f3(r['hrnn_y'])} |")
        L.append("")
    five = [r for r in rows if r["set"] != "msmarco"]
    L += ["## Summary over SIFT, GIST, T2I, Msong, DBpedia", "",
          "| target | cells | count ratio min / median / max | cells with count ratio >= 1 | HRNN nav min-max | ARC beam min-max | median count ratio per set |",
          "|---|---|---|---|---|---|---|"]
    for t in (0.9, 0.95, 0.98, 0.99):
        c = [r for r in five if r["target"] == t]
        v = [r["count"] for r in c]
        per = ", ".join(f"{s} {st.median([r['count'] for r in c if r['set'] == s]):.2f}" for s in SETS[:-1] if any(r["set"] == s for r in c))
        L.append(f"| {t} | {len(c)} | {min(v):.2f} / {st.median(v):.2f} / {max(v):.2f} | {sum(x >= 1 for x in v)} | "
                 f"{min(r['hrnn_nav'] for r in c):.0f}-{max(r['hrnn_nav'] for r in c):.0f} | {min(r['arc_beam'] for r in c):.0f}-{max(r['arc_beam'] for r in c):.0f} | {per} |")
    L += ["", "| set | HRNN nav at 0.95 (k 10 / 50 / 100 / 256) | ARC beam at 0.95 | proxies m at 0.95 | proxies m at 0.99 | yield at k 100, 0.95: ARC lists / ARC cont. / HRNN |",
          "|---|---|---|---|---|---|"]
    for s in SETS:
        a = sorted((r for r in rows if r["set"] == s and r["target"] == 0.95), key=lambda r: r["k"])
        b = sorted((r for r in rows if r["set"] == s and r["target"] == 0.99), key=lambda r: r["k"])
        y = next((r for r in a if r["k"] == 100), None)
        L.append(f"| {s} | {' / '.join(f'{r['hrnn_nav']:.0f}' for r in a)} | {' / '.join(f'{r['arc_beam']:.0f}' for r in a)} | "
                 f"{' / '.join(str(r['hrnn_m']) for r in a)} | {' / '.join(str(r['hrnn_m']) for r in b)} | "
                 + (f"{f2(y['arc_y_list'])} / {f3(y['arc_y_cont'])} / {f3(y['hrnn_y'])}" if y else "-") + " |")
    (OUT / "a4_table_ft.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[-22:]))
    print(len(rows), "rows;", len(missing), "missing")


main()
