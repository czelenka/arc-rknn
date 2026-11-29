# P3.3 multi-thread throughput (inter-query parallelism, one node per set)

QPS = reps x nq / wall time of one timed pass over the test half (each thread answers whole queries; dynamic schedule, one query per iteration), median over the passes. Placement: T threads on the first T CPUs (numactl --physcpubind, OMP_PROC_BIND=close, OMP_PLACES=threads), memory interleaved over all NUMA nodes; speedup = QPS(T) / QPS(1) in that placement. Bridge = one thread on CPU 0 with memory on node 0 (the Stage-1 placement), shown as QPS x Stage-1 ms / 1000 (1.00: the throughput mode at one thread matches the Stage-1 latency). ratio = QPS arc / QPS HRNN at equal thread count. HRNN: served K = 256 (DP-6 reference); arc: compact tier k_ref 100, W 64, k_pd 100, c2m48. Configurations: the single-thread readout's fastest cell reaching the target.

## sift (p33_sift_r2; reference results\s1_sift\out)

| k | target | method | cfg | QPS T1 | QPS T8 | QPS T16 | QPS T32 | x T8 | x T16 | x T32 | bridge | det |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.95 | hrnn | K256 ef50 th100 m20 | 2,123 | 14,059 | 24,834 | 20,251 | 6.62 | 11.70 | 9.54 | 1.01 | same |
| 10 | 0.95 | arc | sl_k100_e12_l5_o64p16kk:pl g64 | 3,716 | 24,720 | 44,657 | 43,465 | 6.65 | 12.02 | 11.70 | 1.00 | same |
| 10 | 0.99 | hrnn | K256 ef50 th256 m20 | 1,144 | 7,461 | 13,000 | 10,296 | 6.52 | 11.37 | 9.00 | 1.01 | same |
| 10 | 0.99 | arc | sl_k100_e8_l3_o64p64D:pl g64 | 1,673 | 11,199 | 20,304 | 19,370 | 6.70 | 12.14 | 11.58 | 1.02 | same |
| 100 | 0.95 | hrnn | K256 ef50 th256 m20 | 1,168 | 7,443 | 12,865 | 10,281 | 6.37 | 11.01 | 8.80 | 1.01 | same |
| 100 | 0.95 | arc | sl_k100_e8_l5_o64p16D:pl g64 | 1,619 | 11,160 | 20,372 | 20,405 | 6.89 | 12.58 | 12.61 | 1.02 | same |
| 100 | 0.99 | hrnn | K256 ef100 th256 m50 | 593 | 3,749 | 6,479 | 5,144 | 6.32 | 10.92 | 8.67 | 1.01 | same |
| 100 | 0.99 | arc | sl_k100_e24_l5_o64p64D:pl g64 | 831 | 5,771 | 10,487 | 10,834 | 6.94 | 12.61 | 13.03 | 1.02 | same |
| 256 | 0.95 | hrnn | K256 ef50 th256 m30 | 861 | 5,697 | 9,842 | 7,785 | 6.62 | 11.43 | 9.04 | 1.01 | same |
| 256 | 0.95 | arc | sl_k100_e8_l5_o64p16kk:pl g64 | 894 | 6,491 | 11,635 | 12,568 | 7.26 | 13.02 | 14.07 | 1.05 | same |
| 256 | 0.99 | hrnn | K256 ef20 th256 m100 | 389 | 2,406 | 4,192 | 3,268 | 6.19 | 10.78 | 8.41 | 1.01 | same |
| 256 | 0.99 | arc | sl_k100_e24_l5_o64p64kk:pl g64 | 504 | 3,633 | 6,468 | 7,218 | 7.21 | 12.83 | 14.32 | 1.01 | same |

QPS ratio arc / HRNN:

| k | target | T1 | T8 | T16 | T32 |
|---|---|---|---|---|---|
| 10 | 0.95 | 1.75 | 1.76 | 1.80 | 2.15 |
| 10 | 0.99 | 1.46 | 1.50 | 1.56 | 1.88 |
| 100 | 0.95 | 1.39 | 1.50 | 1.58 | 1.98 |
| 100 | 0.99 | 1.40 | 1.54 | 1.62 | 2.11 |
| 256 | 0.95 | 1.04 | 1.14 | 1.18 | 1.61 |
| 256 | 0.99 | 1.30 | 1.51 | 1.54 | 2.21 |

Sentinel (HRNN T32 once more at the end of the job): QPS change +0.8% to +1.0% over 6 cells.

