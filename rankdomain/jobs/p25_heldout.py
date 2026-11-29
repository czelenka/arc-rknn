# Held-out check of the k_max = 500 code (codepack key c2m48k500) at k in {256, 500} on the test half, exactly as
# code_heldout.py does it (its run(), truth radii from the K = 512 table through KTAB=512). Arms: col, c2m48k500 (unconstrained knots),
# c2m48k500_p1 (P1-feasible tail), head64 (packed P1_KH64 rows), head64_drop (packed P1_KH64_drop rows, the index's variant).
#   python rankdomain/jobs/p25_heldout.py sift|msmarco_holdout [--ks=256,500] [--force]   -> rankdomain/out/code_heldout_<ds>_k500.json
import sys, os
os.environ.setdefault("KTAB", "512")
sys.path.insert(0, "rankdomain")
import code_heldout as ch

NAME = "c2m48k500"
ch.CODES[NAME] = ({"col": None, NAME: None, NAME + "_p1": None, "head64": "P1_KH64", "head64_drop": "P1_KH64_drop"}, {"head64": 64, "head64_drop": 64}, "_k500")

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]; flags = [a for a in sys.argv[1:] if a.startswith("--")]
    ks = next(([int(k) for k in f.split("=")[1].split(",")] for f in flags if f.startswith("--ks=")), [256, 500])
    if "--table" in flags: ch.table(args, "_k500"); sys.exit()
    for ds in args: ch.run(ds, [], "--force" in flags, ks, NAME)
