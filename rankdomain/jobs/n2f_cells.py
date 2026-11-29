# Cell lists, per-cell merge and k = 65 readout of the fast-tail re-time jobs (rankdomain/jobs/n2f_decode.sh).
#   python rankdomain/jobs/n2f_cells.py [gen]          -> rankdomain/jobs/n2f/<set>/{job.env, <group>/{group.env, arc_sel.txt, hrnn_cells_K<K>.txt}};
#                                                         prints cell counts per job (checked against rankdomain/out/n2f_inventory.md) and time estimates
#   python rankdomain/jobs/n2f_cells.py merge <out>/<group> [<run dir>]   per-cell outputs -> the n2c_decode.sh layout in <out>/<group> (stdlib only;
#                                                         the job runs it at its end, it can be re-run on fetched results)
#   python rankdomain/jobs/n2f_cells.py k65 <out>/<group> [variant]       k = 65 group: macro / micro recall and precision of the timed cells (test half)
#   python -I rankdomain/jobs/n2f_cells.py truth65 msong|msmarco [--out DIR] [--check]   (local GPU) truth at k = 65 for both halves with
#                                                         split_prep.py's code (load_set, table, gt_pass, write_gt; float64, ties by id), --check: the
#                                                         same call at k = 256 must equal the existing rknn_gt_{tune,test}_k256.bin byte for byte
# Arc cells of a group: every timed cell of the source job's "selected" (as n2c_cells.py). HRNN cells: "all" = the fastest cell at any K (fast_cfg)
# and the reference cell of HRNN's matched index (built and served with K = 256; dp6_cfg) of every (k, target) of the source job (n2f_inventory.csv, from n2_kprofile.csv); "gap" = only the cells
# the n2c2 job did not time; SIFT-10M: matched-index cell (stage2_p23_sift10m_hm.csv) and the fastest cell over K 256 / 500 (both served), re-derived from
# results/p23_sift10m_hm/out with stage1_table.py's loaders. Cells files hold one cell per line (no warm-up line: n2f_decode.sh adds it per call).
import sys, csv, json, pathlib, re, collections, glob, os, shutil
from array import array
ROOT = pathlib.Path(__file__).resolve().parents[2]; RES = ROOT / "results"; OUTD = ROOT / "rankdomain/out"; CELLD = ROOT / "rankdomain/jobs/n2f"
G = lambda **kw: kw
# set -> (DS, job.env extra, groups); group: name, source job, timed k, code, KTAB, variants, HRNN cells mode, HRNN_SERVE, MODE
SETS = {
    "gist": ("gist-960-euclidean", {}, [G(g="s1", src="s1_gistm", ks=[10, 50, 100, 256], code="c2m48", ktab="", var="code,ft", hrnn="all", serve=1),
                                        G(g="k500", src="p4m2_gist", ks=[500], code="c2m48k500", ktab="512", var="code,ft", hrnn="all", serve=1)]),
    "msong": ("msong_holdout2", {}, [G(g="s1", src="p21_msong", ks=[10, 50, 100, 256], code="c2m48", ktab="", var="code,ft", hrnn="all", serve=1),
                                     G(g="k65", src="p21_msong", ks=[65], code="c2m48", ktab="", var="code,ft", hrnn="none", serve=1, mode="count")]),
    "dbpedia": ("dbpedia_holdout", {}, [G(g="s1", src="p21_dbpedia", ks=[10, 50, 100, 256], code="c2m48", ktab="", var="code,ft", hrnn="all", serve=1)]),
    "msmarco": ("msmarco_holdout", {}, [G(g="s1", src="s1_msmarco", ks=[10, 50, 100, 256], code="c2m48", ktab="", var="ft", hrnn="all", serve=1),
                                        G(g="k500", src="p4m2_msmarco", ks=[500], code="c2m48k500", ktab="512", var="code,ft", hrnn="all", serve=1),
                                        G(g="k65", src="s1_msmarco", ks=[65], code="c2m48", ktab="", var="code,ft", hrnn="none", serve=1, mode="count")]),
    "sift10m": ("sift10m", {"ARCIN_FROM": "data/sift10m/arcin_sift10m"},
                [G(g="s1", src="p23_sift10m_hm", ks=[10, 100, 256], code="c2m48", ktab="", var="code,ft", hrnn="sift10m", serve=2)]),
    "sift": ("sift-128-euclidean", {}, [G(g="s1", src="s1_sift", ks=[10, 50, 100, 256], code="c2m48", ktab="", var="ft", hrnn="all", serve=1)]),
    "t2i": ("t2i_holdout2", {}, [G(g="s1", src="s1_t2i", ks=[10, 50, 100, 256], code="c2m48", ktab="", var="ft", hrnn="all", serve=1)]),
}
# per-call load overhead in s (build_only load check of the source / n2c2 jobs, exit_codes.txt step durations) and the job's --mem (MB) / partition
OVH = {"sift": 6, "t2i": 9, "msmarco": 22, "gist": 10, "msong": 20, "dbpedia": 30, "sift10m": 40}
MEM = {"gist": (160000, ""), "msong": (160000, ""), "dbpedia": (200000, ""), "msmarco": (160000, ""), "sift10m": (400000, "highmem"), "sift": (120000, ""), "t2i": (120000, "")}
ROUNDS, PASSES, CAL = 3, 3, 1.0
NEIGH = int(os.environ.get("N2F_NEIGH", 2))   # frontier neighbours per HRNN reference (0: references only; for the estimate comparison)
PQC_REC = 48   # u32 cell, u32 q, f32 recall, f32 precision, u32 returned, u32 truth, u32 ndc, ndc_nav, ndc_list, ndc_cont, pops, f32 ms


