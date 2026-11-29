# P3.3 multi-thread throughput (inter-query parallelism, one node per set)

QPS = reps x nq / wall time of one timed pass over the test half (each thread answers whole queries; dynamic schedule, one query per iteration), median over the passes. Placement: T threads on the first T CPUs (numactl --physcpubind, OMP_PROC_BIND=close, OMP_PLACES=threads), memory interleaved over all NUMA nodes; speedup = QPS(T) / QPS(1) in that placement. Bridge = one thread on CPU 0 with memory on node 0 (the Stage-1 placement), shown as QPS x Stage-1 ms / 1000 (1.00: the throughput mode at one thread matches the Stage-1 latency). ratio = QPS arc / QPS HRNN at equal thread count. HRNN: served K = 256 (DP-6 reference); arc: compact tier k_ref 100, W 64, k_pd 100, c2m48. Configurations: the single-thread readout's fastest cell reaching the target.

## sift (p33f_sift; reference results\s1_sift\out)

| k | target | method | cfg | QPS T1 | QPS T8 | QPS T16 | QPS T32 | x T8 | x T16 | x T32 | bridge | det |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.95 | hrnn | K256 ef50 th100 m20 | 2,034 | 14,239 | 25,227 | 20,126 | 7.00 | 12.40 | 9.89 | 1.02 | same |
| 10 | 0.95 | arc | sl_k100_e12_l5_o64p16kk:pl g64 | 3,742 | 25,108 | 43,292 | 42,240 | 6.71 | 11.57 | 11.29 | 1.02 | DIFF |
| 10 | 0.99 | hrnn | K256 ef50 th256 m20 | 1,125 | 7,611 | 13,364 | 10,247 | 6.76 | 11.88 | 9.11 | 1.02 | same |
| 10 | 0.99 | arc | sl_k100_e8_l3_o64p64D:pl g64 | 1,643 | 11,033 | 19,398 | 19,245 | 6.71 | 11.80 | 11.71 | 1.01 | DIFF |
| 100 | 0.95 | hrnn | K256 ef50 th256 m20 | 913 | 7,563 | 13,146 | 10,229 | 8.29 | 14.41 | 11.21 | 1.01 | same |
| 100 | 0.95 | arc | sl_k100_e8_l5_o64p16D:pl g64 | 1,618 | 11,261 | 19,681 | 19,920 | 6.96 | 12.16 | 12.31 | 1.00 | DIFF |
| 100 | 0.99 | hrnn | K256 ef100 th256 m50 | 568 | 3,820 | 6,661 | 5,066 | 6.72 | 11.72 | 8.92 | 1.02 | same |
| 100 | 0.99 | arc | sl_k100_e24_l5_o64p64D:pl g64 | 826 | 5,798 | 10,089 | 10,586 | 7.02 | 12.21 | 12.81 | 1.01 | DIFF |
| 256 | 0.95 | hrnn | K256 ef50 th256 m30 | 799 | 5,799 | 10,187 | 7,729 | 7.26 | 12.75 | 9.68 | 1.01 | same |
| 256 | 0.95 | arc | sl_k100_e8_l5_o64p16kk:pl g64 | 1,018 | 7,155 | 12,386 | 12,948 | 7.03 | 12.17 | 12.72 | 1.23 | DIFF |
| 256 | 0.99 | hrnn | K256 ef20 th256 m100 | 372 | 2,462 | 4,309 | 3,195 | 6.61 | 11.57 | 8.58 | 1.02 | same |
| 256 | 0.99 | arc | sl_k100_e24_l5_o64p64kk:pl g64 | 570 | 3,999 | 6,960 | 7,420 | 7.01 | 12.21 | 13.01 | 1.17 | DIFF |

QPS ratio arc / HRNN:

| k | target | T1 | T8 | T16 | T32 |
|---|---|---|---|---|---|
| 10 | 0.95 | 1.84 | 1.76 | 1.72 | 2.10 |
| 10 | 0.99 | 1.46 | 1.45 | 1.45 | 1.88 |
| 100 | 0.95 | 1.77 | 1.49 | 1.50 | 1.95 |
| 100 | 0.99 | 1.45 | 1.52 | 1.51 | 2.09 |
| 256 | 0.95 | 1.27 | 1.23 | 1.22 | 1.68 |
| 256 | 0.99 | 1.53 | 1.62 | 1.62 | 2.32 |