Determinism: every cell same (recall, micro recall, precision, returned within 1e-6 of the reference; one result hash across thread counts and placements; HRNN hash = Stage-1 dump hash)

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
| 10 | 0.95 | hrnn | K256 ef10 th20 m5 | 6,284 | 27,907 | 50,636 | 41,285 | 4.44 | 8.06 | 6.57 | 0.99 | same |
| 10 | 0.95 | arc | sl_k100_e8_l2:pl g64 | 6,584 | 28,805 | 46,549 | 28,420 | 4.38 | 7.07 | 4.32 | 1.03 | same |
| 10 | 0.99 | hrnn | K256 ef20 th50 m10 | 3,404 | 15,611 | 28,220 | 36,371 | 4.59 | 8.29 | 10.69 | 1.00 | same |
| 10 | 0.99 | arc | sl_k100_e12_l5_o64p32kk:pl g64 | 1,894 | 8,673 | 15,911 | 21,271 | 4.58 | 8.40 | 11.23 | 1.01 | same |
| 100 | 0.95 | hrnn | K256 ef20 th256 m3 | 2,301 | 10,506 | 19,040 | 24,075 | 4.57 | 8.27 | 10.46 | 1.00 | same |
| 100 | 0.95 | arc | sl_k100_e24_l5_o64p16D:pl g64 | 1,516 | 6,910 | 12,596 | 17,169 | 4.56 | 8.31 | 11.33 | 1.02 | same |
| 100 | 0.99 | hrnn | K256 ef20 th256 m30 | 651 | 3,049 | 5,482 | 6,972 | 4.68 | 8.42 | 10.70 | 0.99 | same |
| 100 | 0.99 | arc | sl_k100_e16_l5_o64p64D:pl g64 | 652 | 2,962 | 5,389 | 7,422 | 4.54 | 8.26 | 11.38 | 1.03 | same |
| 256 | 0.95 | hrnn | K256 ef10 th256 m30 | 657 | 3,036 | 5,439 | 7,191 | 4.62 | 8.27 | 10.94 | 0.99 | same |
| 256 | 0.95 | arc | sl_k100_e8_l2_o64p32kk:pl g64 | 500 | 2,432 | 4,385 | 5,970 | 4.86 | 8.77 | 11.94 | 1.02 | same |
| 256 | 0.99 | hrnn | K256 ef20 th256 m150 | 180 | 836 | 1,489 | 1,931 | 4.64 | 8.26 | 10.72 | 0.99 | same |
| 256 | 0.99 | arc | sl_k100_e8_l2_o64p128kk:pl g64 | 251 | 1,216 | 1,356 | 2,946 | 4.84 | 5.39 | 11.72 | 1.02 | same |

QPS ratio arc / HRNN:

| k | target | T1 | T8 | T16 | T32 |
|---|---|---|---|---|---|
| 10 | 0.95 | 1.05 | 1.03 | 0.92 | 0.69 |
| 10 | 0.99 | 0.56 | 0.56 | 0.56 | 0.58 |
| 100 | 0.95 | 0.66 | 0.66 | 0.66 | 0.71 |
| 100 | 0.99 | 1.00 | 0.97 | 0.98 | 1.06 |
| 256 | 0.95 | 0.76 | 0.80 | 0.81 | 0.83 |
| 256 | 0.99 | 1.39 | 1.45 | 0.91 | 1.53 |

Sentinel (HRNN T32 once more at the end of the job): QPS change +0.1% to +1.9% over 6 cells.

Determinism: every cell same (recall, micro recall, precision, returned within 1e-6 of the reference; one result hash across thread counts and placements; HRNN hash = Stage-1 dump hash)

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
| 10 | 0.95 | hrnn | K256 ef100 th100 m20 | 564 | 2,247 | 4,047 | 5,471 | 3.99 | 7.18 | 9.71 | 0.99 | same |
| 10 | 0.95 | arc | sl_k100_e16_l5_o64p32D:pl g64 | 962 | 4,279 | 7,687 | 10,311 | 4.45 | 7.99 | 10.72 | 1.00 | same |
| 10 | 0.99 | hrnn | K256 ef200 th200 m50 | 210 | 871 | 1,558 | 2,051 | 4.14 | 7.41 | 9.76 | 0.99 | same |
| 10 | 0.99 | arc | sl_k100_e24_l5_o64p192D:pl g64 | 261 | 1,152 | 2,070 | 2,756 | 4.41 | 7.93 | 10.56 | 0.99 | same |
| 100 | 0.95 | hrnn | K256 ef100 th100 m50 | 374 | 1,544 | 2,775 | 3,437 | 4.12 | 7.41 | 9.18 | 0.99 | same |
| 100 | 0.95 | arc | sl_k100_e24_l5_o64p32D:pl g64 | 459 | 2,042 | 3,670 | 4,911 | 4.45 | 8.00 | 10.70 | 0.99 | same |
| 100 | 0.99 | hrnn | K256 ef200 th256 m150 | 99 | 440 | 776 | 847 | 4.46 | 7.86 | 8.59 | 0.99 | same |
| 100 | 0.99 | arc | sl_k100_e24_l3_o64p128D:pl g64 | 216 | 953 | 1,710 | 2,262 | 4.42 | 7.93 | 10.49 | 0.99 | same |
| 256 | 0.95 | hrnn | K256 ef100 th256 m50 | 214 | 910 | 1,622 | 2,146 | 4.25 | 7.58 | 10.03 | 0.99 | same |
| 256 | 0.95 | arc | sl_k100_e24_l2_o64p32kk:pl g64 | 267 | 1,241 | 1,982 | 2,958 | 4.64 | 7.42 | 11.07 | 0.99 | same |
| 256 | 0.99 | hrnn | K256 ef400 th256 m200 | 74 | 327 | 581 | 786 | 4.44 | 7.89 | 10.68 | 0.99 | same |
| 256 | 0.99 | arc | sl_k100_e8_l3_o64p192kk:pl g64 | 112 | 518 | 896 | 1,204 | 4.63 | 8.01 | 10.76 | 0.99 | same |

QPS ratio arc / HRNN:

| k | target | T1 | T8 | T16 | T32 |
|---|---|---|---|---|---|
| 10 | 0.95 | 1.71 | 1.90 | 1.90 | 1.88 |
| 10 | 0.99 | 1.24 | 1.32 | 1.33 | 1.34 |
| 100 | 0.95 | 1.23 | 1.32 | 1.32 | 1.43 |
| 100 | 0.99 | 2.19 | 2.17 | 2.20 | 2.67 |
| 256 | 0.95 | 1.25 | 1.36 | 1.22 | 1.38 |
| 256 | 0.99 | 1.52 | 1.58 | 1.54 | 1.53 |

Sentinel (HRNN T32 once more at the end of the job): QPS change -0.5% to +0.5% over 6 cells.

Determinism: every cell same (recall, micro recall, precision, returned within 1e-6 of the reference; one result hash across thread counts and placements; HRNN hash = Stage-1 dump hash)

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

