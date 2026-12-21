# Readout of a job nd_<set> (rankdomain/jobs/nd_timed.sh): Arc built from HRNN's approximate kNN graph (nd) against
# Arc built from the exact table and against HRNN, timed in one job on one node (passes nd, exact, ndre in out/<pass>).
#   python rankdomain/nd_timed_readout.py results/nd_<set> [--md <file>]   (default rankdomain/out/nd_timed/nd_<set>.md and .csv)
# Conventions as rankdomain/m2b_readout.py / stage1_table.py:
#   recall, precision  macro over the queries of the test half (recall over queries with a non-empty exact answer, precision over
#                      queries that returned something); exact ground truth for every method
#   time               fastest timed cell that reaches the target on the test half (Arc: mean over the rounds of its run; HRNN: fastest
#                      pass (S.HSTAT), warm-up cells dropped); HRNN = its fastest index over K = 256 and 500
#   ndc                distance computations per query of that same cell in the counting pass on the tuning half (both methods; the
#                      timed HRNN runs do not count)
#   ratios             HRNN / Arc(nd), HRNN / Arc(exact), Arc(nd) / Arc(exact) in ms; above 1 in the first two = Arc faster
# Arc (nd) is read from out/nd (counted, selected and timed there); out/ndre, if present, re-times the same cells after the exact
# pass and is reported as an anchor (Arc(nd) ms in ndre / nd per cell, and the ratio to Arc(exact) with the ndre times).
import sys, csv, pathlib, argparse, statistics as st
import stage1_table as S

ap = argparse.ArgumentParser(); ap.add_argument("res"); ap.add_argument("--md"); a = ap.parse_args()
D = pathlib.Path(a.res); D = D / "out" if (D / "out").is_dir() else D
T = [0.9, 0.95, 0.98, 0.99]
f = S.f


def fastest(cells, t):
    ok = [c for c in cells if c["recall"] == c["recall"] and c["recall"] >= t]
    return min(ok, key=lambda c: c["ms"]) if ok else None


def prec(c):
    if c is None: return S.NAN
    if "macro_prec" in c: return c["macro_prec"]
    p = c["pq"]["prec"] if "pq" in c else None
    return float(p[p >= 0].mean()) if p is not None and (p >= 0).any() else c["o"].get("macro_precision", S.NAN)


def arc(dname):
    """Arc cells of one pass with the counting-pass ndc (tuning half) of the same cell"""
    P = D / dname
    if not P.is_dir() or not next(P.glob("arc_cpp_*_arc_kref100_dec.json"), None): return None, P
    A = S.load_arc(P, 100, 100); ex = (A["cnt"] or {}).get("explore", {})
    for c in A["cells"]:
        c["ndc_t"] = c["ndc"]; c["ndc"] = ex.get(str(c["k"]), {}).get(c["key"], {}).get(c["knob"], {}).get("ndc", S.NAN)
    return A, P


AN, PN = arc("nd"); AX, PX = arc("exact"); AR, PR = arc("ndre")
assert AN and AX, f"need {D}/nd and {D}/exact with arc_cpp_*_arc_kref100_dec.json"
HK = sorted(int(p.stem.split("_K")[1]) for p in PX.glob("hrnn_time_K*.csv") if p.stem.split("_K")[1].isdigit())
H = {K: S.load_hrnn(PX, K, K < 500) for K in HK}
KS = sorted({c["k"] for c in AN["cells"]} & {c["k"] for c in AX["cells"]})

