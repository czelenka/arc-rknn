# Per-job readout of the fast-tail-decode re-time (jobs rankdomain/jobs/n2f_decode.sh -> results/n2f_<set>/out/<group>/, group = s1 | k500 | k65).
#   python -I rankdomain/n2f_table.py [n2f_t2i ...] [--force]  -> rankdomain/out/n2f_tab/<job>.{csv,md}, merged rankdomain/out/n2f_table.{md,csv}
#   python -I rankdomain/n2f_table.py --check-n2c                -> core run on the four n2c2 jobs vs rankdomain/out/n2c_table.csv
# No job given: every n2f job in JOBS whose results dir exists (a job is read only when every group of rankdomain/jobs/n2f/<set>/job.env is merged, merge.txt
# "missing 0"); an existing partial is kept unless --force. Per (job, group): anchors (code vs source job, ft vs n2c2 ft, HRNN vs source and n2c2), ft = code
# per-query records (every field but ms and the cell number), ns per distance computation by k and continuation order, per-phase split, per (k, target) the
# fastest arc cell of every variant against two HRNN references (fast = fastest timed cell at any K; dp6 = smallest served K >= 256 reaching the target, else the
# plain K = 500 file) with ratio = HRNN ms / arc ms split into count ratio x cost ratio (as n2c_table.py; HRNN ndc from the source job's count csv), and for the
# k = 65 group the end-to-end precision / recall of the selected cells against the code-only values of p4_code_arms.csv (arm base).
# Functions arc / split / stage1 / g are n2c_table.py's, unchanged.
import sys, csv, re, argparse, pathlib, statistics
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import stage1_table as S
import n2c_table as N

ROOT = pathlib.Path(__file__).resolve().parents[1]
RES, OUT = ROOT / "results", ROOT / "rankdomain" / "out"
TAB = OUT / "n2f_tab"
NAN = float("nan")
T = [0.9, 0.95, 0.98, 0.99, 0.995]
# n2f job -> group -> (source job, n2c2 anchor job); source of a group is also read from its group.env (SRC)
JOBS = {"n2f_gist": {"s1": ("s1_gistm", None), "k500": ("p4m2_gist", None)},
        "n2f_msong": {"s1": ("p21_msong", None), "k65": (None, None)},
        "n2f_dbpedia": {"s1": ("p21_dbpedia", None)},
        "n2f_msmarco": {"s1": ("s1_msmarco", "n2c2_msmarco"), "k500": ("p4m2_msmarco", None), "k65": (None, None)},
        "n2f_sift10m": {"s1": ("p23_sift10m_hm", None)},
        "n2f_sift": {"s1": ("s1_sift", "n2c2_sift")},
        "n2f_t2i": {"s1": ("s1_t2i", "n2c2_t2i")}}
N2C2 = ["n2c2_sift", "n2c2_t2i", "n2c2_msmarco", "n2c2_sift500"]
COLS = ["table", "job", "group", "variant", "k", "fam", "target", "reference", "metric", "value", "n", "note"]
K65_ARMS = {"msong_holdout2": "msong_holdout2", "msmarco_holdout": "msmarco_holdout"}


def fmt(x, n=1): return N.g(x, n)


def row(table, job, grp, variant="", k="", fam="", target="", reference="", metric="", value=NAN, n="", note=""):
    return dict(table=table, job=job, group=grp, variant=variant, k=k, fam=fam, target=target, reference=reference, metric=metric, value=value, n=n, note=note)


def envfile(p):
    d = {}
    if p.exists():
        for l in p.read_text().replace("\r", "").splitlines():
            if "=" in l and not l.startswith("#"): a, b = l.split("=", 1); d[a.strip()] = b.strip()
    return d