Sentinel (HRNN T32 once more at the end of the job): QPS change +0.5% to +2.2% over 6 cells.

Determinism: DIFF:

- arc k 10 target 0.95: hashes ['5aed64bb1453c1cf'], ref {'rec': 0.9507023465, 'micro': 0.9617589969, 'prec': 0.997417791869584, 'ret': 8.6458}, tp [(0.95132053, 0.96289686, 0.99750271, 8.6556)]
- arc k 10 target 0.99: hashes ['2450f27fc77403ef'], ref {'rec': 0.9921605729, 'micro': 0.9938867941, 'prec': 0.9974381162920455, 'ret': 8.9354}, tp [(0.99255237, 0.99439995, 0.99741421, 8.9404)]
- arc k 100 target 0.95: hashes ['1057c194cd5893fb'], ref {'rec': 0.954805005, 'micro': 0.9663802234, 'prec': 0.9937518146064308, 'ret': 97.3052}, tp [(0.9545299, 0.9662843, 0.99368064, 97.298)]
- arc k 100 target 0.99: hashes ['3cd502bb561ddb37'], ref {'rec': 0.9926755899, 'micro': 0.9935770099, 'prec': 0.9934158910029359, 'ret': 100.0658}, tp [(0.99274741, 0.99355103, 0.99342287, 100.0628)]
- arc k 256 target 0.95: hashes ['8b8b5082edf8d2e4'], ref {'rec': 0.9588200211, 'micro': 0.9668304117, 'prec': 0.9953284024238587, 'ret': 251.112}, tp [(0.95881984, 0.9669039, 0.99532512, 251.1304)]
- arc k 256 target 0.99: hashes ['c9da42ee8d095459'], ref {'rec': 0.9905719577, 'micro': 0.9916319837, 'prec': 0.9951644944667816, 'ret': 257.5952}, tp [(0.99053703, 0.99164513, 0.9951549, 257.5992)]

Placement ([numa] lines of the job):

- `[numa] T=1 local: numactl --physcpubind=0 --membind=0 -> policy: bind;preferred node: 0;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 ;`
- `[numa] T=1 local: numactl --physcpubind=0 --membind=0 -> policy: bind;preferred node: 0;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 ;`
- `[numa] T=1 inter: numactl --physcpubind=0 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 `
- `[numa] T=1 inter: numactl --physcpubind=0 --interleave=all -> policy: interleave;preferred node: 2 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 2;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 `
- `[numa] T=8 inter: numactl --physcpubind=0,1,2,3,4,5,6,7 --interleave=all -> policy: interleave;preferred node: 4 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 4;physcpubind: 0 1 2 3 4 5 6 7 ;cpubind:`
- `[numa] T=8 inter: numactl --physcpubind=0,1,2,3,4,5,6,7 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 1 2 3 4 5 6 7 ;cpubind:`
- `[numa] T=16 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 `
- `[numa] T=16 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 2 (interleave next);interleavemask: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `

Peak RSS (GB): arc_tp_T16_inter 2.2, arc_tp_T1_inter 2.2, arc_tp_T1_local 2.2, arc_tp_T32_inter 2.2, arc_tp_T8_inter 2.2, hrnn_tp_T16_inter 5.1, hrnn_tp_T1_inter 5.1, hrnn_tp_T1_local 5.1, hrnn_tp_T32_inter 5.1, hrnn_tp_T32_inter_sentinel 5.1, hrnn_tp_T8_inter 5.1

## gist (p33f_gist; reference results\s1_gistm\out)

