# Multi-thread throughput (inter-query parallelism, one node per set)

QPS = reps x nq / wall time of one timed pass over the test half (each thread answers whole queries; dynamic schedule, one query per iteration), fastest pass (highest QPS; column qps_median of the csv). Placement: T threads on the first T CPUs (numactl --physcpubind, OMP_PROC_BIND=close, OMP_PLACES=threads), memory interleaved over all NUMA nodes; speedup = QPS(T) / QPS(1) in that placement. Bridge = one thread on CPU 0 with memory on node 0 (the s1 placement), shown as QPS x s1 ms / 1000 (1.00: the throughput mode at one thread matches the s1 latency). ratio = QPS arc / QPS HRNN at equal thread count. HRNN: served K = 256 (matched HRNN index); arc: compact tier k_ref 100, W 64, k_pd 100, c2m48. Configurations: the single-thread readout's fastest cell reaching the target.

## sift (p33f_sift; reference results\s1_sift\out)

| k | target | method | cfg | QPS T1 | QPS T8 | QPS T16 | QPS T32 | x T8 | x T16 | x T32 | bridge | det |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.95 | hrnn | K256 ef50 th100 m20 | 2,060 | 14,346 | 25,276 | 20,177 | 6.96 | 12.27 | 9.79 | 1.02 | same |
| 10 | 0.95 | arc | sl_k100_e12_l5_o64p16kk:pl g64 | 3,744 | 25,192 | 43,345 | 42,443 | 6.73 | 11.58 | 11.34 | 1.02 | DIFF |
| 10 | 0.99 | hrnn | K256 ef50 th256 m20 | 1,135 | 7,628 | 13,382 | 10,279 | 6.72 | 11.79 | 9.06 | 1.02 | same |
| 10 | 0.99 | arc | sl_k100_e8_l3_o64p64D:pl g64 | 1,644 | 11,039 | 19,458 | 19,287 | 6.71 | 11.83 | 11.73 | 1.01 | DIFF |
| 100 | 0.95 | hrnn | K256 ef50 th256 m20 | 1,099 | 7,598 | 13,167 | 10,261 | 6.92 | 11.99 | 9.34 | 1.01 | same |
| 100 | 0.95 | arc | sl_k100_e8_l5_o64p16D:pl g64 | 1,620 | 11,270 | 19,773 | 19,921 | 6.96 | 12.20 | 12.30 | 1.02 | DIFF |
| 100 | 0.99 | hrnn | K256 ef100 th256 m50 | 571 | 3,833 | 6,670 | 5,071 | 6.71 | 11.68 | 8.88 | 1.02 | same |
| 100 | 0.99 | arc | sl_k100_e24_l5_o64p64D:pl g64 | 828 | 5,801 | 10,175 | 10,601 | 7.01 | 12.29 | 12.81 | 1.01 | DIFF |
| 256 | 0.95 | hrnn | K256 ef50 th256 m30 | 844 | 5,807 | 10,202 | 7,757 | 6.88 | 12.09 | 9.19 | 1.01 | same |
| 256 | 0.95 | arc | sl_k100_e8_l5_o64p16kk:pl g64 | 1,018 | 7,164 | 12,445 | 13,000 | 7.03 | 12.22 | 12.76 | 1.24 | DIFF |
| 256 | 0.99 | hrnn | K256 ef20 th256 m100 | 373 | 2,465 | 4,319 | 3,198 | 6.62 | 11.59 | 8.58 | 1.02 | same |
| 256 | 0.99 | arc | sl_k100_e24_l5_o64p64kk:pl g64 | 571 | 4,026 | 6,997 | 7,473 | 7.05 | 12.25 | 13.08 | 1.17 | DIFF |

QPS ratio arc / HRNN:

| k | target | T1 | T8 | T16 | T32 |
|---|---|---|---|---|---|
| 10 | 0.95 | 1.82 | 1.76 | 1.71 | 2.10 |
| 10 | 0.99 | 1.45 | 1.45 | 1.45 | 1.88 |
| 100 | 0.95 | 1.47 | 1.48 | 1.50 | 1.94 |
| 100 | 0.99 | 1.45 | 1.51 | 1.53 | 2.09 |
| 256 | 0.95 | 1.21 | 1.23 | 1.22 | 1.68 |
| 256 | 0.99 | 1.53 | 1.63 | 1.62 | 2.34 |

