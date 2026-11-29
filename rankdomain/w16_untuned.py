# Untuned k. Section 3.4 of the paper: "a query at a k that was not tuned uses the setting of the nearest tuned k".
# For k' in {20, 30, 75, 150, 200} and targets 0.9 .. 0.99 the configuration the paper's timing selected at a neighbouring tuned k
# (rankdomain/out/n2f_bootstrap.csv, variant ft, reference fast, job n2f_<set>@s1, column arc_cell) is run at k' on the test queries.
#   python rankdomain/w16_untuned.py cfg <set>      prints the --slcfg list (union of the set's selected cells at k 10, 50, 100, 256)
#   python rankdomain/w16_untuned.py table [set ..] reads results/w16b_<set>/out/arc_count_<set>.json (+ _cells.csv, _pqc.bin; written by
#                                                   rankdomain/w16_run.sh: arc_search --count_only 1 --fast_tail 1 on the test half) and writes
#                                                   rankdomain/out/w16/untuned_k.csv and untuned_k.md
# Recall: macro over queries with a non-empty exact answer; precision: macro over queries that returned something (stage1_table.quant);
# ndc: mean distance computations per query (arc_search counting pass, rechecks included).
import sys, csv, json, re, math, pathlib, numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]; OUT = ROOT / "rankdomain/out/w16"
SETS = ["sift", "gist", "msmarco", "t2i", "msong", "dbpedia"]
TUNED = [10, 50, 100, 256]; KNEW = [20, 30, 75, 150, 200]; TARGETS = ["0.9", "0.95", "0.98", "0.99"]; TOL = 0.005
PQC = np.dtype([("cell", "<u4"), ("q", "<u4"), ("rec", "<f4"), ("prec", "<f4"), ("ret", "<u4"), ("truth", "<u4"), ("ndc", "<u4"), ("nav", "<u4"),
                ("list", "<u4"), ("cont", "<u4"), ("pops", "<u4"), ("ms", "<f4")])


def nb(k):
    """(lower, upper, nearest in log k) tuned neighbours of an untuned k"""
    lo = max(t for t in TUNED if t < k); hi = min(t for t in TUNED if t > k)
    return lo, hi, (lo if math.log(k / lo) <= math.log(hi / k) else hi)


def cells(s):
    """{(k, target): (cfg key without index prefix, g, arc_recall of the csv)}"""
    c = {}
    for r in csv.DictReader(open(ROOT / "rankdomain/out/n2f_bootstrap.csv")):
        if r["set"] == s and r["job"] == f"n2f_{s}@s1" and r["variant"] == "ft" and r["reference"] == "fast" and int(r["k"]) in TUNED and r["target"] in TARGETS:
            key, g = r["arc_cell"].split(" g"); c[int(r["k"]), r["target"]] = (key, int(g), float(r["arc_recall"]))
    return c


def slcfg(key):
    """sl_k100_e12_l5_o64p16kk:pl -> 100e12l5o64p16kk (arc_search --slcfg; D: no suffix; navigation order from --slkey 2)"""
    m = re.fullmatch(r"sl_k(\d+)_e(\d+)_l(\d+)(?:_o(\d+)p(\d+)(D|kk))?:pl", key); assert m, key
    return f"{m[1]}e{m[2]}l{m[3]}" + (f"o{m[4]}p{m[5]}{'kk' if m[6] == 'kk' else ''}" if m[4] else "")


def load(s):
    f = ROOT / f"results/w16b_{s}/out/arc_count_{s}.json"; J = json.load(open(f)); nq = J["env"]["nq"]; assert J["env"]["fast_tail"] == 1 and J["env"]["explore_nq"] == nq
    rows = list(csv.DictReader(open(f.with_name(f.stem + "_cells.csv")))); pq = np.memmap(f.with_name(f.stem + "_pqc.bin"), PQC, "r"); assert len(pq) == len(rows) * nq
    R = {}
    for i, r in enumerate(rows):
        p = pq[i * nq:(i + 1) * nq]; assert int(r["cell"]) == i and (p["cell"] == i).all()
        rec = p["rec"][p["rec"] >= 0].astype(np.float64); pre = p["prec"][p["prec"] >= 0].astype(np.float64); key = r["key"].split(":", 2)[2]
        x = J["explore"][r["k"]][r["key"]][r["g"]]; assert abs(x["r"] - rec.mean()) < 1e-6, (r, x["r"], rec.mean())
        R[int(r["k"]), key, int(r["g"])] = dict(recall=float(rec.mean()), precision=float(pre.mean()), ndc=float(p["ndc"].astype(np.float64).mean()),
                                               nq_truth=len(rec), ret=float(p["ret"].mean()), truth=float(p["truth"].mean()))
    return J, R