def arc_json(job):
    return json.load(open(next((RES / job / "out").glob("arc_cpp_*_arc_kref100_dec.json"))))


def hcell(cfg, k):   # "K256 ef20 th256 m5" -> (K, "k ef th m")
    K, ef, th, m = [int(x.lstrip("Kefthm")) for x in cfg.split()]; return K, f"{k} {ef} {th} {m}"


def frontier(src, serve, ks, inv):
    """[(k, target, K, [reference cell, next two])] per HRNN reference (fastest cell over every K; matched index = smallest served K >= 256 reaching the target,
    else plain 500) of every (k, target): the source job's timed cells on that K reaching the target on the test half in ascending ms
    (stage1_table.py loaders: median over passes, warm-up dropped); the reference must be the first of them (checked against n2_kprofile.csv / stage2 csv)"""
    sys.path.insert(0, str(ROOT / "rankdomain")); import stage1_table as S
    D = RES / src / "out"; HK = [int(f.stem.split("_K")[1]) for f in D.glob("hrnn_time_K*.csv") if re.fullmatch(r"hrnn_time_K\d+", f.stem)]
    H = {K: S.load_hrnn(D, K, serve == 2 or K < 500) for K in HK}
    if inv is None:   # SIFT-10M: references from stage2_p23_sift10m_hm.csv (hrnn_cfg = matched-index cell, hrnn_bestK / _ms = fastest)
        refs = [(int(r["k"]), float(r["target"]), r["hrnn_cfg"], int(r["hrnn_bestK"]), float(r["hrnn_bestK_ms"])) for r in csv.DictReader(open(OUTD / "stage2_p23_sift10m_hm.csv"))]
    else:
        refs = [(int(o["k"]), float(o["target"]), o["dp6_cfg"], o["fast_cfg"], None) for o in inv if o["kprofile_job"] == src and int(o["k"]) in ks]
    out = []
    for k, t, dp6, fast, fms in refs:
        hb = S.best([c for K in H for c in H[K]["cells"] if c["k"] == k], t); hd = S.hrnn_ref(H, k, t)
        for name, h, cfg in (("fast", hb, fast if fms is None else None), ("dp6", hd, dp6)):
            if h is None: continue
            if cfg is not None: assert h["cfg"] == cfg, (src, k, t, name, h["cfg"], cfg)
            else: assert h["K"] == fast and abs(h["ms"] - fms) <= 1e-9 * fms, (src, k, t, h, fms)
            fr = sorted((c for c in H[h["K"]]["cells"] if c["k"] == k and c["recall"] >= t), key=lambda c: c["ms"]); assert fr[0] is h, (src, k, t, name)
            out.append((k, t, h["K"], [f"{k} {c['ef']} {c['th']} {c['m']}" for c in fr[:1 + NEIGH]]))
    return out