rows = []
for k in KS:
    an = [c for c in AN["cells"] if c["k"] == k]; ax = [c for c in AX["cells"] if c["k"] == k]; ar = [c for c in AR["cells"] if c["k"] == k] if AR else []
    hc = [c for K in HK for c in H[K]["cells"] if c["k"] == k]
    for t in T:
        n, x, h = fastest(an, t), fastest(ax, t), fastest(hc, t)
        r = next((c for c in ar if n and c["key"] == n["key"] and c["knob"] == n["knob"]), None)   # the nd cell re-timed in ndre
        rn = fastest(ar, t)
        g = lambda c, kk: c[kk] if c else S.NAN
        rows.append(dict(k=k, target=t, nd_cfg=g(n, "cfg") if n else "", nd_ms=g(n, "ms"), nd_recall=g(n, "recall"), nd_prec=prec(n), nd_ndc=g(n, "ndc"), nd_ndc_test=g(n, "ndc_t"),
                         ex_cfg=g(x, "cfg") if x else "", ex_ms=g(x, "ms"), ex_recall=g(x, "recall"), ex_prec=prec(x), ex_ndc=g(x, "ndc"), ex_ndc_test=g(x, "ndc_t"),
                         h_cfg=g(h, "cfg") if h else "", h_K=g(h, "K") if h else "", h_ms=g(h, "ms"), h_recall=g(h, "recall"), h_prec=prec(h), h_ndc=g(h, "ndc"),
                         r_h_nd=h["ms"] / n["ms"] if h and n else S.NAN, r_h_ex=h["ms"] / x["ms"] if h and x else S.NAN, r_nd_ex=n["ms"] / x["ms"] if n and x else S.NAN,
                         ndc_nd_ex=n["ndc"] / x["ndc"] if n and x else S.NAN, ndc_h_nd=h["ndc"] / n["ndc"] if h and n else S.NAN,
                         re_same_ms=g(r, "ms"), re_same_vs_nd=r["ms"] / n["ms"] if r and n else S.NAN,
                         re_ms=g(rn, "ms"), re_recall=g(rn, "recall"), re_nd_ex=rn["ms"] / x["ms"] if rn and x else S.NAN, re_h_nd=h["ms"] / rn["ms"] if h and rn else S.NAN))

out = pathlib.Path(a.md) if a.md else S.ROOT / "rankdomain" / "out" / "nd_timed" / f"{D.parent.name}.md"
out.parent.mkdir(parents=True, exist_ok=True)
csvf = out.with_suffix(".csv")
with open(csvf, "w", newline="") as fh:
    w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
ok = lambda v: v == v
med = lambda v: st.median(v) if v else S.NAN
env = S.load_env(PX)
L = [f"# Arc built from HRNN's approximate kNN graph: time and recall ({D})", "",
     "Written by `rankdomain/nd_timed_readout.py`; conventions in its header. One job, one node: Arc (nd) in pass nd, HRNN "
     f"(K = {', '.join(map(str, HK))}) and Arc (exact) in pass exact" + (", Arc (nd) re-timed in pass ndre" if AR else "") + ". "
     f"Compact tier, k_ref 100, W 64, k_pd 100, M 16, c2m48 with the stored first radii and the table decode; targets {', '.join(map(str, T))}; "
     f"{env.get('SELECT', '?')} Arc cells and {env.get('HRNN_SELECT', '?')} HRNN cells per (k, target). Node: "
     f"{(PX / 'node.txt').read_text(errors='replace').split()[-1] if (PX / 'node.txt').exists() else '?'}"
     f"{' / ' + (PN / 'node.txt').read_text(errors='replace').split()[-1] if (PN / 'node.txt').exists() else ''}.", ""]
for k in KS:
    L += [f"## k = {k}", ""]
    S.md(L, ["target", "Arc (nd) ms, recall, precision, ndc", "Arc (exact) ms, recall, precision, ndc", "HRNN ms, recall, precision, ndc (K)",
             "HRNN / Arc(nd)", "HRNN / Arc(exact)", "Arc(nd) / Arc(exact)", "ndc nd / exact"],
         [[r["target"], f"{f(r['nd_ms'])}, {f(r['nd_recall'], 4)}, {f(r['nd_prec'], 4)}, {f(r['nd_ndc'], 0)}",
           f"{f(r['ex_ms'])}, {f(r['ex_recall'], 4)}, {f(r['ex_prec'], 4)}, {f(r['ex_ndc'], 0)}",
           f"{f(r['h_ms'])}, {f(r['h_recall'], 4)}, {f(r['h_prec'], 4)}, {f(r['h_ndc'], 0)} ({r['h_K']})",
           f(r["r_h_nd"], 2), f(r["r_h_ex"], 2), f(r["r_nd_ex"], 3), f(r["ndc_nd_ex"], 3)] for r in rows if r["k"] == k])
