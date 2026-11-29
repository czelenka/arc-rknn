#!/usr/bin/env bash
# Insert runs, step 1 on a GPU node: for one set and both splits (uni:
# random 10 %, clu: the 10 % nearest to 20 random seeds) the exact 257-NN table of the 90 % set, the frozen c2m48 codec and its code,
# and the start state of arc_insert.cpp (rankdomain/ins_proto.py prep / build, rankdomain/ins_export.py export) -> data/cache/ins/
# {<set>_A_<split>.npz, <set>_code_<split>.pt, <set>_code_A_<split>.npz, cpp_[t2i_]<split>/}. Step 2: rankdomain/jobs/ins_cluster.sh.
#   rc run cluster --name ins_prep_<set> --gpus 1 --cpus 8 --mem 64000 --time 02:00:00 \
#     -- 'bash rankdomain/jobs/ins_prep.sh <set>'                                                   (set: sift | t2i)
set -euo pipefail
export PYTHONUNBUFFERED=1
SET=${1:?usage: ins_prep.sh sift|t2i}
case $SET in sift) DS=sift-128-euclidean; CPP=cpp_;; t2i) DS=t2i_holdout2; CPP=cpp_t2i_;; *) echo "set $SET"; exit 2;; esac
export INS_DS=$SET INS_LOW=keep
nvidia-smi --query-gpu=name,memory.total --format=csv || true
for sp in ${SPLITS:-uni clu}; do
  python rankdomain/ins_proto.py prep --split=$sp
  python rankdomain/ins_proto.py build --split=$sp
  python rankdomain/ins_export.py export --split=$sp
  D=data/cache/ins/$CPP$sp
  cmp $D/X.fbin data/hrnn/$DS/base.fbin && echo "$D/X.fbin equals data/hrnn/$DS/base.fbin"   # the truth files and the rebuild index index these rows
done
du -sh data/cache/ins
echo "ins_prep $SET done"
