# Shared readers for the table and fig_*.py scripts. Read-only on the raw job outputs
# results/<job>_<set>/out : arc_cpp_*.json (+ _pq.bin), hrnn_*_k*_hrnn_ef*_{p<i>,count}_theta*.log.
import re, json, math, pathlib
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
RES = ROOT / "results"
OUT = ROOT / "rankdomain" / "out"
SETS = ["sift", "gist", "t2i", "msong", "msmarco"]
TARGETS = [0.9, 0.95, 0.98, 0.99, 0.995]
HIMIN = {"gist": 0.965, "sift": 0.98, "t2i": 0.98, "msong": 0.98, "msmarco": 0.98}   # hi jobs time only cells from these targets up
LOG2E = math.log2(math.e)
NAN = float("nan")

NAME = re.compile(r"hrnn_.*_k(\d+)_hrnn_ef(\d+)_(p\d+|count|sentinel)_theta(\d+)\.log")
BLK = re.compile(r"\[4\] Search: nq=(\d+)\s+m=(\d+)[^\n]*\n(.*?)(?=\[4\] Search:|\Z)", re.S)
PQ = np.dtype([("ms", "<f4"), ("ndc", "<u4"), ("rec", "<f4"), ("ret", "<u4")])


def jobdir(job, s):
    return RES / f"{job}_{s}" / "out"


def tier_of(fam):
    return "list" if fam.startswith("sl") else "compact" if fam == "bf_pd" else "graph"


def best(pts, t, key=lambda p: p["ms"]):
    ok = [p for p in pts if p["recall"] >= t]
    return min(ok, key=key) if ok else None


# ---------------------------------------------------------------- arc
def load_arc(D):
    f = next(pathlib.Path(D).glob("arc_cpp_*.json"))
    js = json.load(open(f))
    fam = js["families"]
    cells = []
    for k, per in js["runs"].items():
        for key, mm in per.items():
            for g, o in mm.items():
                cells.append(dict(k=int(k), key=key, knob=g, fam=fam.get(key, "?"), tier=tier_of(fam.get(key, "?")),
                                  cfg=key.split(":", 2)[-1] + f" g{g}", recall=o["macro_recall"], ms=o["ms_mean"], ndc=o["ndc"], o=o))
    return dict(f=f, js=js, env=js["env"], cells=cells)


def arc_bytes(arc):
    """structure bytes per point beyond the raw vectors: graph tier, plus the pd edge / list tiers, code sizes"""
    m = arc["js"]["meta"]
    ix = next(n for n, v in m.items() if isinstance(v, dict) and "index_B_pt" in v)
    g = m[ix]["index_B_pt"] - 4 * arc["env"]["d"]
    cb = m.get("codes_B_pt", {})                 # keyed by the code family (DEC / CODE_NAME: c2m48; c2m in the early smoke runs)
    return dict(graph=g, pd=m.get("pd_B_pt", {}), code_packed=cb.get(m.get("DEC"), next(iter(cb.values()), None) if len(cb) == 1 else cb.get("c2m")), code_in_block=m.get("code_in_index_B_pt"),
                raw=4 * arc["env"]["d"], build_s=m[ix].get("build_s"))


def cell_bytes(arc, c, b=None):
    b = b or arc_bytes(arc)
    cfg = c["key"].split(":")[2] if c["key"].count(":") >= 2 else ""
    mt = re.match(r"(bf_pd\d+k\d+|sl_k\d+)", cfg)
    return b["graph"] + (b["pd"].get(mt[1], NAN) if mt else 0)


def truth_sizes(D, arc, k):
    """per-query |RkNN_k| from the truth file named in the arc log, or None if the file is not on this machine"""
    log = next(pathlib.Path(D).glob("arc_cpp_*.log")).read_text()
    m = re.search(r"inputs: .*? gt (\S+)", log)
    p = ROOT / m[1].replace("{k}", str(k)) if m else None
    if not p or not p.exists():
        return None
    with open(p, "rb") as fh:
        nq = np.frombuffer(fh.read(4), "<u4")[0]
        off = np.frombuffer(fh.read(4 * (nq + 1)), "<u4").astype(np.int64)
    return np.diff(off)


def pq_cell(arc, c):
    """per-query records (ms, ndc, rec, ret) of a timed cell; cells are stored in the order of js['selected']"""
    js = arc["js"]
    sel = js["selected"]
    nq = js["pq"]["nq"]
    idx = 0
    for kk, lst in sel.items():
        if kk == str(c["k"]):
            name = f"{c['key']}|{c['knob']}"
            if name not in lst:
                return None
            idx += lst.index(name)
            break
        idx += len(lst)
    else:
        return None
    f = arc["f"].with_name(arc["f"].stem + "_pq.bin")
    if not f.exists():
        return None
    return np.memmap(f, PQ, "r", offset=idx * nq * PQ.itemsize, shape=(nq,))


def quantiles(a, tsz=None):
    """Recall and precision quantiles p1, p5, p10, p50, fraction of queries with recall 1, macro precision.
    Recall over queries with a non-empty truth. Precision over queries with a non-empty returned set; needs the
    per-query truth size (tsz) because the record holds recall, not the hit count."""
    out = {}
    ok = a["rec"] >= 0
    r = np.asarray(a["rec"][ok], dtype=np.float64)
    for p in (1, 5, 10, 50):
        out[f"rec_p{p}"] = float(np.quantile(r, p / 100, method="lower"))
    out["rec_full"] = float(np.mean(r >= 1 - 1e-6))
    out["rec_macro"] = float(r.mean())
    if tsz is not None:
        ret = a["ret"].astype(np.float64)
        tp = np.where(ok, np.rint(np.where(ok, a["rec"], 0) * tsz), 0)
        pr = (tp / np.maximum(ret, 1))[ret > 0]
        for p in (1, 5, 10, 50):
            out[f"prec_p{p}"] = float(np.quantile(pr, p / 100, method="lower"))
        out["prec_macro"] = float(pr.mean())
        out["prec_full"] = float(np.mean(pr >= 1 - 1e-6))
        out["ret0"] = float(np.mean(ret == 0))
    return out


