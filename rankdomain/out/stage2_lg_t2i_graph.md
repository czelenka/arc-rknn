# Stage-1 readout lg_t2i (t2i_holdout2; n = 998,000, d = 200, test queries 1000; W = 64, k_pd = 100, k_ref [100], HRNN K [256, 10], served below 500)

HRNN ms: median over the passes of a cell, warm-up cell of every pass dropped; HRNN reference per (k, target): the smallest served K >= 256 that reaches the target, else the plain K = 500 file. Arc: compact tier only (the job's TIER), fastest timed cell reaching the target (3 rounds, best round per query, mean). ratio = HRNN ms / arc ms (best cells); [interp] = at equal recall on the two Pareto fronts. ndc = distance computations per query on the test half.

## Builds and memory (structure bytes per point beyond the raw vectors)

| index | build s (32 thr) | graph tier B/pt (block incl. code) | compact lists sl_k100 W64 | compact tier total | code in block B | packed code B/pt |
|---|---|---|---|---|---|---|
| arc k_ref 100 (M 16, efC 200) | 51 | 234.5 | - | - | 78 | c2m48 26.2 |

| K | build s | build RSS GB | plain file B/pt | plain formula 144+12K | served measured B/pt (compacted block + float32 kdist) | served incl. RkNN graph B/pt | served formula 140+8K | Table 5 140+4K | timed RSS B/pt - 4d |
|---|---|---|---|---|---|---|---|---|---|
| 256 | 144 | 6.1 | 3233 | 3216 | 1164 | 2196 | 2188 | 1164 | 2305 |
| 10 | 100 | 2.3 | 281 | 264 | 180 | 228 | 220 | 180 | 337 |

Served measured = `[compactForServing] elem_size` after compaction minus 4d, plus the `kdist_matrix` bytes per point (from `hrnn_time_K<K>.log`); the kdist matrix is float32 x K, so that column equals the Table 5 convention 140 + 4K. It leaves out the RkNN graph (CSR of n K_knng entries, 4 B each, plus 8 B offsets per point), which compactForServing keeps and every query reads; 'served incl. RkNN graph' adds it (AG-V_p25 N4, 2026-10-12) and equals the J2 1.3 served formula 140 + 8K plus 8.

## Speed per k and target: HRNN reference and the compact tier per k_ref

### k = 10 (truth 10,423 members over 1000 queries, mean 10.4)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef20 th100 m5 | 0.134 | 944 | 0.9096 | 0.145 (965) r 0.9565 | 0.92 [0.92] |
| 0.95 | K256 ef10 th256 m5 | 0.203 | 1314 | 0.9512 | 0.145 (965) r 0.9565 | 1.41 [1.38] |
| 0.98 | K256 ef50 th100 m30 | 0.377 | 2301 | 0.9847 | 0.221 (1431) r 0.9845 | 1.70 [1.52] |
| 0.99 | K256 ef10 th200 m30 | 0.512 | 2945 | 0.9910 | 0.292 (1850) r 0.9942 | 1.75 [1.84] |
| 0.995 | K256 ef100 th256 m30 | 0.724 | 4224 | 0.9964 | 0.356 (2224) r 0.9965 | 2.03 [1.94] |

### k = 50 (truth 51,346 members over 1000 queries, mean 51.3)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef20 th200 m5 | 0.196 | 1281 | 0.9091 | 0.162 (1055) r 0.9166 | 1.21 [1.21] |
| 0.95 | K256 ef20 th256 m10 | 0.323 | 1959 | 0.9626 | 0.235 (1494) r 0.9638 | 1.37 [1.27] |
| 0.98 | K256 ef20 th200 m30 | 0.520 | 2945 | 0.9823 | 0.339 (2105) r 0.9855 | 1.53 [1.57] |
| 0.99 | K256 ef100 th256 m30 | 0.730 | 4224 | 0.9906 | 0.420 (2574) r 0.9909 | 1.74 [1.71] |
| 0.995 | K256 ef50 th200 m100 | 1.167 | 6207 | 0.9959 | 0.630 (3767) r 0.9971 | 1.85 [2.10] |

### k = 100 (truth 102,256 members over 1000 queries, mean 102.3)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef10 th200 m10 | 0.260 | 1554 | 0.9167 | 0.231 (1420) r 0.9249 | 1.12 [1.12] |
| 0.95 | K256 ef10 th200 m20 | 0.406 | 2318 | 0.9601 | 0.324 (1967) r 0.9661 | 1.25 [1.21] |
| 0.98 | K256 ef50 th256 m30 | 0.661 | 3658 | 0.9823 | 0.449 (2691) r 0.9837 | 1.47 [1.49] |
| 0.99 | K256 ef100 th256 m50 | 0.952 | 5186 | 0.9916 | 0.630 (3717) r 0.9920 | 1.51 [1.56] |
| 0.995 | K256 ef200 th200 m100 | 1.350 | 7198 | 0.9951 | 0.910 (5295) r 0.9959 | 1.48 [1.65] |

### k = 256 (truth 262,216 members over 1000 queries, mean 262.2)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef50 th256 m10 | 0.378 | 2337 | 0.9055 | 0.442 (2312) r 0.9326 | 0.86 [0.86] |
| 0.95 | K256 ef10 th256 m30 | 0.602 | 3391 | 0.9601 | 0.603 (3108) r 0.9681 | 1.00 [1.01] |
| 0.98 | K256 ef100 th256 m50 | 0.930 | 5186 | 0.9815 | 0.811 (4136) r 0.9827 | 1.15 [1.16] |
| 0.99 | K256 ef10 th256 m100 | 1.329 | 7039 | 0.9904 | 1.097 (5546) r 0.9903 | 1.21 [1.22] |
| 0.995 | K256 ef400 th256 m150 | 2.110 | 11263 | 0.9957 | 1.817 (9001) r 0.9951 | 1.16 [1.11] |

## DP-6 cells (k in {10, 50, 100, 256} x targets 0.9, 0.95, 0.98, 0.99): compact tier at least as fast as the HRNN reference

| k_ref | cells decided | arc at least as fast (best cell) | same [interp] | HRNN does not reach | arc does not reach | min ratio | median ratio | max ratio | information: vs HRNN's fastest over every K incl. plain 500 |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 16 | 13 (81 %) | 14 (88 %) | 0 | 0 | 0.86 | 1.31 | 1.75 | 13 (81 %), median 1.31 |

## DP-3: compact-tier time per k_ref relative to the best k_ref at the cell (k in {10, 50, 100, 256} x targets 0.95, 0.99)

| k_ref | k10 t0.95 | k10 t0.99 | k50 t0.95 | k50 t0.99 | k100 t0.95 | k100 t0.99 | k256 t0.95 | k256 t0.99 | worst |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

## Precision, F1 and per-query quantiles (best k_ref per cell; arc from `_pqc.bin` of the timed run, HRNN from its median pass)

### k = 10

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9565 | 0.9096 | 0.998 | 0.999 | 0.986 | 0.973 | 0.998 | 1.000 | 0.000 | 0.750 | 0.857 | 1.000 | 0.808 | 0.938 | 1.000 | 1.000 | 0.000 | 0.500 | 1.000 | 0/0/0 | 0.137/0.265 | 0.127/0.315 |
| 0.95 | 100 | 0.9565 | 0.9512 | 0.998 | 1.000 | 0.986 | 0.987 | 0.998 | 1.000 | 0.000 | 0.750 | 0.857 | 1.000 | 0.808 | 0.938 | 1.000 | 1.000 | 0.000 | 0.667 | 1.000 | 0/0/0 | 0.137/0.265 | 0.187/0.608 |
| 0.98 | 100 | 0.9845 | 0.9847 | 0.998 | 1.000 | 0.994 | 0.996 | 0.998 | 1.000 | 0.667 | 0.900 | 1.000 | 1.000 | 0.915 | 0.938 | 1.000 | 1.000 | 0.500 | 1.000 | 1.000 | 0/0/0 | 0.210/0.401 | 0.362/0.962 |
| 0.99 | 100 | 0.9942 | 0.9910 | 0.998 | 1.000 | 0.997 | 0.997 | 0.998 | 1.000 | 0.800 | 1.000 | 1.000 | 1.000 | 0.963 | 0.938 | 1.000 | 1.000 | 0.667 | 1.000 | 1.000 | 0/0/0 | 0.282/0.556 | 0.481/1.392 |
| 0.995 | 100 | 0.9965 | 0.9964 | 0.998 | 1.000 | 0.998 | 0.998 | 0.998 | 1.000 | 0.875 | 1.000 | 1.000 | 1.000 | 0.979 | 0.938 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0/0/0 | 0.346/0.656 | 0.698/1.850 |

### k = 50

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9166 | 0.9091 | 0.997 | 0.999 | 0.967 | 0.971 | 0.997 | 1.000 | 0.000 | 0.722 | 0.824 | 0.958 | 0.212 | 0.950 | 0.984 | 1.000 | 0.375 | 0.657 | 0.985 | 0/0/0 | 0.153/0.326 | 0.185/0.527 |
| 0.95 | 100 | 0.9638 | 0.9626 | 0.997 | 0.999 | 0.987 | 0.990 | 0.997 | 0.999 | 0.700 | 0.853 | 0.904 | 0.987 | 0.430 | 0.950 | 0.981 | 1.000 | 0.667 | 0.824 | 0.983 | 0/0/0 | 0.221/0.490 | 0.299/0.960 |
| 0.98 | 100 | 0.9855 | 0.9823 | 0.997 | 0.999 | 0.994 | 0.995 | 0.997 | 0.999 | 0.846 | 0.929 | 0.955 | 1.000 | 0.686 | 0.950 | 0.981 | 1.000 | 0.714 | 0.909 | 0.983 | 0/0/0 | 0.319/0.661 | 0.489/1.420 |
| 0.99 | 100 | 0.9909 | 0.9906 | 0.997 | 0.999 | 0.996 | 0.997 | 0.997 | 0.999 | 0.882 | 0.951 | 0.974 | 1.000 | 0.788 | 0.950 | 0.981 | 1.000 | 0.846 | 0.944 | 0.981 | 0/0/0 | 0.394/0.839 | 0.702/1.939 |
| 0.995 | 100 | 0.9971 | 0.9959 | 0.997 | 0.999 | 0.998 | 0.998 | 0.997 | 0.999 | 0.929 | 0.980 | 1.000 | 1.000 | 0.913 | 0.950 | 0.981 | 1.000 | 0.900 | 1.000 | 0.981 | 0/0/0 | 0.596/1.264 | 1.126/2.677 |

### k = 100

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9249 | 0.9167 | 0.994 | 0.999 | 0.966 | 0.972 | 0.993 | 0.999 | 0.000 | 0.773 | 0.852 | 0.957 | 0.069 | 0.952 | 0.973 | 1.000 | 0.339 | 0.680 | 0.980 | 0/0/0 | 0.220/0.508 | 0.241/0.785 |
| 0.95 | 100 | 0.9661 | 0.9601 | 0.994 | 0.999 | 0.984 | 0.988 | 0.993 | 0.999 | 0.750 | 0.881 | 0.918 | 0.981 | 0.231 | 0.950 | 0.972 | 1.000 | 0.605 | 0.824 | 0.982 | 0/0/0 | 0.308/0.656 | 0.379/1.156 |
| 0.98 | 100 | 0.9837 | 0.9823 | 0.993 | 0.999 | 0.991 | 0.995 | 0.993 | 0.999 | 0.864 | 0.934 | 0.960 | 0.993 | 0.423 | 0.952 | 0.972 | 1.000 | 0.778 | 0.903 | 0.980 | 0/0/0 | 0.425/0.939 | 0.628/1.805 |
| 0.99 | 100 | 0.9920 | 0.9916 | 0.993 | 0.999 | 0.994 | 0.997 | 0.993 | 0.999 | 0.927 | 0.962 | 0.976 | 1.000 | 0.614 | 0.952 | 0.972 | 1.000 | 0.875 | 0.956 | 0.980 | 0/0/0 | 0.592/1.278 | 0.919/2.371 |
| 0.995 | 100 | 0.9959 | 0.9951 | 0.993 | 0.999 | 0.995 | 0.998 | 0.993 | 0.999 | 0.947 | 0.981 | 0.987 | 1.000 | 0.736 | 0.952 | 0.973 | 1.000 | 0.895 | 0.973 | 0.980 | 0/0/0 | 0.855/1.940 | 1.310/3.042 |

### k = 256

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9326 | 0.9055 | 0.995 | 0.999 | 0.967 | 0.962 | 0.995 | 0.999 | 0.542 | 0.843 | 0.880 | 0.954 | 0.004 | 0.973 | 0.984 | 0.996 | 0.535 | 0.723 | 0.981 | 0/0/0 | 0.420/0.910 | 0.358/1.010 |
| 0.95 | 100 | 0.9681 | 0.9601 | 0.995 | 0.999 | 0.984 | 0.986 | 0.995 | 0.998 | 0.844 | 0.910 | 0.934 | 0.976 | 0.038 | 0.971 | 0.984 | 0.996 | 0.667 | 0.847 | 0.980 | 0/0/0 | 0.568/1.307 | 0.562/1.771 |
| 0.98 | 100 | 0.9827 | 0.9815 | 0.995 | 0.999 | 0.990 | 0.993 | 0.995 | 0.998 | 0.909 | 0.950 | 0.961 | 0.988 | 0.126 | 0.970 | 0.984 | 0.996 | 0.830 | 0.925 | 0.979 | 0/0/0 | 0.750/1.738 | 0.897/2.316 |
| 0.99 | 100 | 0.9903 | 0.9904 | 0.995 | 0.999 | 0.993 | 0.996 | 0.995 | 0.998 | 0.942 | 0.970 | 0.978 | 0.993 | 0.227 | 0.972 | 0.984 | 0.996 | 0.870 | 0.959 | 0.980 | 0/0/0 | 1.045/2.207 | 1.280/3.048 |
| 0.995 | 100 | 0.9951 | 0.9957 | 0.995 | 0.999 | 0.995 | 0.998 | 0.995 | 0.998 | 0.971 | 0.983 | 0.988 | 0.997 | 0.395 | 0.970 | 0.984 | 0.996 | 0.937 | 0.979 | 0.980 | 0/0/0 | 1.710/3.579 | 2.037/4.187 |

## Counting pass on the tuning half: fewest distance computations of a compact cell reaching the target, per k_ref (P1.3 confirmation of DP-4; simulator values in K_stage0 9b)

| target | k_ref | k8 | k10 | k16 | k32 | k50 | k100 | k150 | k200 | k256 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.95 | 100 | 915 | 958 | 1056 | 1284 | 1485 | 1941 | 2314 | 2661 | 2994 |
| 0.99 | 100 | 1791 | 1850 | 1975 | 2303 | 2582 | 3730 | 4329 | 4820 | 5340 |

EN-6 (HRNN): rank of the fastest timed cell among the timed cells reaching the target, ordered by the counting-pass ndc (1 = fewest); per (k, target) at the reference K:

| k | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| 10 | 2/51 (K256) | 1/41 (K256) | 1/31 (K256) | 1/17 (K256) | 1/11 (K256) |
| 50 | 1/51 (K256) | 1/41 (K256) | 1/31 (K256) | 1/21 (K256) | 1/10 (K256) |
| 100 | 1/51 (K256) | 1/41 (K256) | 1/31 (K256) | 1/21 (K256) | 5/11 (K256) |
| 256 | 1/38 (K256) | 1/32 (K256) | 1/22 (K256) | 1/19 (K256) | 6/9 (K256) |

## HRNN at every K (served below 500): fastest cell reaching the target, ms (ndc); '-' = not reached or k > K

### k = 10

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.134 (944) | 0.203 (1314) | 0.377 (2301) | 0.512 (2945) | 0.724 (4224) |
| K 10 served | 0.329 (2124) | 0.458 (2872) | - | - | - |

### k = 50

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.196 (1281) | 0.323 (1959) | 0.520 (2945) | 0.730 (4224) | 1.167 (6207) |
| K 10 served | - | - | - | - | - |

### k = 100

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.260 (1554) | 0.406 (2318) | 0.661 (3658) | 0.952 (5186) | 1.350 (7198) |
| K 10 served | - | - | - | - | - |

### k = 256

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.378 (2337) | 0.602 (3391) | 0.930 (5186) | 1.329 (7039) | 2.110 (11263) |
| K 10 served | - | - | - | - | - |

## check_timing.py

- PASS T1 inputs: query data/hrnn/t2i_holdout2/query_test.fbin (HRNN ['data/hrnn/t2i_holdout2/query_test.fbin']); truth per k: k=10 total 10423 nq 1000, k=50 total 51346 nq 1000, k=100 total 102256 nq 1
- PASS T2 node: host {'node38'}; scaling_governor ['performance']; boost ['1']; enabled ['[always] madvise never']; defrag ['always defer defer+madvise [madvise] never']; numa_balancing ['1']; load at sta
- PASS T3 placement: node-0 share HRNN min 1.000, arc min 1.000; huge pages HRNN min 0.946, arc min 0.956; arc pinned True; HRNN physcpubind 0 True
- PASS T4 repeat: HRNN pass spread median 0.0095 p95 0.0205 (207 cells); arc round spread median 0.0025 p95 0.0073 (62 cells); round 0 above the best later round: median +0.0020
- PASS T5 warm-up: HRNN first blocks: m values [] (1 = discarded warm-up); arc fastest round histogram {0: 15, 1: 16, 2: 31}
- PASS T6 drift: HRNN sentinel vs first pass [0.0062]; arc last vs first round median -0.0010
- PASS T7 arc determinism: 62 timed cells, 0 with differing results between rounds / counting pass or recall implementations []
- PASS T7 HRNN determinism: recall of 207 timed cells (passes, sentinel) differs between passes or from the counting pass in 0 cells []; counting pass compared in 0 cells, 207 more counted on the other 
- PASS T8 per-ndc: ns per distance computation (incl. search overhead): arc median 173, HRNN median 174, ratio 0.993; microbenchmark lifted/plain hot 1.022 cold 1.095 (lifted 116.1 ns, plain 106.1 ns co
- FAIL T9 timer: timer pair 2177.7 ns = 0.02834 of the fastest mean query (0.0768 ms)
- PASS T11 node load: quiet check 0.00 busy CPUs after 1 tries; HRNN processes: foreign CPUs median -0.05 max 0.00; arc passes: median 0.00 p95 0.05 max 0.16
- FAILED: T9 timer
