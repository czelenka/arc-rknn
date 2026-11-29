# CPU-only build from HRNN's NN-descent graph: the index built without a GPU. HRNN's build keeps its NN-descent kNN graph in the index
# file (hrnn.h saveIndex: every level-0 record holds the KNNG slot [u16 count (in a u32) | K x (u32 internal id, f32 d^2)],
# ascending, self excluded; the label (size_t) at label_offset_ maps internal ids to base rows). This script reads those lists
# and builds code and edges from them with the unchanged recipes, all on the CPU:
#   extract  --idx F --tag T --base B      kNN lists in base-row order, d recomputed in float64 from B and re-sorted ->
#                                          data/cache/rd_<T>_knnI256.i32, rd_<T>_knnD2_256.f32 (pd_lists.py cache format),
#                                          data/cache/<T>_knn256_f64.npy (codepack.py table format)
#   radii    --tag T --exact E             per k: mean / quantiles of r_nd / r_ex - 1, fraction of exact radii, list recall
#   code     --tag T [--work W --exact E --ds D] [--ref R]
#                                          codepack.py <T> c2m48 --pack (CLI unchanged, CUDA hidden -> torch on the CPU) ->
#                                          data/cache/code_<T>.npz; with --work: the same CLI in the work tree W on the exact
#                                          table E under the name D (exact path), outputs W/data/cache/code_<D>.npz;
#                                          --ref: byte comparison of the index rows (c2m48_blk_P1_KH64_drop) with R;
#                                          --codepack F: another copy of the CLI (with its codec.py beside it)
#   heldout  --tag T --exact E --ref R --base B --query Q
#                                          code_heldout.py's measure on the CPU (truth float64 d^2 <= r_k^2 from E; member
#                                          float32 d^2 <= r_hat^2): arms col (r_k (1 + 1e-6)), col_nd (r_nd (1 + 1e-6)),
#                                          code_ex (index rows of R), code_nd (index rows of code_<T>.npz), nine k
#   edges    --tag T --exact_edges P       pd_lists.py <T> 100 c64 (from the extract cache, CPU) -> data/cache/rd_<T>_pdc100_W64,
#                                          overlap with the exact CSR P (.off / .i32)
#   sim      --tag T --ref R --base B --query Q [--gt G] [--exact E] [--nq N]
#                                          simulator (sim_graph.py + sim_search.py, compact tier, k_pd 100, W 64, arc graph
#                                          k_ref 100, M 16) on two sets in a work tree: <T>_ex (code R, exact edges) and <T>
#                                          (nd code and edges); truth from G (rknn_gt_..._k{k}.bin) or brute force from E
# Every stage writes <out>/a13_<T>_<stage>.json with wall and CPU seconds (self + children; children are 0 on Windows).
# Fixed configuration: code c2m48, K_H 64, P1, knot drop; edges k_pd 100, W 64; arc graph k_ref 100, M 16.
import sys, os, json, time, shutil, subprocess, argparse, numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
KS = [8, 10, 16, 32, 50, 100, 150, 200, 256]
K = 256
CODE, VARIANT, SIM_CODE = "c2m48", "P1_KH64_drop", "c2m48:64:drop"
KPD, W, KREF, M = 100, 64, 100, 16
T0 = time.time()


def log(s): print(f"[{time.time() - T0:6.0f}s] {s}", flush=True)


def cpu(): t = os.times(); return t.user + t.system + t.children_user + t.children_system


def fbin(path):
    h = np.fromfile(path, np.uint32, 2); return np.memmap(path, np.float32, "r", 8, (int(h[0]), int(h[1])))


def table(path):
    """exact k-distance table (n, 256) float64: .npy (codepack format) or rd_<ds>_knnD2_256.f32 (squared, float32)."""
    if path.endswith(".npy"):   # 257 / 400-column tables (r_k in column k-1) are cut to the first 256 columns
        T = np.load(path, mmap_mode="r"); return T[:, :K] if T.shape[1] > K else T
    D2 = np.fromfile(path, np.float32).reshape(-1, K); return np.sqrt(D2.astype(np.float64))