# ---------------------------------------------------------------- HRNN
def blocks(text):
    for nq, m, body in BLK.findall(text):
        g = lambda pat: float(re.search(pat + r"\s*=\s*([\d.]+)", body)[1]) if re.search(pat + r"\s*=\s*([\d.]+)", body) else NAN
        yield int(m), dict(macro=g("Macro Recall"), micro=g("Micro Recall"), avg=g("Avg results/query"), qps=g("QPS"), ndc=g("NDC/query"), lat=g(r"mean"))


def hrnn_variant(name):
    """(K, served) of an HRNN log. All logs read here are the plain K = 500 index; served-mode logs are not
    recognised by name."""
    return 500, False


def load_hrnn(D, drop_warmup=True):
    """timed cells of every p<i> log (the first block of a log is the warm-up and is dropped), each
    with the NDC/query of the same (k, ef, theta, m) from the count log."""
    cells, count = [], {}
    for f in sorted(pathlib.Path(D).glob("hrnn_*.log")):
        mt = NAME.match(f.name)
        if not mt:
            continue
        k, ef, tag, th = int(mt[1]), int(mt[2]), mt[3], int(mt[4])
        bl = list(blocks(f.read_text()))
        if tag == "count":
            for m, b in bl:
                count[(k, ef, th, m)] = b["ndc"]
        elif tag.startswith("p"):
            K, served = hrnn_variant(f.name)
            for i, (m, b) in enumerate(bl):
                if i == 0 and drop_warmup:
                    continue
                cells.append(dict(k=k, ef=ef, th=th, m=m, pas=int(tag[1:]), recall=b["macro"], micro=b["micro"], avg=b["avg"],
                                  ms=1000 / b["qps"], K=K, served=served, cfg=f"ef{ef}th{th}m{m}"))
    for c in cells:
        c["ndc"] = count.get((c["k"], c["ef"], c["th"], c["m"]), NAN)
    return cells


def hrnn_ref(cells, k, t, kmax=None):
    """HRNN reference cell: the smallest served K >= kmax that reaches t; fall back to the plain K = 500 index."""
    ck = [c for c in cells if c["k"] == k]
    if kmax:
        for K in sorted({c["K"] for c in ck if c["served"] and c["K"] >= kmax}):
            b = best([c for c in ck if c["served"] and c["K"] == K], t)
            if b:
                return b
    return best([c for c in ck if not c["served"]], t)


def read_hrnn_dump(path):
    """Per-query HRNN results from `hrnn_search --dump_results`: not implemented, returns None."""
    return None


# ---------------------------------------------------------------- curves
def pareto(pts):
    """lower-right envelope of (recall, ms): increasing ms must buy strictly more recall"""
    out, top = [], -1
    for p in sorted(pts, key=lambda p: (p["ms"], -p["recall"])):
        if p["recall"] > top:
            out.append(p)
            top = p["recall"]
    return out


def ms_at(pts, t):
    """ms at recall t, linear between neighbouring Pareto points; None above the best recall, first point's ms below the lowest"""
    f = pareto(pts)
    if not f or f[-1]["recall"] < t:
        return None
    for a, b in zip(f, f[1:]):
        if a["recall"] >= t:
            return a["ms"]
        if b["recall"] >= t:
            w = (t - a["recall"]) / (b["recall"] - a["recall"])
            return a["ms"] + w * (b["ms"] - a["ms"])
    return f[0]["ms"]


# ---------------------------------------------------------------- memory
def acct(K, v=0.5):
    """structure B/pt of HRNN at k_max = K: served 140 + 8K, plain 144 + 12K (links 132 + slot 4 + 8K + lists 4K + 8),
    Table 5 convention 140 + 4K, hypothetical 8-bit radii 140 + 5K, hypothetical radii at the bound 140 + 4K + K log2(e/v) / 8"""
    return dict(served=140 + 8 * K, plain=144 + 12 * K, table5=140 + 4 * K, bits8=140 + 5 * K,
                at_bound=140 + 4 * K + K * math.log2(math.e / v) / 8, bound=K * math.log2(math.e / v) / 8)


def bound(K, v):
    return K * math.log2(math.e / v) / 8


def lid(s, K=256, n=100000):
    """median per-point MLE LID at K = 256 from data/cache/rd_<s>_knn400.npy (SIFT 19.7, GIST 43.6); None if no table"""
    cache = OUT / "ag7_lid.json"
    c = json.load(open(cache)) if cache.exists() else {}
    if s in c:
        return c[s]
    p = ROOT / "data" / "cache" / f"rd_{s}_knn400.npy"
    if not p.exists():
        return None
    a = np.load(p, mmap_mode="r")
    idx = np.sort(np.random.default_rng(0).choice(a.shape[0], min(n, a.shape[0]), replace=False))
    r = np.asarray(a[idx], dtype=np.float64)
    r = r[r[:, 0] > 0]
    v = float(np.median(-1 / np.mean(np.log(r[:, :K - 1] / r[:, K - 1:K]), axis=1)))
    c[s] = v
    OUT.mkdir(exist_ok=True)
    json.dump(c, open(cache, "w"))
    return v
