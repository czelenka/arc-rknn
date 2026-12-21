# Multi-thread throughput (inter-query parallelism, one node per set)

QPS = reps x nq / wall time of one timed pass over the test half (each thread answers whole queries; dynamic schedule, one query per iteration), fastest pass (highest QPS; column qps_median of the csv). Placement: T threads on the first T CPUs (numactl --physcpubind, OMP_PROC_BIND=close, OMP_PLACES=threads), memory interleaved over all NUMA nodes; speedup = QPS(T) / QPS(1) in that placement. Bridge = one thread on CPU 0 with memory on node 0 (the s1 placement), shown as QPS x s1 ms / 1000 (1.00: the throughput mode at one thread matches the s1 latency). ratio = QPS arc / QPS HRNN at equal thread count. HRNN: served K = 256 (matched HRNN index); arc: compact tier k_ref 100, W 64, k_pd 100, c2m48. Configurations: the single-thread readout's fastest cell reaching the target.

## sift (p33_sift; reference results\s1_sift\out)

| k | target | method | cfg | QPS T1 | QPS T8 | QPS T16 | QPS T32 | x T8 | x T16 | x T32 | bridge | det |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.95 | hrnn | K256 ef50 th100 m20 | 1,966 | 13,437 | 23,919 | 19,217 | 6.83 | 12.17 | 9.77 | 0.97 | same |
| 10 | 0.95 | arc | sl_k100_e12_l5_o64p16kk:pl g64 | 3,491 | 23,120 | 42,597 | 40,469 | 6.62 | 12.20 | 11.59 | 0.98 | same |
| 10 | 0.99 | hrnn | K256 ef50 th256 m20 | 1,058 | 7,169 | 12,701 | 9,777 | 6.77 | 12.00 | 9.24 | 0.97 | same |
| 10 | 0.99 | arc | sl_k100_e8_l3_o64p64D:pl g64 | 1,544 | 10,564 | 19,500 | 17,986 | 6.84 | 12.63 | 11.65 | 0.99 | same |
| 100 | 0.95 | hrnn | K256 ef50 th256 m20 | 1,069 | 7,154 | 12,609 | 9,783 | 6.69 | 11.80 | 9.16 | 0.97 | same |
| 100 | 0.95 | arc | sl_k100_e8_l5_o64p16D:pl g64 | 1,516 | 10,577 | 19,458 | 19,035 | 6.98 | 12.83 | 12.55 | 0.99 | same |
| 100 | 0.99 | hrnn | K256 ef100 th256 m50 | 546 | 3,621 | 6,347 | 4,837 | 6.64 | 11.63 | 8.87 | 0.98 | same |
| 100 | 0.99 | arc | sl_k100_e24_l5_o64p64D:pl g64 | 783 | 5,432 | 10,102 | 10,078 | 6.94 | 12.90 | 12.87 | 0.99 | same |
| 256 | 0.95 | hrnn | K256 ef50 th256 m30 | 822 | 5,487 | 9,647 | 7,400 | 6.68 | 11.74 | 9.00 | 0.98 | same |
| 256 | 0.95 | arc | sl_k100_e8_l5_o64p16kk:pl g64 | 854 | 6,145 | 11,014 | 11,704 | 7.19 | 12.89 | 13.70 | 1.00 | same |
| 256 | 0.99 | hrnn | K256 ef20 th256 m100 | 357 | 2,328 | 4,096 | 3,036 | 6.51 | 11.46 | 8.50 | 0.98 | same |
| 256 | 0.99 | arc | sl_k100_e24_l5_o64p64kk:pl g64 | 481 | 3,467 | 6,207 | 6,781 | 7.20 | 12.89 | 14.09 | 0.97 | same |

QPS ratio arc / HRNN:

| k | target | T1 | T8 | T16 | T32 |
|---|---|---|---|---|---|
| 10 | 0.95 | 1.78 | 1.72 | 1.78 | 2.11 |
| 10 | 0.99 | 1.46 | 1.47 | 1.54 | 1.84 |
| 100 | 0.95 | 1.42 | 1.48 | 1.54 | 1.95 |
| 100 | 0.99 | 1.43 | 1.50 | 1.59 | 2.08 |
| 256 | 0.95 | 1.04 | 1.12 | 1.14 | 1.58 |
| 256 | 0.99 | 1.35 | 1.49 | 1.52 | 2.23 |

