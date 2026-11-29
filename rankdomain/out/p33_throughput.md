# P3.3 multi-thread throughput (inter-query parallelism, one node per set)

QPS = reps x nq / wall time of one timed pass over the test half (each thread answers whole queries; dynamic schedule, one query per iteration), median over the passes. Placement: T threads on the first T CPUs (numactl --physcpubind, OMP_PROC_BIND=close, OMP_PLACES=threads), memory interleaved over all NUMA nodes; speedup = QPS(T) / QPS(1) in that placement. Bridge = one thread on CPU 0 with memory on node 0 (the Stage-1 placement), shown as QPS x Stage-1 ms / 1000 (1.00: the throughput mode at one thread matches the Stage-1 latency). ratio = QPS arc / QPS HRNN at equal thread count. HRNN: served K = 256 (DP-6 reference); arc: compact tier k_ref 100, W 64, k_pd 100, c2m48. Configurations: the single-thread readout's fastest cell reaching the target.

## sift (p33_sift; reference results\s1_sift\out)

| k | target | method | cfg | QPS T1 | QPS T8 | QPS T16 | QPS T32 | x T8 | x T16 | x T32 | bridge | det |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.95 | hrnn | K256 ef50 th100 m20 | 1,213 | 13,415 | 23,888 | 19,163 | 11.05 | 19.69 | 15.79 | 0.96 | same |
| 10 | 0.95 | arc | sl_k100_e12_l5_o64p16kk:pl g64 | 3,490 | 22,970 | 42,415 | 40,314 | 6.58 | 12.15 | 11.55 | 0.98 | same |
| 10 | 0.99 | hrnn | K256 ef50 th256 m20 | 642 | 7,163 | 12,695 | 9,729 | 11.16 | 19.79 | 15.17 | 0.97 | same |
| 10 | 0.99 | arc | sl_k100_e8_l3_o64p64D:pl g64 | 1,543 | 10,511 | 19,492 | 17,984 | 6.81 | 12.63 | 11.66 | 0.99 | same |
| 100 | 0.95 | hrnn | K256 ef50 th256 m20 | 921 | 7,147 | 12,604 | 9,743 | 7.76 | 13.69 | 10.58 | 0.97 | same |
| 100 | 0.95 | arc | sl_k100_e8_l5_o64p16D:pl g64 | 1,516 | 10,524 | 19,352 | 18,981 | 6.94 | 12.77 | 12.52 | 0.99 | same |
| 100 | 0.99 | hrnn | K256 ef100 th256 m50 | 543 | 3,617 | 6,324 | 4,818 | 6.66 | 11.65 | 8.87 | 0.97 | same |
| 100 | 0.99 | arc | sl_k100_e24_l5_o64p64D:pl g64 | 782 | 5,431 | 10,083 | 10,072 | 6.95 | 12.90 | 12.88 | 0.99 | same |
| 256 | 0.95 | hrnn | K256 ef50 th256 m30 | 776 | 5,483 | 9,627 | 7,388 | 7.07 | 12.41 | 9.53 | 0.97 | same |
| 256 | 0.95 | arc | sl_k100_e8_l5_o64p16kk:pl g64 | 854 | 6,143 | 11,011 | 11,693 | 7.19 | 12.89 | 13.69 | 0.99 | same |
| 256 | 0.99 | hrnn | K256 ef20 th256 m100 | 357 | 2,326 | 4,085 | 3,036 | 6.52 | 11.45 | 8.51 | 0.97 | same |
| 256 | 0.99 | arc | sl_k100_e24_l5_o64p64kk:pl g64 | 481 | 3,461 | 6,194 | 6,740 | 7.19 | 12.87 | 14.01 | 0.95 | same |

QPS ratio arc / HRNN:

| k | target | T1 | T8 | T16 | T32 |
|---|---|---|---|---|---|
| 10 | 0.95 | 2.88 | 1.71 | 1.78 | 2.10 |
| 10 | 0.99 | 2.41 | 1.47 | 1.54 | 1.85 |
| 100 | 0.95 | 1.65 | 1.47 | 1.54 | 1.95 |
| 100 | 0.99 | 1.44 | 1.50 | 1.59 | 2.09 |
| 256 | 0.95 | 1.10 | 1.12 | 1.14 | 1.58 |
| 256 | 0.99 | 1.35 | 1.49 | 1.52 | 2.22 |

Sentinel (HRNN T32 once more at the end of the job): QPS change +0.5% to +2.3% over 6 cells.

