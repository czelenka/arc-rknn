"""Parse one baseline search log (and the result dump, if the binary wrote one) into a row of a per-method CSV.
Usage: python p22_cell.py METHOD LOG CSV GT NQ STATUS KEY=VAL ...  [--dump FILE] [--block I]
METHOD sft|rdt|hamg. STATUS ok|warmup|capped|failed (capped/failed: only the KEY=VAL columns and the status are written). --block I: the I-th r block of a hamg_search log.
Recall is the binary's macro recall (queries with |GT| > 0); with a dump (--dump_results, added to the searchers by a patch) it is recomputed
here and precision is exact (macro over queries with a non-empty result; precision_micro = all hits / all returned). Without a dump precision stays empty.
Stdlib only."""
import array, csv, os, re, struct, sys

args = sys.argv[1:]
dump = None; block = None
if "--dump" in args:
    i = args.index("--dump"); dump = args[i + 1]; del args[i:i + 2]
if "--block" in args:
    i = args.index("--block"); block = int(args[i + 1]); del args[i:i + 2]
method, log, csvp, gtp, nq, status, *kv = args
nq = int(nq)
row = dict(a.split("=", 1) for a in kv)
row["method"] = method; row["nq"] = nq; row["status"] = status
cols = ["ds", "method", "k", "nq", "t", "verify_ef", "r", "k_bar", "recall", "precision", "precision_micro", "avg_results", "mean_gt",
        "search_ms", "ms_per_q", "anns_cands_per_q", "cell_wall_s", "exit", "status", "dump"]


def rx(pat, txt, cast=float):
    m = re.search(pat, txt)
    return cast(m.group(1)) if m else None


def read_gt(p, n):
    with open(p, "rb") as f:
        nqg = struct.unpack("I", f.read(4))[0]
        off = array.array("I"); off.frombytes(f.read(4 * (nqg + 1)))
        ids = array.array("I"); ids.frombytes(f.read(4 * off[n]))
    return off, ids


def read_dump(p):
    with open(p, "rb") as f:
        n = struct.unpack("I", f.read(4))[0]
        off = array.array("I"); off.frombytes(f.read(4 * (n + 1)))
        ids = array.array("I"); ids.frombytes(f.read(4 * off[n]))
    return n, off, ids


if status in ("ok", "warmup"):
    txt = open(log, errors="replace").read()
    if block is not None:  # hamg_search: one "[4] Searching" section per r
        txt = txt.split("[4] Searching")[block + 1]
    off, gids = read_gt(gtp, nq)
    row["mean_gt"] = (off[nq]) / nq
    if method in ("sft", "rdt"):
        row["recall"] = rx(r"RkNN Recall\s*=\s*([-\d.eE+]+)", txt)
        row["avg_results"] = rx(r"Avg results\s*=\s*([-\d.eE+]+)", txt)
        row["search_ms"] = rx(r"Search time\s*=\s*(\d+) ms", txt)
        row["k_bar"] = rx(r"k_bar=(\d+)", txt, int)
        row["verify_ef"] = rx(r"verify_ef\s*=\s*(\d+)", txt, int)
        row["ms_per_q"] = row["search_ms"] / nq
    else:
        row["recall"] = rx(r"RkNN Recall\s*=\s*([-\d.eE+]+)", txt)
        row["avg_results"] = rx(r"Avg results\s*=\s*([-\d.eE+]+)", txt)
        row["search_ms"] = rx(r"Done \((\d+) ms", txt)
        row["ms_per_q"] = row["search_ms"] / nq
        row["anns_cands_per_q"] = rx(r"ANNS verification candidates/query total=\d+\s+avg=([-\d.eE+]+)", txt)
    if dump and os.path.exists(dump):
        n, doff, dids = read_dump(dump)
        assert n == nq, f"{dump}: {n} queries, expected {nq}"
        rec, prec, found_t, ret_t, nr, npc = 0.0, 0.0, 0, 0, 0, 0
        for q in range(nq):
            g = set(gids[off[q]:off[q + 1]]); r = list(dids[doff[q]:doff[q + 1]]); f = len(g.intersection(r))
            found_t += f; ret_t += len(r)
            if g: rec += f / len(g); nr += 1
            if r: prec += f / len(r); npc += 1
        row["recall"] = rec / nr if nr else 0.0
        row["precision"] = prec / npc if npc else 1.0
        row["precision_micro"] = found_t / ret_t if ret_t else 1.0
        row["avg_results"] = ret_t / nq
        row["dump"] = dump
new = not os.path.exists(csvp)
with open(csvp, "a", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols, extrasaction="raise")
    if new: w.writeheader()
    w.writerow(row)
print(",".join(f"{c}={row.get(c, '')}" for c in ("method", "k", "t", "verify_ef", "r", "status", "recall", "precision", "precision_micro", "avg_results", "ms_per_q")))