Sentinel (HRNN T32 once more at the end of the job): QPS change +0.2% to +2.1% over 6 cells.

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
| 10 | 0.95 | hrnn | K256 ef200 th200 m20 | 102 | 475 | 843 | 1,020 | 4.66 | 8.27 | 10.00 | 0.99 | same |
| 10 | 0.95 | arc | sl_k100_e8_l5_o64p96D:pl g64 | 390 | 1,741 | 3,240 | 4,526 | 4.46 | 8.30 | 11.60 | 0.98 | same |
| 10 | 0.99 | hrnn | K256 ef400 th200 m50 | 53 | 254 | 449 | 552 | 4.83 | 8.54 | 10.50 | 0.99 | same |
| 10 | 0.99 | arc | sl_k100_e12_l3_o64p256kk:pl g64 | 184 | 822 | 1,525 | 2,099 | 4.46 | 8.27 | 11.39 | 0.99 | same |
| 100 | 0.95 | hrnn | K256 ef200 th200 m50 | 55 | 273 | 478 | 475 | 4.95 | 8.66 | 8.60 | 0.99 | same |
| 100 | 0.95 | arc | sl_k100_e8_l5_o64p192D:pl g64 | 133 | 598 | 1,108 | 1,528 | 4.48 | 8.31 | 11.46 | 1.00 | same |
| 100 | 0.99 | hrnn | K256 ef400 th256 m100 | 30 | 152 | 265 | 267 | 5.04 | 8.77 | 8.83 | 0.99 | same |
| 100 | 0.99 | arc | sl_k100_e12_l5_o64p256kk:pl g64 | 115 | 516 | 955 | 1,332 | 4.47 | 8.27 | 11.54 | 1.06 | same |
| 256 | 0.95 | hrnn | K256 ef400 th256 m50 | 45 | 221 | 389 | 478 | 4.90 | 8.62 | 10.60 | 0.99 | same |
| 256 | 0.95 | arc | sl_k100_e8_l5_o64p64kk:pl g64 | 161 | 720 | 1,325 | 1,859 | 4.47 | 8.23 | 11.54 | 1.06 | same |
| 256 | 0.99 | hrnn | K256 ef400 th256 m200 | 21 | 107 | 188 | 236 | 5.11 | 8.99 | 11.27 | 0.99 | same |
| 256 | 0.99 | arc | sl_k100_e16_l5_o64p384D:pl g64 | 71 | 323 | 597 | 781 | 4.53 | 8.37 | 10.96 | 1.01 | same |

QPS ratio arc / HRNN:

| k | target | T1 | T8 | T16 | T32 |
|---|---|---|---|---|---|
| 10 | 0.95 | 3.83 | 3.66 | 3.84 | 4.44 |
| 10 | 0.99 | 3.51 | 3.24 | 3.40 | 3.81 |
| 100 | 0.95 | 2.42 | 2.19 | 2.32 | 3.22 |
| 100 | 0.99 | 3.82 | 3.39 | 3.61 | 4.99 |
| 256 | 0.95 | 3.57 | 3.26 | 3.40 | 3.89 |
| 256 | 0.99 | 3.40 | 3.02 | 3.17 | 3.31 |

Sentinel (HRNN T32 once more at the end of the job): QPS change -1.3% to +0.9% over 6 cells.

