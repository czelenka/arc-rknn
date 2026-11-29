# Comparability checks of one job's timings: are the arc's and HRNN's ms/q measured alike?
# Runs at the end of same_node_job.sh (out/check.txt) and locally on fetched results; with a second directory (a run of the
# same set on another node, e.g. results/final_<ds>/out) also the cross-node test. Exit code 1 if a test fails.
#   python rankdomain/check_timing.py results/<job>/out [results/final_<ds>/out]
# T1 inputs     both drivers read the same query and truth files (paths, nq, truth totals per k), checksums recorded
# T2 node       one host and CPU model, governor / boost / THP / NUMA balancing unchanged from start to end, load at start
# T3 placement  both drivers' memory on NUMA node 0 (>= 95 %), huge pages (>= 80 %), timed thread on CPU 0
# T4 repeat     spread of HRNN's passes and of the arc's rounds per cell (median < 3 %, p95 < 10 %); with 3+ rounds the arc's
#               spread over rounds 1.. (each cell keeps its fastest round), round 0's excess reported apart
# T5 warm-up    HRNN's first block per process (m=1, discarded) is no winner; which arc round is fastest
# T6 drift      HRNN sentinel after the arc vs its first pass (within 3 %); arc last round vs first
# T7 determin.  arc: rounds and counting pass give identical results per query, two recall implementations agree;
#               HRNN: counting pass recall equals the timed passes'
# T8 per-ndc    ms per distance computation of both drivers against the distance microbenchmark (lifted d+2 vs plain d)
# T9 timer      timer overhead per query against the fastest mean query time
# T10 x-node    HRNN cells timed in both directories: equal recall (same index and queries), time ratio; arc ms/ndc ratio
# T11 load      CPUs busy on the node besides the timed thread: quiet check at the start, during each HRNN process, each arc pass
#               (foreign load on a node lowered the timed core's clock and slowed the arc 1.5-2.3x)
import re, sys, csv, json, pathlib, statistics as st
OUT = pathlib.Path(sys.argv[1]); REF = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else None
BLOCK = re.compile(r"\[4\] Search: nq=(\d+)\s+m=(\d+).*?Macro Recall = ([\d.]+).*?Latency \(ms\): mean=([\d.]+).*?QPS = ([\d.]+)(?:\s+NDC/query = ([\d.]+))?", re.S)
NAME = re.compile(r"hrnn_.*_k(\d+)_hrnn_ef(\d+)_(p\d+|count|sentinel)_theta(\d+)\.log")
TIME = re.compile(r"hrnn_time_K(\d+)(_sentinel)?\.csv")
COUNT = re.compile(r"hrnn_count_K(\d+)\.csv")
fails = []


def say(ok, t, msg):
    tag = "PASS" if ok is True else "WARN" if ok is None else "FAIL"
    if ok is False: fails.append(t)
    print(f"{tag} {t}: {msg}")


def q(v, p):
    v = sorted(v); return v[min(len(v) - 1, int(p * len(v)))] if v else float("nan")


