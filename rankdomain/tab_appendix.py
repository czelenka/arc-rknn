# Supplement tables: build variance (supplement Table 3), constant-memory baselines, radius models (supplement Table 1), decode cost. LaTeX fragments (tabular only)
# into rankdomain/paper/tab/: a2_variance.tex, a3_baselines.tex, a3b_radius.tex, a6_decode.tex. Original decode except the build variance and the ft column of the decode cost.
#   Build variance: SIFT and GIST (jobs p27_sift, p27_gist). The readout rankdomain/p27_table.py writes markdown only, so this script repeats its
#       reading of results/p27_<set>/out/s{1,2,3}/arc_cpp_*_arc_kref100_dec.json and rankdomain/out/stage1_s1_{sift,gistm}.csv.
#   Baselines and radius models: rankdomain/out/p22_table.csv (rows best ratio) and rankdomain/out/radius_models_{sift,gist,msmarco_holdout}.json.
#   Decode cost: rankdomain/out/n2c_table.csv.
#   python -I rankdomain/tab_appendix.py
import csv, json, math, pathlib, statistics

OUT = pathlib.Path("rankdomain/paper/tab"); OUT.mkdir(parents=True, exist_ok=True)
rdcsv = lambda f: list(csv.DictReader(open(f"rankdomain/out/{f}")))
NM = dict(sift="SIFT", gist="GIST", t2i="T2I", msong="Msong", dbpedia="DBpedia", msmarco="MSMARCO")
def write(name, header, lines):
    (OUT / name).write_text(header + "\n".join(lines) + "\n", encoding="utf-8"); print("wrote", OUT / name)

# =============================================================== build variance
KS, TS = (10, 50, 100, 256), (0.9, 0.95, 0.98, 0.99)
S1CSV = dict(sift="stage1_s1_sift.csv", gist="stage1_s1_gistm.csv")


def best(set_, seed):
    js = json.load(open(next(pathlib.Path(f"results/p27f_{set_}/out/s{seed}").glob("arc_cpp_*_arc_kref100_dec.json"))))   # table decode
    out = {}
    for k, per in js["runs"].items():
        for key, mm in per.items():
            for g, o in mm.items():
                for t in TS:
                    if o["macro_recall"] >= t and ((int(k), t) not in out or o["ms_mean"] < out[(int(k), t)]):
                        out[(int(k), t)] = o["ms_mean"]
    return out


a2 = []
for s in ("sift", "gist"):
    B = {sd: best(s, sd) for sd in (1, 2, 3)}
    S1 = {(int(r["k"]), float(r["target"])): float(r["ratio"]) for r in csv.DictReader(open("rankdomain/out/n2f_bootstrap.csv"))   # as p27_table.py f
          if r["job"] == f"n2f_{s}@s1" and r["variant"] == "ft" and r["reference"] == "dp6" and r["ratio"] not in ("", "nan")}
    rel, allr, wins = [], [], []
    for k in KS:
        for t in TS:
            a = [B[sd].get((k, t)) for sd in (1, 2, 3)]; r1 = S1.get((k, t))
            if not a[0]:
                continue
            q = [x / a[0] for x in a[1:] if x]
            rr = [r1 * a[0] / x for x in a[1:] if x] if r1 else []
            rel += q; allr += ([r1] if r1 else []) + rr
            if r1 and r1 >= 1:
                wins += rr
    a2.append(dict(set=s, ncell=len([1 for k in KS for t in TS if B[1].get((k, t))]), med=statistics.median(rel), lo=min(rel), hi=max(rel), n=len(rel),
                   win_min=min(wins), below=sum(v < 1 for v in allr), nall=len(allr), min_all=min(allr)))
L = [r"\begin{tabular}{lccccc}", r"\toprule",
     r" & \multicolumn{2}{c}{arc time ratio} & \multicolumn{3}{c}{speed ratio vs HRNN} \\", r"\cmidrule(lr){2-3}\cmidrule(lr){4-6}",
     r"set & median & range & wins$^{a}$ & $<1^{b}$ & lowest \\", r"\midrule"]