| k | target | method | cfg | QPS T1 | QPS T8 | QPS T16 | QPS T32 | x T8 | x T16 | x T32 | bridge | det |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.95 | hrnn | K256 ef200 th200 m20 | 102 | 475 | 842 | 1,014 | 4.67 | 8.27 | 9.96 | 0.99 | same |
| 10 | 0.95 | arc | sl_k100_e8_l5_o64p96D:pl g64 | 390 | 1,737 | 3,008 | 4,499 | 4.45 | 7.71 | 11.54 | 0.98 | same |
| 10 | 0.99 | hrnn | K256 ef400 th200 m50 | 52 | 254 | 448 | 551 | 4.83 | 8.55 | 10.49 | 0.99 | same |
| 10 | 0.99 | arc | sl_k100_e12_l3_o64p256kk:pl g64 | 184 | 821 | 1,525 | 2,097 | 4.46 | 8.27 | 11.38 | 0.99 | same |
| 100 | 0.95 | hrnn | K256 ef200 th200 m50 | 55 | 273 | 478 | 472 | 4.94 | 8.66 | 8.55 | 0.99 | same |
| 100 | 0.95 | arc | sl_k100_e8_l5_o64p192D:pl g64 | 133 | 597 | 1,108 | 1,527 | 4.48 | 8.32 | 11.46 | 1.00 | same |
| 100 | 0.99 | hrnn | K256 ef400 th256 m100 | 30 | 152 | 265 | 267 | 5.04 | 8.77 | 8.82 | 0.99 | same |
| 100 | 0.99 | arc | sl_k100_e12_l5_o64p256kk:pl g64 | 115 | 516 | 913 | 1,326 | 4.47 | 7.91 | 11.49 | 1.06 | same |
| 256 | 0.95 | hrnn | K256 ef400 th256 m50 | 45 | 221 | 389 | 478 | 4.89 | 8.62 | 10.60 | 0.99 | same |
| 256 | 0.95 | arc | sl_k100_e8_l5_o64p64kk:pl g64 | 161 | 718 | 1,050 | 1,850 | 4.46 | 6.53 | 11.50 | 1.06 | same |
| 256 | 0.99 | hrnn | K256 ef400 th256 m200 | 21 | 107 | 188 | 236 | 5.10 | 8.96 | 11.25 | 0.99 | same |
| 256 | 0.99 | arc | sl_k100_e16_l5_o64p384D:pl g64 | 71 | 323 | 548 | 779 | 4.53 | 7.69 | 10.93 | 1.01 | same |

QPS ratio arc / HRNN:

| k | target | T1 | T8 | T16 | T32 |
|---|---|---|---|---|---|
| 10 | 0.95 | 3.83 | 3.66 | 3.57 | 4.44 |
| 10 | 0.99 | 3.51 | 3.24 | 3.40 | 3.81 |
| 100 | 0.95 | 2.42 | 2.19 | 2.32 | 3.24 |
| 100 | 0.99 | 3.82 | 3.39 | 3.45 | 4.97 |
| 256 | 0.95 | 3.56 | 3.25 | 2.70 | 3.87 |
| 256 | 0.99 | 3.40 | 3.02 | 2.92 | 3.31 |

Sentinel (HRNN T32 once more at the end of the job): QPS change -1.1% to +1.0% over 6 cells.

Determinism: every cell same (recall, micro recall, precision, returned within 1e-6 of the reference; one result hash across thread counts and placements; HRNN hash = Stage-1 dump hash)

Placement ([numa] lines of the job):

- `[numa] T=1 local: numactl --physcpubind=0 --membind=0 -> policy: bind;preferred node: 0;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 ;`
- `[numa] T=1 local: numactl --physcpubind=0 --membind=0 -> policy: bind;preferred node: 0;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 ;`
- `[numa] T=1 inter: numactl --physcpubind=0 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 `
- `[numa] T=1 inter: numactl --physcpubind=0 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 `
- `[numa] T=8 inter: numactl --physcpubind=0,1,2,3,4,5,6,7 --interleave=all -> policy: interleave;preferred node: 2 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 2;physcpubind: 0 1 2 3 4 5 6 7 ;cpubind:`
- `[numa] T=8 inter: numactl --physcpubind=0,1,2,3,4,5,6,7 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 1 2 3 4 5 6 7 ;cpubind:`
- `[numa] T=16 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 `
- `[numa] T=16 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `

Peak RSS (GB): arc_tp_T16_inter 11.5, arc_tp_T1_inter 11.5, arc_tp_T1_local 11.5, arc_tp_T32_inter 11.5, arc_tp_T8_inter 11.5, hrnn_tp_T16_inter 11.3, hrnn_tp_T1_inter 11.3, hrnn_tp_T1_local 11.3, hrnn_tp_T32_inter 11.3, hrnn_tp_T32_inter_sentinel 11.3, hrnn_tp_T8_inter 11.3

## t2i (p33f_t2i; reference results\s1_t2i\out)

| k | target | method | cfg | QPS T1 | QPS T8 | QPS T16 | QPS T32 | x T8 | x T16 | x T32 | bridge | det |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.95 | hrnn | K256 ef10 th256 m5 | 3,205 | 22,896 | 41,381 | 36,709 | 7.14 | 12.91 | 11.45 | 0.99 | same |
| 10 | 0.95 | arc | sl_k100_e12_l3_o64p8D:pl g64 | 6,295 | 39,654 | 67,634 | 62,560 | 6.30 | 10.74 | 9.94 | 0.95 | same |
| 10 | 0.99 | hrnn | K256 ef10 th200 m30 | 1,330 | 9,481 | 17,282 | 17,874 | 7.13 | 12.99 | 13.44 | 0.99 | same |
| 10 | 0.99 | arc | sl_k100_e8_l5_o64p32D:pl g64 | 3,079 | 20,189 | 35,614 | 32,519 | 6.56 | 11.57 | 10.56 | 0.97 | same |
| 100 | 0.95 | hrnn | K256 ef10 th200 m20 | 1,722 | 11,990 | 21,329 | 22,524 | 6.96 | 12.38 | 13.08 | 0.98 | same |
| 100 | 0.95 | arc | sl_k100_e24_l5_o64p16D:pl g64 | 2,298 | 15,318 | 26,934 | 25,940 | 6.67 | 11.72 | 11.29 | 0.99 | same |
| 100 | 0.99 | hrnn | K256 ef100 th256 m50 | 720 | 5,175 | 9,204 | 10,094 | 7.18 | 12.78 | 14.01 | 0.99 | same |
| 100 | 0.99 | arc | sl_k100_e16_l5_o64p64D:pl g64 | 1,208 | 8,083 | 14,181 | 14,663 | 6.69 | 11.73 | 12.13 | 0.99 | same |
| 256 | 0.95 | hrnn | K256 ef20 th256 m30 | 1,042 | 7,941 | 14,294 | 14,919 | 7.62 | 13.72 | 14.32 | 1.00 | same |
| 256 | 0.95 | arc | sl_k100_e24_l5_o64p16kk:pl g64 | 1,412 | 9,484 | 16,675 | 17,367 | 6.72 | 11.81 | 12.30 | 1.16 | same |
| 256 | 0.99 | hrnn | K256 ef20 th256 m100 | 517 | 3,616 | 6,451 | 6,754 | 7.00 | 12.48 | 13.07 | 0.99 | same |
| 256 | 0.99 | arc | sl_k100_e16_l5_o64p64kk:pl g64 | 802 | 5,429 | 9,468 | 10,211 | 6.77 | 11.81 | 12.74 | 1.17 | same |

QPS ratio arc / HRNN:

| k | target | T1 | T8 | T16 | T32 |
|---|---|---|---|---|---|
| 10 | 0.95 | 1.96 | 1.73 | 1.63 | 1.70 |
| 10 | 0.99 | 2.31 | 2.13 | 2.06 | 1.82 |
| 100 | 0.95 | 1.33 | 1.28 | 1.26 | 1.15 |
| 100 | 0.99 | 1.68 | 1.56 | 1.54 | 1.45 |
| 256 | 0.95 | 1.36 | 1.19 | 1.17 | 1.16 |
| 256 | 0.99 | 1.55 | 1.50 | 1.47 | 1.51 |