def hrnn_logs(D):
    """(K, k, ef, theta, tag) -> blocks (m, recall, ms, ndc) in file order, warm-up dropped; the log texts {name: text}; old layout only: the dropped
    first blocks of the timed logs (m, ms, fastest later block of that m). Tags: p1.. timed passes, sentinel, count (ndc set; counting half).
    Current layout: hrnn_time_K<K>[_sentinel].csv (one row per cell and pass, warm-up rows named in _warmup.txt), hrnn_count_K<K>.csv.
    Old layout (K = 0): one log per (k, ef, theta, pass), the first block of every p* and sentinel log is the warm-up."""
    H, T, F = {}, {}, []
    files = [(f, TIME.fullmatch(f.name)) for f in sorted(D.glob("hrnn_time_K*.csv"))]
    for f, mt in [x for x in files if x[1]]:
        warm = set(map(int, re.findall(r"\d+", re.search(r"warmup_cells (\S+)", f.with_name(f.stem + "_warmup.txt").read_text())[1])))
        T[f.stem + ".log"] = f.with_suffix(".log").read_text()
        for i, r in enumerate(csv.DictReader(open(f))):
            if i in warm: continue
            tag = "sentinel" if mt[2] else f"p{int(r['pass']) + 1}"
            H.setdefault((int(mt[1]), int(r["k"]), int(r["ef"]), int(r["theta"]), tag), []).append((int(r["m"]), float(r["macro_recall"]), float(r["ms_mean"]), None))
    if H:
        files = [(f, COUNT.fullmatch(f.name)) for f in sorted(D.glob("hrnn_count_K*.csv"))]
        for f, mc in [x for x in files if x[1]]:
            for r in csv.DictReader(open(f)):
                if r["count_mode"] == "1":
                    H.setdefault((int(mc[1]), int(r["k"]), int(r["ef"]), int(r["theta"]), "count"), []).append((int(r["m"]), float(r["macro_recall"]), 0.0, float(r["ndc"])))
        return H, T, F
    for f in D.glob("hrnn_*.log"):
        m = NAME.search(f.name)
        if not m: continue
        k, ef, tag, th = int(m[1]), int(m[2]), m[3], int(m[4])
        txt = f.read_text(); T[f.name] = txt
        bl = [(int(b[1]), float(b[2]), float(b[3]), float(b[5]) if b[5] else None) for b in BLOCK.findall(txt)]
        if tag != "count" and bl:
            if tag != "sentinel": F.append((bl[0][0], bl[0][2], min((b[2] for b in bl[1:] if b[0] == bl[0][0]), default=None)))
            bl = bl[1:]
        H[(0, k, ef, th, tag)] = bl
    return H, T, F


H, HT, WARM = hrnn_logs(OUT)
arcj = sorted(OUT.glob("arc_cpp_*.json")); A = json.load(open(arcj[0])) if arcj else None
alog = arcj[0].with_suffix(".log").read_text() if arcj else ""
man = {f.stem.split("_", 1)[1]: f.read_text() for f in OUT.glob("manifest_*.txt")}
timed = {key: v for key, v in H.items() if key[4].startswith("p")}
print(f"{OUT}: {len(timed)} HRNN timed series, arc json {'yes' if A else 'no'}, manifests {sorted(man)}")

# T1 inputs
if A and HT and "env" in A:
    qa = re.search(r"inputs: base (\S+) query (\S+) gt (\S+)", alog)
    qh = {p for t in HT.values() for p in re.findall(r"\[1\] Loading queries (\S+)", t)}
    gh = {(int(re.search(r"_k(\d+)\.bin", p)[1]), p, int(n), int(tot)) for t in HT.values() for p, n, tot in re.findall(r"\[2\] Loading RkNN GT (\S+)\s+nq=(\d+)\s+total=(\d+)", t)}
    same_q = qa and qh == {qa[2]}
    tot_ok = all(tot == int(A["env"]["truth"][str(k)]["total"]) and path == qa[3].replace("{k}", str(k)) and nq == A["env"]["nq"]
                 for k, path, nq, tot in gh) if qa else False
    say(bool(same_q and tot_ok and (OUT / "inputs.md5").exists()), "T1 inputs",
        f"query {qa[2] if qa else '?'} (HRNN {sorted(qh)}); truth per k: " + ", ".join(f"k={k} total {t} nq {n}" for k, _, n, t in sorted(gh))
        + f" vs arc {[int(A['env']['truth'][str(k)]['total']) for k, *_ in sorted(gh)]}; inputs.md5 {'present' if (OUT / 'inputs.md5').exists() else 'missing'}")
else:
    say(None, "T1 inputs", "needs HRNN logs and the arc json in one directory")