def hrnn_cells(D, cntdir, serve):
    """HRNN timed cells (median over the passes, first row of every pass = warm-up dropped) with ndc from the count csv of cntdir (tuning half), as n2c_table.hrnn;
    key (k, cfg); K and the served flag (K < 500, or every K when serve == 2) are kept"""
    out = {}
    for tf in sorted(D.glob("hrnn_time_K*.csv")):
        mt = re.fullmatch(r"hrnn_time_K(\d+)", tf.stem)
        if not mt: continue
        K = int(mt[1]); rows = list(csv.DictReader(open(tf))); seen, grp = set(), {}
        for r in rows:
            if r["pass"] not in seen: seen.add(r["pass"]); continue
            grp.setdefault((int(r["k"]), int(r["ef"]), int(r["theta"]), int(r["m"])), []).append((float(r["ms_mean"]), float(r["macro_recall"])))
        cnt = {}; cf = cntdir / f"hrnn_count_K{K}.csv" if cntdir else None
        if cf and cf.exists():
            for r in csv.DictReader(open(cf)):
                if r["count_mode"] == "1": cnt[(int(r["k"]), int(r["ef"]), int(r["theta"]), int(r["m"]))] = float(r["ndc"])
        for (k, ef, th, m), l in grp.items():
            out[(k, f"K{K} ef{ef} th{th} m{m}")] = dict(K=K, served=K < 500 or serve == "2", k=k, cfg=f"K{K} ef{ef} th{th} m{m}", ms=statistics.median(x[0] for x in l),
                                                       recall=l[0][1], ndc=cnt.get((k, ef, th, m), NAN))
    return out


def ref_fast(H, k, t):
    hc = [h for h in H.values() if h["k"] == k and h["recall"] >= t]
    return min(hc, key=lambda x: x["ms"]) if hc else None


def ref_dp6(H, k, t):
    for pool in (lambda h: h["served"] and h["K"] >= 256, lambda h: not h["served"]):
        for K in sorted({h["K"] for h in H.values() if pool(h)}):
            ok = [h for h in H.values() if h["k"] == k and h["K"] == K and h["recall"] >= t]
            if ok: return min(ok, key=lambda x: x["ms"])
    return None


def stats(r):
    return (float(np.median(r)), float(min(r)), float(max(r))) if len(r) else (NAN, NAN, NAN)


def rec_diff(a, b):
    """number of per-query records differing in any field but ms and cell; a, b: structured arrays of equal length"""
    bad = np.zeros(len(a), bool)
    for f in S.PQC.names:
        if f not in ("ms", "cell"): bad |= (a[f] != b[f])
    return int(bad.sum())