n = len(rows)
reach = [r for r in rows if ok(r["nd_ms"])]
L += ["## Summary", "",
      f"- Arc (nd) reaches the target in {len(reach)} of {n} combinations (Arc (exact) {sum(ok(r['ex_ms']) for r in rows)}, HRNN {sum(ok(r['h_ms']) for r in rows)}).",
      f"- Arc (nd) reaches the target and is at least as fast as HRNN's fastest index in {sum(ok(r['r_h_nd']) and r['r_h_nd'] >= 1 for r in rows)} of {n}"
      f" (Arc (exact): {sum(ok(r['r_h_ex']) and r['r_h_ex'] >= 1 for r in rows)} of {n}).",
      f"- Median HRNN / Arc(nd) {f(med([r['r_h_nd'] for r in rows if ok(r['r_h_nd'])]), 2)}, HRNN / Arc(exact) {f(med([r['r_h_ex'] for r in rows if ok(r['r_h_ex'])]), 2)}, "
      f"Arc(nd) / Arc(exact) {f(med([r['r_nd_ex'] for r in rows if ok(r['r_nd_ex'])]), 3)} (range {f(min([r['r_nd_ex'] for r in rows if ok(r['r_nd_ex'])], default=S.NAN), 3)} "
      f"to {f(max([r['r_nd_ex'] for r in rows if ok(r['r_nd_ex'])], default=S.NAN), 3)}).",
      f"- Median distance computations Arc(nd) / Arc(exact) {f(med([r['ndc_nd_ex'] for r in rows if ok(r['ndc_nd_ex'])]), 3)}, HRNN / Arc(nd) {f(med([r['ndc_h_nd'] for r in rows if ok(r['ndc_h_nd'])]), 2)}.",
      f"- Precision of the fastest cells: Arc (nd) {f(min([r['nd_prec'] for r in rows if ok(r['nd_prec'])], default=S.NAN), 4)} to {f(max([r['nd_prec'] for r in rows if ok(r['nd_prec'])], default=S.NAN), 4)}, "
      f"Arc (exact) {f(min([r['ex_prec'] for r in rows if ok(r['ex_prec'])], default=S.NAN), 4)} to {f(max([r['ex_prec'] for r in rows if ok(r['ex_prec'])], default=S.NAN), 4)}.", ""]
if AR:
    q = [r["re_same_vs_nd"] for r in rows if ok(r["re_same_vs_nd"])]
    L += ["## Anchor: Arc (nd) re-timed after the exact pass (pass ndre, same cells)", "",
          f"- ms in ndre / ms in nd of the selected cell: median {f(med(q), 3)}, range {f(min(q, default=S.NAN), 3)} to {f(max(q, default=S.NAN), 3)} ({len(q)} cells).",
          f"- With the ndre times: Arc(nd) / Arc(exact) median {f(med([r['re_nd_ex'] for r in rows if ok(r['re_nd_ex'])]), 3)}; HRNN / Arc(nd) median "
          f"{f(med([r['re_h_nd'] for r in rows if ok(r['re_h_nd'])]), 2)}, at least as fast in {sum(ok(r['re_h_nd']) and r['re_h_nd'] >= 1 for r in rows)} of {n}.", ""]
L += ["## check_timing.py", ""]
for p in (PN, PX, PR):
    if p and (p / "check.txt").exists():
        L += [f"- {p.name}: " + "; ".join(x[:160] for x in (p / "check.txt").read_text(errors="replace").splitlines() if x.startswith(("FAIL", "FAILED", "all")))]
for p in ("nd_gate.txt", "passes.txt"):
    if (D / p).exists(): L += ["", f"## {p}", "", "```", (D / p).read_text(errors="replace").strip(), "```"]
out.write_text("\n".join(L) + "\n", encoding="utf-8")
sys.stdout.reconfigure(encoding="utf-8"); print("\n".join(L)); print(f"wrote {out} and {csvf} ({n} rows)")
