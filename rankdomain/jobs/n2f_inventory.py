# Inventory of fast-tail-decode (ft) timings per (set, k, target) for the compact tier.
#   python rankdomain/jobs/n2f_inventory.py   -> rankdomain/out/n2f_inventory.{csv,md}
# Cell sets: n2_kprofile.csv (16 cells per set, k in {10, 50, 100, 256} x targets 0.9, 0.95, 0.98, 0.99, on six sets, 4 k=500 cells on sift/msmarco/gist) and the six SIFT-10M cells.
# Timed = present in an n2c2_* job (arc cell in the ft / code json "selected" and "runs", HRNN cell in hrnn_time_K<K>.csv, same job).
import csv, json, pathlib, collections
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[2]; RES = ROOT / "results"; OUT = ROOT / "rankdomain/out"
JOBS = {("sift", "s1_sift"): "n2c2_sift", ("t2i", "s1_t2i"): "n2c2_t2i", ("msmarco", "s1_msmarco"): "n2c2_msmarco", ("sift", "p4m2_sift"): "n2c2_sift500"}


def load(job):
    D = RES / job / "out"; r = dict(job=job, arc={}, hrnn=set(), hrnn_rec={}, counts={})
    for v in ("ft", "code"):
        f = next(D.glob(f"arc_cpp_*_arc_kref100_dec_{v}.json")); js = json.load(open(f)); nq = js["env"]["nq"]
        npq = f.with_name(f.stem + "_pq.bin").stat().st_size // 16
        cells = set(); rec = {}
        for k, lst in js["selected"].items():
            for e in lst:
                key, g = e.rsplit("|", 1); c = (int(k), key.split(":")[-2], str(int(float(g)))); cells.add(c)
                rec[c] = js["runs"][k][key][g]["macro_recall"]
        r["arc"][v] = (cells, rec); r["counts"][v] = (len(cells), nq, npq, js["env"]["fast_tail"])
    hc = set(); nh = {}
    for tf in D.glob("hrnn_time_K*.csv"):
        if "_cells" in tf.name: continue
        K = int(tf.stem.split("_K")[1]); rows = list(csv.DictReader(open(tf))); seen = set(); grp = collections.defaultdict(list)
        for x in rows:
            if x["pass"] not in seen: seen.add(x["pass"]); continue
            grp[(int(x["k"]), K, int(x["ef"]), int(x["theta"]), int(x["m"]))].append(float(x["macro_recall"]))
        for c, l in grp.items(): hc.add(c); r["hrnn_rec"][c] = l[0]
        nh[K] = (len(set(x["cell"] for x in csv.DictReader(open(tf.with_name(tf.stem + "_cells.csv"))))), len(grp))
    r["hrnn"] = hc; r["counts"]["hrnn"] = nh
    return r


def hkey(k, cfg):
    p = cfg.split(); return (int(k), int(p[0][1:]), int(p[1][2:]), int(p[2][2:]), int(p[3][1:]))


def akey(k, cfg):
    c, g = cfg.split(":"); return (int(k), c, g.split()[1][1:])


