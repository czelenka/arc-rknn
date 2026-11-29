#!/usr/bin/env bash
# Re-time on the table decode (ARC_FT=1) the experiments timed only with the original tail decode, every arc call on a
# job-local graph-cache copy (LOCAL_CACHE=1). Settings are those of the original jobs (results/<job>/out/<job>.env); only the two options and,
# for SIFT, the resume source differ.
#   bash rankdomain/jobs/d12_launch.sh print        the rc run lines      bash rankdomain/jobs/d12_launch.sh submit   submit them all
# Jobs (original -> re-time):
#   lg_<set> -> lgf_<set>   tier ablation compact / list / graph, HRNN K 256 and 10 timed in the same job; RESUME_FROM the original source,
#                           except SIFT: the shared SIFT graph cache had been rebuilt, so lgf_sift counts anew.
#   p33_<set> -> p33f_<set> throughput 1-32 threads at the cells of rankdomain/p33_table.py cells (unchanged).
#   p27_<set> -> p27f_<set> build variance, three graphs (seed 1 = the current shared cache).
#   a4od_msmarco -> a4odf_msmarco  MSMARCO with out-of-document queries; counting resumed from the original job.
set -euo pipefail
RC="rc"; R=/cluster/arc-rknn/runs
LG="QSPLIT=both HRNN_K=256,10 HRNN_SERVE=1 HRNN_GRID='ef=10,20,50,100,200,400,800;theta=10,20,30,50,100,200,256,300,500;m=1,3,5,10,20,30,50,100,150,200' HRNN_SELECT=10 SELECT=3 KREF=100 KS=8,10,16,32,50,100,150,200,256 KS_TIMED=10,50,100,256 TARGETS=0.9,0.95,0.98,0.99,0.995 ROUNDS=3 PASSES=3 CODE_NAME=c2m48 CODE_FMT=P1 KH=64 CODE_DROP=1 M=16 EFC=200 W=64 KPD=100 SLE=8,12,16,24 SLL=2,3,5 PATIENCE=0,4,8,16,32,64,96,128,192,256,384 SLKEY=2 CONT=D,kk LKPD=256 SEED=1 QUIET_MAX=0.5 ARC_FT=1 LOCAL_CACHE=1"
lines() {
  echo "$RC run cluster --name lgf_sift --time 12:00:00 --cpus 32 --mem 160000 --env OMP_NUM_THREADS=32 -- \"$LG TIER=compact,list,graph bash rankdomain/same_node_job.sh sift-128-euclidean\""
  echo "$RC run cluster --name lgf_gist --time 08:00:00 --cpus 32 --mem 160000 --env OMP_NUM_THREADS=32 -- \"$LG TIER=compact,list,graph RESUME_FROM=$R/s1_gist_resume/out bash rankdomain/same_node_job.sh gist-960-euclidean\""
  echo "$RC run cluster --name lgf_t2i --time 02:00:00 --cpus 32 --mem 160000 --env OMP_NUM_THREADS=32 -- \"$LG TIER=compact,list,graph RESUME_FROM=$R/s1_t2i/out bash rankdomain/same_node_job.sh t2i_holdout2\""
  echo "$RC run cluster --name lgf_msmarco --time 02:00:00 --cpus 32 --mem 160000 --env OMP_NUM_THREADS=32 -- \"$LG TIER=compact,list,graph RESUME_FROM=$R/p21_msmarco_list2/out bash rankdomain/same_node_job.sh msmarco_holdout\""
  echo "$RC run cluster --name a4odf_msmarco --time 02:30:00 --cpus 32 --mem 160000 --env OMP_NUM_THREADS=32 -- \"${LG/HRNN_K=256,10/HRNN_K=50,100,256,500} QSUF=_od TIER=compact RESUME_FROM=$R/a4od_msmarco/out bash rankdomain/same_node_job.sh msmarco_holdout\""
  echo "$RC run cluster --name p27f_sift --time 04:00:00 --cpus 32 --mem 120000 --env OMP_NUM_THREADS=32 -- \"ARC_FT=1 LOCAL_CACHE=1 bash rankdomain/jobs/p27_variance.sh\""
  echo "$RC run cluster --name p27f_gist --time 04:00:00 --cpus 32 --mem 160000 --env OMP_NUM_THREADS=32 -- \"ARC_FT=1 LOCAL_CACHE=1 DS=gist-960-euclidean S1_OUT=$R/s1_gist_resume/out bash rankdomain/jobs/p27_variance.sh\""
  bash rankdomain/jobs/p33_throughput.sh launch all | grep "rc run" | sed -E 's/--name p33_([a-z]+)/--name p33f_\1/; s/ -- bash / --env ARC_FT=1 --env LOCAL_CACHE=1 -- bash /'
}
case ${1:-print} in
  print) lines;;
  submit) lines | while IFS= read -r l; do echo "+ $l"; eval "$l" 2>&1 | tail -1; done;;
  *) echo "usage: $0 print|submit"; exit 2;;
esac