def table(sets):
    OUT.mkdir(parents=True, exist_ok=True); rows = []; L = []; summ = []
    H = ["# Untuned k: the configuration of a neighbouring tuned k, run at k' (AG-W16b, 2026-11-12)", "",
         "Source: `rankdomain/w16_untuned.py table`; raw `results/w16b_<set>/out/`; log `review/agents/AG-W16b.md`. Test queries, compact tier (W 64, k_pd 100, "
         "k_ref 100), code c2m48 P1 K_H 64 drop (78 B), `--fast_tail 1`. Graph: local rebuild (WSL, 6 threads, M 16, efC 200, seed 1), not the cluster's graph; "
         "the tuned-k cells are recomputed on it (`recall here` next to the csv's `arc_recall` from the cluster graph). "
         "Recall macro over queries with a non-empty exact answer, precision macro over queries that returned something, ndc = mean distance computations per query. "
         "No times (shared machine).", "",
         "Rules: nearest = configuration of the tuned k nearest in log k (20 -> 10, 30 -> 50, 75 -> 100, 150 -> 100, 200 -> 256); larger = of the next larger tuned k; "
         "smaller = of the next smaller tuned k. `short` = target - recall where the target is missed. The selection at a tuned k keeps the fastest cell that reaches "
         "the target on the cluster graph, so the margins at the tuned k are small (see `recall here`) and the rebuilt graph alone moves some tuned cells below the target.", ""]
    for s in sets:
        try: J, R = load(s)
        except FileNotFoundError: continue
        C = cells(s)
        L += [f"## {s}", "", f"n = {J['env']['n']}, nq = {J['env']['nq']}; graph max level {J['env']['graph_max_level']}, mean level-0 degree {J['env']['graph_deg0_mean']:.2f}; "
              f"{len({v[0] for v in C.values()})} distinct selected configurations.", "",
              "Tuned k, selected cell recomputed on the rebuilt graph:", "",
              "| k | target | cell | recall here | arc_recall (csv, cluster graph) | diff | precision | ndc | reaches target |", "|---|---|---|---|---|---|---|---|---|"]
        for k in TUNED:
            for t in TARGETS:
                if (k, t) not in C: continue
                key, g, ar = C[k, t]; x = R[k, key, g]
                L.append(f"| {k} | {t} | {key} g{g} | {x['recall']:.4f} | {ar:.4f} | {x['recall'] - ar:+.4f} | {x['precision']:.4f} | {x['ndc']:.0f} | {'yes' if x['recall'] >= float(t) else 'NO'} |")
                rows.append(dict(set=s, k=k, target=t, rule="tuned", cfg_k=k, cell=f"{key} g{g}", recall=x["recall"], precision=x["precision"], ndc=x["ndc"], reached=int(x["recall"] >= float(t)),
                                 shortfall=max(0.0, float(t) - x["recall"]), csv_arc_recall=ar, ndc_cfg_at_own_k=x["ndc"], recall_cfg_at_own_k=x["recall"], best_counted_ndc="", best_counted_cell="",
                                 nq_truth=x["nq_truth"], mean_truth=x["truth"], mean_returned=x["ret"]))
        M = ["", "Untuned k', one line per (k', target). Recall under the three rules (bold = target missed), precision and ndc of the nearest rule, ndc of the larger rule, "
             "the ndc of the two neighbours' selected cells at their own k (this graph), and the cheapest counted cell that reaches the target at k' "
             "(in-sample on the test queries, only among this set's selected configurations: a lower bound on what tuning at k' would pick from them):", "",
             "| k' | target | nearest k | recall nearest | recall larger | recall smaller | precision (nearest) | ndc nearest | ndc larger | ndc at smaller tuned k | ndc at larger tuned k | cheapest counted reaching t: ndc |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        D = ["", "Per rule and cell (n = nearest in log k, L = larger neighbour, S = smaller neighbour; `own` = the same cell at its own tuned k on this graph):", "",
             "| k' | target | rule | from k | cell | recall | short | precision | ndc | own recall | own ndc |", "|---|---|---|---|---|---|---|---|---|---|---|"]
        for k in KNEW:
            lo, hi, near = nb(k)
            for t in TARGETS:
                ok = [(v["ndc"], key) for (kk, key, g), v in R.items() if kk == k and v["recall"] >= float(t)]; best = min(ok) if ok else None
                X = {}
                for rule, ck in (("nearest", near), ("larger", hi), ("smaller", lo)):
                    key, g, _ = C[ck, t]; x = R[k, key, g]; o = R[ck, key, g]; sh = max(0.0, float(t) - x["recall"]); X[rule] = (x, o, sh)
                    if rule == "nearest" or ck != near:
                        D.append(f"| {k} | {t} | {'n' if rule == 'nearest' else rule[0].upper()} | {ck} | {key} g{g} | {x['recall']:.4f} | {'' if sh == 0 else f'{sh:.4f}'} | {x['precision']:.4f} | "
                                 f"{x['ndc']:.0f} | {o['recall']:.4f} | {o['ndc']:.0f} |")
                    rows.append(dict(set=s, k=k, target=t, rule=rule, cfg_k=ck, cell=f"{key} g{g}", recall=x["recall"], precision=x["precision"], ndc=x["ndc"], reached=int(sh == 0), shortfall=sh,
                                     csv_arc_recall="", ndc_cfg_at_own_k=o["ndc"], recall_cfg_at_own_k=o["recall"], best_counted_ndc=best[0] if best else "", best_counted_cell=best[1] if best else "",
                                     nq_truth=x["nq_truth"], mean_truth=x["truth"], mean_returned=x["ret"]))
                f = lambda r: f"{X[r][0]['recall']:.4f}" if X[r][2] == 0 else f"**{X[r][0]['recall']:.4f}**"
                M.append(f"| {k} | {t} | {near} | {f('nearest')} | {f('larger')} | {f('smaller')} | {X['nearest'][0]['precision']:.4f} | {X['nearest'][0]['ndc']:.0f} | {X['larger'][0]['ndc']:.0f} | "
                         f"{X['smaller'][1]['ndc']:.0f} | {X['larger'][1]['ndc']:.0f} | {f'{best[0]:.0f}' if best else 'none'} |")
        L += M + D + [""]
        for rule in ("nearest", "larger", "smaller"):
            rr = [r for r in rows if r["set"] == s and r["rule"] == rule]; miss = [r for r in rr if not r["reached"]]; w = max(rr, key=lambda r: r["shortfall"])
            ratio = [r["ndc"] / r["best_counted_ndc"] for r in rr if r["reached"]]
            summ.append([s, rule, f"{len(rr) - len(miss)} / {len(rr)}", f"{sum(r['shortfall'] <= TOL for r in rr)} / {len(rr)}", f"{w['shortfall']:.4f} (k' {w['k']}, t {w['target']})" if miss else "-",
                         f"{np.mean([r['shortfall'] for r in miss]):.4f}" if miss else "-", f"{np.median(ratio):.2f}" if ratio else "-"])
        tn = [r for r in rows if r["set"] == s and r["rule"] == "tuned"]; w = max(tn, key=lambda r: r["shortfall"])
        summ.append([s, "tuned k, this graph", f"{sum(r['reached'] for r in tn)} / {len(tn)}", f"{sum(r['shortfall'] <= TOL for r in tn)} / {len(tn)}",
                     f"{w['shortfall']:.4f} (k {w['k']}, t {w['target']})" if w["shortfall"] > 0 else "-", "-", "-"])
    S = ["## Summary", "", "Cells (k', target) that reach the target, 20 per set and rule (5 k' x 4 targets); last line per set: the 16 tuned cells (4 k x 4 targets) on the rebuilt graph "
         f"(the noise floor of this measurement). `within {TOL}` counts recall >= target - {TOL}. Last column: median over the reached cells of ndc / ndc of the cheapest counted cell "
         "reaching the target at k'.", "",
         f"| set | rule | reached | within {TOL} | largest shortfall | mean shortfall of the misses | median ndc / cheapest |", "|---|---|---|---|---|---|---|"] + ["| " + " | ".join(x) + " |" for x in summ] + [""]
    for rule in ("nearest", "larger", "smaller", "tuned"):
        rr = [r for r in rows if r["rule"] == rule]
        if rr: S.append(f"All sets, {rule}: {sum(r['reached'] for r in rr)} / {len(rr)} reached, {sum(r['shortfall'] <= TOL for r in rr)} / {len(rr)} within {TOL}, largest shortfall {max(r['shortfall'] for r in rr):.4f}.")
    S.append("")
    (OUT / "untuned_k.md").write_text("\n".join(H + S + L) + "\n", encoding="utf-8")
    with open(OUT / "untuned_k.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print("\n".join(S)); print(f"wrote {OUT / 'untuned_k.md'}, {OUT / 'untuned_k.csv'} ({len(rows)} rows)")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["cfg"]: print(",".join(sorted({slcfg(v[0]) for v in cells(a[1]).values()})))
    elif a[:1] == ["table"]: table(a[1:] or SETS)
    else: sys.exit("usage: w16_untuned.py cfg <set> | table [set ..]")