def save(out, tag, stage, res, t, c):
    res.update(stage=stage, tag=tag, wall_s=round(time.time() - t, 1), cpu_s=round(cpu() - c, 1), host=os.uname().nodename if hasattr(os, "uname") else os.environ.get("COMPUTERNAME"),
               threads=int(os.environ.get("THREADS", "0")) or os.cpu_count(), date=time.strftime("%Y-%m-%d %H:%M:%S"))
    os.makedirs(out, exist_ok=True); f = f"{out}/a13_{tag}_{stage}.json"; json.dump(res, open(f, "w"), indent=1); log(f"-> {f} (wall {res['wall_s']} s, cpu {res['cpu_s']} s)")


def run(cmd, logf, cwd=REPO, env=None):
    e = dict(os.environ, CUDA_VISIBLE_DEVICES="-1", PYTHONUNBUFFERED="1", **(env or {}))   # "-1": an empty value does not hide the GPU on Windows
    with open(logf, "w") as f: rc = subprocess.run(cmd, cwd=cwd, env=e, stdout=f, stderr=subprocess.STDOUT).returncode
    if rc: print(open(logf).read()[-3000:]); sys.exit(f"failed ({rc}): {' '.join(cmd)}")


def link(src, dst):
    """symlink (cluster), else hard link (same volume), else copy (local Windows smoke)."""
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.lexists(dst): os.remove(dst)
    for f in (os.symlink, os.link, shutil.copyfile):
        try: f(os.path.abspath(src), dst); return
        except OSError: pass


# ---------------------------------------------------------------------------------------------------------------- extract
HDR = [("magic", "<u4"), ("offsetLevel0", "<u8"), ("max_elements", "<u8"), ("n", "<u8"), ("size_data_per_element", "<u8"), ("label_offset", "<u8"),
       ("offsetData", "<u8"), ("maxlevel", "<i4"), ("enterpoint", "<u4"), ("maxM", "<u8"), ("maxM0", "<u8"), ("M", "<u8"), ("mult", "<f8"),
       ("ef_construction", "<u8"), ("K_knng", "<u8"), ("size_knng_slot", "<u8"), ("offsetKNNG", "<u8"), ("knng_built", "u1"), ("rknng_built", "u1")]


def read_hrnn(idx):
    """header dict, KNNG count (n,), internal ids (n, K_knng) u32, d^2 (n, K_knng) f32, labels (n,) in internal order."""
    h = np.fromfile(idx, np.dtype(HDR), 1)[0]; H = {k: h[k].item() for k, _ in HDR}
    assert H["magic"] == 0x4E4E5248 and H["knng_built"] == 1 and H["K_knng"] > 0, H
    n, S, Kk, o = H["n"], H["size_data_per_element"], H["K_knng"], H["offsetKNNG"]
    rec = np.memmap(idx, np.uint8, "r", np.dtype(HDR).itemsize, (n, S))
    cnt = np.ascontiguousarray(rec[:, o:o + 2]).view(np.uint16).ravel().astype(np.int64)
    ent = np.ascontiguousarray(rec[:, o + 4:o + 4 + 8 * Kk]).view(np.dtype([("id", "<u4"), ("d2", "<f4")])).reshape(n, Kk)
    lab = np.ascontiguousarray(rec[:, H["label_offset"]:H["label_offset"] + 8]).view(np.uint64).ravel().astype(np.int64)
    return H, cnt, ent["id"].copy(), ent["d2"].copy(), lab, rec