Sentinel (HRNN T32 once more at the end of the job): QPS change +0.3% to +2.3% over 6 cells.

Determinism: every cell same (recall, micro recall, precision, returned within 1e-6 of the reference; one result hash across thread counts and placements; HRNN hash = s1 dump hash)

Placement ([numa] lines of the job):

- `[numa] T=1 local: numactl --physcpubind=0 --membind=0 -> policy: bind;preferred node: 0;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 ;`
- `[numa] T=1 local: numactl --physcpubind=0 --membind=0 -> policy: bind;preferred node: 0;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 ;`
- `[numa] T=1 inter: numactl --physcpubind=0 --interleave=all -> policy: interleave;preferred node: 2 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 2;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 `
- `[numa] T=1 inter: numactl --physcpubind=0 --interleave=all -> policy: interleave;preferred node: 4 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 4;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 `
- `[numa] T=8 inter: numactl --physcpubind=0,1,2,3,4,5,6,7 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 1 2 3 4 5 6 7 ;cpubind:`
- `[numa] T=8 inter: numactl --physcpubind=0,1,2,3,4,5,6,7 --interleave=all -> policy: interleave;preferred node: 2 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 2;physcpubind: 0 1 2 3 4 5 6 7 ;cpubind:`
- `[numa] T=16 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15 --interleave=all -> policy: interleave;preferred node: 2 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 2;physcpubind: 0 `
- `[numa] T=16 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `

Peak RSS (GB): arc_tp_T16_inter 2.2, arc_tp_T1_inter 2.2, arc_tp_T1_local 2.2, arc_tp_T32_inter 2.2, arc_tp_T8_inter 2.2, hrnn_tp_T16_inter 5.1, hrnn_tp_T1_inter 5.1, hrnn_tp_T1_local 5.1, hrnn_tp_T32_inter 5.1, hrnn_tp_T32_inter_sentinel 5.1, hrnn_tp_T8_inter 5.1

## gist (p33_gist; reference results\s1_gistm\out)

| k | target | method | cfg | QPS T1 | QPS T8 | QPS T16 | QPS T32 | x T8 | x T16 | x T32 | bridge | det |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.95 | hrnn | K256 ef200 th200 m20 | 101 | 447 | 813 | 984 | 4.41 | 8.02 | 9.70 | 0.96 | same |
| 10 | 0.95 | arc | sl_k100_e8_l5_o64p96D:pl g64 | 393 | 1,649 | 3,267 | 4,187 | 4.19 | 8.31 | 10.65 | 0.98 | same |
| 10 | 0.99 | hrnn | K256 ef400 th200 m50 | 53 | 239 | 432 | 532 | 4.55 | 8.24 | 10.13 | 0.95 | same |
| 10 | 0.99 | arc | sl_k100_e12_l3_o64p256kk:pl g64 | 197 | 775 | 1,541 | 1,984 | 3.92 | 7.80 | 10.05 | 0.97 | same |
| 100 | 0.95 | hrnn | K256 ef200 th200 m50 | 55 | 257 | 459 | 461 | 4.65 | 8.31 | 8.33 | 0.95 | same |
| 100 | 0.95 | arc | sl_k100_e8_l5_o64p192D:pl g64 | 144 | 565 | 1,123 | 1,435 | 3.91 | 7.79 | 9.95 | 0.98 | same |
| 100 | 0.99 | hrnn | K256 ef400 th256 m100 | 30 | 143 | 254 | 258 | 4.73 | 8.42 | 8.55 | 0.95 | same |
| 100 | 0.99 | arc | sl_k100_e12_l5_o64p256kk:pl g64 | 107 | 485 | 945 | 1,139 | 4.55 | 8.86 | 10.68 | 0.98 | same |
| 256 | 0.95 | hrnn | K256 ef400 th256 m50 | 45 | 208 | 376 | 463 | 4.61 | 8.35 | 10.26 | 0.95 | same |
| 256 | 0.95 | arc | sl_k100_e8_l5_o64p64kk:pl g64 | 148 | 677 | 1,314 | 1,618 | 4.57 | 8.88 | 10.93 | 0.98 | same |
| 256 | 0.99 | hrnn | K256 ef400 th256 m200 | 21 | 101 | 181 | 229 | 4.76 | 8.55 | 10.82 | 0.95 | same |
| 256 | 0.99 | arc | sl_k100_e16_l5_o64p384D:pl g64 | 68 | 304 | 600 | 733 | 4.49 | 8.86 | 10.82 | 0.98 | same |

