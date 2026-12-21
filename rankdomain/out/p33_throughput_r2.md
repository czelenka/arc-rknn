# Multi-thread throughput (inter-query parallelism, one node per set)

QPS = reps x nq / wall time of one timed pass over the test half (each thread answers whole queries; dynamic schedule, one query per iteration), fastest pass (highest QPS; column qps_median of the csv). Placement: T threads on the first T CPUs (numactl --physcpubind, OMP_PROC_BIND=close, OMP_PLACES=threads), memory interleaved over all NUMA nodes; speedup = QPS(T) / QPS(1) in that placement. Bridge = one thread on CPU 0 with memory on node 0 (the s1 placement), shown as QPS x s1 ms / 1000 (1.00: the throughput mode at one thread matches the s1 latency). ratio = QPS arc / QPS HRNN at equal thread count. HRNN: served K = 256 (matched HRNN index); arc: compact tier k_ref 100, W 64, k_pd 100, c2m48. Configurations: the single-thread readout's fastest cell reaching the target.

## sift (p33_sift_r2; reference results\s1_sift\out)

| k | target | method | cfg | QPS T1 | QPS T8 | QPS T16 | QPS T32 | x T8 | x T16 | x T32 | bridge | det |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.95 | hrnn | K256 ef50 th100 m20 | 2,137 | 14,063 | 24,943 | 20,278 | 6.58 | 11.67 | 9.49 | 1.01 | same |
| 10 | 0.95 | arc | sl_k100_e12_l5_o64p16kk:pl g64 | 3,718 | 24,801 | 44,663 | 43,488 | 6.67 | 12.01 | 11.70 | 1.01 | same |
| 10 | 0.99 | hrnn | K256 ef50 th256 m20 | 1,188 | 7,474 | 13,021 | 10,318 | 6.29 | 10.97 | 8.69 | 1.01 | same |
| 10 | 0.99 | arc | sl_k100_e8_l3_o64p64D:pl g64 | 1,682 | 11,214 | 20,412 | 19,408 | 6.67 | 12.14 | 11.54 | 1.02 | same |
| 100 | 0.95 | hrnn | K256 ef50 th256 m20 | 1,173 | 7,443 | 12,876 | 10,299 | 6.35 | 10.98 | 8.78 | 1.01 | same |
| 100 | 0.95 | arc | sl_k100_e8_l5_o64p16D:pl g64 | 1,623 | 11,190 | 20,474 | 20,486 | 6.90 | 12.62 | 12.62 | 1.02 | same |
| 100 | 0.99 | hrnn | K256 ef100 th256 m50 | 595 | 3,749 | 6,501 | 5,161 | 6.31 | 10.93 | 8.68 | 1.01 | same |
| 100 | 0.99 | arc | sl_k100_e24_l5_o64p64D:pl g64 | 832 | 5,781 | 10,536 | 10,862 | 6.95 | 12.67 | 13.06 | 1.02 | same |
| 256 | 0.95 | hrnn | K256 ef50 th256 m30 | 899 | 5,700 | 9,925 | 7,809 | 6.34 | 11.05 | 8.69 | 1.01 | same |
| 256 | 0.95 | arc | sl_k100_e8_l5_o64p16kk:pl g64 | 897 | 6,505 | 11,636 | 12,570 | 7.25 | 12.97 | 14.01 | 1.05 | same |
| 256 | 0.99 | hrnn | K256 ef20 th256 m100 | 390 | 2,411 | 4,218 | 3,269 | 6.19 | 10.82 | 8.39 | 1.02 | same |
| 256 | 0.99 | arc | sl_k100_e24_l5_o64p64kk:pl g64 | 505 | 3,634 | 6,477 | 7,242 | 7.20 | 12.83 | 14.35 | 1.01 | same |

QPS ratio arc / HRNN:

| k | target | T1 | T8 | T16 | T32 |
|---|---|---|---|---|---|
| 10 | 0.95 | 1.74 | 1.76 | 1.79 | 2.14 |
| 10 | 0.99 | 1.42 | 1.50 | 1.57 | 1.88 |
| 100 | 0.95 | 1.38 | 1.50 | 1.59 | 1.99 |
| 100 | 0.99 | 1.40 | 1.54 | 1.62 | 2.10 |
| 256 | 0.95 | 1.00 | 1.14 | 1.17 | 1.61 |
| 256 | 0.99 | 1.30 | 1.51 | 1.54 | 2.22 |

