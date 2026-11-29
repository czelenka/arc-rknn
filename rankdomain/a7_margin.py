# Recall margin of the compared cells (table decode). For every row of
# rankdomain/out/n2f_bootstrap.csv with variant ft, reference fast, job n2f_<set>@s1 (k in 10 / 50 / 100 / 256), the 95 % interval of the macro recall
# of the fixed arc cell and of the fixed HRNN cell over the same 2,000 paired resamples as n2f_bootstrap.py (draw_weights, seed offset per set);
# a cell "lacks margin" when the lower end lies below the target.
#   python -I rankdomain/a7_margin.py   -> rankdomain/out/a7_margin.{csv,md}, rankdomain/paper/tab/a7_margin.tex
import sys, csv, pathlib, collections
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import n2f_bootstrap as NB
import p4_bootstrap as PB

SETS = ["sift", "gist", "t2i", "msong", "dbpedia", "msmarco"]
NM = dict(sift="SIFT", gist="GIST", t2i="T2I", msong="Msong", dbpedia="DBpedia", msmarco="MSMARCO")
OUT = NB.OUT


def interval(Wc, c):
    r = (Wc @ c["q_rec"]) / (Wc @ c["q_ok"].astype(np.float64))
    return PB.ci(r)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    R = [r for r in csv.DictReader(open(OUT / "n2f_bootstrap.csv")) if r["variant"] == "ft" and r["reference"] == "fast"
         and r["job"] in {f"n2f_{s}@s1" for s in SETS} and r["side"] not in ("", "no_cell")]
    rows = []
    for s in SETS:
        job = f"n2f_{s}@s1"; D = NB.jdir(job)
        ac, nq, _ = NB.arc_cells(D, "_ft")
        HKs = sorted(int(p.stem.split("_K")[1]) for p in D.glob("hrnn_time_K*.csv") if "_cells" not in p.name)
        hc = [c for K in HKs for c in PB.hrnn_records(D, K, K < 500, nq)]
        Wc = NB.draw_weights(nq, NB.OFF[s])
        A = {(c["k"], c["cfg"]): c for c in ac}; H = {(c["k"], c["cfg"]): c for c in hc}
        for r in (r for r in R if r["set"] == s):
            k, t = int(r["k"]), float(r["target"])
            a, h = A[(k, r["arc_cell"])], H[(k, r["hrnn_cell"])]
            alo, ahi = interval(Wc, a); hlo, hhi = interval(Wc, h)
            rows.append(dict(set=s, k=k, target=t, nq=nq, arc_cell=r["arc_cell"], arc_recall=a["recall"], arc_lo=alo, arc_hi=ahi,
                             hrnn_cell=r["hrnn_cell"], hrnn_recall=h["recall"], hrnn_lo=hlo, hrnn_hi=hhi))
        print(f"{job}: nq {nq}, {sum(1 for x in rows if x['set'] == s)} cells")
    with open(OUT / "a7_margin.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
    C = collections.OrderedDict()
    for s in SETS:
        rs = [x for x in rows if x["set"] == s]
        C[s] = dict(n=len(rs), nq=rs[0]["nq"], arc=sum(x["arc_lo"] < x["target"] for x in rs), hrnn=sum(x["hrnn_lo"] < x["target"] for x in rs),
                    arc_min=min(x["arc_lo"] - x["target"] for x in rs), hrnn_min=min(x["hrnn_lo"] - x["target"] for x in rs))
    md = ["| set | test queries | cells | arc below | HRNN below | arc lowest lo - target | HRNN lowest lo - target |", "|---|---|---|---|---|---|---|"]
    md += [f"| {s} | {c['nq']} | {c['n']} | {c['arc']} | {c['hrnn']} | {c['arc_min']:+.4f} | {c['hrnn_min']:+.4f} |" for s, c in C.items()]
    (OUT / "a7_margin.md").write_text("Recall margin of the compared cells (table decode, n2f_<set>@s1, reference fast): cells whose 95 % recall interval "
                                      "reaches below the target, written by a7_margin.py.\n\n" + "\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    L = [r"\begin{tabular}{lrrrr}", r"\toprule", r"set & queries & cells & \sysC & HRNN \\", r"\midrule"]
    L += [f"{NM[s]} & {c['nq']:,} & {c['n']} & {c['arc']} & {c['hrnn']} \\\\".replace(",", r"\,") for s, c in C.items()]
    L += [r"\bottomrule", r"\end{tabular}"]
    (OUT.parent / "paper" / "tab" / "a7_margin.tex").write_text(
        "% A7 recall margin (rankdomain/a7_margin.py from rankdomain/out/n2f_bootstrap.csv and the n2f_<set>@s1 per-query records): cells of the\n"
        "% comparison against HRNN's fastest index whose 95 % recall interval (2,000 paired query resamples) reaches below the target.\n" + "\n".join(L) + "\n", encoding="utf-8")
    print("wrote", OUT / "a7_margin.csv", OUT.parent / "paper" / "tab" / "a7_margin.tex")


if __name__ == "__main__":
    main()