Determinism: every cell same (recall, micro recall, precision, returned within 1e-6 of the reference; one result hash across thread counts and placements; HRNN hash = Stage-1 dump hash)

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
| 10 | 0.95 | hrnn | K256 ef200 th200 m20 | 101 | 447 | 812 | 979 | 4.42 | 8.03 | 9.69 | 0.96 | same |
| 10 | 0.95 | arc | sl_k100_e8_l5_o64p96D:pl g64 | 377 | 1,648 | 3,266 | 4,183 | 4.37 | 8.66 | 11.09 | 0.98 | same |
| 10 | 0.99 | hrnn | K256 ef400 th200 m50 | 52 | 239 | 432 | 531 | 4.56 | 8.26 | 10.15 | 0.95 | same |
| 10 | 0.99 | arc | sl_k100_e12_l3_o64p256kk:pl g64 | 174 | 775 | 1,539 | 1,983 | 4.44 | 8.82 | 11.36 | 0.97 | same |
| 100 | 0.95 | hrnn | K256 ef200 th200 m50 | 55 | 257 | 459 | 458 | 4.65 | 8.31 | 8.29 | 0.95 | same |
| 100 | 0.95 | arc | sl_k100_e8_l5_o64p192D:pl g64 | 128 | 565 | 1,121 | 1,427 | 4.43 | 8.79 | 11.19 | 0.98 | same |
| 100 | 0.99 | hrnn | K256 ef400 th256 m100 | 30 | 143 | 254 | 257 | 4.73 | 8.41 | 8.50 | 0.95 | same |
| 100 | 0.99 | arc | sl_k100_e12_l5_o64p256kk:pl g64 | 107 | 484 | 930 | 1,138 | 4.54 | 8.73 | 10.67 | 0.98 | same |
| 256 | 0.95 | hrnn | K256 ef400 th256 m50 | 45 | 208 | 376 | 462 | 4.61 | 8.34 | 10.25 | 0.95 | same |
| 256 | 0.95 | arc | sl_k100_e8_l5_o64p64kk:pl g64 | 148 | 676 | 1,297 | 1,613 | 4.56 | 8.76 | 10.90 | 0.97 | same |
| 256 | 0.99 | hrnn | K256 ef400 th256 m200 | 21 | 101 | 181 | 227 | 4.76 | 8.55 | 10.76 | 0.95 | same |
| 256 | 0.99 | arc | sl_k100_e16_l5_o64p384D:pl g64 | 68 | 304 | 596 | 730 | 4.49 | 8.80 | 10.78 | 0.98 | same |

QPS ratio arc / HRNN:

| k | target | T1 | T8 | T16 | T32 |
|---|---|---|---|---|---|
| 10 | 0.95 | 3.73 | 3.69 | 4.02 | 4.27 |
| 10 | 0.99 | 3.33 | 3.25 | 3.56 | 3.73 |
| 100 | 0.95 | 2.31 | 2.20 | 2.44 | 3.12 |
| 100 | 0.99 | 3.53 | 3.39 | 3.66 | 4.43 |
| 256 | 0.95 | 3.29 | 3.25 | 3.45 | 3.49 |
| 256 | 0.99 | 3.20 | 3.02 | 3.30 | 3.21 |

Sentinel (HRNN T32 once more at the end of the job): QPS change -0.8% to +0.6% over 6 cells.

