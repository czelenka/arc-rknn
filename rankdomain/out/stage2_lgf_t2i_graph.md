# Stage-1 readout lgf_t2i (t2i_holdout2; n = 998,000, d = 200, test queries 1000; W = 64, k_pd = 100, k_ref [100], HRNN K [256, 10], served below 500)

HRNN ms: median over the passes of a cell, warm-up cell of every pass dropped; HRNN reference per (k, target): the smallest served K >= 256 that reaches the target, else the plain K = 500 file. Arc: compact tier only (the job's TIER), fastest timed cell reaching the target (3 rounds, best round per query, mean). ratio = HRNN ms / arc ms (best cells); [interp] = at equal recall on the two Pareto fronts. ndc = distance computations per query on the test half.

## Builds and memory (structure bytes per point beyond the raw vectors)

| index | build s (32 thr) | graph tier B/pt (block incl. code) | compact lists sl_k100 W64 | compact tier total | code in block B | packed code B/pt |
|---|---|---|---|---|---|---|
| arc k_ref 100 (M 16, efC 200) | 51 | 234.5 | - | - | 78 | c2m48 26.2 |

| K | build s | build RSS GB | plain file B/pt | plain formula 144+12K | served measured B/pt (compacted block + float32 kdist) | served incl. RkNN graph B/pt | served formula 140+8K | Table 5 140+4K | timed RSS B/pt - 4d |
|---|---|---|---|---|---|---|---|---|---|
| 256 | 144 | 6.1 | 3233 | 3216 | 1164 | 2196 | 2188 | 1164 | 2305 |
| 10 | - | - | 281 | 264 | 180 | 228 | 220 | 180 | 337 |

Served measured = `[compactForServing] elem_size` after compaction minus 4d, plus the `kdist_matrix` bytes per point (from `hrnn_time_K<K>.log`); the kdist matrix is float32 x K, so that column equals the Table 5 convention 140 + 4K. It leaves out the RkNN graph (CSR of n K_knng entries, 4 B each, plus 8 B offsets per point), which compactForServing keeps and every query reads; 'served incl. RkNN graph' adds it (AG-V_p25 N4, 2026-10-12) and equals the J2 1.3 served formula 140 + 8K plus 8.

## Speed per k and target: HRNN reference and the compact tier per k_ref

### k = 10 (truth 10,423 members over 1000 queries, mean 10.4)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef10 th200 m3 | 0.132 | 925 | 0.9073 | 0.152 (965) r 0.9565 | 0.87 [0.87] |
| 0.95 | K256 ef10 th256 m5 | 0.202 | 1314 | 0.9512 | 0.152 (965) r 0.9565 | 1.33 [1.31] |
| 0.98 | K256 ef50 th100 m30 | 0.377 | 2301 | 0.9847 | 0.233 (1431) r 0.9845 | 1.62 [1.46] |
| 0.99 | K256 ef10 th200 m30 | 0.512 | 2945 | 0.9910 | 0.308 (1850) r 0.9942 | 1.66 [1.79] |
| 0.995 | K256 ef100 th256 m30 | 0.726 | 4224 | 0.9964 | 0.375 (2224) r 0.9965 | 1.93 [1.90] |

### k = 50 (truth 51,346 members over 1000 queries, mean 51.3)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef20 th200 m5 | 0.195 | 1281 | 0.9091 | 0.170 (1055) r 0.9166 | 1.14 [1.14] |
| 0.95 | K256 ef20 th256 m10 | 0.321 | 1959 | 0.9626 | 0.248 (1494) r 0.9638 | 1.29 [1.22] |
| 0.98 | K256 ef20 th200 m30 | 0.518 | 2945 | 0.9823 | 0.357 (2105) r 0.9855 | 1.45 [1.49] |
| 0.99 | K256 ef100 th256 m30 | 0.731 | 4224 | 0.9906 | 0.443 (2574) r 0.9909 | 1.65 [1.63] |
| 0.995 | K256 ef20 th200 m100 | 1.161 | 6207 | 0.9959 | 0.663 (3767) r 0.9971 | 1.75 [1.82] |

### k = 100 (truth 102,256 members over 1000 queries, mean 102.3)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef10 th200 m10 | 0.258 | 1554 | 0.9167 | 0.239 (1420) r 0.9249 | 1.08 [1.08] |
| 0.95 | K256 ef10 th200 m20 | 0.404 | 2318 | 0.9601 | 0.339 (1967) r 0.9661 | 1.19 [1.16] |
| 0.98 | K256 ef50 th256 m30 | 0.652 | 3658 | 0.9823 | 0.472 (2691) r 0.9837 | 1.38 [1.40] |
| 0.99 | K256 ef100 th256 m50 | 0.951 | 5186 | 0.9916 | 0.661 (3717) r 0.9920 | 1.44 [1.49] |
| 0.995 | K256 ef200 th200 m100 | 1.340 | 7198 | 0.9951 | 0.955 (5295) r 0.9959 | 1.40 [1.56] |

### k = 256 (truth 262,216 members over 1000 queries, mean 262.2)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef50 th256 m10 | 0.375 | 2337 | 0.9055 | 0.398 (2204) r 0.9322 | 0.94 [0.94] |
| 0.95 | K256 ef20 th256 m30 | 0.599 | 3391 | 0.9601 | 0.556 (3008) r 0.9649 | 1.08 [1.04] |
| 0.98 | K256 ef100 th256 m50 | 0.934 | 5186 | 0.9815 | 0.747 (3977) r 0.9826 | 1.25 [1.25] |
| 0.99 | K256 ef20 th256 m100 | 1.328 | 7039 | 0.9904 | 1.020 (5342) r 0.9903 | 1.30 [1.30] |
| 0.995 | K256 ef400 th256 m150 | 2.104 | 11263 | 0.9957 | 1.719 (8790) r 0.9952 | 1.22 [1.18] |

## DP-6 cells (k in {10, 50, 100, 256} x targets 0.9, 0.95, 0.98, 0.99): compact tier at least as fast as the HRNN reference

| k_ref | cells decided | arc at least as fast (best cell) | same [interp] | HRNN does not reach | arc does not reach | min ratio | median ratio | max ratio | information: vs HRNN's fastest over every K incl. plain 500 |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 16 | 14 (88 %) | 14 (88 %) | 0 | 0 | 0.87 | 1.30 | 1.66 | 14 (88 %), median 1.30 |

## DP-3: compact-tier time per k_ref relative to the best k_ref at the cell (k in {10, 50, 100, 256} x targets 0.95, 0.99)

| k_ref | k10 t0.95 | k10 t0.99 | k50 t0.95 | k50 t0.99 | k100 t0.95 | k100 t0.99 | k256 t0.95 | k256 t0.99 | worst |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

## Precision, F1 and per-query quantiles (best k_ref per cell; arc from `_pqc.bin` of the timed run, HRNN from its median pass)

### k = 10

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9565 | 0.9073 | 0.998 | 0.999 | 0.986 | 0.974 | 0.998 | 1.000 | 0.000 | 0.750 | 0.857 | 1.000 | 0.808 | 0.938 | 1.000 | 1.000 | 0.000 | 0.500 | 1.000 | 0/0/0 | 0.143/0.285 | 0.124/0.335 |
| 0.95 | 100 | 0.9565 | 0.9512 | 0.998 | 1.000 | 0.986 | 0.987 | 0.998 | 1.000 | 0.000 | 0.750 | 0.857 | 1.000 | 0.808 | 0.938 | 1.000 | 1.000 | 0.000 | 0.667 | 1.000 | 0/0/0 | 0.143/0.285 | 0.186/0.609 |
| 0.98 | 100 | 0.9845 | 0.9847 | 0.998 | 1.000 | 0.994 | 0.996 | 0.998 | 1.000 | 0.667 | 0.900 | 1.000 | 1.000 | 0.915 | 0.938 | 1.000 | 1.000 | 0.500 | 1.000 | 1.000 | 0/0/0 | 0.221/0.435 | 0.362/0.956 |
| 0.99 | 100 | 0.9942 | 0.9910 | 0.998 | 1.000 | 0.997 | 0.997 | 0.998 | 1.000 | 0.800 | 1.000 | 1.000 | 1.000 | 0.963 | 0.938 | 1.000 | 1.000 | 0.667 | 1.000 | 1.000 | 0/0/0 | 0.296/0.591 | 0.478/1.499 |
| 0.995 | 100 | 0.9965 | 0.9964 | 0.998 | 1.000 | 0.998 | 0.998 | 0.998 | 1.000 | 0.875 | 1.000 | 1.000 | 1.000 | 0.979 | 0.938 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0/0/0 | 0.365/0.715 | 0.697/1.834 |

### k = 50

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9166 | 0.9091 | 0.997 | 0.999 | 0.967 | 0.971 | 0.997 | 1.000 | 0.000 | 0.722 | 0.824 | 0.958 | 0.212 | 0.950 | 0.984 | 1.000 | 0.375 | 0.657 | 0.985 | 0/0/0 | 0.161/0.341 | 0.183/0.535 |
| 0.95 | 100 | 0.9638 | 0.9626 | 0.997 | 0.999 | 0.987 | 0.990 | 0.997 | 0.999 | 0.700 | 0.853 | 0.904 | 0.987 | 0.430 | 0.950 | 0.981 | 1.000 | 0.667 | 0.824 | 0.983 | 0/0/0 | 0.233/0.509 | 0.296/0.970 |
| 0.98 | 100 | 0.9855 | 0.9823 | 0.997 | 0.999 | 0.994 | 0.995 | 0.997 | 0.999 | 0.846 | 0.929 | 0.955 | 1.000 | 0.686 | 0.950 | 0.981 | 1.000 | 0.714 | 0.909 | 0.983 | 0/0/0 | 0.334/0.716 | 0.485/1.481 |
| 0.99 | 100 | 0.9909 | 0.9906 | 0.997 | 0.999 | 0.996 | 0.997 | 0.997 | 0.999 | 0.882 | 0.951 | 0.974 | 1.000 | 0.788 | 0.950 | 0.981 | 1.000 | 0.846 | 0.944 | 0.981 | 0/0/0 | 0.412/0.888 | 0.702/1.871 |
| 0.995 | 100 | 0.9971 | 0.9959 | 0.997 | 0.999 | 0.998 | 0.998 | 0.997 | 0.999 | 0.929 | 0.980 | 1.000 | 1.000 | 0.913 | 0.950 | 0.981 | 1.000 | 0.900 | 1.000 | 0.981 | 0/0/0 | 0.627/1.325 | 1.120/2.764 |

### k = 100

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9249 | 0.9167 | 0.994 | 0.999 | 0.966 | 0.972 | 0.993 | 0.999 | 0.000 | 0.773 | 0.852 | 0.957 | 0.069 | 0.952 | 0.973 | 1.000 | 0.339 | 0.680 | 0.980 | 0/0/0 | 0.226/0.519 | 0.238/0.774 |
| 0.95 | 100 | 0.9661 | 0.9601 | 0.994 | 0.999 | 0.984 | 0.988 | 0.993 | 0.999 | 0.750 | 0.881 | 0.918 | 0.981 | 0.231 | 0.950 | 0.972 | 1.000 | 0.605 | 0.824 | 0.982 | 0/0/0 | 0.321/0.699 | 0.377/1.182 |
| 0.98 | 100 | 0.9837 | 0.9823 | 0.993 | 0.999 | 0.991 | 0.995 | 0.993 | 0.999 | 0.864 | 0.934 | 0.960 | 0.993 | 0.423 | 0.952 | 0.972 | 1.000 | 0.778 | 0.903 | 0.980 | 0/0/0 | 0.445/1.001 | 0.616/1.799 |
| 0.99 | 100 | 0.9920 | 0.9916 | 0.993 | 0.999 | 0.994 | 0.997 | 0.993 | 0.999 | 0.927 | 0.962 | 0.976 | 1.000 | 0.614 | 0.952 | 0.972 | 1.000 | 0.875 | 0.956 | 0.980 | 0/0/0 | 0.622/1.339 | 0.915/2.400 |
| 0.995 | 100 | 0.9959 | 0.9951 | 0.993 | 0.999 | 0.995 | 0.998 | 0.993 | 0.999 | 0.947 | 0.981 | 0.987 | 1.000 | 0.736 | 0.952 | 0.973 | 1.000 | 0.895 | 0.973 | 0.980 | 0/0/0 | 0.893/2.081 | 1.304/2.972 |

### k = 256

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9322 | 0.9055 | 0.995 | 0.999 | 0.968 | 0.962 | 0.995 | 0.999 | 0.595 | 0.830 | 0.877 | 0.954 | 0.005 | 0.970 | 0.984 | 0.996 | 0.535 | 0.723 | 0.981 | 0/0/0 | 0.378/0.859 | 0.353/1.009 |
| 0.95 | 100 | 0.9649 | 0.9601 | 0.995 | 0.999 | 0.982 | 0.986 | 0.995 | 0.998 | 0.818 | 0.911 | 0.930 | 0.976 | 0.047 | 0.970 | 0.984 | 0.996 | 0.667 | 0.847 | 0.980 | 0/0/0 | 0.530/1.214 | 0.559/1.684 |
| 0.98 | 100 | 0.9826 | 0.9815 | 0.995 | 0.999 | 0.990 | 0.993 | 0.995 | 0.998 | 0.918 | 0.949 | 0.962 | 0.987 | 0.112 | 0.971 | 0.984 | 0.996 | 0.830 | 0.925 | 0.979 | 0/0/0 | 0.702/1.662 | 0.898/2.330 |
| 0.99 | 100 | 0.9903 | 0.9904 | 0.995 | 0.999 | 0.993 | 0.996 | 0.995 | 0.998 | 0.941 | 0.972 | 0.978 | 0.993 | 0.227 | 0.970 | 0.984 | 0.996 | 0.870 | 0.959 | 0.980 | 0/0/0 | 0.955/2.175 | 1.276/3.136 |
| 0.995 | 100 | 0.9952 | 0.9957 | 0.995 | 0.999 | 0.995 | 0.998 | 0.995 | 0.998 | 0.972 | 0.983 | 0.988 | 0.997 | 0.411 | 0.970 | 0.984 | 0.996 | 0.937 | 0.979 | 0.980 | 0/0/0 | 1.617/3.529 | 2.041/4.295 |

## Counting pass on the tuning half: fewest distance computations of a compact cell reaching the target, per k_ref (P1.3 confirmation of DP-4; simulator values in K_stage0 9b)

| target | k_ref | k8 | k10 | k16 | k32 | k50 | k100 | k150 | k200 | k256 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.95 | 100 | 915 | 958 | 1056 | 1284 | 1485 | 1941 | 2314 | 2661 | 2994 |
| 0.99 | 100 | 1791 | 1850 | 1975 | 2303 | 2582 | 3730 | 4329 | 4820 | 5340 |

EN-6 (HRNN): rank of the fastest timed cell among the timed cells reaching the target, ordered by the counting-pass ndc (1 = fewest); per (k, target) at the reference K:

| k | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| 10 | 1/51 (K256) | 1/41 (K256) | 1/31 (K256) | 1/17 (K256) | 1/11 (K256) |
| 50 | 1/51 (K256) | 1/41 (K256) | 1/31 (K256) | 1/21 (K256) | 1/10 (K256) |
| 100 | 1/51 (K256) | 1/41 (K256) | 1/31 (K256) | 1/21 (K256) | 5/11 (K256) |
| 256 | 1/38 (K256) | 1/32 (K256) | 1/22 (K256) | 1/19 (K256) | 6/9 (K256) |

## HRNN at every K (served below 500): fastest cell reaching the target, ms (ndc); '-' = not reached or k > K

### k = 10

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.132 (925) | 0.202 (1314) | 0.377 (2301) | 0.512 (2945) | 0.726 (4224) |
| K 10 served | 0.326 (2124) | 0.455 (2872) | - | - | - |

### k = 50

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.195 (1281) | 0.321 (1959) | 0.518 (2945) | 0.731 (4224) | 1.161 (6207) |
| K 10 served | - | - | - | - | - |

### k = 100

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.258 (1554) | 0.404 (2318) | 0.652 (3658) | 0.951 (5186) | 1.340 (7198) |
| K 10 served | - | - | - | - | - |

### k = 256

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.375 (2337) | 0.599 (3391) | 0.934 (5186) | 1.328 (7039) | 2.104 (11263) |
| K 10 served | - | - | - | - | - |

## check_timing.py

- PASS T1 inputs: query data/hrnn/t2i_holdout2/query_test.fbin (HRNN ['data/hrnn/t2i_holdout2/query_test.fbin']); truth per k: k=10 total 10423 nq 1000, k=50 total 51346 nq 1000, k=100 total 102256 nq 1
- PASS T2 node: host {'node22'}; scaling_governor ['performance']; boost ['1']; enabled ['[always] madvise never']; defrag ['always defer defer+madvise [madvise] never']; numa_balancing ['1']; load at sta
- PASS T3 placement: node-0 share HRNN min 1.000, arc min 1.000; huge pages HRNN min 0.944, arc min 0.955; arc pinned True; HRNN physcpubind 0 True
- PASS T4 repeat: HRNN pass spread median 0.0098 p95 0.0221 (207 cells); arc round spread median 0.0011 p95 0.0060 (62 cells); round 0 above the best later round: median +0.0015
- PASS T5 warm-up: HRNN first blocks: m values [] (1 = discarded warm-up); arc fastest round histogram {0: 11, 1: 22, 2: 29}
- PASS T6 drift: HRNN sentinel vs first pass [0.0189]; arc last vs first round median -0.0010
- PASS T7 arc determinism: 62 timed cells, 0 with differing results between rounds / counting pass or recall implementations []
- PASS T7 HRNN determinism: recall of 207 timed cells (passes, sentinel) differs between passes or from the counting pass in 0 cells []; counting pass compared in 0 cells, 207 more counted on the other 
- PASS T8 per-ndc: ns per distance computation (incl. search overhead): arc median 176, HRNN median 174, ratio 1.012; microbenchmark lifted/plain hot 1.034 cold 1.100 (lifted 115.5 ns, plain 105.0 ns co
- PASS T9 timer: timer pair 53.4 ns = 0.00067 of the fastest mean query (0.0801 ms)
- PASS T11 node load: quiet check 0.01 busy CPUs after 1 tries; HRNN processes: foreign CPUs median -0.03 max -0.01; arc passes: median 0.00 p95 0.05 max 0.10
- all checks passed (WARN = not decidable or informational)
