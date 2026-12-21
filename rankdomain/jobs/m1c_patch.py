# Variants of HRNN's published header for the cause of its slower queries (rankdomain/jobs/m1c_cause.sh).
#   python rankdomain/jobs/m1c_patch.py <path to hnswlib/hrnn.h of an overlay copy> <c|d>
# Edits searchRknn_impl only (the function of the timed runs), in place:
#   c  the deleted-flag test on every scanned reverse-list entry is removed (one read of the candidate's level-0 header per entry)
#   d  all three deleted-flag tests are removed (proxy, reverse-list entry, verified candidate)
# With no deleted point the answers do not change. The script stops if a line is not found exactly once.
import sys

path, variant = sys.argv[1], sys.argv[2]
src = open(path, newline="").read()
lo = src.index("std::vector<labeltype> searchRknn_impl("); hi = src.index("std::vector<labeltype> searchRknn_profiled(")
body = src[lo:hi]
SCAN = ("uint32_t cand = (uint32_t)(packed >> rknng_rank_bits_);\n                if (isMarkedDeleted(cand)) continue;\n",
        "uint32_t cand = (uint32_t)(packed >> rknng_rank_bits_);\n")
PROXY = ("            if (isMarkedDeleted(proxy)) continue;\n", "")
VERIFY = ("uint32_t cand = candidates[i];\n            if (isMarkedDeleted(cand)) continue;\n", "uint32_t cand = candidates[i];\n")
for old, new in {"c": [SCAN], "d": [SCAN, PROXY, VERIFY]}[variant]:
    old, new = (x.replace("\n", "\r\n") if "\r\n" in body else x for x in (old, new))
    assert body.count(old) == 1, (variant, old, body.count(old))
    body = body.replace(old, new)
assert body.count("isMarkedDeleted") == {"c": 2, "d": 0}[variant]
open(path, "w", newline="").write(src[:lo] + body + src[hi:])
print(f"m1c_patch {variant}: {path} patched")