Determinism: every cell same (recall, micro recall, precision, returned within 1e-6 of the reference; one result hash across thread counts and placements; HRNN hash = Stage-1 dump hash)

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
| 10 | 0.95 | hrnn | K256 ef10 th256 m5 | 1,929 | 20,075 | 39,996 | 34,493 | 10.41 | 20.73 | 17.88 | 0.89 | same |
| 10 | 0.95 | arc | sl_k100_e12_l3_o64p8D:pl g64 | 5,902 | 37,537 | 65,069 | 56,802 | 6.36 | 11.03 | 9.62 | 0.91 | same |
| 10 | 0.99 | hrnn | K256 ef10 th200 m30 | 897 | 8,289 | 15,998 | 16,471 | 9.24 | 17.83 | 18.36 | 0.91 | same |
| 10 | 0.99 | arc | sl_k100_e8_l5_o64p32D:pl g64 | 2,853 | 18,659 | 36,372 | 29,310 | 6.54 | 12.75 | 10.27 | 0.92 | same |
| 100 | 0.95 | hrnn | K256 ef10 th200 m20 | 1,575 | 10,530 | 20,771 | 20,765 | 6.69 | 13.19 | 13.19 | 0.89 | same |
| 100 | 0.95 | arc | sl_k100_e24_l5_o64p16D:pl g64 | 2,114 | 14,055 | 27,648 | 23,290 | 6.65 | 13.08 | 11.02 | 0.93 | same |
| 100 | 0.99 | hrnn | K256 ef100 th256 m50 | 599 | 4,584 | 8,807 | 9,332 | 7.66 | 14.71 | 15.59 | 0.91 | same |
| 100 | 0.99 | arc | sl_k100_e16_l5_o64p64D:pl g64 | 1,111 | 7,424 | 14,354 | 13,327 | 6.68 | 12.91 | 11.99 | 0.92 | same |
| 256 | 0.95 | hrnn | K256 ef20 th256 m30 | 673 | 7,002 | 13,465 | 13,722 | 10.40 | 20.00 | 20.38 | 0.91 | same |
| 256 | 0.95 | arc | sl_k100_e24_l5_o64p16kk:pl g64 | 1,165 | 7,993 | 15,499 | 15,180 | 6.86 | 13.30 | 13.03 | 0.93 | same |
| 256 | 0.99 | hrnn | K256 ef20 th256 m100 | 464 | 3,217 | 6,158 | 6,251 | 6.93 | 13.26 | 13.46 | 0.92 | same |
| 256 | 0.99 | arc | sl_k100_e16_l5_o64p64kk:pl g64 | 664 | 4,542 | 8,777 | 9,023 | 6.84 | 13.21 | 13.58 | 0.94 | same |

QPS ratio arc / HRNN:

| k | target | T1 | T8 | T16 | T32 |
|---|---|---|---|---|---|
| 10 | 0.95 | 3.06 | 1.87 | 1.63 | 1.65 |
| 10 | 0.99 | 3.18 | 2.25 | 2.27 | 1.78 |
| 100 | 0.95 | 1.34 | 1.33 | 1.33 | 1.12 |
| 100 | 0.99 | 1.86 | 1.62 | 1.63 | 1.43 |
| 256 | 0.95 | 1.73 | 1.14 | 1.15 | 1.11 |
| 256 | 0.99 | 1.43 | 1.41 | 1.43 | 1.44 |