def extract(a):
    t, c = time.time(), cpu(); import torch
    if a.threads: torch.set_num_threads(a.threads)
    H, cnt, iid, d2, lab, rec = read_hrnn(a.idx); n, Kk = len(cnt), H["K_knng"]
    X = fbin(a.base); assert X.shape[0] == n, (X.shape, n)
    assert np.array_equal(np.sort(lab), np.arange(n)), "labels are not a permutation of 0..n-1"
    o = H["offsetData"]; chk = np.random.default_rng(0).choice(n, 1000, replace=False)   # parse check: the stored vectors are the base rows of their labels
    vec_ok = bool(all(np.array_equal(np.frombuffer(rec[i, o:o + 4 * X.shape[1]].tobytes(), np.float32), X[lab[i]]) for i in chk))
    assert vec_ok, "stored vectors differ from the base rows of their labels"
    row = np.empty(n, np.int64); row[lab] = np.arange(n)                  # base row -> internal id
    short = int((cnt < K).sum()); assert Kk >= K, f"index K_knng {Kk} < {K}"
    ids = lab[iid[row, :K].astype(np.int64)]; dd = d2[row, :K].astype(np.float64); cn = cnt[row]
    for r in np.flatnonzero(cn < K):                                     # rows with fewer than K entries: repeat the last one
        m = max(int(cn[r]), 1); ids[r, m:] = ids[r, m - 1]; dd[r, m:] = dd[r, m - 1]
    log(f"{a.idx}: n={n} K_knng={Kk} M={H['M']} efc={H['ef_construction']}; rows with < {K} entries: {short}; vectors match labels; ids mapped [{time.time() - t:.0f}s]")
    D = np.empty((n, K), np.float64); Xt = torch.from_numpy(np.ascontiguousarray(X))
    selfhit = 0; B = 4096 if X.shape[1] <= 128 else max(256, 4096 * 128 // X.shape[1])   # rows per chunk, about 1 GB per float64 copy at any d
    for s in range(0, n, B):                                              # float64 distances to the listed neighbours
        e = min(s + B, n); xi = Xt[s:e].double(); y = Xt[torch.from_numpy(ids[s:e].ravel())].double().view(e - s, K, -1)
        D[s:e] = torch.sqrt(((y - xi[:, None, :]) ** 2).sum(-1)).numpy(); selfhit += int((ids[s:e] == np.arange(s, e)[:, None]).sum())
    rel = np.abs(D ** 2 - dd) / np.maximum(D ** 2, 1e-12)
    o2 = np.argsort(D, axis=1, kind="stable"); resorted = int((o2 != np.arange(K)[None]).any(1).sum())
    D = np.take_along_axis(D, o2, 1); ids = np.take_along_axis(ids, o2, 1)
    dup = int((np.diff(np.sort(ids, 1), axis=1) == 0).any(1).sum())
    os.makedirs("data/cache", exist_ok=True); f = f"data/cache/rd_{a.tag}"
    ids.astype(np.int32).tofile(f + "_knnI256.i32"); (D ** 2).astype(np.float32).tofile(f + "_knnD2_256.f32"); np.save(f"data/cache/{a.tag}_knn256_f64.npy", D)
    res = dict(idx=a.idx, base=a.base, header={k: H[k] for k in ("n", "K_knng", "M", "maxM0", "ef_construction", "size_data_per_element")}, rows_short=short,
               rows_with_duplicate_ids=dup, self_in_list=selfhit, rows_resorted_by_float64=resorted, max_rel_dev_d2_hrnn_vs_float64=float(rel.max()),
               files=[f + "_knnI256.i32", f + "_knnD2_256.f32", f"data/cache/{a.tag}_knn256_f64.npy"])
    log(f"short {short}, duplicate-id rows {dup}, self entries {selfhit}, resorted rows {resorted}, max rel dev of HRNN's f32 d^2 {rel.max():.2e}")
    save(a.out, a.tag, "extract", res, t, c)


# ---------------------------------------------------------------------------------------------------------------- radii
def radii(a):
    t, c = time.time(), cpu()
    Tx = table(a.exact); Tn = np.load(f"data/cache/{a.tag}_knn256_f64.npy", mmap_mode="r"); n = len(Tn); assert Tx.shape == Tn.shape, (Tx.shape, Tn.shape)
    res = dict(exact=a.exact, n=n, tol_exact=a.tol, per_k={})
    allexact = np.ones(n, bool); below = 0
    for k in sorted(set(KS) | {1, 2, 4, 64, 128}):
        x = np.asarray(Tx[:, k - 1], np.float64); y = np.asarray(Tn[:, k - 1], np.float64); pos = x > 0
        r = y[pos] / x[pos] - 1; ex = np.where(pos, np.abs(y - x) <= a.tol * x, y == 0); allexact &= ex
        lo = int((y < x * (1 - a.tol)).sum()); below += lo
        rec = np.zeros(n)                                                  # list recall: listed entries within the exact r_k
        for s in range(0, n, 1 << 16): rec[s:s + (1 << 16)] = (np.asarray(Tn[s:s + (1 << 16), :k]) <= np.asarray(Tx[s:s + (1 << 16), k - 1:k]) * (1 + a.tol)).sum(1) / k
        res["per_k"][str(k)] = dict(mean_rel_err=float(r.mean()), median_rel_err=float(np.median(r)), p90=float(np.percentile(r, 90)), p99=float(np.percentile(r, 99)),
                                    max_rel_err=float(r.max()), frac_exact=float(ex.mean()), rows_below_exact=lo, rows_zero_exact=int((~pos).sum()),
                                    list_recall=float(rec.mean()), frac_list_complete=float((rec >= 1).mean()))
        log(f"k={k}: rel err mean {r.mean():.2e} median {np.median(r):.2e} p99 {np.percentile(r, 99):.2e} max {r.max():.2e}; exact radii {ex.mean():.4f}; list recall {rec.mean():.4f}; below exact {lo}")
    res["frac_rows_all_measured_k_exact"] = float(allexact.mean()); res["rows_below_exact_total"] = below
    save(a.out, a.tag, "radii", res, t, c)


# ---------------------------------------------------------------------------------------------------------------- code
def compare_code(f, ref):
    z, r = np.load(f), np.load(ref); key = f"{CODE}_blk_{VARIANT}"
    A, B = z[key], r[key]; res = dict(file=f, ref=ref, key=key, shape=list(A.shape), ref_shape=list(B.shape))
    if A.shape == B.shape:
        res.update(bytes_equal=bool(np.array_equal(A, B)), rows_differ=int((A != B).any(1).sum()), cls_differ=int((z["cls"] != r["cls"]).sum()),
                   hi_rows_differ=int((z[CODE + "_hi"] != r[CODE + "_hi"]).any(1).sum()), cen_equal=bool(np.array_equal(z["cen"], r["cen"])),
                   lo_w_equal=bool(np.array_equal(z[f"{CODE}_lo_{VARIANT}"], r[f"{CODE}_lo_{VARIANT}"]) and np.array_equal(z[f"{CODE}_w_{VARIANT}"], r[f"{CODE}_w_{VARIANT}"])))
    log(f"compare {f} vs {ref}: {res}")
    return res


def code(a):
    t, c = time.time(), cpu()
    if a.work:                                                             # exact path: the CLI in a work tree on the exact table
        ds, cwd = a.ds, a.work; tf = f"{cwd}/data/cache/{ds}_knn256_f64.npy"
        if a.exact.endswith(".npy"): link(a.exact, tf)
        else: os.makedirs(os.path.dirname(tf), exist_ok=True); np.save(tf, table(a.exact))
    else: ds, cwd = a.tag, REPO
    outf = f"{cwd}/data/cache/code_{ds}.npz"
    if os.path.exists(outf) and not a.keep: os.remove(outf)
    logf = f"{a.out}/codepack_{a.tag}{'_exact' if a.work else ''}.log"; os.makedirs(a.out, exist_ok=True)
    run([PY, os.path.abspath(a.codepack), ds, CODE, "--pack"], logf, cwd=cwd, env={"OMP_NUM_THREADS": str(a.threads or os.cpu_count())})
    cuda = subprocess.run([PY, "-c", "import torch; print(torch.cuda.is_available())"], env=dict(os.environ, CUDA_VISIBLE_DEVICES="-1"), capture_output=True, text=True).stdout.strip()
    assert cuda == "False", f"the encoder's subprocess sees a GPU ({cuda})"
    z = np.load(outf); res = dict(path="exact" if a.work else "nd", ds=ds, file=outf, log=logf, device="cpu (CUDA_VISIBLE_DEVICES=-1, torch.cuda.is_available() False)",
                                  row_bytes=int(z[f"{CODE}_blk_{VARIANT}"].shape[1]), bits_entropy=float(z[CODE + "_bits"]), knots=z[CODE + "_ks"].tolist(),
                                  **{k: int(z[f"{CODE}_hic_d64_{k}"]) for k in ("rows_reencoded", "rows_raised")},
                                  head64_cliprows=int(z[f"{CODE}_head64_cliprows"]), check=next((json.loads(l.split("check:", 1)[1]) for l in open(logf) if "  check:" in l), None))
    if a.ref: res["compare"] = compare_code(outf, a.ref)
    save(a.out, a.tag, "code_exact" if a.work else "code", res, t, c)


# ---------------------------------------------------------------------------------------------------------------- heldout
def heldout(a):
    t, c = time.time(), cpu(); import torch
    sys.path.insert(0, f"{REPO}/rankdomain"); from codepack import code_from_rows
    if a.threads: torch.set_num_threads(a.threads)
    Tx = table(a.exact); Tn = np.load(f"data/cache/{a.tag}_knn256_f64.npy", mmap_mode="r"); n = len(Tn)
    X = fbin(a.base); Q = np.ascontiguousarray(fbin(a.query)[:a.nq] if a.nq else fbin(a.query)); nq = len(Q); assert len(X) == n
    zx, zn = np.load(a.ref), np.load(f"data/cache/code_{a.tag}.npz"); cx, cn = code_from_rows(zx, CODE, VARIANT), code_from_rows(zn, CODE, VARIANT)
    names = ["col", "col_nd", "code_ex", "code_nd"]; idx = np.arange(n)
    R2 = torch.from_numpy(np.stack([np.asarray(Tx[:, k - 1], np.float64) ** 2 for k in KS]))
    RH = torch.from_numpy(np.stack([np.stack([np.asarray(Tx[:, k - 1], np.float64) * (1 + 1e-6), np.asarray(Tn[:, k - 1], np.float64) * (1 + 1e-6),
                                              cx.hi(idx, k), cn.hi(idx, k)]) for k in KS]) ** 2)          # (k, arm, n)
    log(f"heldout {a.tag}: n={n} nq={nq} ({a.query}); radii ready")
    tp = np.zeros((len(names), len(KS), nq), np.int64); ret = np.zeros_like(tp); tr = np.zeros((len(KS), nq), np.int64)
    Qd = torch.from_numpy(Q).double(); qn = (Qd * Qd).sum(1); QC, BC = 256, 65536
    with torch.no_grad():
        for b in range(0, n, BC):
            e = min(b + BC, n); Xc = torch.from_numpy(np.ascontiguousarray(X[b:e])).double(); xn = (Xc * Xc).sum(1)
            for qa in range(0, nq, QC):
                qb = min(qa + QC, nq)
                d2 = (qn[qa:qb, None] - 2.0 * (Qd[qa:qb] @ Xc.T) + xn[None, :]).clamp_(min=0); d2f = d2.float().double()
                for ki in range(len(KS)):
                    tt = d2 <= R2[ki, b:e][None]; tr[ki, qa:qb] += tt.sum(1).numpy()
                    for ai in range(len(names)):
                        p = d2f <= RH[ki, ai, b:e][None]; tp[ai, ki, qa:qb] += (p & tt).sum(1).numpy(); ret[ai, ki, qa:qb] += p.sum(1).numpy()
            if b // BC % 4 == 0: log(f"  base {e}/{n}")
    assert not torch.cuda.is_initialized()
    res = dict(exact=a.exact, ref=a.ref, code=f"data/cache/code_{a.tag}.npz", variant=f"{CODE}_{VARIANT}", query=a.query, nq=nq, n=n, ks=KS, arms=names,
               truth="float64 d^2 <= r_k^2, r_k exact", membership="float32(d^2) <= r_hat^2 (arc_search member)", results={})
    for ai, nm in enumerate(names):
        res["results"][nm] = {}
        for ki, k in enumerate(KS):
            T_, R_, P_ = tr[ki].astype(float), ret[ai, ki].astype(float), tp[ai, ki].astype(float); ht, hr = T_ > 0, R_ > 0
            res["results"][nm][str(k)] = dict(recall_micro=float(P_.sum() / T_.sum()), precision_micro=float(P_.sum() / R_.sum()) if R_.sum() else None,
                                              recall_macro=float((P_[ht] / T_[ht]).mean()), precision_macro=float((P_[hr] / R_[hr]).mean()),
                                              fp_per_query=float((R_ - P_).mean()), fn_per_query=float((T_ - P_).mean()), truth_mean=float(T_.mean()))
    for k in KS:
        log(f"k={k:3d} truth/q {res['results']['col'][str(k)]['truth_mean']:7.1f} | " + " | ".join(
            f"{nm} P {res['results'][nm][str(k)]['precision_micro']:.4f} R {res['results'][nm][str(k)]['recall_micro']:.4f}" for nm in names))
    save(a.out, a.tag, "heldout", res, t, c)


# ---------------------------------------------------------------------------------------------------------------- edges
def edges(a):
    t, c = time.time(), cpu()
    run([PY, f"{REPO}/rankdomain/pd_lists.py", a.tag, str(KPD), f"c{W}"], f"{a.out}/pd_lists_{a.tag}.log", env={"OMP_NUM_THREADS": str(a.threads or os.cpu_count())})
    wall_pd, cpu_pd = time.time() - t, cpu() - c
    f = f"data/cache/rd_{a.tag}_pdc{KPD}_W{W}"
    on, inn = np.fromfile(f + ".off", np.int64), np.fromfile(f + ".i32", np.int32); ox, ix = np.fromfile(a.exact_edges + ".off", np.int64), np.fromfile(a.exact_edges + ".i32", np.int32)
    n = len(on) - 1; assert len(ox) - 1 == n; cn_, cx_ = np.diff(on), np.diff(ox)
    kn = np.repeat(np.arange(n, dtype=np.int64), cn_) * n + inn; kx = np.repeat(np.arange(n, dtype=np.int64), cx_) * n + ix
    common = np.isin(kx, kn, assume_unique=True); per = np.bincount(np.repeat(np.arange(n), cx_), weights=common, minlength=n)
    eq = cn_ == cx_; pos_eq = np.repeat(eq, cx_); m = np.zeros(len(ix), bool)   # rows of equal length with equal entries in order
    sel = np.flatnonzero(pos_eq); m[sel] = ix[sel] == inn[np.repeat(on[:-1] - ox[:-1], cx_)[sel] + sel]
    bad = np.bincount(np.repeat(np.arange(n), cx_), weights=~m & pos_eq, minlength=n); same_order = eq & (bad == 0)
    ne = cx_ > 0
    res = dict(exact_edges=a.exact_edges, nd_edges=f, kpd=KPD, W=W, pd_lists_wall_s=round(wall_pd, 1), pd_lists_cpu_s=round(cpu_pd, 1),
               entries_exact=int(len(ix)), entries_nd=int(len(inn)), bytes_per_pt_nd=4 * len(inn) / n + 8, bytes_per_pt_exact=4 * len(ix) / n + 8,
               entry_recall=float(common.mean()), entry_precision=float(common.sum() / len(inn)),
               row_overlap_mean=float((per[ne] / cx_[ne]).mean()), rows_set_equal=float(((per == cx_) & (cn_ == cx_)).mean()), rows_equal_in_order=float(same_order.mean()),
               empty_rows_exact=float((cx_ == 0).mean()), empty_rows_nd=float((cn_ == 0).mean()), rows_full_exact=float((cx_ == W).mean()), rows_full_nd=float((cn_ == W).mean()))
    log(f"edges: {res}")
    save(a.out, a.tag, "edges", res, t, c)


# ---------------------------------------------------------------------------------------------------------------- sim
def sim(a):
    t, c = time.time(), cpu(); wk = os.path.abspath(a.work); out = os.path.abspath(a.out); ks = [int(k) for k in a.ks.split(",")]
    sets = {f"{a.tag}_ex": (a.ref, a.exact_edges), a.tag: (f"data/cache/code_{a.tag}.npz", f"data/cache/rd_{a.tag}_pdc{KPD}_W{W}")}
    if not a.gt: Tx = table(a.exact); cols = np.stack([np.asarray(Tx[:, k - 1], np.float64) for k in ks], 1)
    res = dict(ks=ks, nq=a.nq, query=a.query, gt=a.gt or f"brute force from {a.exact}", sim_code=SIM_CODE, kpd=KPD, W=W, kref=KREF, M=M, units={})
    env = {"SIM_CODE": SIM_CODE, "PYTHONPATH": os.pathsep.join([f"{REPO}/rankdomain", f"{REPO}/rskip/src"]), "NUMBA_NUM_THREADS": str(a.threads or os.cpu_count()),
           "OMP_NUM_THREADS": str(a.threads or os.cpu_count())}
    for ds, (cf, ef) in sets.items():
        t1, c1 = time.time(), cpu()
        link(a.base, f"{wk}/data/hrnn/{ds}/base.fbin"); link(cf, f"{wk}/data/cache/code_{ds}.npz")
        for x in (".off", ".i32"): link(ef + x, f"{wk}/data/cache/rd_{ds}_pdc{KPD}_W{W}{x}")
        if not a.gt: np.savez(f"{wk}/data/cache/rd_{ds}_cols.npz", ks=np.asarray(ks), cols=cols)
        run([PY, f"{REPO}/rankdomain/sim_graph.py", ds, "arc", str(KREF), str(M), "--threads", str(a.threads or os.cpu_count())], f"{out}/a13_sim_graph_{ds}.log", cwd=wk, env=env)
        tg = time.time() - t1
        cmd = [PY, f"{REPO}/rankdomain/sim_search.py", ds, "arc", str(KREF), str(M), "--query", os.path.abspath(a.query), "--tiers", "compact", "--ks", a.ks,
               "--kpds", str(KPD), "--ws", str(W), "--out", out] + (["--gt", os.path.abspath(a.gt)] if a.gt else []) + (["--nq", str(a.nq)] if a.nq else [])
        run(cmd, f"{out}/a13_sim_search_{ds}.log", cwd=wk, env=env)
        J = json.load(open(f"{out}/topo_{ds}_arc_M{M}_kref{KREF}.json"))
        res["units"][ds] = dict(graph_wall_s=round(tg, 1), wall_s=round(time.time() - t1, 1), cpu_s=round(cpu() - c1, 1), ceiling=J["meta"].get("ceiling"),
                                best={str(k): J["units"][f"compact|kpd{KPD}|W{W}|k{k}"]["best"] for k in ks})
    for k in ks:
        for tg_ in ("0.9", "0.95", "0.99"):
            bx, bn = (res["units"][ds]["best"][str(k)].get(tg_) for ds in sets)
            log(f"k={k} target {tg_}: exact-build ndc {bx['ndc'] if bx else '-'} | nd-build ndc {bn['ndc'] if bn else '-'}" + (f" | ratio {bn['ndc'] / bx['ndc']:.3f}" if bx and bn else ""))
    save(a.out, a.tag, "sim", res, t, c)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("stage", choices=["extract", "radii", "code", "heldout", "edges", "sim"])
    for o in ("idx", "tag", "base", "exact", "ref", "query", "gt", "work", "ds", "exact_edges"): ap.add_argument("--" + o)
    ap.add_argument("--out", default=(os.environ["RC_RUN_DIR"] + "/out") if os.environ.get("RC_RUN_DIR") else "rankdomain/out/a13")
    ap.add_argument("--nq", type=int, default=0); ap.add_argument("--threads", type=int, default=int(os.environ.get("THREADS", "0")))
    ap.add_argument("--tol", type=float, default=1e-5); ap.add_argument("--ks", default="10,100,256"); ap.add_argument("--keep", action="store_true")
    ap.add_argument("--codepack", default=f"{REPO}/rankdomain/codepack.py")   # the encoder CLI (a pinned copy next to its codec.py may stand in)
    a = ap.parse_args(); os.chdir(REPO)
    globals()[a.stage](a)