Determinism: every cell same (recall, micro recall, precision, returned within 1e-6 of the reference; one result hash across thread counts and placements; HRNN hash = s1 dump hash)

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
| 10 | 0.95 | hrnn | K256 ef10 th256 m5 | 3,320 | 22,910 | 41,402 | 36,717 | 6.90 | 12.47 | 11.06 | 0.99 | same |
| 10 | 0.95 | arc | sl_k100_e12_l3_o64p8D:pl g64 | 6,312 | 39,788 | 68,038 | 62,854 | 6.30 | 10.78 | 9.96 | 0.95 | same |
| 10 | 0.99 | hrnn | K256 ef10 th200 m30 | 1,349 | 9,481 | 17,348 | 17,899 | 7.03 | 12.86 | 13.27 | 0.99 | same |
| 10 | 0.99 | arc | sl_k100_e8_l5_o64p32D:pl g64 | 3,079 | 20,215 | 35,684 | 32,633 | 6.56 | 11.59 | 10.60 | 0.97 | same |
| 100 | 0.95 | hrnn | K256 ef10 th200 m20 | 1,726 | 11,995 | 21,408 | 22,534 | 6.95 | 12.40 | 13.05 | 0.98 | same |
| 100 | 0.95 | arc | sl_k100_e24_l5_o64p16D:pl g64 | 2,298 | 15,319 | 26,944 | 26,008 | 6.67 | 11.72 | 11.32 | 0.99 | same |
| 100 | 0.99 | hrnn | K256 ef100 th256 m50 | 731 | 5,176 | 9,214 | 10,102 | 7.08 | 12.60 | 13.82 | 0.99 | same |
| 100 | 0.99 | arc | sl_k100_e16_l5_o64p64D:pl g64 | 1,210 | 8,090 | 14,215 | 14,687 | 6.69 | 11.75 | 12.14 | 0.99 | same |
| 256 | 0.95 | hrnn | K256 ef20 th256 m30 | 1,120 | 7,943 | 14,331 | 14,934 | 7.09 | 12.79 | 13.33 | 1.00 | same |
| 256 | 0.95 | arc | sl_k100_e24_l5_o64p16kk:pl g64 | 1,413 | 9,505 | 16,720 | 17,379 | 6.73 | 11.83 | 12.30 | 1.16 | same |
| 256 | 0.99 | hrnn | K256 ef20 th256 m100 | 523 | 3,616 | 6,484 | 6,755 | 6.92 | 12.40 | 12.92 | 1.00 | same |
| 256 | 0.99 | arc | sl_k100_e16_l5_o64p64kk:pl g64 | 803 | 5,433 | 9,491 | 10,215 | 6.77 | 11.82 | 12.73 | 1.17 | same |

QPS ratio arc / HRNN:

| k | target | T1 | T8 | T16 | T32 |
|---|---|---|---|---|---|
| 10 | 0.95 | 1.90 | 1.74 | 1.64 | 1.71 |
| 10 | 0.99 | 2.28 | 2.13 | 2.06 | 1.82 |
| 100 | 0.95 | 1.33 | 1.28 | 1.26 | 1.15 |
| 100 | 0.99 | 1.65 | 1.56 | 1.54 | 1.45 |
| 256 | 0.95 | 1.26 | 1.20 | 1.17 | 1.16 |
| 256 | 0.99 | 1.54 | 1.50 | 1.46 | 1.51 |

Sentinel (HRNN T32 once more at the end of the job): QPS change -0.0% to +1.8% over 6 cells.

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

Peak RSS (GB): arc_tp_T16_inter 3.0, arc_tp_T1_inter 3.0, arc_tp_T1_local 3.0, arc_tp_T32_inter 3.0, arc_tp_T8_inter 3.0, hrnn_tp_T16_inter 5.7, hrnn_tp_T1_inter 5.7, hrnn_tp_T1_local 5.7, hrnn_tp_T32_inter 5.7, hrnn_tp_T32_inter_sentinel 5.7, hrnn_tp_T8_inter 5.7

## msmarco (p33f_msmarco; reference results\s1_msmarco\out)

| k | target | method | cfg | QPS T1 | QPS T8 | QPS T16 | QPS T32 | x T8 | x T16 | x T32 | bridge | det |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.95 | hrnn | K256 ef10 th20 m5 | 6,506 | 27,706 | 50,554 | 59,885 | 4.26 | 7.77 | 9.20 | 1.00 | same |
| 10 | 0.95 | arc | sl_k100_e8_l2:pl g64 | 6,674 | 28,967 | 46,875 | 29,400 | 4.34 | 7.02 | 4.40 | 1.02 | same |
| 10 | 0.99 | hrnn | K256 ef20 th50 m10 | 3,487 | 15,596 | 28,141 | 36,395 | 4.47 | 8.07 | 10.44 | 1.00 | same |
| 10 | 0.99 | arc | sl_k100_e12_l5_o64p32kk:pl g64 | 1,955 | 8,725 | 15,918 | 21,255 | 4.46 | 8.14 | 10.87 | 1.03 | same |
| 100 | 0.95 | hrnn | K256 ef20 th256 m3 | 2,360 | 10,535 | 18,947 | 24,026 | 4.46 | 8.03 | 10.18 | 1.00 | same |
| 100 | 0.95 | arc | sl_k100_e24_l5_o64p16D:pl g64 | 1,518 | 6,925 | 12,620 | 17,440 | 4.56 | 8.31 | 11.49 | 1.03 | same |
| 100 | 0.99 | hrnn | K256 ef20 th256 m30 | 673 | 3,058 | 5,473 | 6,965 | 4.55 | 8.13 | 10.35 | 1.00 | same |
| 100 | 0.99 | arc | sl_k100_e16_l5_o64p64D:pl g64 | 640 | 2,962 | 5,387 | 7,520 | 4.63 | 8.41 | 11.74 | 1.01 | same |
| 256 | 0.95 | hrnn | K256 ef10 th256 m30 | 688 | 3,044 | 5,422 | 7,214 | 4.42 | 7.88 | 10.48 | 1.00 | same |
| 256 | 0.95 | arc | sl_k100_e8_l2_o64p32kk:pl g64 | 519 | 2,436 | 4,411 | 6,181 | 4.69 | 8.50 | 11.91 | 1.09 | same |
| 256 | 0.99 | hrnn | K256 ef20 th256 m150 | 190 | 837 | 1,488 | 1,958 | 4.40 | 7.82 | 10.29 | 1.00 | same |
| 256 | 0.99 | arc | sl_k100_e8_l2_o64p128kk:pl g64 | 261 | 1,217 | 2,205 | 3,045 | 4.66 | 8.44 | 11.66 | 1.09 | same |