# T2 node
if man:
    hosts = {re.search(r"host (\S+)", t)[1] for t in man.values()}
    keys = ["scaling_governor", "cpufreq/boost", "transparent_hugepage/enabled", "transparent_hugepage/defrag", "numa_balancing"]
    vals = {kk: {re.search(re.escape(kk) + r": (.*)", t)[1] for t in man.values() if re.search(re.escape(kk) + r": (.*)", t)} for kk in keys}
    load = float(re.search(r"loadavg (\S+)", man.get("start", "loadavg nan"))[1])
    say(len(hosts) == 1 and all(len(v) <= 1 for v in vals.values()), "T2 node",
        f"host {hosts}; " + "; ".join(f"{kk.split('/')[-1]} {sorted(v)}" for kk, v in vals.items()) + f"; load at start {load}")
    if load > 2: say(None, "T2 load", f"1-min load {load} at start: other processes on the node")
else:
    say(None, "T2 node", "no manifests (job before 2026-10-07)")

# T3 placement
def numa_share(txt):
    out = []
    for line in re.findall(r"\[numa\] .*? GB per node:(.*)", txt):
        g = [float(x) for x in re.findall(r"N\d+=([\d.]+)", line)]
        if sum(g) > 0.5: out.append(g[0] / sum(g))
    return out
def thp_share(txt):
    r = [int(x) for x in re.findall(r"\[thp\] .*? Rss:\s+(\d+) kB", txt)]; h = [int(x) for x in re.findall(r"\[thp\] .*? AnonHugePages:\s+(\d+) kB", txt)]
    return [b / a for a, b in zip(r, h) if a]
nh = [s for t in HT.values() for s in numa_share(t)]; na = numa_share(alog)
th_h = [s for t in HT.values() for s in thp_share(t)]; th_a = thp_share(alog)
pinned = "timed thread pinned to CPU 0" in alog; hp = "physcpubind: 0" in man.get("hrnn", man.get("start", "")) or not man
say(bool((not nh or min(nh) >= 0.95) and (not na or min(na) >= 0.95) and (not th_h or min(th_h) >= 0.8) and (not th_a or min(th_a) >= 0.8) and (pinned or not A) and hp),
    "T3 placement", f"node-0 share HRNN min {min(nh, default=float('nan')):.3f}, arc min {min(na, default=float('nan')):.3f}; huge pages HRNN min "
    f"{min(th_h, default=float('nan')):.3f}, arc min {min(th_a, default=float('nan')):.3f}; arc pinned {pinned}; HRNN physcpubind 0 {hp}")

# T4 repeatability (HRNN: warm-up cells are dropped by hrnn_logs)
cells, rcl = {}, {}
for (K, k, ef, th, tag), bl in timed.items():
    for m, r, ms, _ in bl:
        cells.setdefault((K, k, ef, th, m), []).append(ms); rcl.setdefault((K, k, ef, th, m), r)
hs = [max(v) / min(v) - 1 for v in cells.values() if len(v) > 1]
R = [o["rounds_ms"] for per in (A or {}).get("runs", {}).values() for mm in per.values() for o in mm.values() if len(o.get("rounds_ms", [])) > 1]
as_ = [max(r[1:]) / min(r[1:]) - 1 if len(r) > 2 else max(r) / min(r) - 1 for r in R]
r0 = [r[0] / min(r[1:]) - 1 for r in R]
ok4 = all(st.median(v) < 0.03 and q(v, 0.95) < 0.10 for v in (hs, as_) if v)
say(ok4 if (hs or as_) else None, "T4 repeat", f"HRNN pass spread median {st.median(hs) if hs else float('nan'):.4f} p95 {q(hs, 0.95):.4f} ({len(hs)} cells); "
    f"arc round spread median {st.median(as_) if as_ else float('nan'):.4f} p95 {q(as_, 0.95):.4f} ({len(as_)} cells); round 0 above the best later "
    f"round: median {st.median(r0) if r0 else float('nan'):+.4f}")

# T5 warm-up
first = WARM   # old layout only: the new driver's warm-up is the first selected cell once more, not m = 1
best_round = {}
for per in (A or {}).get("runs", {}).values():
    for mm in per.values():
        for o in mm.values():
            if o.get("rounds_ms"): i = min(range(len(o["rounds_ms"])), key=lambda j: o["rounds_ms"][j]); best_round[i] = best_round.get(i, 0) + 1