for r in a2:
    L.append(f"{NM[r['set']]} & {r['med']:.3f} & {r['lo']:.2f}--{r['hi']:.2f} & {r['win_min']:.3f} & {r['below']}/{r['nall']} & {r['min_all']:.3f} \\\\")
L += [r"\bottomrule", r"\end{tabular}"]
write("a2_variance.tex", "% A2 build variance (rankdomain/tab_appendix.py; results/p27f_{sift,gist}/out/s1..s3 and out/n2f_bootstrap.csv, n2f_<set>@s1 ft dp6). 16 DP-6 cells, compact tier, k_ref 100, three\n"
      "% a: lowest ratio of the cells above 1 in Stage 1, on the two new graphs; b: cells below 1 out of 16 cells x 3 graphs (Stage-1 graph included); lowest: over all three graphs.\n"
      "% arc graphs (seed 1 = Stage-1 graph) timed in one job on one node; ratio = Stage-1 speed ratio against HRNN scaled by arc(seed 1) / arc(seed s). Table decode (D12); HRNN is not re-timed.\n", L)
print("Build variance, table decode (compare out/p27f_sift.md, out/p27f_gist.md; original decode SIFT 6 of 48 below 1, GIST 0 of 48)")
for r in a2:
    print("  ", r)

# =============================================================== baselines
P = rdcsv("p22_table.csv")
ABBR = dict(sft="S", rdt="R", hamg="H")
SETS = ["sift", "gist", "t2i", "msong", "dbpedia", "msmarco"]
L = [r"\begin{tabular}{lccccc}", r"\toprule", r"set & \multicolumn{4}{c}{$k=10$, target} & $k=100$ \\", r"\cmidrule(lr){2-5}\cmidrule(lr){6-6}",
     r" & 0.9 & 0.95 & 0.98 & 0.99 & min--max \\", r"\midrule"]
a3 = []
for s in SETS:
    rows = [r for r in P if r["set"] == s]
    cs = []
    for t in ("0.9", "0.95", "0.98", "0.99"):
        c = [(float(r["ratio"]), r["method"]) for r in rows if r["k"] == "10" and r["target"] == t and r["ratio"] != ""]
        if c:
            v, m = min(c); cs.append(f"{v:.1f}$^{{\\mathrm{{{ABBR[m]}}}}}$")
        else:
            cs.append("--")
    c100 = [float(r["ratio"]) for r in rows if r["k"] == "100" and r["ratio"] != ""]
    cs.append(f"{min(c100):,.0f}--{max(c100):,.0f}".replace(",", r"\,") if c100 else "--")
    br = max(float(r["best_recall"]) for r in rows if r["k"] == "10")
    a3.append((s, cs, br))
    L.append(f"{NM[s]} & " + " & ".join(cs) + r" \\")
L += [r"\bottomrule", r"\end{tabular}"]
write("a3_baselines.tex", "% A3 constant-memory RkNN baselines (rankdomain/tab_appendix.py from rankdomain/out/p22_table.csv). k = 10: HRNN-less baselines HNSW-SFT (S), HNSW-RDT (R), HAMG (H); cell = time of the\n"
      "% fastest baseline reaching the target / compact tier (k_ref 100), letter = which baseline; -- = no baseline reaches the target in the budget (GIST: best recall 0.679 at k = 10;\n"
      "% Msong 0.98 / 0.99: best recall 0.950). k = 100: min--max over all baselines and targets where reached (30 min budget per cell, K2:80). HAMG on SIFT and Msong only.\n"
      "% Original decode (D1). First 1,000 (SIFT) / 500 test queries (HAMG 100) for the baselines, full test half for the arc.\n", L)
print("Baselines (SIFT 36.8/25.3/73.3/50.5, T2I 54.1/60.6/38.7/169.0, MSMARCO 60.5/73.4/90.5/29.3, DBpedia 62.4/42.7/41.1/18.0, Msong 287.8/184.5/-/-; k=100 168-12,705)")
for s, cs, br in a3:
    print(f"  {s:8s}", " | ".join(c.replace("$^{\\mathrm{", "^").replace("}}$", "") for c in cs), f"  best recall k=10 {br:.3f}")