Sentinel (HRNN T32 once more at the end of the job): QPS change +0.1% to +1.8% over 6 cells.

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

Peak RSS (GB): arc_tp_T16_inter 3.0, arc_tp_T1_inter 3.0, arc_tp_T1_local 3.0, arc_tp_T32_inter 3.0, arc_tp_T8_inter 3.0, hrnn_tp_T16_inter 5.7, hrnn_tp_T1_inter 5.7, hrnn_tp_T1_local 5.7, hrnn_tp_T32_inter 5.7, hrnn_tp_T32_inter_sentinel 5.7, hrnn_tp_T8_inter 5.7

## msmarco (p33f_msmarco; reference results\s1_msmarco\out)

| k | target | method | cfg | QPS T1 | QPS T8 | QPS T16 | QPS T32 | x T8 | x T16 | x T32 | bridge | det |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.95 | hrnn | K256 ef10 th20 m5 | 6,396 | 27,692 | 50,367 | 59,833 | 4.33 | 7.87 | 9.35 | 1.00 | same |
| 10 | 0.95 | arc | sl_k100_e8_l2:pl g64 | 6,438 | 28,966 | 41,895 | 28,987 | 4.50 | 6.51 | 4.50 | 1.01 | same |
| 10 | 0.99 | hrnn | K256 ef20 th50 m10 | 3,444 | 15,580 | 28,137 | 36,345 | 4.52 | 8.17 | 10.55 | 1.00 | same |
| 10 | 0.99 | arc | sl_k100_e12_l5_o64p32kk:pl g64 | 1,898 | 8,725 | 15,911 | 21,211 | 4.60 | 8.38 | 11.17 | 1.03 | same |
| 100 | 0.95 | hrnn | K256 ef20 th256 m3 | 2,335 | 10,525 | 18,946 | 24,012 | 4.51 | 8.11 | 10.28 | 1.00 | same |
| 100 | 0.95 | arc | sl_k100_e24_l5_o64p16D:pl g64 | 1,478 | 6,925 | 12,613 | 17,437 | 4.69 | 8.53 | 11.80 | 1.02 | same |
| 100 | 0.99 | hrnn | K256 ef20 th256 m30 | 667 | 3,055 | 5,458 | 6,956 | 4.58 | 8.18 | 10.43 | 1.00 | same |
| 100 | 0.99 | arc | sl_k100_e16_l5_o64p64D:pl g64 | 640 | 2,961 | 5,383 | 7,503 | 4.62 | 8.41 | 11.72 | 1.01 | same |
| 256 | 0.95 | hrnn | K256 ef10 th256 m30 | 669 | 3,039 | 5,417 | 7,210 | 4.54 | 8.09 | 10.77 | 1.00 | same |
| 256 | 0.95 | arc | sl_k100_e8_l2_o64p32kk:pl g64 | 518 | 2,434 | 4,337 | 6,180 | 4.70 | 8.37 | 11.92 | 1.09 | same |
| 256 | 0.99 | hrnn | K256 ef20 th256 m150 | 188 | 836 | 1,486 | 1,956 | 4.46 | 7.92 | 10.42 | 1.00 | same |
| 256 | 0.99 | arc | sl_k100_e8_l2_o64p128kk:pl g64 | 261 | 1,216 | 1,837 | 3,036 | 4.66 | 7.04 | 11.63 | 1.09 | same |

QPS ratio arc / HRNN:

| k | target | T1 | T8 | T16 | T32 |
|---|---|---|---|---|---|
| 10 | 0.95 | 1.01 | 1.05 | 0.83 | 0.48 |
| 10 | 0.99 | 0.55 | 0.56 | 0.57 | 0.58 |
| 100 | 0.95 | 0.63 | 0.66 | 0.67 | 0.73 |
| 100 | 0.99 | 0.96 | 0.97 | 0.99 | 1.08 |
| 256 | 0.95 | 0.77 | 0.80 | 0.80 | 0.86 |
| 256 | 0.99 | 1.39 | 1.45 | 1.24 | 1.55 |

Sentinel (HRNN T32 once more at the end of the job): QPS change -0.3% to +0.7% over 6 cells.