say(all(m == 1 for m, _, _ in first) or not first, "T5 warm-up", f"HRNN first blocks: m values {sorted({m for m, _, _ in first})} (1 = discarded warm-up); "
    f"arc fastest round histogram {dict(sorted(best_round.items()))}")

# T6 drift
dr = []
for (K, k, ef, th, tag), bl in H.items():
    if tag != "sentinel": continue
    p1 = {m: ms for m, r, ms, _ in H.get((K, k, ef, th, "p1"), [])}
    dr += [ms / p1[m] - 1 for m, r, ms, _ in bl if m in p1]
ad = [o["rounds_ms"][-1] / o["rounds_ms"][0] - 1 for per in (A or {}).get("runs", {}).values() for mm in per.values() for o in mm.values()
      if len(o.get("rounds_ms", [])) > 1]
say((all(abs(x) < 0.03 for x in dr) if dr else None), "T6 drift", f"HRNN sentinel vs first pass {[round(x, 4) for x in dr]}; "
    f"arc last vs first round median {st.median(ad) if ad else float('nan'):+.4f}")

# T7 determinism and recall implementations
if A:
    bad = [(k, key, g) for k, per in A["runs"].items() for key, mm in per.items() for g, o in mm.items()
           if o.get("det_mismatch", 0) or o.get("cnt_mismatch", 0) or o.get("recall_ok", 1) != 1]
    n = sum(len(mm) for per in A["runs"].values() for mm in per.values())
    say(not bad, "T7 arc determinism", f"{n} timed cells, {len(bad)} with differing results between rounds / counting pass or recall implementations {bad[:3]}")
def same_half(K):   # counting and timed pass read the same query file (QSPLIT=both: tuning half vs test half; old layout: always)
    c = sorted(OUT.glob(f"hrnn_count_K{K}_k*.log")); qp = lambda f: re.search(r"\[1\] Loading queries (\S+)", f.read_text())[1]
    return K == 0 or bool(c) and qp(c[0]) == qp(OUT / f"hrnn_time_K{K}.log")
rt = {}
for (K, k, ef, th, tag), bl in H.items():
    for m, r, _, _ in bl if tag != "count" else []: rt.setdefault((K, k, ef, th, m), []).append(r)
hb = [c for c, v in rt.items() if max(v) - min(v) > 1e-9]   # timed passes and sentinel of one cell
nc = {True: 0, False: 0}
for (K, k, ef, th, tag), bl in H.items():
    for m, r, _, _ in bl if tag == "count" else []:
        c = (K, k, ef, th, m)
        if c in rt: nc[same_half(K)] += 1; hb += [c] if same_half(K) and abs(r - rt[c][0]) > 1e-9 else []
if timed: say(not hb, "T7 HRNN determinism", f"recall of {len(rt)} timed cells (passes, sentinel) differs between passes or from the counting pass in {len(hb)} cells {hb[:3]}; "
              f"counting pass compared in {nc[True]} cells, {nc[False]} more counted on the other query half (not comparable)")

# T8 per-ndc cost (HRNN: timed blocks with the counting pass's ndc at the same setting; arc: timed cells)
hn = []
for (K, k, ef, th, tag), bl in timed.items():
    nd = {m: x for m, r, ms, x in H.get((K, k, ef, th, "count"), []) if x}
    hn += [ms / nd[m] * 1e6 for m, r, ms, _ in bl if m in nd]
an = [o["ms_mean"] / o["ndc"] * 1e6 for per in (A or {}).get("runs", {}).values() for mm in per.values() for o in mm.values() if o.get("ndc")]
if hn and an and "env" in A:
    ratio = st.median(an) / st.median(hn); dn = A["env"]["dist_ns"]
    exp = dn["lifted_cold"] / dn["plain_cold"]
    say(True if 0.8 <= ratio <= 1.5 else None, "T8 per-ndc", f"ns per distance computation (incl. search overhead): arc median {st.median(an):.0f}, HRNN median "
        f"{st.median(hn):.0f}, ratio {ratio:.3f}; microbenchmark lifted/plain hot {dn['lifted_hot'] / dn['plain_hot']:.3f} cold {exp:.3f} "
        f"(lifted {dn['lifted_cold']:.1f} ns, plain {dn['plain_cold']:.1f} ns cold)")