allk10 = [(float(r["ratio"]), r["set"], r["method"], r["target"]) for r in P if r["k"] == "10" and r["ratio"] != ""]
print("  smallest ratio over all baselines at k = 10:", min(allk10), "(18.0 DBpedia SFT 0.99)")
allk100 = [float(r["ratio"]) for r in P if r["k"] == "100" and r["ratio"] != ""]
print("  k = 100 range over all rows where reached: %.0f-%.0f (168-12,705)" % (min(allk100), max(allk100)))

# =============================================================== radius models
RM = {s: json.load(open(f"rankdomain/out/radius_models_{f}.json")) for s, f in (("sift", "sift"), ("gist", "gist"), ("msmarco", "msmarco_holdout"))}
MODELS = [("8-bit radius per $k$", "8bit"), ("MRkNNCoP upper line", "mrknncop_up"), ("best log-log line", "best_line"), (r"AMRkNN, fit on $[8, 256]$", "amrknn"),
          (r"AMRkNN, fit on $[1, 256]$", "amrknn_k1"), (r"\sys code", "c2m48_head64_P1_drop")]
THEOREM_ROW = False   # the row of the bound is printed below but not in the paper table
L = [r"\begin{tabular}{lrccc}", r"\toprule", r"model & B/pt & SIFT & GIST & MSMARCO \\", r"\midrule"]
rm = {}
for k in (10, 100, 256):
    L.append(r"\multicolumn{5}{l}{\emph{" + f"$k={k}$" + r", precision / recall}} \\")
    for lab, key in MODELS:
        cs = []
        for s in ("sift", "gist", "msmarco"):
            r = next(x for x in RM[s]["rows"] if x["model"] == key and x["k"] == k)
            cs.append(f"{r['precision']:.3f}/{r['recall']:.3f}"); rm[(k, key, s)] = (r["precision"], r["recall"])
            bp = r["bytes_pp"]
        L.append(f"{lab} & {bp:.0f} & " + " & ".join(cs) + r" \\")
    th = [next(x for x in RM[s]["theorem_rows"] if x["k"] == k and "v = 0.5" in x["formula"]) for s in ("sift", "gist", "msmarco")]
    if THEOREM_ROW:
        L.append(f"bound $v=0.5$ & {th[0]['bytes_pp']:.0f} & " + " & ".join(f"{t['precision']:.3f}/{t['recall']:.3f}" for t in th) + r" \\")
    if k != 256:
        L.append(r"\midrule")
L += [r"\bottomrule", r"\end{tabular}"]
write("a3b_radius.tex", "% A3 (second part) radius models at constant memory (rankdomain/tab_appendix.py from rankdomain/out/radius_models_{sift,gist,msmarco_holdout}.json, K0:85). Micro precision / recall of the\n"
      "% membership test d^2 <= r_hat^2 on the held-out test queries (SIFT 5000, GIST 1000, MSMARCO 500). Upper-bound rows have recall 1 by construction.\n", L)
print("Radius models (k=256 precision: 8-bit .926/.727/.897; MRkNNCoP .879/.274/.085; best log-log .975/.953/.497; AMRkNN .976@.977 / .253@.966 / .233@.994; [1,256] .64/.11/.12; v=0.5 .952/.995/.998 at k=10/100/256)")
for k in (10, 100, 256):
    for lab, key in MODELS:
        print(f"  k={k:3d} {key:22s}", " ".join(f"{rm[(k, key, s)][0]:.4f}/{rm[(k, key, s)][1]:.4f}" for s in ("sift", "gist", "msmarco")))
print("  MSMARCO k=100: amrknn_k1 precision %.4f recall %.4f vs code %.4f (0.9953 > 0.9934 at recall 0.75)" % (*rm[(100, 'amrknn_k1', 'msmarco')], rm[(100, 'c2m48_head64_P1_drop', 'msmarco')][0]))

# =============================================================== decode cost
N = rdcsv("n2c_table.csv")
def ns(job, k, fam, var):
    return next(float(r["value"]) for r in N if r["job"] == job and r["table"] == "ns_per_ndc" and int(r["k"]) == k and r["fam"] == fam and r["variant"] == var)