def anchors(job, grp, L, rows, V, H, src, s1, n2, n2H, srcH):
    """a) code / source ms, ft / source ms (informational), b) ft vs n2c2 ft, c) HRNN vs source and n2c2, ft = code records"""
    def ms_ratio(new, old, keymap=lambda c: c):
        return [new[c]["ms"] / old[c]["ms"] for c in new if c in old and old[c]["ms"] > 0]
    def put(tag, ref, r, note=""):
        m, lo, hi = stats(r)
        for nm, x in (("median", m), ("min", lo), ("max", hi)): rows.append(row("anchor", job, grp, tag, reference=ref, metric=nm, value=x, n=len(r), note=note))
        return m, lo, hi
    if src and "code" in V:
        r = ms_ratio(V["code"], s1); m, lo, hi = put("code", f"src:{src}", r)
        L.append(f"- Anchor (a): code / source job {src} ms over {len(r)} common cells: median {m:.3f}, range {lo:.3f}-{hi:.3f} ({'within' if abs(m - 1) <= 0.05 else 'OUTSIDE'} 5 %).")
    if src and "ft" in V:
        r = ms_ratio(V["ft"], s1); m, lo, hi = put("ft", f"src:{src}", r, "ft ms / source job code ms (other node)")
        L.append(f"- ft / source job {src} (original decode) ms over {len(r)} common cells: median {m:.3f}, range {lo:.3f}-{hi:.3f}.")
    if n2:
        for v in V:
            if v in n2:
                r = ms_ratio(V[v], n2[v]); m, lo, hi = put(v, "n2c2", r)
                L.append(f"- Anchor (b): {v} / n2c2 job {v} ms over {len(r)} common cells: median {m:.3f}, range {lo:.3f}-{hi:.3f}.")
    for nm, Hs in (("src", srcH), ("n2c2", n2H)):
        if Hs and H:
            r = [H[c]["ms"] / Hs[c]["ms"] for c in H if c in Hs]
            if r:
                m, lo, hi = put("hrnn", nm, r)
                per = {K: stats([H[c]["ms"] / Hs[c]["ms"] for c in H if c in Hs and H[c]["K"] == K]) for K in sorted({H[c]["K"] for c in H if c in Hs})}
                for K, (pm, plo, phi) in per.items():
                    for mn, x in (("median", pm), ("min", plo), ("max", phi)): rows.append(row("anchor", job, grp, f"hrnn_K{K}", reference=nm, metric=mn, value=x, n=len([c for c in H if c in Hs and H[c]["K"] == K])))
                L.append(f"- Anchor (c): HRNN cells / {nm} job ms over {len(r)} common cells: median {m:.3f}, range {lo:.3f}-{hi:.3f}; per K " +
                         ", ".join(f"{K}: {pm:.3f} ({plo:.3f}-{phi:.3f})" for K, (pm, plo, phi) in per.items()) + ".")
    # ft = code
    if "code" in V and "ft" in V:
        nq = len(next(iter(V["code"].values()))["pqc"]); bad = sum(rec_diff(V["code"][c]["pqc"], V["ft"][c]["pqc"]) for c in V["code"])
        rows.append(row("ft_eq", job, grp, "ft", reference="code", metric="differing_records", value=bad, n=len(V["code"]) * nq))
        L.append(f"- ft vs code per-query records (every field but ms, within the job, {len(V['code'])} cells x {nq} queries): {bad} differing records.")
    if "ft" in V:
        for nm, ref in (("source job " + str(src), s1), ("n2c2 job", n2)):
            if not ref: continue
            if nm.startswith("n2c2"): ref = {c: dict(pqc=x["pqc"]) for c, x in (n2 or {}).get("code", {}).items()} if "code" in (n2 or {}) else None
            if not ref: continue
            nq = len(next(iter(V["ft"].values()))["pqc"]); bad = n = miss = 0
            for c in V["ft"]:
                rr = ref.get(c); rr = None if rr is None else (rr.get("pq") if "pq" in rr else rr.get("pqc"))
                if rr is None or len(rr) != nq: miss += 1; continue
                bad += rec_diff(V["ft"][c]["pqc"], rr); n += 1
            rows.append(row("ft_eq", job, grp, "ft", reference="src" if nm.startswith("source") else "n2c2", metric="differing_records", value=bad, n=n * nq, note=f"{miss} cells without records"))
            L.append(f"- ft records vs original-decode records of the {nm} (every field but ms, {n} cells x {nq} queries; {miss} cells not comparable): {bad} differing records.")