def main():
    J = {key: load(job) for key, job in JOBS.items()}
    rows = list(csv.DictReader(open(OUT / "n2_kprofile.csv")))
    out = []; gaps = collections.defaultdict(list)
    for x in rows:
        key = (x["set"], x["job"]); j = J.get(key); k, t = int(x["k"]), float(x["target"])
        a, d, f = akey(k, x["arc_cfg"]), hkey(k, x["dp6_cfg"]), hkey(k, x["fast_cfg"])
        aft = j is not None and a in j["arc"]["ft"][0]; acd = j is not None and a in j["arc"]["code"][0]
        hf = j is not None and f in j["hrnn"]; hd = j is not None and d in j["hrnn"]
        out.append(dict(set=x["set"], k=k, target=t, arc_ft=int(aft), arc_code=int(acd), hrnn_fast_timed=int(hf), hrnn_dp6_timed=int(hd),
                        source_job=j["job"] if j else "", kprofile_job=x["job"], arc_cfg=x["arc_cfg"], dp6_cfg=x["dp6_cfg"], fast_cfg=x["fast_cfg"],
                        same_hrnn_cell=int(d == f)))
    # SIFT-10M
    for x in csv.DictReader(open(OUT / "stage2_p23_sift10m_hm.csv")):
        out.append(dict(set="sift10m", k=int(x["k"]), target=float(x["target"]), arc_ft=0, arc_code=0, hrnn_fast_timed=0, hrnn_dp6_timed=0, source_job="",
                        kprofile_job="stage2_p23_sift10m_hm", arc_cfg=x["arc_cfg"], dp6_cfg=x["hrnn_cfg"], fast_cfg="(not listed; bestK ms %s at K%s)" % (x["hrnn_bestK_ms"], x["hrnn_bestK"]),
                        same_hrnn_cell=-1))
    with open(OUT / "n2f_inventory.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, list(out[0])); w.writeheader(); w.writerows(out)
    L = ["# N2 fast-tail inventory", "", "Source `rankdomain/jobs/n2f_inventory.py`. Timed = in an n2c2_* job (arc cell in the ft json; HRNN cell in hrnn_time_K<K>.csv of the same job). "
         "arc_cfg / dp6_cfg / fast_cfg from `out/n2_kprofile.csv` (dp6 = HRNN DP-6 reference cell, fast = HRNN's fastest cell at any K); SIFT-10M from `out/stage2_p23_sift10m_hm.csv` "
         "(hrnn_cfg = DP-6 cell; the fastest-K cell config is not stored there, only its ms).", "", "## Job record counts", "",
         "| job | ft cells | nq | ft pq records (cells x nq) | code cells | code pq records | HRNN cells per K (distinct timed / cells.csv rows) |", "|---|---|---|---|---|---|---|"]
    for key, j in J.items():
        c = j["counts"]; L.append(f"| {j['job']} | {c['ft'][0]} | {c['ft'][1]} | {c['ft'][2]} = {c['ft'][0]} x {c['ft'][2] // c['ft'][0]} | {c['code'][0]} | {c['code'][2]} | "
                                  + "; ".join(f"K{K}: {v[1]}" for K, v in sorted(c['hrnn'].items())) + " |")
    L += ["", "## Coverage per set and k", "", "| set | k | targets | arc ft | arc code | HRNN fast timed | HRNN DP-6 timed | fast = DP-6 cell | job |", "|---|---|---|---|---|---|---|---|---|"]
    gr = collections.OrderedDict()
    for o in out: gr.setdefault((o["set"], o["k"]), []).append(o)
    for (s, k), l in gr.items():
        n = len(l); L.append(f"| {s} | {k} | {n} | {sum(o['arc_ft'] for o in l)}/{n} | {sum(o['arc_code'] for o in l)}/{n} | {sum(o['hrnn_fast_timed'] for o in l)}/{n} | "
                             f"{sum(o['hrnn_dp6_timed'] for o in l)}/{n} | {sum(o['same_hrnn_cell'] == 1 for o in l) if s != 'sift10m' else '-'}/{n} | {l[0]['source_job'] or '-'} |")
    L += ["", "## Gap cells (arc ft missing, or an HRNN cell missing)", ""]
    need = collections.defaultdict(lambda: collections.defaultdict(set))
    for o in out:
        if o["arc_ft"] and o["hrnn_fast_timed"] and o["hrnn_dp6_timed"]: continue
        gaps[o["set"]].append(o)
    for s, l in gaps.items():
        L += [f"### {s}: {len(l)} cells", "", "| k | target | missing | arc_cfg | dp6_cfg | fast_cfg |", "|---|---|---|---|---|---|"]
        for o in l:
            miss = ",".join(n for n, f in (("arc_ft", o["arc_ft"]), ("hrnn_fast", o["hrnn_fast_timed"]), ("hrnn_dp6", o["hrnn_dp6_timed"])) if not f)
            L.append(f"| {o['k']} | {o['target']} | {miss} | {o['arc_cfg']} | {o['dp6_cfg']} | {o['fast_cfg']} |")
            for c, f in ((o["dp6_cfg"], o["hrnn_dp6_timed"]), (o["fast_cfg"], o["hrnn_fast_timed"])):
                if c.startswith("K") and not f: need[s][int(c.split()[0][1:])].add((o["k"], c))
        L.append("")
    L += ["## Untimed HRNN cells to time, per set and index K (distinct (k, cell); sift10m lists only the DP-6 cells, its fastest-K cells are not stored)", ""]
    for s, d in need.items(): L.append(f"- {s}: " + "; ".join(f"K{K}: {len(v)} cells" for K, v in sorted(d.items())) + f"; total {sum(len(v) for v in d.values())}")
    (OUT / "n2f_inventory.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