Determinism: every cell same (recall, micro recall, precision, returned within 1e-6 of the reference; one result hash across thread counts and placements; HRNN hash = Stage-1 dump hash)

Placement ([numa] lines of the job):

- `[numa] T=1 local: numactl --physcpubind=0 --membind=0 -> policy: bind;preferred node: 0;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 ;`
- `[numa] T=1 local: numactl --physcpubind=0 --membind=0 -> policy: bind;preferred node: 0;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 ;`
- `[numa] T=1 inter: numactl --physcpubind=0 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 `
- `[numa] T=1 inter: numactl --physcpubind=0 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 `
- `[numa] T=8 inter: numactl --physcpubind=0,1,2,3,4,5,6,7 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 1 2 3 4 5 6 7 ;cpubind:`
- `[numa] T=8 inter: numactl --physcpubind=0,1,2,3,4,5,6,7 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 1 2 3 4 5 6 7 ;cpubind:`
- `[numa] T=16 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15 --interleave=all -> policy: interleave;preferred node: 1 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 1;physcpubind: 0 `
- `[numa] T=16 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15 --interleave=all -> policy: interleave;preferred node: 2 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 2;physcpubind: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 2 (interleave next);interleavemask: 0 `

Peak RSS (GB): arc_tp_T16_inter 12.2, arc_tp_T1_inter 12.2, arc_tp_T1_local 12.2, arc_tp_T32_inter 12.2, arc_tp_T8_inter 12.2, hrnn_tp_T16_inter 11.8, hrnn_tp_T1_inter 11.8, hrnn_tp_T1_local 11.8, hrnn_tp_T32_inter 11.8, hrnn_tp_T32_inter_sentinel 11.8, hrnn_tp_T8_inter 11.8

## msong (p33f_msong; reference results\p21_msong\out)

| k | target | method | cfg | QPS T1 | QPS T8 | QPS T16 | QPS T32 | x T8 | x T16 | x T32 | bridge | det |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.95 | hrnn | K256 ef20 th100 m10 | 1,785 | 8,736 | 17,502 | 26,161 | 4.90 | 9.81 | 14.66 | 0.99 | same |
| 10 | 0.95 | arc | sl_k100_e8_l3_o64p16D:pl g64 | 3,178 | 15,215 | 30,538 | 38,395 | 4.79 | 9.61 | 12.08 | 0.97 | same |
| 10 | 0.99 | hrnn | K256 ef50 th256 m10 | 859 | 4,053 | 8,502 | 11,937 | 4.72 | 9.90 | 13.90 | 0.99 | same |
| 10 | 0.99 | arc | sl_k100_e8_l2_o64p32kk:pl g64 | 2,048 | 9,857 | 19,949 | 28,027 | 4.81 | 9.74 | 13.69 | 0.99 | same |
| 100 | 0.95 | hrnn | K256 ef20 th256 m10 | 895 | 4,466 | 9,322 | 12,929 | 4.99 | 10.42 | 14.45 | 0.99 | same |
| 100 | 0.95 | arc | sl_k100_e8_l5_o64p16D:pl g64 | 1,590 | 7,734 | 15,636 | 21,968 | 4.86 | 9.83 | 13.81 | 1.00 | same |
| 100 | 0.99 | hrnn | K256 ef50 th256 m30 | 415 | 2,103 | 4,384 | 5,656 | 5.07 | 10.56 | 13.63 | 0.99 | same |
| 100 | 0.99 | arc | sl_k100_e16_l5_o64p64D:pl g64 | 865 | 4,215 | 8,387 | 11,929 | 4.87 | 9.69 | 13.79 | 0.99 | same |
| 256 | 0.95 | hrnn | K256 ef20 th256 m20 | 569 | 2,874 | 5,975 | 7,904 | 5.05 | 10.50 | 13.89 | 0.99 | same |
| 256 | 0.95 | arc | sl_k100_e8_l5_o64p16D:pl g64 | 1,019 | 5,104 | 9,948 | 14,268 | 5.01 | 9.76 | 14.00 | 1.01 | same |
| 256 | 0.99 | hrnn | K256 ef100 th256 m50 | 291 | 1,464 | 3,056 | 3,786 | 5.04 | 10.51 | 13.02 | 0.99 | same |
| 256 | 0.99 | arc | sl_k100_e8_l5_o64p64D:pl g64 | 598 | 3,011 | 5,861 | 8,312 | 5.03 | 9.79 | 13.89 | 1.00 | same |