Sentinel (HRNN T32 once more at the end of the job): QPS change +0.4% to +0.8% over 6 cells.

Determinism: every cell same (recall, micro recall, precision, returned within 1e-6 of the reference; one result hash across thread counts and placements; HRNN hash = s1 dump hash)

Placement ([numa] lines of the job):

- `[numa] T=1 local: numactl --physcpubind=0 --membind=0 -> policy: bind;preferred node: 0;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 ;`
- `[numa] T=1 local: numactl --physcpubind=0 --membind=0 -> policy: bind;preferred node: 0;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 ;`
- `[numa] T=1 inter: numactl --physcpubind=0 --interleave=all -> policy: interleave;preferred node: 2 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 2;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 `
- `[numa] T=1 inter: numactl --physcpubind=0 --interleave=all -> policy: interleave;preferred node: 4 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 4;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 `
- `[numa] T=8 inter: numactl --physcpubind=0,1,2,3,4,5,6,7 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 1 2 3 4 5 6 7 ;cpubind:`
- `[numa] T=8 inter: numactl --physcpubind=0,1,2,3,4,5,6,7 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 1 2 3 4 5 6 7 ;cpubind:`
- `[numa] T=16 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 `
- `[numa] T=16 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15 --interleave=all -> policy: interleave;preferred node: 4 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 4;physcpubind: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 2 (interleave next);interleavemask: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `

Peak RSS (GB): arc_tp_T16_inter 2.2, arc_tp_T1_inter 2.2, arc_tp_T1_local 2.2, arc_tp_T32_inter 2.2, arc_tp_T8_inter 2.2, hrnn_tp_T16_inter 5.1, hrnn_tp_T1_inter 5.1, hrnn_tp_T1_local 5.1, hrnn_tp_T32_inter 5.1, hrnn_tp_T32_inter_sentinel 5.1, hrnn_tp_T8_inter 5.1

## msmarco (p33_msmarco_r2; reference results\s1_msmarco\out)

| k | target | method | cfg | QPS T1 | QPS T8 | QPS T16 | QPS T32 | x T8 | x T16 | x T32 | bridge | det |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.95 | hrnn | K256 ef10 th20 m5 | 6,341 | 27,916 | 50,686 | 41,430 | 4.40 | 7.99 | 6.53 | 0.99 | same |
| 10 | 0.95 | arc | sl_k100_e8_l2:pl g64 | 6,596 | 28,834 | 46,552 | 28,512 | 4.37 | 7.06 | 4.32 | 1.03 | same |
| 10 | 0.99 | hrnn | K256 ef20 th50 m10 | 3,405 | 15,615 | 28,239 | 36,390 | 4.59 | 8.29 | 10.69 | 1.00 | same |
| 10 | 0.99 | arc | sl_k100_e12_l5_o64p32kk:pl g64 | 1,894 | 8,675 | 15,919 | 21,282 | 4.58 | 8.40 | 11.23 | 1.02 | same |
| 100 | 0.95 | hrnn | K256 ef20 th256 m3 | 2,302 | 10,513 | 19,052 | 24,094 | 4.57 | 8.28 | 10.47 | 1.00 | same |
| 100 | 0.95 | arc | sl_k100_e24_l5_o64p16D:pl g64 | 1,516 | 6,911 | 12,599 | 17,177 | 4.56 | 8.31 | 11.33 | 1.03 | same |
| 100 | 0.99 | hrnn | K256 ef20 th256 m30 | 652 | 3,054 | 5,483 | 6,982 | 4.68 | 8.41 | 10.70 | 1.00 | same |
| 100 | 0.99 | arc | sl_k100_e16_l5_o64p64D:pl g64 | 652 | 2,963 | 5,389 | 7,427 | 4.54 | 8.26 | 11.38 | 1.03 | same |
| 256 | 0.95 | hrnn | K256 ef10 th256 m30 | 659 | 3,039 | 5,442 | 7,194 | 4.61 | 8.26 | 10.92 | 0.99 | same |
| 256 | 0.95 | arc | sl_k100_e8_l2_o64p32kk:pl g64 | 500 | 2,435 | 4,391 | 5,974 | 4.87 | 8.78 | 11.95 | 1.03 | same |
| 256 | 0.99 | hrnn | K256 ef20 th256 m150 | 181 | 837 | 1,489 | 1,935 | 4.63 | 8.25 | 10.71 | 0.99 | same |
| 256 | 0.99 | arc | sl_k100_e8_l2_o64p128kk:pl g64 | 252 | 1,218 | 2,195 | 2,947 | 4.84 | 8.73 | 11.72 | 1.03 | same |

