"""Mechanism of the arc graph: where a search by power distance gets stuck on the raw, plain and arc graph.

Section 3.4 of the paper claims: on a graph built by position alone, a point whose ball is much larger than those of its graph
neighbours is a local minimum of the power distance, and the search finds no path from one large ball to the next; the arc links
points of similar radius, so the members of an answer are connected. Measured here per query (tuning queries, k = k_ref, members =
exact answer) on the bottom layer of the simulator graphs (data/cache/sim_<ds>_<arm>_kref<kref>_M<M>.npz, out-links adj0):
  reach c   share of the members reached from the point of smallest power distance by a breadth-first search that only enters the
            c * |answer| points of smallest power distance (c = 1, 2, 4): the part of the answer that a search restricted to
            near-members can reach (macro mean over queries, and micro over all members)
  locmin    share of the members whose out-neighbours all have a larger power distance (local minima of the power distance)
  deg       mean out-degree of the bottom layer (degree control: raw graphs with larger M)
The power distance is d(q, x)^2 + ee(x) with ee = R^2 - r_kref(x)^2 stored in the graph file (the same in every arm).
  python rankdomain/w18_mechanism.py <ds> <arm:kref:M>... [--nq 300] [--k K] [--out DIR]   -> DIR/mech_<ds>_<arm>_kref<kref>_M<M>.json
  python rankdomain/w18_mechanism.py --table [--out DIR]                                   -> DIR/mechanism.md
"""
import sys, os, json, glob, time
import numpy as np

sys.path.insert(0, "rankdomain")
T0 = time.time()
CS = (1, 2, 4)


def log(s):
    print(f"[{time.time() - T0:6.0f}s] {s}", flush=True)


def opt(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def read_gt(path):
    raw = np.fromfile(path, np.uint32); nq = int(raw[0]); off = raw[1:2 + nq].astype(np.int64)
    return off, raw[2 + nq:2 + nq + off[-1]].astype(np.int64)


def read_fbin(path):
    h = np.fromfile(path, np.uint32, 2); return np.fromfile(path, np.float32, offset=8).reshape(int(h[0]), int(h[1]))


def reach(adj, seed, inside, members, n):
    """members reached from seed by BFS over out-links that stays inside the boolean mask `inside`."""
    seen = np.zeros(n, bool); seen[seed] = True; front = np.array([seed])
    while len(front):
        nb = adj[front].ravel(); nb = nb[nb >= 0]
        nb = nb[inside[nb] & ~seen[nb]]
        nb = np.unique(nb); seen[nb] = True; front = nb
    return int(seen[members].sum())


def run(ds, spec, nq, k, out):
    from sim_graph import base
    arm, kref, M = spec.split(":"); kref, M = int(kref), int(M); k = k or kref
    g = np.load(f"data/cache/sim_{ds}_{arm}_kref{kref}_M{M}.npz")
    adj, ee = g["adj0"].astype(np.int64), g["ee"].astype(np.float64); n = len(ee)
    stem = {"sift": "sift-128-euclidean", "gist": "gist-960-euclidean"}.get(ds, ds)
    Q = read_fbin(f"data/hrnn/{stem}/query_tune.fbin")[:nq].astype(np.float32)
    off, ids = read_gt(f"data/hrnn/{stem}/rknn_gt_tune_k{k}.bin")
    X = base(ds); assert len(X) == n
    x2 = np.einsum("ij,ij->i", X, X, dtype=np.float64)
    deg = float((adj >= 0).sum(1).mean())
    res = {c: [] for c in CS}; tot = {c: 0 for c in CS}; nmem = 0; loc = []; locn = 0
    log(f"{ds} {spec}: n {n}, degree {deg:.1f}, {len(Q)} queries, k {k}")
    for s in range(0, len(Q), 50):
        G = Q[s:s + 50] @ X.T                                                     # float32 inner products
        for j in range(len(G)):
            qi = s + j; A = ids[off[qi]:off[qi + 1]]; m = len(A)
            if m == 0: continue
            D = x2 - 2.0 * G[j].astype(np.float64) + ee                           # power distance up to the constant |q|^2 - R^2
            seed = int(np.argmin(D)); nmem += m
            top = np.argpartition(D, min(n - 1, max(CS) * m))[:max(CS) * m]; top = top[np.argsort(D[top])]
            for c in CS:
                inside = np.zeros(n, bool); inside[top[:c * m]] = True; inside[A] = True     # the c * m nearest in power distance and the members
                r = reach(adj, seed, inside, A, n); res[c].append(r / m); tot[c] += r
            nb = adj[A]; dn = np.where(nb >= 0, D[np.clip(nb, 0, n - 1)], np.inf)
            lm = (dn.min(1) > D[A]).sum(); loc.append(lm / m); locn += lm
        log(f"  {min(s + 50, len(Q))} queries")
    J = dict(ds=ds, arm=arm, kref=kref, M=M, k=k, nq=len(Q), degree=deg, members=nmem,
             reach_macro={c: float(np.mean(res[c])) for c in CS}, reach_micro={c: tot[c] / nmem for c in CS},
             locmin_macro=float(np.mean(loc)), locmin_micro=locn / nmem)
    os.makedirs(out, exist_ok=True)
    with open(f"{out}/mech_{ds}_{arm}_kref{kref}_M{M}.json", "w") as f: json.dump(J, f, indent=1)
    log(json.dumps(J))


def table(out):
    rows = [json.load(open(f)) for f in sorted(glob.glob(f"{out}/mech_*.json"))]
    L = ["# Mechanism of the arc graph (rankdomain/w18_mechanism.py)", "",
         "Bottom layer of the simulator graphs, tuning queries, k = k_ref. reach c: share of the members reached from the point of smallest",
         "power distance by a BFS that only enters the members and the c * |answer| points of smallest power distance (macro / micro). locmin: share of the",
         "members that are local minima of the power distance (macro / micro).", "",
         "| set | arm | k_ref | M | degree | queries | reach 1 | reach 2 | reach 4 | locmin |", "|---|---|---|---|---|---|---|---|---|---|"]
    for J in rows:
        r = lambda c: f"{J['reach_macro'][str(c)]:.3f} / {J['reach_micro'][str(c)]:.3f}"
        L.append(f"| {J['ds']} | {J['arm']} | {J['kref']} | {J['M']} | {J['degree']:.1f} | {J['nq']} | {r(1)} | {r(2)} | {r(4)} | "
                 f"{J['locmin_macro']:.3f} / {J['locmin_micro']:.3f} |")
    open(f"{out}/mechanism.md", "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    out = opt("--out", os.environ.get("MECH_OUT", "rankdomain/out/w18"))
    if "--table" in sys.argv: table(out)
    else:
        a = [x for i, x in enumerate(sys.argv[1:], 1) if not x.startswith("--") and not sys.argv[i - 1].startswith("--")]
        for spec in a[1:]: run(a[0], spec, int(opt("--nq", 300)), int(opt("--k", 0)), out)
