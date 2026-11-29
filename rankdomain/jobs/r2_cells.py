# Cell lists for the re-timing jobs r2_gist_k100 and r2_dbpedia_list (added measurements, same node).
# Writes rankdomain/jobs/r2/<set>/ (read by same_node_job.sh CELLS_FROM, with RESUME_FROM = the original run):
#   hrnn_cells_K<K>.txt  the original run's timed HRNN cells at the re-timed k with original test recall < RMAX, plus the fastest cell
#                        reaching RMAX (anchor); original order, first line repeated as the warm-up (select_cells.py convention)
#   arc_count_<short>_arc_kref100_dec<TS>_sel.txt  every originally timed arc cell at the re-timed k (anchors) + the new patience cells
# and checks every arc key against the configurations same_node_job.sh's cfgs() generates from SLE / SLL / PATIENCE / CONT.
#   python rankdomain/jobs/r2_cells.py [gist|dbpedia ...]       (reads results/<job>/out locally; prints cells and the cost estimate)
#   python rankdomain/jobs/r2_cells.py compare <new job> <old job> [tiers, default compact]   cross-job anchors: time ratio new / old
#       and recall equality over the cells both jobs timed (HRNN per K, arc per tier), e.g. compare r2_gist_k100 s1_gistm
import sys, re, pathlib, statistics
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "rankdomain"))
import stage1_table as s1

RMAX = 0.99
NAME, CODE = "arc_kref100_dec", "c2m48"
SLE, SLL, CONT = [8, 12, 16, 24], [2, 3, 5], ["D", "kk"]
# per set: original readout dir, HRNN K, the re-timed k, PATIENCE for the job (default grid + the new values), and per tier the new cells
SETS = {
    "gist": dict(job="s1_gistm", short="gist", K=[256, 500], ks=[100],
                 patience=[0, 4, 8, 16, 32, 40, 48, 64, 72, 80, 96, 112, 128, 160, 192, 256, 384],
                 tiers={"compact": dict(kpd=100, p2="o64", g=64, new={100: dict(el=[(8, 5), (16, 5)], pat=[40, 48, 72, 80, 96, 112, 128, 160])})}),
    "dbpedia": dict(job="p21_dbpedia", short="dbpedia_holdout", K=[256, 500], ks=[100, 256],
                    patience=[0, 4, 8, 10, 12, 16, 20, 24, 32, 40, 48, 64, 96, 128, 192, 256, 384],
                    tiers={"list": dict(kpd=256, p2="c64", g=512, new={100: dict(el=[(16, 5), (24, 5)], pat=[20, 24, 32, 40, 48]),
                                                                          256: dict(el=[(16, 5), (24, 5)], pat=[10, 12, 20, 24, 32, 40, 48])}),
                           "compact": dict(kpd=100, p2="o64", g=64, new={100: dict(el=[], pat=[]),   # k = 100: anchors only
                                                                             256: dict(el=[(16, 3), (24, 3)], pat=[10, 12, 20, 24])})}),
}


def key(kpd, E, L, p2, P, o):
    return f"{NAME}:{CODE}:sl_k{kpd}_e{E}_l{L}" + (f"_{p2}p{P}{o}" if P else "") + ":pl"


def pat(k):
    m = re.search(r"_[oc]\d+p(\d+)(?:D|kk):", k); return int(m[1]) if m else 0


def generated(kpd, p2, patience):
    """the keys same_node_job.sh cfgs() + arc_search --slcfg produce (navigation order SLKEY = 2 -> ':pl')"""
    return {key(kpd, E, L, p2, P, o) for E in SLE for L in SLL for P in patience for o in CONT if not (P == 0 and o != CONT[0])}