QPS ratio arc / HRNN:

| k | target | T1 | T8 | T16 | T32 |
|---|---|---|---|---|---|
| 10 | 0.95 | 3.88 | 3.69 | 4.02 | 4.26 |
| 10 | 0.99 | 3.76 | 3.24 | 3.56 | 3.73 |
| 100 | 0.95 | 2.61 | 2.19 | 2.45 | 3.12 |
| 100 | 0.99 | 3.53 | 3.40 | 3.72 | 4.41 |
| 256 | 0.95 | 3.28 | 3.26 | 3.49 | 3.50 |
| 256 | 0.99 | 3.20 | 3.02 | 3.32 | 3.21 |

Sentinel (HRNN T32 once more at the end of the job): QPS change -1.4% to +0.1% over 6 cells.

Determinism: every cell same (recall, micro recall, precision, returned within 1e-6 of the reference; one result hash across thread counts and placements; HRNN hash = s1 dump hash)

Placement ([numa] lines of the job):

- `[numa] T=1 local: numactl --physcpubind=0 --membind=0 -> policy: bind;preferred node: 0;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 ;`
- `[numa] T=1 local: numactl --physcpubind=0 --membind=0 -> policy: bind;preferred node: 0;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 ;`
- `[numa] T=1 inter: numactl --physcpubind=0 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 `
- `[numa] T=1 inter: numactl --physcpubind=0 --interleave=all -> policy: interleave;preferred node: 1 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 1;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 `
- `[numa] T=8 inter: numactl --physcpubind=0,1,2,3,4,5,6,7 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 1 2 3 4 5 6 7 ;cpubind:`
- `[numa] T=8 inter: numactl --physcpubind=0,1,2,3,4,5,6,7 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 1 2 3 4 5 6 7 ;cpubind:`
- `[numa] T=16 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 `
- `[numa] T=16 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `

Peak RSS (GB): arc_tp_T16_inter 11.5, arc_tp_T1_inter 11.5, arc_tp_T1_local 11.5, arc_tp_T32_inter 11.5, arc_tp_T8_inter 11.5, hrnn_tp_T16_inter 11.3, hrnn_tp_T1_inter 11.3, hrnn_tp_T1_local 11.3, hrnn_tp_T32_inter 11.3, hrnn_tp_T32_inter_sentinel 11.3, hrnn_tp_T8_inter 11.3

## t2i (p33_t2i; reference results\s1_t2i\out)

| k | target | method | cfg | QPS T1 | QPS T8 | QPS T16 | QPS T32 | x T8 | x T16 | x T32 | bridge | det |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.95 | hrnn | K256 ef10 th256 m5 | 3,028 | 20,136 | 40,036 | 34,558 | 6.65 | 13.22 | 11.41 | 0.89 | same |
| 10 | 0.95 | arc | sl_k100_e12_l3_o64p8D:pl g64 | 6,045 | 38,392 | 68,378 | 56,954 | 6.35 | 11.31 | 9.42 | 0.92 | same |
| 10 | 0.99 | hrnn | K256 ef10 th200 m30 | 1,232 | 8,330 | 16,006 | 16,510 | 6.76 | 12.99 | 13.40 | 0.90 | same |
| 10 | 0.99 | arc | sl_k100_e8_l5_o64p32D:pl g64 | 2,857 | 18,662 | 36,474 | 29,432 | 6.53 | 12.77 | 10.30 | 0.92 | same |
| 100 | 0.95 | hrnn | K256 ef10 th200 m20 | 1,575 | 10,594 | 20,776 | 20,830 | 6.73 | 13.19 | 13.23 | 0.89 | same |
| 100 | 0.95 | arc | sl_k100_e24_l5_o64p16D:pl g64 | 2,114 | 14,059 | 27,667 | 23,331 | 6.65 | 13.09 | 11.04 | 0.93 | same |
| 100 | 0.99 | hrnn | K256 ef100 th256 m50 | 680 | 4,587 | 8,812 | 9,333 | 6.75 | 12.96 | 13.73 | 0.91 | same |
| 100 | 0.99 | arc | sl_k100_e16_l5_o64p64D:pl g64 | 1,112 | 7,452 | 14,474 | 13,353 | 6.70 | 13.02 | 12.01 | 0.92 | same |
| 256 | 0.95 | hrnn | K256 ef20 th256 m30 | 676 | 7,004 | 13,528 | 13,743 | 10.37 | 20.02 | 20.34 | 0.91 | same |
| 256 | 0.95 | arc | sl_k100_e24_l5_o64p16kk:pl g64 | 1,179 | 7,999 | 15,649 | 15,190 | 6.79 | 13.27 | 12.89 | 0.93 | same |
| 256 | 0.99 | hrnn | K256 ef20 th256 m100 | 483 | 3,222 | 6,173 | 6,252 | 6.67 | 12.78 | 12.95 | 0.92 | same |
| 256 | 0.99 | arc | sl_k100_e16_l5_o64p64kk:pl g64 | 667 | 4,558 | 8,848 | 9,027 | 6.84 | 13.27 | 13.54 | 0.94 | same |