QPS ratio arc / HRNN:

| k | target | T1 | T8 | T16 | T32 |
|---|---|---|---|---|---|
| 10 | 0.95 | 1.78 | 1.74 | 1.74 | 1.47 |
| 10 | 0.99 | 2.38 | 2.43 | 2.35 | 2.35 |
| 100 | 0.95 | 1.78 | 1.73 | 1.68 | 1.70 |
| 100 | 0.99 | 2.08 | 2.00 | 1.91 | 2.11 |
| 256 | 0.95 | 1.79 | 1.78 | 1.66 | 1.81 |
| 256 | 0.99 | 2.06 | 2.06 | 1.92 | 2.20 |

Sentinel (HRNN T32 once more at the end of the job): QPS change -0.1% to +2.1% over 6 cells.

Determinism: every cell same (recall, micro recall, precision, returned within 1e-6 of the reference; one result hash across thread counts and placements; HRNN hash = Stage-1 dump hash)

Placement ([numa] lines of the job):

- `[numa] T=1 local: numactl --physcpubind=0 --membind=0 -> policy: bind;preferred node: 0;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 ;`
- `[numa] T=1 local: numactl --physcpubind=0 --membind=0 -> policy: bind;preferred node: 0;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 ;`
- `[numa] T=1 inter: numactl --physcpubind=0 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 `
- `[numa] T=1 inter: numactl --physcpubind=0 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 `
- `[numa] T=8 inter: numactl --physcpubind=0,1,2,3,4,5,6,7 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 1 2 3 4 5 6 7 ;cpubind:`
- `[numa] T=8 inter: numactl --physcpubind=0,1,2,3,4,5,6,7 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 1 2 3 4 5 6 7 ;cpubind:`
- `[numa] T=16 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15 --interleave=all -> policy: interleave;preferred node: 2 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 2;physcpubind: 0 `
- `[numa] T=16 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 2 (interleave next);interleavemask: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 2 (interleave next);interleavemask: 0 `

Peak RSS (GB): arc_tp_T16_inter 5.4, arc_tp_T1_inter 5.4, arc_tp_T1_local 5.4, arc_tp_T32_inter 5.4, arc_tp_T8_inter 5.4, hrnn_tp_T16_inter 7.2, hrnn_tp_T1_inter 7.2, hrnn_tp_T1_local 7.2, hrnn_tp_T32_inter 7.2, hrnn_tp_T32_inter_sentinel 7.2, hrnn_tp_T8_inter 7.2

## dbpedia (p33f_dbpedia; reference results\p21_dbpedia\out)