def build(job, grp, D, src, n2job, serve, mode):
    """-> (md lines, rows) of one (job, group) directory D"""
    L, rows = [], []
    V = {}; env = None
    for v in N.VARS:
        if next(D.glob(f"arc_cpp_*_arc_kref100_dec_{v}.json"), None): V[v], env = N.arc(D, v)
    nq = env["nq"]; node = (D / "node.txt").read_text().split("\n") if (D / "node.txt").exists() else ["", "?"]
    title = f"## {job}" + (f" / {grp}" if grp else "")
    L += [f"{title} ({env['n']:,} x {env['d']}, {nq} test queries; variants {', '.join(V)}; node {node[1] if len(node) > 1 else '?'}, {node[0].split(':')[-1].strip()})", ""]
    if (D / "check.txt").exists(): L.append(f"- check_timing: {(D / 'check.txt').read_text().strip().splitlines()[-1]}")
    if (D / "merge.txt").exists(): L.append(f"- merge: {(D / 'merge.txt').read_text().strip().splitlines()[0]}")
    s1 = N.stage1(src) if src else None
    n2 = {v: N.arc(RES / n2job / "out", v)[0] for v in ("code", "ft") if next((RES / n2job / "out").glob(f"arc_cpp_*_arc_kref100_dec_{v}.json"), None)} if n2job and (RES / n2job / "out").exists() else None
    H = hrnn_cells(D, RES / src / "out" if src else None, serve) if any(D.glob("hrnn_time_K*.csv")) else {}
    srcH = hrnn_cells(RES / src / "out", RES / src / "out", envfile(next((RES / src / "out").glob("*.env"), pathlib.Path("none"))).get("HRNN_SERVE", "1")) if src and H else None
    n2H = hrnn_cells(RES / n2job / "out", RES / (N.S1.get(n2job) or src) / "out", "1") if n2job and H and (RES / n2job / "out").exists() else None
    anchors(job, grp, L, rows, V, H, src, s1, n2, n2H, srcH)
    L.append(f"- dist_ns of the job (lifted d+2 hot / cold): {fmt(env['dist_ns']['lifted_hot'])} / {fmt(env['dist_ns']['lifted_cold'])}.")
    L.append("")
    # ns per distance computation (source job's original decode as pseudo-variant when the group has no code arm)
    ref = "code" if "code" in V else next(iter(V))
    VV = list(V) + (["code(src)"] if "code" not in V and s1 else [])
    hd = ["k", "continuation order", "cells"] + [f"{v} ns/ndc" for v in VV] + ["ft / code" if "code" in V else "ft / code(src, other node)", "col / code"]
    tb = []
    for k in sorted({c[0] for c in V[ref]}):
        for fam in ("none", "D", "kk"):
            ks = [c for c in V[ref] if c[0] == k and V[ref][c]["fam"] == fam]
            if not ks: continue
            med = {v: float(np.median([V[v][c]["ms"] * 1e6 / V[v][c]["ndc"] for c in ks if c in V[v]])) for v in V}
            if "code(src)" in VV:
                kk = [c for c in ks if c in s1]
                med["code(src)"] = float(np.median([s1[c]["ms"] * 1e6 / s1[c]["ndc"] for c in kk])) if kk else NAN
            base = med.get("code", med.get("code(src)", NAN))
            tb.append([k, fam, len(ks)] + [fmt(med[v]) for v in VV] + [fmt(med.get("ft", NAN) / base, 3), fmt(med.get("col", NAN) / med.get("code", NAN), 3)])
            for v in VV: rows.append(row("ns_per_ndc", job, grp, v, k, fam, metric="ns_per_ndc", value=med[v], n=len(ks)))
    L += ["### ns per distance computation (median over the timed cells)", ""]; S.md(L, hd, tb)
    # per-phase split
    if mode.get("split", True):
        tb = []
        for v in V:
            for k in sorted({c[0] for c in V[v]}):
                for fam in ("D", "kk"):
                    cs = [V[v][c] for c in V[v] if c[0] == k and V[v][c]["fam"] == fam]
                    if len(cs) < 2: continue
                    b, r2 = N.split(cs, nq)
                    tb.append([v, k, fam, len(cs), fmt(b[1]), fmt(b[2]), fmt(b[3]), fmt(b[4], 0), fmt(r2, 3)])
                    for nm, x in zip(("const", "beam", "lists", "continuation", "pop"), b): rows.append(row("split", job, grp, v, k, fam, metric=nm, value=float(x), n=len(cs)))
                    rows.append(row("split", job, grp, v, k, fam, metric="r2", value=float(r2), n=len(cs)))
        L += ["### Per-query split of the time (ns per distance computation by phase, ns per pop)", ""]
        S.md(L, ["variant", "k", "order", "cells", "beam", "lists", "continuation", "pop", "R2"], tb)
    # ratios
    if H:
        ks = sorted({c[0] for c in V[ref]})
        for rname, rf in (("fast", ref_fast), ("dp6", ref_dp6)):
            tb = []
            for k in ks:
                for t in T:
                    h = rf(H, k, t)
                    if not h: continue
                    line = [k, t, h["cfg"], fmt(h["ms"], 3), fmt(h["ms"] * 1e6 / h["ndc"])]
                    rows += [row("ratio", job, grp, "", k, "", t, rname, "ref_ms", h["ms"], note=h["cfg"]), row("ratio", job, grp, "", k, "", t, rname, "ref_ndc", h["ndc"], note=h["cfg"])]
                    for v in V:
                        ok = [c for c in V[v].values() if c["k"] == k and c["recall"] >= t]
                        if not ok: line += ["-"] * 4; continue
                        a = min(ok, key=lambda x: x["ms"]); cr = h["ndc"] / a["ndc"]; co = (h["ms"] / h["ndc"]) / (a["ms"] / a["ndc"])
                        line += [fmt(a["ms"], 3), fmt(h["ms"] / a["ms"], 2), fmt(cr, 2), fmt(co, 2)]
                        for nm, x in (("arc_ms", a["ms"]), ("arc_ndc", a["ndc"]), ("arc_recall", a["recall"]), ("ratio", h["ms"] / a["ms"]), ("count_ratio", cr), ("cost_ratio", co)):
                            rows.append(row("ratio", job, grp, v, k, "", t, rname, nm, x, note=f"{a['cfg']} g{a['g']}" if nm == "arc_ms" else ""))
                    tb.append(line)
            L += [f"### Speed ratio HRNN ms / arc ms, reference {rname} ({'fastest timed HRNN cell at any K' if rname == 'fast' else 'smallest served K >= 256 reaching the target, else plain K = 500'}), "
                  "count ratio, cost ratio (fastest cell of each side reaching the target)", ""]
            S.md(L, ["k", "target", "HRNN cell", "HRNN ms", "HRNN ns/ndc"] + [f"{v} {x}" for v in V for x in ("arc ms", "ratio", "count", "cost")], tb)
    if grp == "k65": k65(job, grp, D, V, nq, L, rows)
    return L, rows


