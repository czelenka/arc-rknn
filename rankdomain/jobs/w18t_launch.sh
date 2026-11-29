#!/usr/bin/env bash
# Timed runs at untuned k, of the continuation order and of the list tier on MSMARCO. Cells: rankdomain/jobs/w18t_cells.py; readout: rankdomain/w18t_table.py.
#   bash rankdomain/jobs/w18t_launch.sh print [u|pk|m]       the rc run lines      bash rankdomain/jobs/w18t_launch.sh submit [u|pk|m]   submit them
# u  w18u_<set>: untuned k 20, 30, 75, 150, 200, each method at the cells of the next larger tuned k (n2f_decode.sh, cells w18t/u_<set>);
#    needs data/hrnn/<ds>/rknn_gt_test_k{20,30,75}.bin.
# pk w18pk_<set>: s1 grid counted with the continuation in power (D, kk) and plain (pl) order, selection timed (cells w18t/pk_<set>).
# m  w18m_msmarco: lgf protocol (rankdomain/jobs/d12_launch.sh LG), list tier only, HRNN K 10, 50, 100, 256, 500 timed in the same job;
#    counting and selection copied from lgf_msmarco (RESUME_FROM).
# Limits: estimate of the timed part (w18t_cells.py, n2f call durations) + build, quiet check and cache copy, x 2 or more.
set -euo pipefail
RC="rc"; R=/cluster/arc-rknn/runs
LG="QSPLIT=both HRNN_K=256,10 HRNN_SERVE=1 HRNN_GRID='ef=10,20,50,100,200,400,800;theta=10,20,30,50,100,200,256,300,500;m=1,3,5,10,20,30,50,100,150,200' HRNN_SELECT=10 SELECT=3 KREF=100 KS=8,10,16,32,50,100,150,200,256 KS_TIMED=10,50,100,256 TARGETS=0.9,0.95,0.98,0.99,0.995 ROUNDS=3 PASSES=3 CODE_NAME=c2m48 CODE_FMT=P1 KH=64 CODE_DROP=1 M=16 EFC=200 W=64 KPD=100 SLE=8,12,16,24 SLL=2,3,5 PATIENCE=0,4,8,16,32,64,96,128,192,256,384 SLKEY=2 CONT=D,kk LKPD=256 SEED=1 QUIET_MAX=0.5 ARC_FT=1 LOCAL_CACHE=1"
n2f() {  # <name> <cells dir> <set> <time> <mem>
  echo "$RC run cluster --name $1 --time $4 --cpus 32 --mem $5 --env OMP_NUM_THREADS=32 --env N2F_CELLS=rankdomain/jobs/w18t/$2 -- 'bash rankdomain/jobs/n2f_decode.sh $3'"
}
lines() {
  case $1 in
    u) n2f w18u_sift u_sift sift 01:00:00 120000; n2f w18u_gist u_gist gist 01:30:00 160000; n2f w18u_t2i u_t2i t2i 00:45:00 120000
       n2f w18u_msong u_msong msong 00:45:00 160000; n2f w18u_dbpedia u_dbpedia dbpedia 01:00:00 200000; n2f w18u_msmarco u_msmarco msmarco 00:45:00 160000;;
    pk) n2f w18pk_sift pk_sift sift 02:00:00 120000; n2f w18pk_gist pk_gist gist 03:00:00 160000;;
    m) echo "$RC run cluster --name w18m_msmarco --time 01:30:00 --cpus 32 --mem 160000 --env OMP_NUM_THREADS=32 -- \"${LG/HRNN_K=256,10/HRNN_K=10,50,100,256,500} TIER=list RESUME_FROM=$R/lgf_msmarco/out bash rankdomain/same_node_job.sh msmarco_holdout\"";;
  esac
}
G=${2:-u pk m}
case ${1:-print} in
  print) for g in $G; do lines $g; done;;
  submit) for g in $G; do lines $g; done | while IFS= read -r l; do echo "+ $l"; eval "$l" 2>&1 | tail -3; done;;
  *) echo "usage: $0 print|submit [u|pk|m]"; exit 2;;
esac