def cost(job, k, var):
    v = [float(r["cells"]) for r in N if r["job"] == job and r["table"] == "ratio" and int(r["k"]) == k and r["variant"] == var]
    assert len(v) == 4, (job, k, var, len(v))
    return min(v), max(v)
def spd(job, k, var):
    return [(float(r["fam"]), float(r["value"])) for r in N if r["job"] == job and r["table"] == "ratio" and int(r["k"]) == k and r["variant"] == var]
CELLS = [("sift", "n2c2_sift", k) for k in (10, 50, 100, 256)] + [("sift", "n2c2_sift500", 500)] + [("t2i", "n2c2_t2i", k) for k in (100, 256)] + [("msmarco", "n2c2_msmarco", k) for k in (100, 256)]
L = [r"\begin{tabular}{lrrrrcc}", r"\toprule", r" & & \multicolumn{3}{c}{ns per evaluation} & \multicolumn{2}{c}{cost ratio} \\", r"\cmidrule(lr){3-5}\cmidrule(lr){6-7}",
     r"set & $k$ & orig. & table & saved & orig. & table \\", r"\midrule"]
a6 = []
for s, job, k in CELLS:
    c, f = ns(job, k, "kk", "code"), ns(job, k, "kk", "ft")
    cr, fr = cost(job, k, "code"), cost(job, k, "ft")
    a6.append((s, k, c, f, c - f, (c - f) / c, cr, fr))
    L.append(f"{NM[s]} & {k} & {c:.0f} & {f:.0f} & {c - f:.0f} ({100 * (c - f) / c:.0f}\\,\\%) & {cr[0]:.2f}--{cr[1]:.2f} & {fr[0]:.2f}--{fr[1]:.2f} \\\\")
L += [r"\bottomrule", r"\end{tabular}"]
write("a6_decode.tex", "% A6 decode cost (rankdomain/tab_appendix.py from rankdomain/out/n2c_table.csv; jobs n2c2_sift, n2c2_sift500, n2c2_t2i, n2c2_msmarco). Median ns per distance computation of the cells ordered by\n"
      "% the k-key (d^2 - r_k^2), original decode (code) against the table decode (ft); saved = code - ft; cost ratio = HRNN ns per evaluation / arc ns per evaluation at the fastest cells of\n"
      "% the four targets (min--max). KW:11-30. SIFT k = 500 is the plain K = 500 HRNN file (n2c2_sift500).\n", L)
print("Decode cost (decode 39-49 ns SIFT / 36-40 T2I / 27 MSMARCO at k>=100 (19-22 % / 16-17 % / 8 %); SIFT k-key code->ft 156->156, 162->162, 209->170, 213->172, 224->175; SIFT cost ratio code 0.75-0.78 / 0.69-0.80 / 0.69-0.77 / 0.59-0.65 / 0.57-0.60, ft 0.75-0.79 / 0.69-0.81 / 0.73-0.80 / 0.74-0.79 / 0.73-0.77; T2I k=256 0.76-0.80 -> 0.90-0.98; MSMARCO 0.81-0.86 -> 0.88-0.93)")
for s, k, c, f, d, sh, cr, fr in a6:
    print(f"  {s:8s} k={k:3d} code {c:6.1f} ft {f:6.1f} saved {d:5.1f} ({100 * sh:4.1f} %)  cost ratio code {cr[0]:.2f}-{cr[1]:.2f}  ft {fr[0]:.2f}-{fr[1]:.2f}")
for job, k in (("n2c2_sift", 256), ("n2c2_sift500", 500)):
    print(f"  speed ratio {job} k={k} (target: code -> ft):", [(t, round(a, 2), round(b, 2)) for (t, a), (_, b) in zip(spd(job, k, "code"), spd(job, k, "ft"))], " (k=256 0.93/0.97/1.18/1.27 -> 1.17/1.19/1.43/1.54; k=500 1.05/0.89/1.12/1.13 -> 1.35/1.14/1.44/1.44)")
