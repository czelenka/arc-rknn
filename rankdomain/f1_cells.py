# Macro recall, macro precision and F1 of a timed cell from its per-query records (stage1_table.PQC, key "pq" of the
# cells that stage1_table.load_arc / load_hrnn return). Conventions of stage1_table.quant: recall over queries with a non-empty truth,
# precision over queries that returned something (negative = undefined); F1 of a cell = harmonic mean of its macro precision and macro recall.
import numpy as np
NAN = float("nan")


def macro(c):
    """(macro recall, macro precision, F1) of a cell dict with the per-query records c['pq']; NaN where the records are missing"""
    if c is None or "pq" not in c: return NAN, NAN, NAN
    pq = c["pq"]; r = pq["rec"][pq["rec"] >= 0].astype(np.float64); p = pq["prec"][pq["prec"] >= 0].astype(np.float64)
    r, p = (float(r.mean()) if len(r) else NAN), (float(p.mean()) if len(p) else NAN)
    return r, p, (2 * p * r / (p + r) if p + r > 0 else NAN)
