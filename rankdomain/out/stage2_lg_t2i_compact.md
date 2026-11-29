# Stage-1 readout lg_t2i (t2i_holdout2; n = 998,000, d = 200, test queries 1000; W = 64, k_pd = 100, k_ref [100], HRNN K [256, 10], served below 500)

HRNN ms: median over the passes of a cell, warm-up cell of every pass dropped; HRNN reference per (k, target): the smallest served K >= 256 that reaches the target, else the plain K = 500 file. Arc: compact tier only (the job's TIER), fastest timed cell reaching the target (3 rounds, best round per query, mean). ratio = HRNN ms / arc ms (best cells); [interp] = at equal recall on the two Pareto fronts. ndc = distance computations per query on the test half.

## Builds and memory (structure bytes per point beyond the raw vectors)

| index | build s (32 thr) | graph tier B/pt (block incl. code) | compact lists sl_k100 W64 | compact tier total | code in block B | packed code B/pt |
|---|---|---|---|---|---|---|
| arc k_ref 100 (M 16, efC 200) | 51 | 234.5 | 232.6 | 467.2 | 78 | c2m48 26.2 |

| K | build s | build RSS GB | plain file B/pt | plain formula 144+12K | served measured B/pt (compacted block + float32 kdist) | served incl. RkNN graph B/pt | served formula 140+8K | Table 5 140+4K | timed RSS B/pt - 4d |
|---|---|---|---|---|---|---|---|---|---|
| 256 | 144 | 6.1 | 3233 | 3216 | 1164 | 2196 | 2188 | 1164 | 2305 |
| 10 | 100 | 2.3 | 281 | 264 | 180 | 228 | 220 | 180 | 337 |

Served measured = `[compactForServing] elem_size` after compaction minus 4d, plus the `kdist_matrix` bytes per point (from `hrnn_time_K<K>.log`); the kdist matrix is float32 x K, so that column equals the Table 5 convention 140 + 4K. It leaves out the RkNN graph (CSR of n K_knng entries, 4 B each, plus 8 B offsets per point), which compactForServing keeps and every query reads; 'served incl. RkNN graph' adds it (AG-V_p25 N4, 2026-10-12) and equals the J2 1.3 served formula 140 + 8K plus 8.

## Speed per k and target: HRNN reference and the compact tier per k_ref

### k = 10 (truth 10,423 members over 1000 queries, mean 10.4)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef20 th100 m5 | 0.134 | 944 | 0.9096 | 0.077 (538) r 0.9106 | 1.74 [1.74] |
| 0.95 | K256 ef10 th256 m5 | 0.203 | 1314 | 0.9512 | 0.107 (705) r 0.9524 | 1.91 [1.90] |
| 0.98 | K256 ef50 th100 m30 | 0.377 | 2301 | 0.9847 | 0.167 (979) r 0.9801 | 2.26 [1.93] |
| 0.99 | K256 ef10 th200 m30 | 0.512 | 2945 | 0.9910 | 0.216 (1347) r 0.9905 | 2.38 [2.33] |
| 0.995 | K256 ef100 th256 m30 | 0.724 | 4224 | 0.9964 | 0.340 (2058) r 0.9987 | 2.13 [2.30] |

### k = 50 (truth 51,346 members over 1000 queries, mean 51.3)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef20 th200 m5 | 0.196 | 1281 | 0.9091 | 0.128 (746) r 0.9001 | 1.54 [1.55] |
| 0.95 | K256 ef20 th256 m10 | 0.323 | 1959 | 0.9626 | 0.218 (1332) r 0.9750 | 1.48 [1.48] |
| 0.98 | K256 ef20 th200 m30 | 0.520 | 2945 | 0.9823 | 0.308 (1846) r 0.9896 | 1.69 [1.95] |
| 0.99 | K256 ef100 th256 m30 | 0.730 | 4224 | 0.9906 | 0.345 (1858) r 0.9910 | 2.11 [2.22] |
| 0.995 | K256 ef50 th200 m100 | 1.167 | 6207 | 0.9959 | 0.445 (2601) r 0.9973 | 2.62 [2.86] |

### k = 100 (truth 102,256 members over 1000 queries, mean 102.3)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef10 th200 m10 | 0.260 | 1554 | 0.9167 | 0.171 (1000) r 0.9062 | 1.52 [1.55] |
| 0.95 | K256 ef10 th200 m20 | 0.406 | 2318 | 0.9601 | 0.298 (1715) r 0.9747 | 1.36 [1.54] |
| 0.98 | K256 ef50 th256 m30 | 0.661 | 3658 | 0.9823 | 0.403 (2307) r 0.9881 | 1.64 [1.85] |
| 0.99 | K256 ef100 th256 m50 | 0.952 | 5186 | 0.9916 | 0.558 (3188) r 0.9953 | 1.71 [2.02] |
| 0.995 | K256 ef200 th200 m100 | 1.350 | 7198 | 0.9951 | 0.558 (3188) r 0.9953 | 2.42 [2.43] |

### k = 256 (truth 262,216 members over 1000 queries, mean 262.2)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef50 th256 m10 | 0.378 | 2337 | 0.9055 | 0.434 (1961) r 0.9436 | 0.87 [0.97] |
| 0.95 | K256 ef10 th256 m30 | 0.602 | 3391 | 0.9601 | 0.585 (2608) r 0.9708 | 1.03 [1.12] |
| 0.98 | K256 ef100 th256 m50 | 0.930 | 5186 | 0.9815 | 0.780 (3434) r 0.9860 | 1.19 [1.28] |
| 0.99 | K256 ef10 th256 m100 | 1.329 | 7039 | 0.9904 | 1.038 (4485) r 0.9927 | 1.28 [1.41] |
| 0.995 | K256 ef400 th256 m150 | 2.110 | 11263 | 0.9957 | 1.413 (6001) r 0.9954 | 1.49 [1.46] |

## DP-6 cells (k in {10, 50, 100, 256} x targets 0.9, 0.95, 0.98, 0.99): compact tier at least as fast as the HRNN reference

| k_ref | cells decided | arc at least as fast (best cell) | same [interp] | HRNN does not reach | arc does not reach | min ratio | median ratio | max ratio | information: vs HRNN's fastest over every K incl. plain 500 |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 16 | 15 (94 %) | 15 (94 %) | 0 | 0 | 0.87 | 1.59 | 2.38 | 15 (94 %), median 1.59 |

## DP-3: compact-tier time per k_ref relative to the best k_ref at the cell (k in {10, 50, 100, 256} x targets 0.95, 0.99)

| k_ref | k10 t0.95 | k10 t0.99 | k50 t0.95 | k50 t0.99 | k100 t0.95 | k100 t0.99 | k256 t0.95 | k256 t0.99 | worst |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

## Precision, F1 and per-query quantiles (best k_ref per cell; arc from `_pqc.bin` of the timed run, HRNN from its median pass)

### k = 10

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9106 | 0.9096 | 0.998 | 0.999 | 0.967 | 0.973 | 0.998 | 1.000 | 0.000 | 0.500 | 0.714 | 1.000 | 0.640 | 0.933 | 1.000 | 1.000 | 0.000 | 0.500 | 1.000 | 347/78/113 | 0.072/0.146 | 0.127/0.315 |
| 0.95 | 100 | 0.9524 | 0.9512 | 0.998 | 1.000 | 0.983 | 0.987 | 0.998 | 1.000 | 0.000 | 0.708 | 0.867 | 1.000 | 0.794 | 0.938 | 1.000 | 1.000 | 0.000 | 0.667 | 1.000 | 403/50/252 | 0.101/0.209 | 0.187/0.608 |
| 0.98 | 100 | 0.9801 | 0.9847 | 0.998 | 1.000 | 0.993 | 0.996 | 0.998 | 1.000 | 0.500 | 0.900 | 1.000 | 1.000 | 0.918 | 0.938 | 1.000 | 1.000 | 0.500 | 1.000 | 1.000 | 456/66/457 | 0.158/0.335 | 0.362/0.962 |
| 0.99 | 100 | 0.9905 | 0.9910 | 0.998 | 1.000 | 0.997 | 0.997 | 0.998 | 1.000 | 0.667 | 1.000 | 1.000 | 1.000 | 0.964 | 0.938 | 1.000 | 1.000 | 0.667 | 1.000 | 1.000 | 347/122/878 | 0.204/0.447 | 0.481/1.392 |
| 0.995 | 100 | 0.9987 | 0.9964 | 0.998 | 1.000 | 0.999 | 0.998 | 0.998 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.991 | 0.938 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 347/122/1589 | 0.329/0.677 | 0.698/1.850 |

### k = 50

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9001 | 0.9091 | 0.997 | 0.999 | 0.957 | 0.971 | 0.997 | 1.000 | 0.467 | 0.692 | 0.769 | 0.935 | 0.145 | 0.944 | 0.982 | 1.000 | 0.375 | 0.657 | 0.985 | 456/105/185 | 0.118/0.296 | 0.185/0.527 |
| 0.95 | 100 | 0.9750 | 0.9626 | 0.997 | 0.999 | 0.991 | 0.990 | 0.997 | 0.999 | 0.667 | 0.884 | 0.926 | 1.000 | 0.605 | 0.950 | 0.981 | 1.000 | 0.667 | 0.824 | 0.983 | 456/105/771 | 0.202/0.526 | 0.299/0.960 |
| 0.98 | 100 | 0.9896 | 0.9823 | 0.997 | 0.999 | 0.996 | 0.995 | 0.997 | 0.999 | 0.833 | 0.947 | 0.974 | 1.000 | 0.825 | 0.950 | 0.981 | 1.000 | 0.714 | 0.909 | 0.983 | 456/105/1284 | 0.283/0.716 | 0.489/1.420 |
| 0.99 | 100 | 0.9910 | 0.9906 | 0.997 | 0.999 | 0.996 | 0.997 | 0.997 | 0.999 | 0.833 | 0.955 | 0.976 | 1.000 | 0.833 | 0.950 | 0.981 | 1.000 | 0.846 | 0.944 | 0.981 | 556/92/1210 | 0.317/0.758 | 0.702/1.939 |
| 0.995 | 100 | 0.9973 | 0.9959 | 0.997 | 0.999 | 0.998 | 0.998 | 0.997 | 0.999 | 0.923 | 0.985 | 1.000 | 1.000 | 0.942 | 0.950 | 0.981 | 1.000 | 0.900 | 1.000 | 0.981 | 556/92/1953 | 0.417/0.999 | 1.126/2.677 |

### k = 100

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9062 | 0.9167 | 0.994 | 0.999 | 0.959 | 0.972 | 0.993 | 0.999 | 0.450 | 0.731 | 0.796 | 0.938 | 0.044 | 0.952 | 0.972 | 1.000 | 0.339 | 0.680 | 0.980 | 556/39/405 | 0.160/0.387 | 0.241/0.785 |
| 0.95 | 100 | 0.9747 | 0.9601 | 0.994 | 0.999 | 0.988 | 0.988 | 0.993 | 0.999 | 0.750 | 0.908 | 0.942 | 0.988 | 0.303 | 0.955 | 0.973 | 1.000 | 0.605 | 0.824 | 0.982 | 556/92/1067 | 0.273/0.696 | 0.379/1.156 |
| 0.98 | 100 | 0.9881 | 0.9823 | 0.993 | 0.999 | 0.992 | 0.995 | 0.993 | 0.999 | 0.875 | 0.957 | 0.971 | 1.000 | 0.523 | 0.952 | 0.973 | 1.000 | 0.778 | 0.903 | 0.980 | 556/92/1659 | 0.373/0.974 | 0.628/1.805 |
| 0.99 | 100 | 0.9953 | 0.9916 | 0.993 | 0.999 | 0.995 | 0.997 | 0.993 | 0.999 | 0.949 | 0.976 | 0.986 | 1.000 | 0.714 | 0.950 | 0.973 | 1.000 | 0.875 | 0.956 | 0.980 | 456/105/2626 | 0.516/1.303 | 0.919/2.371 |
| 0.995 | 100 | 0.9953 | 0.9951 | 0.993 | 0.999 | 0.995 | 0.998 | 0.993 | 0.999 | 0.949 | 0.976 | 0.986 | 1.000 | 0.714 | 0.950 | 0.973 | 1.000 | 0.895 | 0.973 | 0.980 | 456/105/2626 | 0.516/1.303 | 1.310/3.042 |

### k = 256

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9436 | 0.9055 | 0.995 | 0.999 | 0.974 | 0.962 | 0.995 | 0.999 | 0.703 | 0.851 | 0.893 | 0.961 | 0.008 | 0.973 | 0.984 | 0.996 | 0.535 | 0.723 | 0.981 | 556/92/1313 | 0.400/1.153 | 0.358/1.010 |
| 0.95 | 100 | 0.9708 | 0.9601 | 0.995 | 0.999 | 0.986 | 0.986 | 0.995 | 0.998 | 0.800 | 0.922 | 0.944 | 0.981 | 0.058 | 0.973 | 0.985 | 0.996 | 0.667 | 0.847 | 0.980 | 556/92/1959 | 0.546/1.507 | 0.562/1.771 |
| 0.98 | 100 | 0.9860 | 0.9815 | 0.995 | 0.999 | 0.992 | 0.993 | 0.995 | 0.998 | 0.922 | 0.959 | 0.972 | 0.991 | 0.161 | 0.971 | 0.985 | 0.996 | 0.830 | 0.925 | 0.979 | 403/113/2918 | 0.725/1.946 | 0.897/2.316 |
| 0.99 | 100 | 0.9927 | 0.9904 | 0.995 | 0.999 | 0.994 | 0.996 | 0.995 | 0.998 | 0.953 | 0.977 | 0.983 | 0.995 | 0.280 | 0.969 | 0.984 | 0.996 | 0.870 | 0.959 | 0.980 | 556/92/3836 | 0.957/2.506 | 1.280/3.048 |
| 0.995 | 100 | 0.9954 | 0.9957 | 0.995 | 0.999 | 0.995 | 0.998 | 0.995 | 0.998 | 0.973 | 0.984 | 0.989 | 0.997 | 0.393 | 0.969 | 0.984 | 0.996 | 0.937 | 0.979 | 0.980 | 556/92/5352 | 1.334/3.291 | 2.037/4.187 |

## Counting pass on the tuning half: fewest distance computations of a compact cell reaching the target, per k_ref (P1.3 confirmation of DP-4; simulator values in K_stage0 9b)

| target | k_ref | k8 | k10 | k16 | k32 | k50 | k100 | k150 | k200 | k256 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.95 | 100 | 673 | 705 | 761 | 920 | 1325 | 1692 | 2011 | 2281 | 2575 |
| 0.99 | 100 | 1322 | 1357 | 1430 | 1626 | 1833 | 3167 | 3623 | 4050 | 4461 |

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