| k | target | method | cfg | QPS T1 | QPS T8 | QPS T16 | QPS T32 | x T8 | x T16 | x T32 | bridge | det |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.95 | hrnn | K256 ef100 th100 m20 | 564 | 2,247 | 4,038 | 5,471 | 3.99 | 7.16 | 9.71 | 0.99 | same |
| 10 | 0.95 | arc | sl_k100_e16_l5_o64p32D:pl g64 | 961 | 4,277 | 7,692 | 10,345 | 4.45 | 8.00 | 10.76 | 0.98 | same |
| 10 | 0.99 | hrnn | K256 ef200 th200 m50 | 210 | 871 | 1,557 | 2,049 | 4.14 | 7.40 | 9.74 | 1.00 | same |
| 10 | 0.99 | arc | sl_k100_e24_l5_o64p192D:pl g64 | 262 | 1,151 | 2,068 | 2,769 | 4.40 | 7.90 | 10.58 | 0.98 | same |
| 100 | 0.95 | hrnn | K256 ef100 th100 m50 | 375 | 1,546 | 2,772 | 3,415 | 4.12 | 7.39 | 9.10 | 1.00 | same |
| 100 | 0.95 | arc | sl_k100_e24_l5_o64p32D:pl g64 | 462 | 2,043 | 3,672 | 4,937 | 4.42 | 7.95 | 10.69 | 0.98 | same |
| 100 | 0.99 | hrnn | K256 ef200 th256 m150 | 99 | 441 | 769 | 838 | 4.46 | 7.79 | 8.48 | 1.00 | same |
| 100 | 0.99 | arc | sl_k100_e24_l3_o64p128D:pl g64 | 217 | 951 | 1,709 | 2,272 | 4.38 | 7.88 | 10.48 | 0.98 | same |
| 256 | 0.95 | hrnn | K256 ef100 th256 m50 | 214 | 910 | 1,622 | 2,133 | 4.25 | 7.57 | 9.95 | 1.00 | same |
| 256 | 0.95 | arc | sl_k100_e24_l2_o64p32kk:pl g64 | 278 | 1,239 | 2,152 | 2,978 | 4.45 | 7.73 | 10.70 | 1.03 | same |
| 256 | 0.99 | hrnn | K256 ef400 th256 m200 | 74 | 327 | 580 | 785 | 4.43 | 7.87 | 10.65 | 1.00 | same |
| 256 | 0.99 | arc | sl_k100_e8_l3_o64p192kk:pl g64 | 117 | 517 | 913 | 1,215 | 4.43 | 7.84 | 10.43 | 1.03 | same |

QPS ratio arc / HRNN:

| k | target | T1 | T8 | T16 | T32 |
|---|---|---|---|---|---|
| 10 | 0.95 | 1.71 | 1.90 | 1.90 | 1.89 |
| 10 | 0.99 | 1.24 | 1.32 | 1.33 | 1.35 |
| 100 | 0.95 | 1.23 | 1.32 | 1.32 | 1.45 |
| 100 | 0.99 | 2.19 | 2.16 | 2.22 | 2.71 |
| 256 | 0.95 | 1.30 | 1.36 | 1.33 | 1.40 |
| 256 | 0.99 | 1.58 | 1.58 | 1.57 | 1.55 |

Sentinel (HRNN T32 once more at the end of the job): QPS change +0.2% to +1.0% over 6 cells.

Determinism: every cell same (recall, micro recall, precision, returned within 1e-6 of the reference; one result hash across thread counts and placements; HRNN hash = Stage-1 dump hash)

Placement ([numa] lines of the job):

- `[numa] T=1 local: numactl --physcpubind=0 --membind=0 -> policy: bind;preferred node: 0;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 ;`
- `[numa] T=1 local: numactl --physcpubind=0 --membind=0 -> policy: bind;preferred node: 0;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 ;`
- `[numa] T=1 inter: numactl --physcpubind=0 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 `
- `[numa] T=1 inter: numactl --physcpubind=0 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 `
- `[numa] T=8 inter: numactl --physcpubind=0,1,2,3,4,5,6,7 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 1 2 3 4 5 6 7 ;cpubind:`
- `[numa] T=8 inter: numactl --physcpubind=0,1,2,3,4,5,6,7 --interleave=all -> policy: interleave;preferred node: 1 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 1;physcpubind: 0 1 2 3 4 5 6 7 ;cpubind:`
- `[numa] T=16 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15 --interleave=all -> policy: interleave;preferred node: 4 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 4;physcpubind: 0 `
- `[numa] T=16 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15 --interleave=all -> policy: interleave;preferred node: 2 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 2;physcpubind: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `

Peak RSS (GB): arc_tp_T16_inter 17.5, arc_tp_T1_inter 17.5, arc_tp_T1_local 17.5, arc_tp_T32_inter 17.5, arc_tp_T8_inter 17.5, hrnn_tp_T16_inter 15.2, hrnn_tp_T1_inter 15.2, hrnn_tp_T1_local 15.2, hrnn_tp_T32_inter 15.2, hrnn_tp_T32_inter_sentinel 15.2, hrnn_tp_T8_inter 15.2