QPS ratio arc / HRNN:

| k | target | T1 | T8 | T16 | T32 |
|---|---|---|---|---|---|
| 10 | 0.95 | 1.04 | 1.03 | 0.92 | 0.69 |
| 10 | 0.99 | 0.56 | 0.56 | 0.56 | 0.58 |
| 100 | 0.95 | 0.66 | 0.66 | 0.66 | 0.71 |
| 100 | 0.99 | 1.00 | 0.97 | 0.98 | 1.06 |
| 256 | 0.95 | 0.76 | 0.80 | 0.81 | 0.83 |
| 256 | 0.99 | 1.39 | 1.46 | 1.47 | 1.52 |

Sentinel (HRNN T32 once more at the end of the job): QPS change +0.0% to +1.5% over 6 cells.

Determinism: every cell same (recall, micro recall, precision, returned within 1e-6 of the reference; one result hash across thread counts and placements; HRNN hash = s1 dump hash)

Placement ([numa] lines of the job):

- `[numa] T=1 local: numactl --physcpubind=0 --membind=0 -> policy: bind;preferred node: 0;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 ;`
- `[numa] T=1 local: numactl --physcpubind=0 --membind=0 -> policy: bind;preferred node: 0;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 ;`
- `[numa] T=1 inter: numactl --physcpubind=0 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 `
- `[numa] T=1 inter: numactl --physcpubind=0 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 `
- `[numa] T=8 inter: numactl --physcpubind=0,1,2,3,4,5,6,7 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 1 2 3 4 5 6 7 ;cpubind:`
- `[numa] T=8 inter: numactl --physcpubind=0,1,2,3,4,5,6,7 --interleave=all -> policy: interleave;preferred node: 2 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 2;physcpubind: 0 1 2 3 4 5 6 7 ;cpubind:`
- `[numa] T=16 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15 --interleave=all -> policy: interleave;preferred node: 4 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 4;physcpubind: 0 `
- `[numa] T=16 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15 --interleave=all -> policy: interleave;preferred node: 4 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 4;physcpubind: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `

Peak RSS (GB): arc_tp_T16_inter 12.2, arc_tp_T1_inter 12.2, arc_tp_T1_local 12.2, arc_tp_T32_inter 12.2, arc_tp_T8_inter 12.2, hrnn_tp_T16_inter 11.8, hrnn_tp_T1_inter 11.8, hrnn_tp_T1_local 11.8, hrnn_tp_T32_inter 11.8, hrnn_tp_T32_inter_sentinel 11.8, hrnn_tp_T8_inter 11.8

## dbpedia (p33_dbpedia_r2; reference results\p21_dbpedia\out)