Sentinel (HRNN T32 once more at the end of the job): QPS change -2.3% to +0.4% over 6 cells.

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
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 4 (interleave next);interleavemask: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 2 (interleave next);interleavemask: 0 `
- `[numa] T=32 inter: numactl --physcpubind=0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31 --interleave=all -> policy: interleave;preferred node: 3 (interleave next);interleavemask: 0 `

Peak RSS (GB): arc_tp_T16_inter 3.0, arc_tp_T1_inter 3.0, arc_tp_T1_local 3.0, arc_tp_T32_inter 3.0, arc_tp_T8_inter 3.0, hrnn_tp_T16_inter 5.7, hrnn_tp_T1_inter 5.7, hrnn_tp_T1_local 5.7, hrnn_tp_T32_inter 5.7, hrnn_tp_T32_inter_sentinel 5.7, hrnn_tp_T8_inter 5.7

## msmarco (p33_msmarco; reference results\s1_msmarco\out)

| k | target | method | cfg | QPS T1 | QPS T8 | QPS T16 | QPS T32 | x T8 | x T16 | x T32 | bridge | det |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.95 | hrnn | K256 ef10 th20 m5 | 6,129 | 25,991 | 48,874 | 39,982 | 4.24 | 7.97 | 6.52 | 0.97 | same |
| 10 | 0.95 | arc | sl_k100_e8_l2:pl g64 | 6,362 | 28,080 | 42,906 | 27,338 | 4.41 | 6.74 | 4.30 | 1.02 | same |
| 10 | 0.99 | hrnn | K256 ef20 th50 m10 | 3,288 | 14,536 | 27,334 | 35,077 | 4.42 | 8.31 | 10.67 | 0.97 | same |
| 10 | 0.99 | arc | sl_k100_e12_l5_o64p32kk:pl g64 | 1,816 | 8,220 | 15,912 | 20,580 | 4.53 | 8.76 | 11.33 | 1.00 | same |
| 100 | 0.95 | hrnn | K256 ef20 th256 m3 | 2,216 | 9,834 | 18,542 | 23,226 | 4.44 | 8.37 | 10.48 | 0.96 | same |
| 100 | 0.95 | arc | sl_k100_e24_l5_o64p16D:pl g64 | 1,457 | 6,514 | 12,620 | 16,577 | 4.47 | 8.66 | 11.38 | 1.01 | same |
| 100 | 0.99 | hrnn | K256 ef20 th256 m30 | 630 | 2,866 | 5,331 | 6,724 | 4.55 | 8.47 | 10.68 | 0.95 | same |
| 100 | 0.99 | arc | sl_k100_e16_l5_o64p64D:pl g64 | 628 | 2,791 | 5,427 | 7,147 | 4.45 | 8.65 | 11.39 | 1.00 | same |
| 256 | 0.95 | hrnn | K256 ef10 th256 m30 | 637 | 2,850 | 5,291 | 6,925 | 4.48 | 8.31 | 10.87 | 0.97 | same |
| 256 | 0.95 | arc | sl_k100_e8_l2_o64p32kk:pl g64 | 483 | 2,286 | 4,364 | 5,750 | 4.73 | 9.03 | 11.89 | 1.00 | same |
| 256 | 0.99 | hrnn | K256 ef20 th256 m150 | 175 | 784 | 1,449 | 1,872 | 4.47 | 8.26 | 10.68 | 0.97 | same |
| 256 | 0.99 | arc | sl_k100_e8_l2_o64p128kk:pl g64 | 243 | 1,144 | 1,799 | 2,837 | 4.70 | 7.40 | 11.66 | 0.99 | same |

QPS ratio arc / HRNN:

| k | target | T1 | T8 | T16 | T32 |
|---|---|---|---|---|---|
| 10 | 0.95 | 1.04 | 1.08 | 0.88 | 0.68 |
| 10 | 0.99 | 0.55 | 0.57 | 0.58 | 0.59 |
| 100 | 0.95 | 0.66 | 0.66 | 0.68 | 0.71 |
| 100 | 0.99 | 1.00 | 0.97 | 1.02 | 1.06 |
| 256 | 0.95 | 0.76 | 0.80 | 0.82 | 0.83 |
| 256 | 0.99 | 1.39 | 1.46 | 1.24 | 1.52 |

Sentinel (HRNN T32 once more at the end of the job): QPS change -0.0% to +5.0% over 6 cells.

Determinism: every cell same (recall, micro recall, precision, returned within 1e-6 of the reference; one result hash across thread counts and placements; HRNN hash = Stage-1 dump hash)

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
| 10 | 0.95 | hrnn | K256 ef20 th100 m10 | 1,647 | 9,508 | 17,803 | 25,092 | 5.77 | 10.81 | 15.24 | 0.89 | same |
| 10 | 0.95 | arc | sl_k100_e8_l3_o64p16D:pl g64 | 2,948 | 15,866 | 29,412 | 32,579 | 5.38 | 9.98 | 11.05 | 0.94 | same |
| 10 | 0.99 | hrnn | K256 ef50 th256 m10 | 782 | 4,476 | 8,341 | 11,430 | 5.73 | 10.67 | 14.62 | 0.89 | same |
| 10 | 0.99 | arc | sl_k100_e8_l2_o64p32kk:pl g64 | 1,846 | 10,156 | 19,102 | 26,018 | 5.50 | 10.35 | 14.10 | 0.93 | same |
| 100 | 0.95 | hrnn | K256 ef20 th256 m10 | 836 | 4,917 | 9,175 | 12,367 | 5.88 | 10.98 | 14.80 | 0.88 | same |
| 100 | 0.95 | arc | sl_k100_e8_l5_o64p16D:pl g64 | 1,446 | 7,976 | 14,942 | 20,205 | 5.51 | 10.33 | 13.97 | 0.94 | same |
| 100 | 0.99 | hrnn | K256 ef50 th256 m30 | 399 | 2,305 | 4,276 | 5,376 | 5.78 | 10.72 | 13.48 | 0.87 | same |
| 100 | 0.99 | arc | sl_k100_e16_l5_o64p64D:pl g64 | 790 | 4,346 | 8,062 | 10,947 | 5.50 | 10.21 | 13.86 | 0.94 | same |
| 256 | 0.95 | hrnn | K256 ef20 th256 m20 | 546 | 3,159 | 5,857 | 7,479 | 5.79 | 10.73 | 13.70 | 0.88 | same |
| 256 | 0.95 | arc | sl_k100_e8_l5_o64p16D:pl g64 | 919 | 5,089 | 9,459 | 13,386 | 5.54 | 10.30 | 14.57 | 0.95 | same |
| 256 | 0.99 | hrnn | K256 ef100 th256 m50 | 276 | 1,601 | 2,964 | 3,599 | 5.81 | 10.75 | 13.05 | 0.87 | same |
| 256 | 0.99 | arc | sl_k100_e8_l5_o64p64D:pl g64 | 543 | 2,994 | 5,599 | 7,745 | 5.52 | 10.32 | 14.27 | 0.95 | same |

QPS ratio arc / HRNN:

| k | target | T1 | T8 | T16 | T32 |
|---|---|---|---|---|---|
| 10 | 0.95 | 1.79 | 1.67 | 1.65 | 1.30 |
| 10 | 0.99 | 2.36 | 2.27 | 2.29 | 2.28 |
| 100 | 0.95 | 1.73 | 1.62 | 1.63 | 1.63 |
| 100 | 0.99 | 1.98 | 1.89 | 1.89 | 2.04 |
| 256 | 0.95 | 1.68 | 1.61 | 1.61 | 1.79 |
| 256 | 0.99 | 1.97 | 1.87 | 1.89 | 2.15 |

Sentinel (HRNN T32 once more at the end of the job): QPS change -0.0% to +1.1% over 6 cells.

Determinism: every cell same (recall, micro recall, precision, returned within 1e-6 of the reference; one result hash across thread counts and placements; HRNN hash = Stage-1 dump hash)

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
| 10 | 0.95 | hrnn | K256 ef100 th100 m20 | 543 | 2,101 | 3,869 | 5,246 | 3.87 | 7.12 | 9.66 | 0.97 | same |
| 10 | 0.95 | arc | sl_k100_e16_l5_o64p32D:pl g64 | 942 | 4,008 | 7,339 | 9,930 | 4.26 | 7.79 | 10.55 | 0.99 | same |
| 10 | 0.99 | hrnn | K256 ef200 th200 m50 | 204 | 814 | 1,491 | 1,965 | 3.99 | 7.32 | 9.64 | 0.97 | same |
| 10 | 0.99 | arc | sl_k100_e24_l5_o64p192D:pl g64 | 255 | 1,080 | 1,977 | 2,651 | 4.23 | 7.74 | 10.38 | 0.99 | same |
| 100 | 0.95 | hrnn | K256 ef100 th100 m50 | 361 | 1,444 | 2,658 | 3,296 | 4.00 | 7.37 | 9.13 | 0.97 | same |
| 100 | 0.95 | arc | sl_k100_e24_l5_o64p32D:pl g64 | 449 | 1,915 | 3,502 | 4,730 | 4.27 | 7.81 | 10.54 | 0.99 | same |
| 100 | 0.99 | hrnn | K256 ef200 th256 m150 | 96 | 412 | 739 | 827 | 4.31 | 7.72 | 8.64 | 0.97 | same |
| 100 | 0.99 | arc | sl_k100_e24_l3_o64p128D:pl g64 | 211 | 892 | 1,633 | 2,173 | 4.23 | 7.75 | 10.31 | 0.99 | same |
| 256 | 0.95 | hrnn | K256 ef100 th256 m50 | 207 | 849 | 1,556 | 2,053 | 4.09 | 7.50 | 9.90 | 0.97 | same |
| 256 | 0.95 | arc | sl_k100_e24_l2_o64p32kk:pl g64 | 262 | 1,162 | 1,238 | 2,851 | 4.44 | 4.73 | 10.90 | 0.98 | same |
| 256 | 0.99 | hrnn | K256 ef400 th256 m200 | 71 | 306 | 558 | 751 | 4.29 | 7.83 | 10.53 | 0.97 | same |
| 256 | 0.99 | arc | sl_k100_e8_l3_o64p192kk:pl g64 | 109 | 484 | 884 | 1,163 | 4.43 | 8.08 | 10.62 | 0.99 | same |

QPS ratio arc / HRNN:

| k | target | T1 | T8 | T16 | T32 |
|---|---|---|---|---|---|
| 10 | 0.95 | 1.73 | 1.91 | 1.90 | 1.89 |
| 10 | 0.99 | 1.25 | 1.33 | 1.33 | 1.35 |
| 100 | 0.95 | 1.24 | 1.33 | 1.32 | 1.44 |
| 100 | 0.99 | 2.20 | 2.16 | 2.21 | 2.63 |
| 256 | 0.95 | 1.26 | 1.37 | 0.80 | 1.39 |
| 256 | 0.99 | 1.53 | 1.58 | 1.58 | 1.55 |

Sentinel (HRNN T32 once more at the end of the job): QPS change -0.0% to +0.4% over 6 cells.

Determinism: every cell same (recall, micro recall, precision, returned within 1e-6 of the reference; one result hash across thread counts and placements; HRNN hash = Stage-1 dump hash)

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