QPS ratio arc / HRNN:

| k | target | T1 | T8 | T16 | T32 |
|---|---|---|---|---|---|
| 10 | 0.95 | 1.03 | 1.05 | 0.93 | 0.49 |
| 10 | 0.99 | 0.56 | 0.56 | 0.57 | 0.58 |
| 100 | 0.95 | 0.64 | 0.66 | 0.67 | 0.73 |
| 100 | 0.99 | 0.95 | 0.97 | 0.98 | 1.08 |
| 256 | 0.95 | 0.75 | 0.80 | 0.81 | 0.86 |
| 256 | 0.99 | 1.37 | 1.45 | 1.48 | 1.56 |

Sentinel (HRNN T32 once more at the end of the job): QPS change -0.4% to +0.5% over 6 cells.

Determinism: every cell same (recall, micro recall, precision, returned within 1e-6 of the reference; one result hash across thread counts and placements; HRNN hash = s1 dump hash)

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
| 10 | 0.95 | hrnn | K256 ef20 th100 m10 | 1,796 | 8,737 | 17,580 | 26,221 | 4.86 | 9.79 | 14.60 | 0.99 | same |
| 10 | 0.95 | arc | sl_k100_e8_l3_o64p16D:pl g64 | 3,181 | 15,225 | 30,936 | 38,411 | 4.79 | 9.72 | 12.07 | 0.97 | same |
| 10 | 0.99 | hrnn | K256 ef50 th256 m10 | 863 | 4,059 | 8,510 | 11,954 | 4.70 | 9.86 | 13.85 | 0.99 | same |
| 10 | 0.99 | arc | sl_k100_e8_l2_o64p32kk:pl g64 | 2,049 | 9,858 | 19,960 | 28,061 | 4.81 | 9.74 | 13.69 | 0.99 | same |
| 100 | 0.95 | hrnn | K256 ef20 th256 m10 | 901 | 4,468 | 9,327 | 12,941 | 4.96 | 10.35 | 14.36 | 0.99 | same |
| 100 | 0.95 | arc | sl_k100_e8_l5_o64p16D:pl g64 | 1,591 | 7,736 | 15,637 | 22,018 | 4.86 | 9.83 | 13.84 | 1.00 | same |
| 100 | 0.99 | hrnn | K256 ef50 th256 m30 | 419 | 2,105 | 4,391 | 5,659 | 5.03 | 10.49 | 13.52 | 0.99 | same |
| 100 | 0.99 | arc | sl_k100_e16_l5_o64p64D:pl g64 | 866 | 4,222 | 8,506 | 11,944 | 4.88 | 9.83 | 13.80 | 0.99 | same |
| 256 | 0.95 | hrnn | K256 ef20 th256 m20 | 571 | 2,878 | 5,985 | 7,913 | 5.04 | 10.49 | 13.86 | 0.99 | same |
| 256 | 0.95 | arc | sl_k100_e8_l5_o64p16D:pl g64 | 1,020 | 5,107 | 10,102 | 14,341 | 5.01 | 9.90 | 14.06 | 1.01 | same |
| 256 | 0.99 | hrnn | K256 ef100 th256 m50 | 291 | 1,466 | 3,064 | 3,802 | 5.04 | 10.53 | 13.07 | 0.99 | same |
| 256 | 0.99 | arc | sl_k100_e8_l5_o64p64D:pl g64 | 599 | 3,014 | 5,929 | 8,337 | 5.03 | 9.90 | 13.93 | 1.00 | same |