| k | target | method | cfg | QPS T1 | QPS T8 | QPS T16 | QPS T32 | x T8 | x T16 | x T32 | bridge | det |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.95 | hrnn | K256 ef100 th100 m20 | 566 | 2,247 | 4,048 | 5,474 | 3.97 | 7.15 | 9.66 | 0.99 | same |
| 10 | 0.95 | arc | sl_k100_e16_l5_o64p32D:pl g64 | 964 | 4,284 | 7,703 | 10,343 | 4.44 | 7.99 | 10.73 | 1.00 | same |
| 10 | 0.99 | hrnn | K256 ef200 th200 m50 | 210 | 871 | 1,558 | 2,052 | 4.14 | 7.40 | 9.75 | 0.99 | same |
| 10 | 0.99 | arc | sl_k100_e24_l5_o64p192D:pl g64 | 261 | 1,152 | 2,071 | 2,757 | 4.41 | 7.93 | 10.55 | 0.99 | same |
| 100 | 0.95 | hrnn | K256 ef100 th100 m50 | 375 | 1,544 | 2,776 | 3,445 | 4.12 | 7.41 | 9.19 | 0.99 | same |
| 100 | 0.95 | arc | sl_k100_e24_l5_o64p32D:pl g64 | 459 | 2,043 | 3,670 | 4,912 | 4.45 | 7.99 | 10.69 | 0.99 | same |
| 100 | 0.99 | hrnn | K256 ef200 th256 m150 | 99 | 440 | 777 | 853 | 4.46 | 7.86 | 8.64 | 0.99 | same |
| 100 | 0.99 | arc | sl_k100_e24_l3_o64p128D:pl g64 | 216 | 954 | 1,712 | 2,263 | 4.41 | 7.92 | 10.48 | 0.99 | same |
| 256 | 0.95 | hrnn | K256 ef100 th256 m50 | 214 | 910 | 1,622 | 2,148 | 4.25 | 7.58 | 10.04 | 1.00 | same |
| 256 | 0.95 | arc | sl_k100_e24_l2_o64p32kk:pl g64 | 268 | 1,241 | 2,228 | 2,959 | 4.64 | 8.32 | 11.05 | 0.99 | same |
| 256 | 0.99 | hrnn | K256 ef400 th256 m200 | 74 | 327 | 581 | 787 | 4.44 | 7.89 | 10.68 | 0.99 | same |
| 256 | 0.99 | arc | sl_k100_e8_l3_o64p192kk:pl g64 | 112 | 518 | 927 | 1,205 | 4.62 | 8.27 | 10.76 | 0.99 | same |

QPS ratio arc / HRNN:

| k | target | T1 | T8 | T16 | T32 |
|---|---|---|---|---|---|
| 10 | 0.95 | 1.70 | 1.91 | 1.90 | 1.89 |
| 10 | 0.99 | 1.24 | 1.32 | 1.33 | 1.34 |
| 100 | 0.95 | 1.23 | 1.32 | 1.32 | 1.43 |
| 100 | 0.99 | 2.19 | 2.17 | 2.20 | 2.65 |
| 256 | 0.95 | 1.25 | 1.36 | 1.37 | 1.38 |
| 256 | 0.99 | 1.52 | 1.58 | 1.59 | 1.53 |

Sentinel (HRNN T32 once more at the end of the job): QPS change -0.6% to -0.1% over 6 cells.

Determinism: every cell same (recall, micro recall, precision, returned within 1e-6 of the reference; one result hash across thread counts and placements; HRNN hash = s1 dump hash)

Placement ([numa] lines of the job):

- `[numa] T=1 local: numactl --physcpubind=0 --membind=0 -> policy: bind;preferred node: 0;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 ;`
- `[numa] T=1 local: numactl --physcpubind=0 --membind=0 -> policy: bind;preferred node: 0;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 ;`
- `[numa] T=1 inter: numactl --physcpubind=0 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 `
- `[numa] T=1 inter: numactl --physcpubind=0 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 `
- `[numa] T=8 inter: numactl --physcpubind=0,1,2,3,4,5,6,7 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 1 2 3 4 5 6 7 ;cpubind:`
- `[numa] T=8 inter: numactl --physcpubind=0,1,2,3,4,5,6,7 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 1 2 3 4 5 6 7 ;cpubind:`
- `[numa] T=16 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 `
- `[numa] T=16 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 2 (interleave next);interleavemask: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `

Peak RSS (GB): arc_tp_T16_inter 17.5, arc_tp_T1_inter 17.5, arc_tp_T1_local 17.5, arc_tp_T32_inter 17.5, arc_tp_T8_inter 17.5, hrnn_tp_T16_inter 15.2, hrnn_tp_T1_inter 15.2, hrnn_tp_T1_local 15.2, hrnn_tp_T32_inter 15.2, hrnn_tp_T32_inter_sentinel 15.2, hrnn_tp_T8_inter 15.2