else:
    say(None, "T8 per-ndc", "needs HRNN counting logs and arc counts")

# T9 timer overhead
if A and A.get("env"):
    tmin = min(o["ms_mean"] for per in A["runs"].values() for mm in per.values() for o in mm.values())
    share = A["env"]["timer_pair_ns"] / (tmin * 1e6)
    say(share < 0.002, "T9 timer", f"timer pair {A['env']['timer_pair_ns']:.1f} ns = {share:.5f} of the fastest mean query ({tmin:.4f} ms)")

# T11 node load
nl = (OUT / "node_load.txt").read_text() if (OUT / "node_load.txt").exists() else ""
qs = re.findall(r"quiet check \d+: ([\d.]+)", nl)
hl = [float(x) - 1 for x in re.findall(r"^hrnn (?:p\d+|K=\d+) .* busy ([\d.]+) CPUs", nl, re.M)]
af = [f for per in (A or {}).get("runs", {}).values() for mm in per.values() for o in mm.values() for f in o.get("rounds_foreign_cpus", [])]
if qs or hl or af:
    ok11 = (not qs or float(qs[-1]) < 0.5) and (not hl or (st.median(hl) < 0.5 and max(hl) < 1.5)) and (not af or (st.median(af) < 0.5 and q(af, 0.95) < 1))
    say(ok11, "T11 node load", f"quiet check {qs[-1] if qs else '-'} busy CPUs after {len(qs)} tries; HRNN processes: foreign CPUs median "
        f"{st.median(hl) if hl else float('nan'):.2f} max {max(hl, default=float('nan')):.2f}; arc passes: median {st.median(af) if af else float('nan'):.2f} "
        f"p95 {q(af, 0.95):.2f} max {max(af, default=float('nan')):.2f}")
else:
    say(None, "T11 node load", "no load records (job before 2026-10-08)")

# T10 cross-node
if REF:
    HR, _, _ = hrnn_logs(REF)
    ref = {}
    for (K, k, ef, th, tag), bl in HR.items():
        if not tag.startswith("p"): continue
        for m, r, ms, _ in bl: ref.setdefault((K, k, ef, th, m), []).append((r, ms))
    rr, rec = [], []
    for c, v in cells.items():
        if c in ref:
            rr.append(min(v) / min(ms for _, ms in ref[c]))
            rec.append(abs(rcl[c] - ref[c][0][0]))
    xa = []
    RA = sorted(REF.glob("arc_cpp_*.json"))
    if A and RA:
        B = json.load(open(RA[0]))["runs"]
        for k, per in A["runs"].items():
            for key, mm in per.items():
                for g, o in mm.items():
                    b = B.get(k, {}).get(key, {}).get(g)
                    if b and b.get("ndc") and o.get("ndc"): xa.append((o["ms_mean"] / o["ndc"]) / (b["ms_mean"] / b["ndc"]))
    disp = A and A.get("env", {}).get("d", 16) % 16 and A["env"]["d"] % 4 == 0   # HRNN's L2 kernel changed for these d (VENDORED.txt)
    if rr:
        say((abs(st.median(rr) - 1) < 0.05 and max(rec) < 1e-9) or (None if disp else False), "T10 cross-node" + (" (HRNN kernel changed for this d)" if disp else ""), f"{len(rr)} HRNN cells: time this/ref median {st.median(rr):.3f} range "
            f"{min(rr):.3f}-{max(rr):.3f}, max recall difference {max(rec):.2e}; arc cells with equal key {len(xa)}: ms/ndc ratio median "
            f"{st.median(xa) if xa else float('nan'):.3f}")
    else:
        say(None, "T10 cross-node", "no HRNN cell in both directories")
print("FAILED: " + ", ".join(fails) if fails else "all checks passed (WARN = not decidable or informational)")
sys.exit(1 if fails else 0)