def hrnn_ms(job, K, line):
    """median ms of an HRNN cell in the source job's hrnn_time_K<K>.csv (warm-up rows dropped), None if not timed there"""
    f = RES / job / "out" / f"hrnn_time_K{K}.csv"
    if not f.exists(): return None
    k, ef, th, m = line.split(); seen, v = set(), []
    for r in csv.DictReader(open(f)):
        if r["pass"] not in seen: seen.add(r["pass"]); continue
        if (r["k"], r["ef"], r["theta"], r["m"]) == (k, ef, th, m): v.append(float(r["ms_mean"]))
    return sorted(v)[len(v) // 2] if v else None


def hrnn_load_s(job, K):
    log = RES / job / "out" / f"hrnn_time_K{K}.log"
    if not log.exists(): return 10.0
    return sum(int(x) for x in re.findall(r"Done \((\d+) ms\)", log.read_text(errors="replace"))[:2]) / 1000 + 2


def gen():
    inv = list(csv.DictReader(open(OUTD / "n2f_inventory.csv")))
    need = collections.defaultdict(lambda: collections.defaultdict(set))   # inventory gap list: set -> K -> {(k, cell)}
    for o in inv:
        if o["set"] == "sift10m": need["sift10m"][256].add(hcell(o["dp6_cfg"], o["k"])[1]); continue
        for c, f in ((o["dp6_cfg"], o["hrnn_dp6_timed"]), (o["fast_cfg"], o["hrnn_fast_timed"])):
            if c.startswith("K") and f == "0": K, l = hcell(c, o["k"]); need[o["set"]][K].add(l)
    f10 = None; rep = []
    for s, (ds, jenv, groups) in SETS.items():
        sd = CELLD / s; shutil.rmtree(sd, ignore_errors=True); sd.mkdir(parents=True)
        (sd / "job.env").write_text("".join(f"{k}={v}\n" for k, v in {"DS": ds, "SETGROUPS": ",".join(g["g"] for g in groups), **jenv}.items()), newline="\n")
        tot = dict(arc_cells=0, arc_calls=0, arc_s=0.0, hrnn=collections.Counter(), hrnn_s=0.0, count_s=0.0); got = collections.defaultdict(set)
        for g in groups:
            gd = sd / g["g"]; gd.mkdir()
            env = dict(MODE=g.get("mode", "time"), KS=",".join(map(str, g["ks"])), CODE_NAME=g["code"], KTAB=g["ktab"], VARIANTS=g["var"], HRNN_SERVE=g["serve"], SRC=g["src"])
            (gd / "group.env").write_text("".join(f"{k}={v}\n" for k, v in env.items()), newline="\n")
            js = arc_json(g["src"]); nq = js["env"]["nq"]; nv = len(g["var"].split(","))
            if env["MODE"] == "count":   # cells come from the job's own counting pass; estimate: s1 counting of the 9 k / 9, cells as one timed k
                tot["count_s"] += 120; ms = [o["ms_mean"] for k in ("50", "100") for key, mm in js["runs"][k].items() for o in mm.values()]
                n = 17; tot["arc_cells"] += n; tot["arc_calls"] += n * nv; tot["arc_s"] += nv * (n * OVH[s] + (ROUNDS + 1) * nq * sum(ms) / len(ms) * n / 1000 * CAL)
                rep.append(f"  {s}/{g['g']}: k = 65 counting on the tuning half (Stage-1 grid, SELECT 3), about {n} cells x {nv} variants (estimate)")
                continue
            lines = []
            for k in map(str, g["ks"]):
                for e in js["selected"][k]:
                    key, gg = e.rsplit("|", 1); lines.append(f"{k} {key} {int(float(gg))}")
                    o = js["runs"][k][key][str(int(float(gg)))]
                    tot["arc_s"] += nv * (OVH[s] + (ROUNDS + 1) * nq * o["ms_mean"] / 1000 * CAL)
            (gd / "arc_sel.txt").write_text("\n".join(lines) + "\n", newline="\n"); tot["arc_cells"] += len(lines); tot["arc_calls"] += len(lines) * nv
            byK = collections.defaultdict(list); nref = 0
            if g["hrnn"] != "none":
                for k, t, K, ls in frontier(g["src"], g["serve"], g["ks"], inv if g["hrnn"] != "sift10m" else None):
                    nref += 1
                    for l in ls:
                        if l not in byK[K]: byK[K].append(l)
            for K, ls in sorted(byK.items()):
                (gd / f"hrnn_cells_K{K}.txt").write_text("\n".join(ls) + "\n", newline="\n"); tot["hrnn"][K] += len(ls); got[K] |= set(ls)
                for l in ls:
                    ms = hrnn_ms(g["src"], K, l)
                    tot["hrnn_s"] += hrnn_load_s(g["src"], K) + PASSES * 2 * nq * ms / 1000
            rep.append(f"  {s}/{g['g']}: {len(lines)} arc cells x {nv} variants ({g['var']}, code {g['code']}{' KTAB ' + g['ktab'] if g['ktab'] else ''}, src {g['src']}, k {env['KS']}); "
                       f"HRNN ({nref} references + up to 2 frontier neighbours each, serve {g['serve']}): " + ", ".join(f"K{K} {len(v)}" for K, v in sorted(byK.items())))
        ok = all(need[s][K] <= got[K] for K in need[s])
        est = tot["arc_s"] + tot["hrnn_s"] + tot["count_s"]
        rep.insert(len(rep) - len(groups), f"{s}: arc {tot['arc_cells']} cells, {tot['arc_calls']} arc calls; HRNN cells {dict(sorted(tot['hrnn'].items()))} "
                   f"(inventory gap list {dict(sorted((K, len(v)) for K, v in need[s].items()))}: {'all included' if ok else 'NOT ALL INCLUDED'}); "
                   f"timed estimate arc {tot['arc_s'] / 60:.0f} min + HRNN {tot['hrnn_s'] / 60:.0f} min + counting {tot['count_s'] / 60:.0f} min = {est / 3600:.2f} h; --mem {MEM[s][0]}{' partition ' + MEM[s][1] if MEM[s][1] else ''}")
    print("\n".join(rep))


# ---------------------------------------------------------------- merge (stdlib only: runs on the node and in WSL)
def renum(buf, off, rec=PQC_REC):
    a = array("I"); a.frombytes(buf); n = rec // 4
    for i in range(0, len(a), n): a[i] += off
    return a.tobytes()


def rows_csv(f):
    with open(f, newline="") as fh: return list(csv.DictReader(fh))


def write_csv(f, rows, head):
    with open(f, "w", newline="") as fh: w = csv.DictWriter(fh, head, lineterminator="\n"); w.writeheader(); w.writerows(rows)


def tag_arc(line):
    k, key, g = line.split(); return f"k{k}_{key.split(':', 2)[2].replace(':', '-')}_g{g}"


def tag_hrnn(K, line):
    k, ef, th, m = line.split(); return f"K{K}_k{k}_ef{ef}_th{th}_m{m}"


def done_host(stem):
    t = pathlib.Path(str(stem) + ".done").read_text(); return re.search(r"host=(\S+)", t)[1]


def merge(gd, rd=None):
    gd = pathlib.Path(gd); C = gd / "cells"; env = dict(l.split("=", 1) for l in (gd / "group.env").read_text().split() if "=" in l)
    short = env["SHORT"]; name = "arc_kref100_dec"; hosts = collections.Counter(); missing = []
    for cf in sorted(gd.glob("hrnn_cells_K*.txt")):
        K = int(cf.stem.split("_K")[1]); lines = [l for l in cf.read_text().splitlines() if l.strip()]
        rows, crow, pqc, logs, warm, off, poff = [], [], b"", [], [], 0, 0
        for l in lines:
            st = C / f"hrnn_{tag_hrnn(K, l)}"
            if not pathlib.Path(str(st) + ".done").exists(): missing.append(st.name); continue
            hosts[done_host(st)] += 1
            r = rows_csv(str(st) + ".csv"); cr = rows_csv(str(st) + "_cells.csv"); seen = {}
            for x in r:
                p = int(x["pass"]); x["pass"] = str(poff + p)
                if p not in seen: seen[p] = 1; warm.append(len(rows))
                rows.append(x)
            for x in cr: x["cell"] = str(int(x["cell"]) + off); x["pass"] = str(poff + int(x["pass"])); crow.append(x)
            pqc += renum(pathlib.Path(str(st) + "_pqc.bin").read_bytes(), off); off += len(cr); poff += len(seen)
            logs.append(f"### {st.name}\n" + pathlib.Path(str(st) + ".log").read_text(errors="replace"))
        if not rows: continue
        write_csv(gd / f"hrnn_time_K{K}.csv", rows, list(rows[0])); write_csv(gd / f"hrnn_time_K{K}_cells.csv", crow, list(crow[0]))
        (gd / f"hrnn_time_K{K}_pqc.bin").write_bytes(pqc); (gd / f"hrnn_time_K{K}.log").write_text("\n".join(logs))
        (gd / f"hrnn_time_K{K}_warmup.txt").write_text(f"cells_file per-cell calls ({len(lines)} cells, each as warm-up + cell) passes {PASSES} warmup_cells {','.join(map(str, warm))}\n")
    sel = [l for l in (gd / "arc_sel.txt").read_text().splitlines() if l.strip()] if (gd / "arc_sel.txt").exists() else []
    for v in env["VARIANTS"].split(","):
        out = None; pq, pqc, crow, logs, off = b"", b"", [], [], 0
        for l in sel:
            st = C / f"arc_{v}_{tag_arc(l)}"
            if not pathlib.Path(str(st) + ".done").exists(): missing.append(st.name); continue
            hosts[done_host(st)] += 1; js = json.load(open(str(st) + ".json")); k, key, g = l.split()
            if out is None:
                out = json.loads(json.dumps(js)); out["runs"] = {}; out["selected"] = {}; out["explore"] = {}; out["env"]["truth"] = {}; out["env"]["cells_from"] = str(gd / f"arc_sel_{v}.txt")
            out["runs"].setdefault(k, {}).setdefault(key, {}).update(js["runs"][k][key]); out["selected"].setdefault(k, []).extend(js["selected"][k])
            out["env"]["truth"].update(js["env"]["truth"]); out["families"].update(js["families"])
            assert len(js["selected"][k]) == 1 and js["env"]["graph_loaded"] == 1 and js["env"]["fast_tail"] == (1 if v == "ft" else 0), (st, js["env"]["graph_loaded"], js["env"]["fast_tail"])
            pq += pathlib.Path(str(st) + "_pq.bin").read_bytes(); pqc += renum(pathlib.Path(str(st) + "_pqc.bin").read_bytes(), off)
            cr = rows_csv(str(st) + "_cells.csv")
            for x in cr: x["cell"] = str(int(x["cell"]) + off); crow.append(x)
            off += len(cr); logs.append(f"### {st.name}\n" + pathlib.Path(str(st) + ".log").read_text(errors="replace"))
        if out is None: continue
        f = gd / f"arc_cpp_{short}_{name}_{v}"
        json.dump(out, open(f"{f}.json", "w")); (gd / f"{f.name}_pq.bin").write_bytes(pq); (gd / f"{f.name}_pqc.bin").write_bytes(pqc)
        write_csv(f"{f}_cells.csv", crow, list(crow[0])); (gd / f"{f.name}.log").write_text("\n".join(logs)); (gd / f"arc_sel_{v}.txt").write_text("\n".join(sel) + "\n")
    if rd:   # the run's node files (manifests, node.txt, node_load.txt, env) next to the merged records, as in an n2c_decode.sh out dir
        for x in glob.glob(f"{rd}/*"):
            if os.path.isfile(x): shutil.copy(x, gd)
    (gd / "merge.txt").write_text(f"hosts {dict(hosts)}\nmissing {len(missing)} {' '.join(missing)}\n")
    print(f"merge {gd}: hosts {dict(hosts)}, missing {len(missing)}{': ' + ' '.join(missing[:6]) if missing else ''}")
    if len(hosts) > 1: print(f"WARNING: cells from {len(hosts)} hosts (resubmitted on another node): ratios are not same-node for every cell")
    return 0 if not missing else 1


def k65(gd, v="ft"):
    """macro / micro recall and precision at k = 65 of every timed cell (test half), and per target the fastest cell reaching it (stage1_table.py rule)"""
    gd = pathlib.Path(gd); f = next(gd.glob(f"arc_cpp_*_{v}.json")); js = json.load(open(f)); nq = js["env"]["nq"]
    cid = {(r["k"], r["key"], r["g"]): int(r["cell"]) for r in rows_csv(str(f)[:-5] + "_cells.csv")}
    raw = pathlib.Path(str(f)[:-5] + "_pqc.bin").read_bytes(); U = array("I"); U.frombytes(raw); F = array("f"); F.frombytes(raw); cells = []
    for k, per in js["runs"].items():
        for key, mm in per.items():
            for g, o in mm.items():
                c = cid[(k, key, g)]; b = c * nq * 12; rec = [F[b + 12 * q + 2] for q in range(nq)]; pre = [F[b + 12 * q + 3] for q in range(nq)]
                ret = [U[b + 12 * q + 4] for q in range(nq)]; tru = [U[b + 12 * q + 5] for q in range(nq)]
                assert all(U[b + 12 * q] == c for q in range(nq))
                hit = sum(round(p * r) for p, r in zip(pre, ret) if p >= 0); pv = [p for p in pre if p >= 0]; rv = [r for r in rec if r >= 0]
                cells.append(dict(k=int(k), cfg=key.split(":", 2)[2] + f" g{g}", ms=o["ms_mean"], ndc=o["ndc"], macro_recall=o["macro_recall"], micro_recall=o["micro_recall"],
                                  macro_recall_pq=sum(rv) / len(rv), macro_precision=sum(pv) / len(pv) if pv else float("nan"),
                                  micro_precision=hit / sum(ret) if sum(ret) else float("nan"), micro_recall_pq=hit / sum(tru), ret0=sum(1 for r in ret if r == 0) / nq))
    cells.sort(key=lambda c: c["ms"]); L = [f"# k = 65 end to end ({f.name}, {nq} test queries, {len(cells)} timed cells)", "",
         "| target | fastest cell reaching it | ms | macro recall | micro recall | macro precision | micro precision |", "|---|---|---|---|---|---|---|"]
    for t in (0.9, 0.95, 0.98, 0.99, 0.995):
        b = next((c for c in cells if c["macro_recall"] >= t), None)
        L.append(f"| {t} | " + (f"{b['cfg']} | {b['ms']:.4f} | {b['macro_recall']:.4f} | {b['micro_recall']:.4f} | {b['macro_precision']:.4f} | {b['micro_precision']:.4f} |" if b else "none reaches | - | - | - | - | - |"))
    L += ["", "| cell | ms | ndc | macro recall (json / records) | micro recall (json / records) | macro precision | micro precision | queries returning nothing |", "|---|---|---|---|---|---|---|---|"]
    L += [f"| {c['cfg']} | {c['ms']:.4f} | {c['ndc']:.0f} | {c['macro_recall']:.4f} / {c['macro_recall_pq']:.4f} | {c['micro_recall']:.4f} / {c['micro_recall_pq']:.4f} | "
          f"{c['macro_precision']:.4f} | {c['micro_precision']:.4f} | {c['ret0']:.3f} |" for c in cells]
    (gd / f"k65_{v}.md").write_text("\n".join(L) + "\n"); print("\n".join(L))


# ---------------------------------------------------------------- k = 65 truth (local GPU, split_prep.py's code)
def truth65(sets, out=None, check=False):
    sys.path.insert(0, str(ROOT / "rankdomain")); os.chdir(ROOT)
    import numpy as np, filecmp, split_prep as sp
    for s in sets:
        d = out or f"data/hrnn/{sp.DIR[s]}"; os.makedirs(d, exist_ok=True); T = sp.table(s); X, Q, _ = sp.load_set(s); assert len(T) == len(X)
        ks = [65] + ([256] if check else [])
        for h in ("tune", "test"):
            R = sp.gt_pass(X, Q[h], {k: np.asarray(T[:, k - 1], np.float64) ** 2 for k in ks})
            for k in ks:
                f = f"{d}/rknn_gt_{h}_k{k}.bin"; assert not os.path.exists(f) or k == 256 and out, f"{f} exists"
                if k == 256: f = f"{d}/check_rknn_gt_{h}_k256.bin"
                sp.write_gt(f, len(Q[h]), *R[k])
                if k == 256:
                    ref = f"data/hrnn/{sp.DIR[s]}/rknn_gt_{h}_k256.bin"; sp.log(f"check {f} vs {ref}: {'equal' if filecmp.cmp(f, ref, shallow=False) else 'DIFFERENT'}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] == "gen": gen()
    elif a[0] == "merge": sys.exit(merge(a[1], a[2] if len(a) > 2 else None))
    elif a[0] == "k65": k65(a[1], a[2] if len(a) > 2 else "ft")
    elif a[0] == "truth65":
        o = a[a.index("--out") + 1] if "--out" in a else None
        truth65([x for x in a[1:] if not x.startswith("--") and x != o], o, "--check" in a)
    else: sys.exit(f"usage: {sys.argv[0]} [gen] | merge <group dir> [run dir] | k65 <group dir> [variant] | truth65 <set> [--out DIR] [--check]")