def k65(job, grp, D, V, nq, L, rows):
    """end-to-end macro / micro precision and recall at k = 65 of the fastest cell per target (test half) vs the code-only values (p4_code_arms.csv, arm base)"""
    short = envfile(D / "group.env").get("SHORT", "")
    code = next((r for r in csv.DictReader(open(OUT / "p4_code_arms.csv")) if r["set"] == short and r["arm"] == "base" and r["k"] == "65"), None)
    L += [f"### k = 65 end to end (fastest cell reaching each target; code-only reference: p4_code_arms.csv set {short}, arm base" + ("" if code else ", NOT FOUND") + ")", ""]
    tb = []
    if code:
        cv = dict(macro_recall=float(code["recall_macro"]), micro_recall=float(code["recall_micro"]), macro_precision=float(code["precision_macro"]), micro_precision=float(code["precision_micro"]))
        tb.append(["code-only", "-", "-", "-", f"{cv['macro_recall']:.4f}", f"{cv['micro_recall']:.4f}", f"{cv['macro_precision']:.4f}", f"{cv['micro_precision']:.4f}", "-", "-"])
    for v in V:
        cells = []
        for c in V[v].values():
            p = c["pqc"]; ret = p["ret"].astype(float); pre = p["prec"].astype(float); rec = p["rec"].astype(float); tru = p["truth"].astype(float)
            hit = np.round(pre[pre >= 0] * ret[pre >= 0]).sum()
            cells.append(dict(c, macro_recall_pq=float(rec[rec >= 0].mean()), macro_precision=float(pre[pre >= 0].mean()) if (pre >= 0).any() else NAN,
                              micro_precision=float(hit / ret.sum()) if ret.sum() else NAN, micro_recall=float(hit / tru.sum()), macro_recall=c["recall"]))
        cells.sort(key=lambda c: c["ms"])
        for t in T:
            b = next((c for c in cells if c["macro_recall"] >= t), None)
            if not b: tb.append([v, t, "none reaches", "-", "-", "-", "-", "-", "-", "-"]); continue
            vals = dict(macro_recall=b["macro_recall"], micro_recall=b["micro_recall"], macro_precision=b["macro_precision"], micro_precision=b["micro_precision"])
            fl = ""
            if code:
                d = {m: vals[m] - cv[m] for m in ("macro_precision", "micro_precision")}
                fl = "FLAG" if max(abs(x) for x in d.values()) > 0.002 else "ok"
                for m in ("macro_precision", "micro_precision"): rows.append(row("k65", job, grp, v, 65, "", t, "code_only", f"{m}_diff", d[m], note=fl))
            for m, x in vals.items(): rows.append(row("k65", job, grp, v, 65, "", t, "arc", m, x, note=f"{b['cfg']} g{b['g']}"))
            rows += [row("k65", job, grp, v, 65, "", t, "arc", "ms", b["ms"], note=f"{b['cfg']} g{b['g']}"), row("k65", job, grp, v, 65, "", t, "arc", "ndc", b["ndc"])]
            tb.append([v, t, f"{b['cfg']} g{b['g']}", f"{b['ms']:.4f}", f"{vals['macro_recall']:.4f}", f"{vals['micro_recall']:.4f}", f"{vals['macro_precision']:.4f}", f"{vals['micro_precision']:.4f}",
                       "" if not code else f"{d['macro_precision']:+.4f} / {d['micro_precision']:+.4f}", fl])
    if code:
        for m, x in cv.items(): rows.append(row("k65", job, grp, "", 65, "", "", "code_only", m, x))
    S.md(L, ["variant", "target", "cell", "ms", "macro recall", "micro recall", "macro precision", "micro precision", "precision diff to code-only (macro / micro)", "flag > 0.002"], tb)


