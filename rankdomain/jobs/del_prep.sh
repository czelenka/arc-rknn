#!/usr/bin/env bash
# Deletion runs, step 1 on a GPU node: the start state of arc_delete.cpp (the full set's code
# to k = 500, codec, lift parameters, self-checks, the splits of the insert experiment) and, per split (uni, clu), arc_search's inputs of an
# index built fresh on the 90 % plus the truth of the 90 % for both query halves, with the rebuild's ids and with the ids of the full set
# (rankdomain/del_export.py export / rebuild) -> data/cache/del/<set>/{*.bin, params.txt, rb_<split>/, gt_<split>/}. Step 2: del_cluster.sh.
# Needs: data/cache/code_<set>.npz (keys c2m48k500_*), data/cache/rd_<set>_knn512.npy, the hdf5 of the set (data/modern/),
# data/hrnn/<DS>/query_{tune,test}.fbin, and the files of rankdomain/jobs/ins_prep.sh for the set: data/cache/ins/<set>_A_<split>.npz,
# <set>_code_<split>.pt, <set>_code_A_<split>.npz (gist: DEL_DS=gist python rankdomain/del_proto.py prep --split=<split>).
#   rc run cluster --name del_prep_<set> --gpus 1 --cpus 8 --mem 64000 --time 01:00:00 \
#     -- 'bash rankdomain/jobs/del_prep.sh <set>'                                                   (set: sift | gist)
# The export and the rebuild also write the stored first radii r_1..r_7 (lowk.bin, rb_<split>/lowk_c2m48.bin; del_cluster.sh LOWK=1).
# LOWK=1: the truth of the 90 % also at k = 1, 2, 4 (KS default 1,2,4,10,50,100,256). For a start state
# that exists, only the k < 8 inputs: python rankdomain/del_export.py lowk --split=<split> (lowk.bin, rb_<split>/lowk_c2m48.bin, truth at 1, 2, 4).
set -euo pipefail
export PYTHONUNBUFFERED=1
SET=${1:?usage: del_prep.sh sift|gist}
case $SET in sift) DS=sift-128-euclidean;; gist) DS=gist-960-euclidean;; *) echo "set $SET"; exit 2;; esac
export DEL_DS=$SET   # del_proto.py's switch; INS_DS stays unset (ins_proto.py's own switch knows sift and t2i only)
nvidia-smi --query-gpu=name,memory.total --format=csv || true
for f in data/cache/code_$SET.npz data/cache/rd_${SET}_knn512.npy data/hrnn/$DS/query_tune.fbin data/hrnn/$DS/query_test.fbin; do [ -f $f ] || { echo "missing $f"; exit 2; }; done
for sp in ${SPLITS:-uni clu}; do for f in ${SET}_A_$sp.npz ${SET}_code_$sp.pt ${SET}_code_A_$sp.npz; do [ -f data/cache/ins/$f ] || { echo "missing data/cache/ins/$f"; exit 2; }; done; done
KS=${KS:-10,50,100,256}; [ "${LOWK:-0}" = 1 ] && [ $KS = 10,50,100,256 ] && KS=1,2,4,$KS
python rankdomain/del_export.py export
for sp in ${SPLITS:-uni clu}; do
  python rankdomain/del_export.py rebuild --split=$sp --ks=$KS
  ls -la data/cache/del/$SET/rb_$sp data/cache/del/$SET/gt_$sp
done
# the full set's rows must be the rows HRNN's index and the lists index: A and B of a split cover base.fbin, the rebuild's base is its A rows
python - <<EOF
import numpy as np
D = "data/cache/del/$SET"; h = np.fromfile("data/hrnn/$DS/base.fbin", np.uint32, 2); n, d = int(h[0]), int(h[1])
X = np.memmap("data/hrnn/$DS/base.fbin", np.float32, "r", 8, (n, d))
for sp in "${SPLITS:-uni clu}".split():
    A = np.fromfile(f"{D}/{sp}_A.bin", np.int32); B = np.fromfile(f"{D}/{sp}_B.bin", np.int32); assert len(A) + len(B) == n, (len(A), len(B), n)
    Y = np.memmap(f"{D}/rb_{sp}/base.fbin", np.float32, "r", 8, (len(A), d)); i = np.arange(0, len(A), 997)
    assert np.array_equal(Y[i], X[A[i]]), "rebuild base differs from base.fbin rows"; print(f"{sp}: rb base equals data/hrnn/$DS/base.fbin on {len(i)} sampled rows of A")
EOF
du -sh data/cache/del/$SET
echo "del_prep $SET done"