QPS ratio arc / HRNN:

| k | target | T1 | T8 | T16 | T32 |
|---|---|---|---|---|---|
| 10 | 0.95 | 2.00 | 1.91 | 1.71 | 1.65 |
| 10 | 0.99 | 2.32 | 2.24 | 2.28 | 1.78 |
| 100 | 0.95 | 1.34 | 1.33 | 1.33 | 1.12 |
| 100 | 0.99 | 1.64 | 1.62 | 1.64 | 1.43 |
| 256 | 0.95 | 1.74 | 1.14 | 1.16 | 1.11 |
| 256 | 0.99 | 1.38 | 1.41 | 1.43 | 1.44 |

Sentinel (HRNN T32 once more at the end of the job): QPS change -2.5% to +0.2% over 6 cells.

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
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 4 (interleave next);interleavemask: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 2 (interleave next);interleavemask: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `

Peak RSS (GB): arc_tp_T16_inter 3.0, arc_tp_T1_inter 3.0, arc_tp_T1_local 3.0, arc_tp_T32_inter 3.0, arc_tp_T8_inter 3.0, hrnn_tp_T16_inter 5.7, hrnn_tp_T1_inter 5.7, hrnn_tp_T1_local 5.7, hrnn_tp_T32_inter 5.7, hrnn_tp_T32_inter_sentinel 5.7, hrnn_tp_T8_inter 5.7

## msmarco (p33_msmarco; reference results\s1_msmarco\out)

| k | target | method | cfg | QPS T1 | QPS T8 | QPS T16 | QPS T32 | x T8 | x T16 | x T32 | bridge | det |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.95 | hrnn | K256 ef10 th20 m5 | 6,132 | 25,996 | 48,922 | 40,402 | 4.24 | 7.98 | 6.59 | 0.97 | same |
| 10 | 0.95 | arc | sl_k100_e8_l2:pl g64 | 6,369 | 28,114 | 42,928 | 27,574 | 4.41 | 6.74 | 4.33 | 1.02 | same |
| 10 | 0.99 | hrnn | K256 ef20 th50 m10 | 3,289 | 14,542 | 27,335 | 35,109 | 4.42 | 8.31 | 10.68 | 0.97 | same |
| 10 | 0.99 | arc | sl_k100_e12_l5_o64p32kk:pl g64 | 1,820 | 8,227 | 15,936 | 20,617 | 4.52 | 8.76 | 11.33 | 1.00 | same |
| 100 | 0.95 | hrnn | K256 ef20 th256 m3 | 2,216 | 9,835 | 18,549 | 23,245 | 4.44 | 8.37 | 10.49 | 0.97 | same |
| 100 | 0.95 | arc | sl_k100_e24_l5_o64p16D:pl g64 | 1,459 | 6,523 | 12,622 | 16,577 | 4.47 | 8.65 | 11.36 | 1.01 | same |
| 100 | 0.99 | hrnn | K256 ef20 th256 m30 | 631 | 2,870 | 5,332 | 6,742 | 4.55 | 8.46 | 10.69 | 0.95 | same |
| 100 | 0.99 | arc | sl_k100_e16_l5_o64p64D:pl g64 | 629 | 2,791 | 5,432 | 7,172 | 4.44 | 8.64 | 11.41 | 1.01 | same |
| 256 | 0.95 | hrnn | K256 ef10 th256 m30 | 637 | 2,851 | 5,299 | 6,939 | 4.47 | 8.32 | 10.89 | 0.96 | same |
| 256 | 0.95 | arc | sl_k100_e8_l2_o64p32kk:pl g64 | 506 | 2,287 | 4,371 | 5,750 | 4.52 | 8.64 | 11.36 | 1.00 | same |
| 256 | 0.99 | hrnn | K256 ef20 th256 m150 | 176 | 785 | 1,451 | 1,874 | 4.46 | 8.25 | 10.65 | 0.97 | same |
| 256 | 0.99 | arc | sl_k100_e8_l2_o64p128kk:pl g64 | 243 | 1,145 | 2,189 | 2,838 | 4.71 | 8.99 | 11.66 | 0.99 | same |

QPS ratio arc / HRNN:

| k | target | T1 | T8 | T16 | T32 |
|---|---|---|---|---|---|
| 10 | 0.95 | 1.04 | 1.08 | 0.88 | 0.68 |
| 10 | 0.99 | 0.55 | 0.57 | 0.58 | 0.59 |
| 100 | 0.95 | 0.66 | 0.66 | 0.68 | 0.71 |
| 100 | 0.99 | 1.00 | 0.97 | 1.02 | 1.06 |
| 256 | 0.95 | 0.79 | 0.80 | 0.82 | 0.83 |
| 256 | 0.99 | 1.38 | 1.46 | 1.51 | 1.51 |

Sentinel (HRNN T32 once more at the end of the job): QPS change -0.1% to +3.9% over 6 cells.

Determinism: every cell same (recall, micro recall, precision, returned within 1e-6 of the reference; one result hash across thread counts and placements; HRNN hash = s1 dump hash)

Placement ([numa] lines of the job):

- `[numa] T=1 local: numactl --physcpubind=0 --membind=0 -> policy: bind;preferred node: 0;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 ;`
- `[numa] T=1 local: numactl --physcpubind=0 --membind=0 -> policy: bind;preferred node: 0;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 ;`
- `[numa] T=1 inter: numactl --physcpubind=0 --interleave=all -> policy: interleave;preferred node: 2 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 2;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 `
- `[numa] T=1 inter: numactl --physcpubind=0 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 `
- `[numa] T=8 inter: numactl --physcpubind=0,1,2,3,4,5,6,7 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 1 2 3 4 5 6 7 ;cpubind:`
- `[numa] T=8 inter: numactl --physcpubind=0,1,2,3,4,5,6,7 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 1 2 3 4 5 6 7 ;cpubind:`
- `[numa] T=16 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 `
- `[numa] T=16 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `

Peak RSS (GB): arc_tp_T16_inter 12.2, arc_tp_T1_inter 12.2, arc_tp_T1_local 12.2, arc_tp_T32_inter 12.2, arc_tp_T8_inter 12.2, hrnn_tp_T16_inter 11.8, hrnn_tp_T1_inter 11.8, hrnn_tp_T1_local 11.8, hrnn_tp_T32_inter 11.8, hrnn_tp_T32_inter_sentinel 11.8, hrnn_tp_T8_inter 11.8

## msong (p33_msong; reference results\p21_msong\out)

| k | target | method | cfg | QPS T1 | QPS T8 | QPS T16 | QPS T32 | x T8 | x T16 | x T32 | bridge | det |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.95 | hrnn | K256 ef20 th100 m10 | 1,669 | 9,526 | 17,818 | 25,102 | 5.71 | 10.68 | 15.04 | 0.89 | same |
| 10 | 0.95 | arc | sl_k100_e8_l3_o64p16D:pl g64 | 2,953 | 15,881 | 29,680 | 32,870 | 5.38 | 10.05 | 11.13 | 0.94 | same |
| 10 | 0.99 | hrnn | K256 ef50 th256 m10 | 797 | 4,480 | 8,343 | 11,435 | 5.62 | 10.47 | 14.35 | 0.90 | same |
| 10 | 0.99 | arc | sl_k100_e8_l2_o64p32kk:pl g64 | 1,847 | 10,185 | 19,124 | 26,112 | 5.52 | 10.36 | 14.14 | 0.93 | same |
| 100 | 0.95 | hrnn | K256 ef20 th256 m10 | 849 | 4,926 | 9,179 | 12,367 | 5.80 | 10.81 | 14.56 | 0.88 | same |
| 100 | 0.95 | arc | sl_k100_e8_l5_o64p16D:pl g64 | 1,447 | 7,989 | 14,957 | 20,269 | 5.52 | 10.34 | 14.01 | 0.94 | same |
| 100 | 0.99 | hrnn | K256 ef50 th256 m30 | 399 | 2,307 | 4,278 | 5,383 | 5.78 | 10.72 | 13.48 | 0.87 | same |
| 100 | 0.99 | arc | sl_k100_e16_l5_o64p64D:pl g64 | 790 | 4,347 | 8,143 | 10,952 | 5.50 | 10.31 | 13.86 | 0.94 | same |
| 256 | 0.95 | hrnn | K256 ef20 th256 m20 | 556 | 3,160 | 5,860 | 7,507 | 5.68 | 10.54 | 13.50 | 0.88 | same |
| 256 | 0.95 | arc | sl_k100_e8_l5_o64p16D:pl g64 | 919 | 5,092 | 9,541 | 13,420 | 5.54 | 10.38 | 14.60 | 0.95 | same |
| 256 | 0.99 | hrnn | K256 ef100 th256 m50 | 276 | 1,602 | 2,965 | 3,607 | 5.81 | 10.75 | 13.07 | 0.88 | same |
| 256 | 0.99 | arc | sl_k100_e8_l5_o64p64D:pl g64 | 543 | 2,997 | 5,608 | 7,751 | 5.52 | 10.32 | 14.27 | 0.95 | same |

QPS ratio arc / HRNN:

| k | target | T1 | T8 | T16 | T32 |
|---|---|---|---|---|---|
| 10 | 0.95 | 1.77 | 1.67 | 1.67 | 1.31 |
| 10 | 0.99 | 2.32 | 2.27 | 2.29 | 2.28 |
| 100 | 0.95 | 1.70 | 1.62 | 1.63 | 1.64 |
| 100 | 0.99 | 1.98 | 1.88 | 1.90 | 2.03 |
| 256 | 0.95 | 1.65 | 1.61 | 1.63 | 1.79 |
| 256 | 0.99 | 1.97 | 1.87 | 1.89 | 2.15 |

Sentinel (HRNN T32 once more at the end of the job): QPS change -0.0% to +0.8% over 6 cells.

Determinism: every cell same (recall, micro recall, precision, returned within 1e-6 of the reference; one result hash across thread counts and placements; HRNN hash = s1 dump hash)

Placement ([numa] lines of the job):

- `[numa] T=1 local: numactl --physcpubind=0 --membind=0 -> policy: bind;preferred node: 0;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 ;`
- `[numa] T=1 local: numactl --physcpubind=0 --membind=0 -> policy: bind;preferred node: 0;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 ;`
- `[numa] T=1 inter: numactl --physcpubind=0 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 `
- `[numa] T=1 inter: numactl --physcpubind=0 --interleave=all -> policy: interleave;preferred node: 2 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 2;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 `
- `[numa] T=8 inter: numactl --physcpubind=0,1,2,3,4,5,6,7 --interleave=all -> policy: interleave;preferred node: 2 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 2;physcpubind: 0 1 2 3 4 5 6 7 ;cpubind:`
- `[numa] T=8 inter: numactl --physcpubind=0,1,2,3,4,5,6,7 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 1 2 3 4 5 6 7 ;cpubind:`
- `[numa] T=16 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 `
- `[numa] T=16 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 2 (interleave next);interleavemask: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `

Peak RSS (GB): arc_tp_T16_inter 5.4, arc_tp_T1_inter 5.4, arc_tp_T1_local 5.4, arc_tp_T32_inter 5.4, arc_tp_T8_inter 5.4, hrnn_tp_T16_inter 7.2, hrnn_tp_T1_inter 7.2, hrnn_tp_T1_local 7.2, hrnn_tp_T32_inter 7.2, hrnn_tp_T32_inter_sentinel 7.2, hrnn_tp_T8_inter 7.2

## dbpedia (p33_dbpedia; reference results\p21_dbpedia\out)

| k | target | method | cfg | QPS T1 | QPS T8 | QPS T16 | QPS T32 | x T8 | x T16 | x T32 | bridge | det |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.95 | hrnn | K256 ef100 th100 m20 | 598 | 2,103 | 3,874 | 5,262 | 3.52 | 6.48 | 8.80 | 0.97 | same |
| 10 | 0.95 | arc | sl_k100_e16_l5_o64p32D:pl g64 | 943 | 4,014 | 7,355 | 9,950 | 4.26 | 7.80 | 10.55 | 0.99 | same |
| 10 | 0.99 | hrnn | K256 ef200 th200 m50 | 236 | 815 | 1,492 | 1,967 | 3.46 | 6.33 | 8.35 | 0.97 | same |
| 10 | 0.99 | arc | sl_k100_e24_l5_o64p192D:pl g64 | 255 | 1,081 | 1,978 | 2,651 | 4.23 | 7.74 | 10.38 | 0.99 | same |
| 100 | 0.95 | hrnn | K256 ef100 th100 m50 | 361 | 1,445 | 2,660 | 3,319 | 4.00 | 7.36 | 9.19 | 0.97 | same |
| 100 | 0.95 | arc | sl_k100_e24_l5_o64p32D:pl g64 | 449 | 1,916 | 3,505 | 4,732 | 4.27 | 7.81 | 10.55 | 0.99 | same |
| 100 | 0.99 | hrnn | K256 ef200 th256 m150 | 96 | 413 | 740 | 827 | 4.31 | 7.72 | 8.63 | 0.97 | same |
| 100 | 0.99 | arc | sl_k100_e24_l3_o64p128D:pl g64 | 211 | 895 | 1,634 | 2,179 | 4.24 | 7.75 | 10.34 | 0.99 | same |
| 256 | 0.95 | hrnn | K256 ef100 th256 m50 | 208 | 851 | 1,558 | 2,059 | 4.09 | 7.49 | 9.90 | 0.97 | same |
| 256 | 0.95 | arc | sl_k100_e24_l2_o64p32kk:pl g64 | 262 | 1,164 | 2,124 | 2,852 | 4.44 | 8.11 | 10.89 | 0.98 | same |
| 256 | 0.99 | hrnn | K256 ef400 th256 m200 | 71 | 306 | 559 | 753 | 4.30 | 7.83 | 10.56 | 0.97 | same |
| 256 | 0.99 | arc | sl_k100_e8_l3_o64p192kk:pl g64 | 109 | 485 | 885 | 1,164 | 4.43 | 8.09 | 10.63 | 0.99 | same |

QPS ratio arc / HRNN:

| k | target | T1 | T8 | T16 | T32 |
|---|---|---|---|---|---|
| 10 | 0.95 | 1.58 | 1.91 | 1.90 | 1.89 |
| 10 | 0.99 | 1.08 | 1.33 | 1.33 | 1.35 |
| 100 | 0.95 | 1.24 | 1.33 | 1.32 | 1.43 |
| 100 | 0.99 | 2.20 | 2.17 | 2.21 | 2.63 |
| 256 | 0.95 | 1.26 | 1.37 | 1.36 | 1.38 |
| 256 | 0.99 | 1.54 | 1.58 | 1.59 | 1.55 |

Sentinel (HRNN T32 once more at the end of the job): QPS change -0.5% to +0.1% over 6 cells.

Determinism: every cell same (recall, micro recall, precision, returned within 1e-6 of the reference; one result hash across thread counts and placements; HRNN hash = s1 dump hash)

Placement ([numa] lines of the job):

- `[numa] T=1 local: numactl --physcpubind=0 --membind=0 -> policy: bind;preferred node: 0;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 ;`
- `[numa] T=1 local: numactl --physcpubind=0 --membind=0 -> policy: bind;preferred node: 0;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 ;`
- `[numa] T=1 inter: numactl --physcpubind=0 --interleave=all -> policy: interleave;preferred node: 2 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 2;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 `
- `[numa] T=1 inter: numactl --physcpubind=0 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 ;cpubind: 0 ;nodebind: 0 ;membind: 0 `
- `[numa] T=8 inter: numactl --physcpubind=0,1,2,3,4,5,6,7 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 1 2 3 4 5 6 7 ;cpubind:`
- `[numa] T=8 inter: numactl --physcpubind=0,1,2,3,4,5,6,7 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 1 2 3 4 5 6 7 ;cpubind:`
- `[numa] T=16 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 `
- `[numa] T=16 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 1 2 3 4 5 6 7 ;interleavenode: 3;physcpubind: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `

Peak RSS (GB): arc_tp_T16_inter 17.5, arc_tp_T1_inter 17.5, arc_tp_T1_local 17.5, arc_tp_T32_inter 17.5, arc_tp_T8_inter 17.5, hrnn_tp_T16_inter 15.2, hrnn_tp_T1_inter 15.2, hrnn_tp_T1_local 15.2, hrnn_tp_T32_inter 15.2, hrnn_tp_T32_inter_sentinel 15.2, hrnn_tp_T8_inter 15.2