def complete(D):
    mt = D / "merge.txt"
    return mt.exists() and re.search(r"^missing 0\b", mt.read_text(), re.M) is not None


def run_job(job, force, tab, mode):
    cf, cm = tab / f"{job}.csv", tab / f"{job}.md"
    if cf.exists() and cm.exists() and not force: print(f"{job}: partial exists, skipped"); return
    top = RES / job / "out"
    if not top.exists(): print(f"{job}: results/{job} not on disk, skipped"); return
    set_ = job.split("_", 1)[1]; jenv = envfile(ROOT / "rankdomain" / "jobs" / "n2f" / set_ / "job.env"); groups = jenv.get("SETGROUPS", "s1").split(",")
    dirs = {g: S.n2f_dir(job, g) for g in groups}
    bad = [g for g, d in dirs.items() if not d.exists() or not complete(d)]
    if bad: print(f"{job}: group(s) {','.join(bad)} missing or not merged completely, skipped"); return
    L, rows = [f"# {job}", ""], []
    for g in groups:
        genv = envfile(dirs[g] / "group.env"); src, n2job = JOBS[job][g]
        if src and src != genv.get("SRC"): print(f"warning: {job}/{g} SRC {genv.get('SRC')} differs from table {src}")
        l, r = build(job, g, dirs[g], src, n2job, genv.get("HRNN_SERVE", "1"), mode); L += l; rows += r
    write(cf, cm, L, rows); print(f"{job}: {len(rows)} rows -> {cf}")


def write(cf, cm, L, rows):
    cf.parent.mkdir(parents=True, exist_ok=True)
    with open(cf, "w", newline="") as fh:
        w = csv.DictWriter(fh, COLS); w.writeheader(); w.writerows(rows)
    cm.write_text("\n".join(L), encoding="utf-8")