QPS ratio arc / HRNN:

| k | target | T1 | T8 | T16 | T32 |
|---|---|---|---|---|---|
| 10 | 0.95 | 1.77 | 1.74 | 1.76 | 1.46 |
| 10 | 0.99 | 2.37 | 2.43 | 2.35 | 2.35 |
| 100 | 0.95 | 1.77 | 1.73 | 1.68 | 1.70 |
| 100 | 0.99 | 2.07 | 2.01 | 1.94 | 2.11 |
| 256 | 0.95 | 1.79 | 1.77 | 1.69 | 1.81 |
| 256 | 0.99 | 2.06 | 2.06 | 1.94 | 2.19 |

Sentinel (HRNN T32 once more at the end of the job): QPS change -0.2% to +1.8% over 6 cells.

Determinism: every cell same (recall, micro recall, precision, returned within 1e-6 of the reference; one result hash across thread counts and placements; HRNN hash = s1 dump hash)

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
| 10 | 0.95 | hrnn | K256 ef100 th100 m20 | 565 | 2,248 | 4,043 | 5,476 | 3.98 | 7.16 | 9.70 | 0.99 | same |
| 10 | 0.95 | arc | sl_k100_e16_l5_o64p32D:pl g64 | 964 | 4,278 | 7,707 | 10,359 | 4.44 | 7.99 | 10.74 | 0.98 | same |
| 10 | 0.99 | hrnn | K256 ef200 th200 m50 | 210 | 872 | 1,558 | 2,051 | 4.14 | 7.40 | 9.74 | 1.00 | same |
| 10 | 0.99 | arc | sl_k100_e24_l5_o64p192D:pl g64 | 262 | 1,152 | 2,069 | 2,769 | 4.40 | 7.90 | 10.57 | 0.98 | same |
| 100 | 0.95 | hrnn | K256 ef100 th100 m50 | 375 | 1,548 | 2,775 | 3,415 | 4.13 | 7.39 | 9.10 | 1.00 | same |
| 100 | 0.95 | arc | sl_k100_e24_l5_o64p32D:pl g64 | 463 | 2,045 | 3,674 | 4,942 | 4.42 | 7.94 | 10.68 | 0.98 | same |
| 100 | 0.99 | hrnn | K256 ef200 th256 m150 | 99 | 441 | 770 | 841 | 4.45 | 7.77 | 8.49 | 1.00 | same |
| 100 | 0.99 | arc | sl_k100_e24_l3_o64p128D:pl g64 | 217 | 954 | 1,711 | 2,275 | 4.39 | 7.87 | 10.47 | 0.98 | same |
| 256 | 0.95 | hrnn | K256 ef100 th256 m50 | 215 | 910 | 1,623 | 2,142 | 4.24 | 7.55 | 9.97 | 1.00 | same |
| 256 | 0.95 | arc | sl_k100_e24_l2_o64p32kk:pl g64 | 279 | 1,240 | 2,226 | 2,981 | 4.44 | 7.97 | 10.68 | 1.03 | same |
| 256 | 0.99 | hrnn | K256 ef400 th256 m200 | 74 | 327 | 580 | 786 | 4.44 | 7.87 | 10.65 | 1.00 | same |
| 256 | 0.99 | arc | sl_k100_e8_l3_o64p192kk:pl g64 | 117 | 517 | 927 | 1,219 | 4.43 | 7.95 | 10.45 | 1.03 | same |

QPS ratio arc / HRNN:

| k | target | T1 | T8 | T16 | T32 |
|---|---|---|---|---|---|
| 10 | 0.95 | 1.71 | 1.90 | 1.91 | 1.89 |
| 10 | 0.99 | 1.24 | 1.32 | 1.33 | 1.35 |
| 100 | 0.95 | 1.23 | 1.32 | 1.32 | 1.45 |
| 100 | 0.99 | 2.19 | 2.16 | 2.22 | 2.70 |
| 256 | 0.95 | 1.30 | 1.36 | 1.37 | 1.39 |
| 256 | 0.99 | 1.58 | 1.58 | 1.60 | 1.55 |

Sentinel (HRNN T32 once more at the end of the job): QPS change +0.1% to +0.7% over 6 cells.

Determinism: every cell same (recall, micro recall, precision, returned within 1e-6 of the reference; one result hash across thread counts and placements; HRNN hash = s1 dump hash)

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

