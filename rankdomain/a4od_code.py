# MSMARCO analysis: the code alone on the out-of-document MSMARCO queries (rankdomain/a4_outdoc_prep.py, test half): p4_code_arms.py's
# held-out membership test (truth float64 d^2 <= r_k^2, answer float32 d^2 <= r_hat^2) with query_test_od.fbin, every k in 8..256, the
# four code arms (base = served c2m48). Separates the code's recall ceiling at small k from the search on these queries.
#   python -I rankdomain/a4od_code.py   -> rankdomain/out/a4od_code_arms.csv
import sys, numpy as np
sys.path.insert(0, "rankdomain")
import p4_code_arms as P
from code_heldout import fbin
P.load_test_queries = lambda ds: (np.ascontiguousarray(fbin("data/hrnn/msmarco_holdout/query_test_od.fbin")), "out-of-document test half (a4_outdoc_prep.py)")
P.OUT_CSV = "rankdomain/out/a4od_code_arms.csv"
P.heldout("msmarco_holdout")