def main(name):
    S = SETS[name]; D = ROOT / "results" / S["job"] / "out"; out = ROOT / "rankdomain" / "jobs" / "r2" / name
    out.mkdir(parents=True, exist_ok=True); env = s1.load_env(D); nq = 1000; tot = {}
    print(f"== {name}: original {D}; PATIENCE={','.join(map(str, S['patience']))}")
    for K in S["K"]:   # HRNN: original lines (order kept) at the re-timed k, recall < RMAX or the fastest cell reaching RMAX
        H = s1.load_hrnn(D, K, K < 500); rec = {(c["k"], c["ef"], c["th"], c["m"]): c for c in H["cells"]}
        lines = (D / f"hrnn_cells_K{K}.txt").read_text().split("\n")[1:]   # line 0 is the warm-up copy
        keep = []
        for k in S["ks"]:
            anchor = s1.best([c for c in H["cells"] if c["k"] == k], RMAX)
            for l in lines:
                p = l.split()
                if len(p) != 4 or int(p[0]) != k: continue
                c = rec[tuple(map(int, p))]
                if (c["recall"] < RMAX or c is anchor) and l not in keep: keep.append(l)
        (out / f"hrnn_cells_K{K}.txt").write_text("\n".join(keep[:1] + keep) + "\n", newline="\n")
        ms = [rec[tuple(map(int, l.split()))]["ms"] for l in keep]
        tot[f"HRNN K{K}"] = (sum(ms) + ms[0]) * nq * int(env.get("PASSES", 3)) / 6e4
        print(f"HRNN K{K}: {len(keep)} cells (+1 warm-up), original median ms {sum(ms):.1f} per query over the cells; "
              f"est. {tot[f'HRNN K{K}']:.1f} min for {env.get('PASSES', 3)} passes")
    for T, t in S["tiers"].items():
        ts = "" if T == "compact" else "_" + T
        A = s1.load_arc(D, 100, int(env.get("KPD", 100)), ts)
        sel = [l.split() for l in (D / f"arc_count_{S['short']}_{NAME}{ts}_sel.txt").read_text().split("\n") if l.strip()]
        gen = generated(t["kpd"], t["p2"], S["patience"]); old = {(c["k"], c["key"], c["knob"]): c for c in A["cells"]}
        rows, est = [], 0.0
        for k in sorted(t["new"]):
            anchors = [(int(a), b, c) for a, b, c in sel if int(a) == k]
            new = [(k, key(t["kpd"], E, L, t["p2"], P, o), str(t["g"])) for (E, L) in t["new"][k]["el"] for P in t["new"][k]["pat"] for o in CONT]
            new = [x for x in new if (x[0], x[1], x[2]) not in {(a, b, c) for a, b, c in anchors}]
            for x in anchors + new:
                assert x[1] in gen, f"key not generated by cfgs(): {x[1]}"
                c = old.get((x[0], x[1], x[2]))
                if c: est += c["ms"]
                else:   # new cell: the original anchor of the same tier with the next larger patience, else the slowest anchor
                    fam = [(pat(o["key"]), o["ms"]) for o in old.values() if o["k"] == k and o["tier"] == T and pat(o["key"])]
                    up = [m for P, m in fam if P >= pat(x[1])]
                    est += min(up) if up else max(m for _, m in fam)
            print(f"arc {T} k={k}: {len(anchors)} anchors (original selection), {len(new)} new cells")
            for a, b, c in anchors:
                o = old.get((a, b, c)); print(f"  anchor {b.split(':')[2]} g{c}: r {o['recall']:.4f} ms {o['ms']:.3f}" if o else f"  anchor {b} g{c}: not in the timed json")
            print("  new: " + ", ".join(sorted({b.split(":")[2] for _, b, _ in new})))
            rows += anchors + new
        f = out / f"arc_count_{S['short']}_{NAME}{ts}_sel.txt"
        f.write_text("".join(f"{a} {b} {c}\n" for a, b, c in rows), newline="\n")
        tot[f"arc {T}"] = est * nq * (int(env.get("ROUNDS", 3)) + 1) / 6e4   # ROUNDS timed rounds + the 1-thread count stage
        print(f"wrote {f.relative_to(ROOT)}: {len(rows)} cells; est. {tot[f'arc {T}']:.1f} min")
    print(f"est. timed stages {sum(tot.values()):.1f} min: " + ", ".join(f"{k} {v:.1f}" for k, v in tot.items()))


def compare(new, old, tiers="compact"):
    N, O = (ROOT / "results" / j / "out" for j in (new, old))
    def show(what, pairs):
        if not pairs: print(f"{what}: no common cells"); return
        r = sorted(a["ms"] / b["ms"] for a, b in pairs); same = sum(abs(a["recall"] - b["recall"]) < 1e-9 for a, b in pairs)
        print(f"{what}: {len(pairs)} common cells, ms {new} / {old} median {statistics.median(r):.3f} (min {r[0]:.3f}, max {r[-1]:.3f}), recall identical in {same}")
    for K in (50, 100, 256, 500):
        if not ((N / f"hrnn_time_K{K}.csv").exists() and (O / f"hrnn_time_K{K}.csv").exists()): continue
        o = {(c["k"], c["ef"], c["th"], c["m"]): c for c in s1.load_hrnn(O, K, K < 500)["cells"]}
        show(f"HRNN K{K}", [(c, o[x]) for c in s1.load_hrnn(N, K, K < 500)["cells"] if (x := (c["k"], c["ef"], c["th"], c["m"])) in o])
    for T in tiers.split(","):
        ts = "" if T == "compact" else "_" + T
        if not all(next(d.glob(f"arc_cpp_*_arc_kref100_dec{ts}.json"), None) for d in (N, O)): print(f"arc {T}: not timed in both"); continue
        o = {(c["k"], c["key"], c["knob"]): c for c in s1.load_arc(O, 100, 100, ts)["cells"]}
        show(f"arc {T}", [(c, o[x]) for c in s1.load_arc(N, 100, 100, ts)["cells"] if (x := (c["k"], c["key"], c["knob"])) in o])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:2] == ["compare"]: compare(*sys.argv[2:])
    else:
        for n in sys.argv[1:] or list(SETS): main(n)