def merge_all(tab):
    parts = [p for j in JOBS for p in [tab / f"{j}.csv"] if p.exists()]
    rows = []
    for p in parts: rows += list(csv.DictReader(open(p)))
    with open(OUT / "n2f_table.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, COLS); w.writeheader(); w.writerows(rows)
    L = ["# Fast-tail-decode re-time: per-job readout (n2f_*)", "",
         "Source `rankdomain/n2f_table.py`, jobs `rankdomain/jobs/n2f_decode.sh`, partials `rankdomain/out/n2f_tab/<job>.{csv,md}`. code = original decode, ft = `arc_search --fast_tail 1` "
         "(same per-query results, only ms differs). Anchors: (a) code against the source job's ms of the same cells (accept: median within 5 %), (b) ft against the ft arm of the n2c2 job, "
         "(c) HRNN cells against the same cells in the source job and in n2c2. Ratios: HRNN ms / arc ms of the fastest arc cell reaching the target (macro recall, test half), split into "
         "count ratio x cost ratio; references: fast = HRNN's fastest timed cell at any K, dp6 = smallest served K >= 256 reaching the target (else plain K = 500).", ""]
    for j in JOBS:
        if (tab / f"{j}.md").exists(): L += [(tab / f"{j}.md").read_text(encoding="utf-8"), ""]
    (OUT / "n2f_table.md").write_text("\n".join(L), encoding="utf-8")
    print(f"merged {len(parts)} partials ({', '.join(p.stem for p in parts)}) -> rankdomain/out/n2f_table.{{md,csv}}")


def check_n2c(mode):
    """core on the four n2c2 jobs (one group = the job's out dir) vs rankdomain/out/n2c_table.{csv,md}: ns_per_ndc (value, cells), split (continuation coefficient, cells), ratio (ratio and
    cost ratio) rows of the csv, and the anchor / ft = code lines of the md. Nothing is written."""
    ref = list(csv.DictReader(open(OUT / "n2c_table.csv"))); refmd = (OUT / "n2c_table.md").read_text(encoding="utf-8"); new = {}; txt = {}
    for job in N2C2:
        D = RES / job / "out"
        if not D.exists(): print(f"{job}: not on disk"); continue
        L, rows = build(job, "", D, N.S1[job], None, "1", mode); txt[job] = "\n".join(L)
        for r in rows:
            k, t = str(r["k"]), repr(r["target"]); v = r["variant"]
            if r["table"] == "ns_per_ndc": new[(job, "ns_per_ndc", k, r["fam"], v)] = (r["value"], str(r["n"]))
            elif r["table"] == "split" and r["metric"] == "continuation": new[(job, "split", k, r["fam"], v)] = (r["value"], str(r["n"]))
            elif r["table"] == "ratio" and r["reference"] == "fast" and r["metric"] == "ratio": new[(job, "ratio", k, t, v)] = (r["value"], None)
            elif r["table"] == "ratio" and r["reference"] == "fast" and r["metric"] == "cost_ratio": new[(job, "cost", k, t, v)] = (r["value"], None)
    n = 0; worst = 0.0; bad = []
    def cmp(key, val, cells=None):
        nonlocal n, worst
        if key not in new: bad.append((key, "absent")); return
        n += 1; d = abs(new[key][0] - val); worst = max(worst, d)
        if d != 0 or (cells is not None and new[key][1] != cells): bad.append((key, new[key], val, cells))
    for r in ref:
        job, k, v = r["job"], r["k"], r["variant"]
        if job not in txt: continue
        if r["table"] in ("ns_per_ndc", "split"): cmp((job, r["table"], k, r["fam"], v), float(r["value"]), r["cells"])
        else: t = repr(float(r["fam"])); cmp((job, "ratio", k, t, v), float(r["value"])); cmp((job, "cost", k, t, v), float(r["cells"]))
    for job in txt:
        sec = refmd.split(f"## {job} ")[1].split("\n## ")[0]
        a_ref = re.search(r"- Anchor: code / Stage-1 ms over (\d+) common cells: median ([\d.]+), range ([\d.]+)-([\d.]+)\.", sec)
        a_new = re.search(r"- Anchor \(a\): code / source job \S+ ms over (\d+) common cells: median ([\d.]+), range ([\d.]+)-([\d.]+) ", txt[job])
        e_ref = re.search(r"\(every field but ms, (\d+) cells x (\d+) queries\): (\d+) differences", sec)
        e_new = re.search(r"\(every field but ms, within the job, (\d+) cells x (\d+) queries\): (\d+) differing records", txt[job])
        for nm, x, y in (("anchor", a_ref, a_new), ("ft=code", e_ref, e_new)):
            if x is None: print(f"{job} {nm}: not in n2c_table.md"); continue
            n += 1; ok = y is not None and x.groups() == y.groups(); print(f"{job} {nm}: n2c_table {x.groups()} | n2f_table {y.groups() if y else None} {'equal' if ok else 'DIFFERENT'}")
            if not ok: bad.append((job, nm))
    print(f"compared {n} values over jobs {', '.join(txt)}; max absolute deviation of the numeric rows {worst}; mismatches or absent: {len(bad)}")
    for m in bad[:20]: print("  ", m)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(); ap.add_argument("jobs", nargs="*"); ap.add_argument("--force", action="store_true"); ap.add_argument("--check-n2c", action="store_true")
    ap.add_argument("--no-split", action="store_true"); ap.add_argument("--tab", default=str(TAB)); a = ap.parse_args()
    mode = dict(split=not a.no_split)
    if a.check_n2c: check_n2c(mode); return
    tab = pathlib.Path(a.tab)
    for j in (a.jobs or list(JOBS)): run_job(j, a.force, tab, mode)
    merge_all(tab)


if __name__ == "__main__":
    main()
