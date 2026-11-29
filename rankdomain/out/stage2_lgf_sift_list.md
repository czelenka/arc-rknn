# Stage-1 readout lgf_sift (sift-128-euclidean; n = 1,000,000, d = 128, test queries 5000; W = 64, k_pd = 100, k_ref [100], HRNN K [256, 10], served below 500)

HRNN ms: median over the passes of a cell, warm-up cell of every pass dropped; HRNN reference per (k, target): the smallest served K >= 256 that reaches the target, else the plain K = 500 file. Arc: compact tier only (the job's TIER), fastest timed cell reaching the target (3 rounds, best round per query, mean). ratio = HRNN ms / arc ms (best cells); [interp] = at equal recall on the two Pareto fronts. ndc = distance computations per query on the test half.

## Builds and memory (structure bytes per point beyond the raw vectors)

| index | build s (32 thr) | graph tier B/pt (block incl. code) | compact lists sl_k100 W64 | compact tier total | code in block B | packed code B/pt |
|---|---|---|---|---|---|---|
| arc k_ref 100 (M 16, efC 200) | 179 | 234.5 | - | - | 78 | c2m48 26.9 |

| K | build s | build RSS GB | plain file B/pt | plain formula 144+12K | served measured B/pt (compacted block + float32 kdist) | served incl. RkNN graph B/pt | served formula 140+8K | Table 5 140+4K | timed RSS B/pt - 4d |
|---|---|---|---|---|---|---|---|---|---|
| 256 | - | - | 3233 | 3216 | 1164 | 2196 | 2188 | 1164 | 2307 |
| 10 | - | - | 281 | 264 | 180 | 228 | 220 | 180 | 339 |

Served measured = `[compactForServing] elem_size` after compaction minus 4d, plus the `kdist_matrix` bytes per point (from `hrnn_time_K<K>.log`); the kdist matrix is float32 x K, so that column equals the Table 5 convention 140 + 4K. It leaves out the RkNN graph (CSR of n K_knng entries, 4 B each, plus 8 B offsets per point), which compactForServing keeps and every query reads; 'served incl. RkNN graph' adds it (AG-V_p25 N4, 2026-10-12) and equals the J2 1.3 served formula 140 + 8K plus 8.

## Speed per k and target: HRNN reference and the compact tier per k_ref

### k = 10 (truth 44,821 members over 5000 queries, mean 9.0)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef20 th256 m5 | 0.220 | 2026 | 0.9173 | 0.134 (972) r 0.9018 | 1.65 [1.65] |
| 0.95 | K256 ef50 th100 m20 | 0.337 | 3013 | 0.9606 | 0.197 (1400) r 0.9518 | 1.71 [1.57] |
| 0.98 | K256 ef50 th200 m20 | 0.539 | 4525 | 0.9870 | 0.307 (2034) r 0.9824 | 1.75 [1.54] |
| 0.99 | K256 ef50 th256 m20 | 0.642 | 5291 | 0.9924 | 0.367 (2347) r 0.9901 | 1.75 [1.70] |
| 0.995 | K256 ef50 th256 m30 | 0.844 | 6712 | 0.9965 | 2.026 (11537) r 0.9997 | 0.42 [1.31] |

### k = 50 (truth 246,539 members over 5000 queries, mean 49.3)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef50 th100 m20 | 0.338 | 3013 | 0.9101 | 0.223 (1538) r 0.9047 | 1.52 [1.52] |
| 0.95 | K256 ef50 th200 m20 | 0.540 | 4525 | 0.9631 | 0.340 (2240) r 0.9614 | 1.59 [1.55] |
| 0.98 | K256 ef100 th200 m30 | 0.788 | 6507 | 0.9818 | 0.485 (3141) r 0.9848 | 1.63 [1.66] |
| 0.99 | K256 ef100 th200 m50 | 1.084 | 8589 | 0.9920 | 0.687 (4410) r 0.9950 | 1.58 [1.72] |
| 0.995 | K256 ef100 th256 m50 | 1.275 | 9957 | 0.9954 | 0.687 (4410) r 0.9950 | 1.85 [1.83] |

### k = 100 (truth 500,390 members over 5000 queries, mean 100.1)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef50 th256 m10 | 0.413 | 3572 | 0.9060 | 0.310 (1989) r 0.9049 | 1.33 [1.38] |
| 0.95 | K256 ef50 th256 m20 | 0.650 | 5291 | 0.9595 | 0.470 (2919) r 0.9643 | 1.38 [1.45] |
| 0.98 | K256 ef20 th200 m50 | 1.005 | 7748 | 0.9819 | 0.653 (3983) r 0.9853 | 1.54 [1.56] |
| 0.99 | K256 ef100 th256 m50 | 1.290 | 9957 | 0.9912 | 0.896 (5364) r 0.9941 | 1.44 [1.59] |
| 0.995 | K256 ef200 th200 m100 | 1.866 | 14131 | 0.9960 | 1.087 (6432) r 0.9962 | 1.72 [1.76] |

### k = 256 (truth 1,292,660 members over 5000 queries, mean 258.5)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef10 th256 m20 | 0.586 | 4731 | 0.9054 | 0.528 (3216) r 0.9304 | 1.11 [1.21] |
| 0.95 | K256 ef50 th256 m30 | 0.845 | 6712 | 0.9524 | 0.731 (4363) r 0.9676 | 1.16 [1.31] |
| 0.98 | K256 ef200 th256 m50 | 1.431 | 11345 | 0.9813 | 0.979 (5723) r 0.9844 | 1.46 [1.47] |
| 0.99 | K256 ef20 th256 m100 | 1.968 | 14681 | 0.9924 | 1.296 (7453) r 0.9918 | 1.52 [1.56] |
| 0.995 | K256 ef100 th256 m150 | 2.634 | 19271 | 0.9966 | 1.728 (9763) r 0.9952 | 1.52 [1.46] |

## DP-6 cells (k in {10, 50, 100, 256} x targets 0.9, 0.95, 0.98, 0.99): compact tier at least as fast as the HRNN reference

| k_ref | cells decided | arc at least as fast (best cell) | same [interp] | HRNN does not reach | arc does not reach | min ratio | median ratio | max ratio | information: vs HRNN's fastest over every K incl. plain 500 |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 16 | 16 (100 %) | 16 (100 %) | 0 | 0 | 1.11 | 1.53 | 1.75 | 16 (100 %), median 1.53 |

## DP-3: compact-tier time per k_ref relative to the best k_ref at the cell (k in {10, 50, 100, 256} x targets 0.95, 0.99)

| k_ref | k10 t0.95 | k10 t0.99 | k50 t0.95 | k50 t0.99 | k100 t0.95 | k100 t0.99 | k256 t0.95 | k256 t0.99 | worst |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

## Precision, F1 and per-query quantiles (best k_ref per cell; arc from `_pqc.bin` of the timed run, HRNN from its median pass)

### k = 10

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9018 | 0.9173 | 0.997 | 1.000 | 0.956 | 0.968 | 0.997 | 1.000 | 0.000 | 0.500 | 0.667 | 1.000 | 0.598 | 0.923 | 1.000 | 1.000 | 0.000 | 0.556 | 1.000 | 372/158/442 | 0.123/0.313 | 0.201/0.528 |
| 0.95 | 100 | 0.9518 | 0.9606 | 0.997 | 1.000 | 0.977 | 0.985 | 0.997 | 1.000 | 0.333 | 0.750 | 0.833 | 1.000 | 0.758 | 0.923 | 1.000 | 1.000 | 0.500 | 0.750 | 1.000 | 446/663/290 | 0.195/0.360 | 0.321/0.649 |
| 0.98 | 100 | 0.9824 | 0.9870 | 0.997 | 1.000 | 0.991 | 0.995 | 0.998 | 1.000 | 0.667 | 0.889 | 0.963 | 1.000 | 0.895 | 0.923 | 1.000 | 1.000 | 0.714 | 0.909 | 1.000 | 446/1029/558 | 0.301/0.574 | 0.509/1.109 |
| 0.99 | 100 | 0.9901 | 0.9924 | 0.997 | 1.000 | 0.994 | 0.997 | 0.997 | 1.000 | 0.750 | 0.941 | 1.000 | 1.000 | 0.932 | 0.923 | 1.000 | 1.000 | 0.750 | 1.000 | 1.000 | 446/663/1237 | 0.351/0.729 | 0.605/1.356 |
| 0.995 | 100 | 0.9997 | 0.9965 | 0.997 | 1.000 | 0.998 | 0.998 | 0.997 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.998 | 0.923 | 1.000 | 1.000 | 0.875 | 1.000 | 1.000 | 516/651/10370 | 2.030/3.141 | 0.796/1.745 |

### k = 50

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9047 | 0.9101 | 0.997 | 1.000 | 0.950 | 0.958 | 0.997 | 1.000 | 0.533 | 0.708 | 0.776 | 0.931 | 0.237 | 0.955 | 0.982 | 1.000 | 0.511 | 0.703 | 1.000 | 649/628/261 | 0.211/0.473 | 0.322/0.657 |
| 0.95 | 100 | 0.9614 | 0.9631 | 0.997 | 1.000 | 0.983 | 0.984 | 0.997 | 1.000 | 0.684 | 0.853 | 0.897 | 0.983 | 0.428 | 0.956 | 0.982 | 1.000 | 0.700 | 0.841 | 1.000 | 372/306/1562 | 0.295/0.971 | 0.509/1.114 |
| 0.98 | 100 | 0.9848 | 0.9818 | 0.997 | 1.000 | 0.992 | 0.992 | 0.997 | 1.000 | 0.840 | 0.929 | 0.955 | 1.000 | 0.662 | 0.956 | 0.981 | 1.000 | 0.800 | 0.909 | 0.994 | 446/424/2270 | 0.426/1.310 | 0.749/1.540 |
| 0.99 | 100 | 0.9950 | 0.9920 | 0.997 | 1.000 | 0.996 | 0.997 | 0.997 | 1.000 | 0.923 | 0.971 | 0.985 | 1.000 | 0.847 | 0.956 | 0.981 | 1.000 | 0.875 | 0.951 | 0.994 | 516/651/3243 | 0.618/1.729 | 1.038/2.137 |
| 0.995 | 100 | 0.9950 | 0.9954 | 0.997 | 1.000 | 0.996 | 0.998 | 0.997 | 1.000 | 0.923 | 0.971 | 0.985 | 1.000 | 0.847 | 0.956 | 0.981 | 1.000 | 0.917 | 0.969 | 0.993 | 516/651/3243 | 0.618/1.729 | 1.221/2.567 |

### k = 100

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9049 | 0.9060 | 0.994 | 1.000 | 0.951 | 0.956 | 0.994 | 1.000 | 0.625 | 0.750 | 0.797 | 0.922 | 0.105 | 0.944 | 0.974 | 1.000 | 0.600 | 0.722 | 0.987 | 649/980/360 | 0.289/0.710 | 0.387/0.898 |
| 0.95 | 100 | 0.9643 | 0.9595 | 0.994 | 1.000 | 0.982 | 0.982 | 0.994 | 1.000 | 0.789 | 0.884 | 0.916 | 0.977 | 0.253 | 0.944 | 0.974 | 1.000 | 0.737 | 0.849 | 0.987 | 446/424/2048 | 0.408/1.363 | 0.613/1.382 |
| 0.98 | 100 | 0.9853 | 0.9819 | 0.994 | 1.000 | 0.991 | 0.992 | 0.993 | 1.000 | 0.875 | 0.944 | 0.962 | 0.994 | 0.461 | 0.944 | 0.974 | 1.000 | 0.833 | 0.920 | 0.986 | 516/648/2819 | 0.575/1.791 | 0.955/2.031 |
| 0.99 | 100 | 0.9941 | 0.9912 | 0.994 | 1.000 | 0.994 | 0.996 | 0.993 | 1.000 | 0.941 | 0.972 | 0.982 | 1.000 | 0.660 | 0.946 | 0.974 | 1.000 | 0.900 | 0.953 | 0.986 | 649/980/3735 | 0.807/2.327 | 1.229/2.594 |
| 0.995 | 100 | 0.9962 | 0.9960 | 0.994 | 1.000 | 0.995 | 0.998 | 0.993 | 1.000 | 0.957 | 0.980 | 0.987 | 1.000 | 0.736 | 0.944 | 0.974 | 1.000 | 0.941 | 0.976 | 0.986 | 649/980/4803 | 0.984/2.794 | 1.807/3.426 |

### k = 256

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9304 | 0.9054 | 0.996 | 0.999 | 0.966 | 0.953 | 0.995 | 0.999 | 0.722 | 0.833 | 0.867 | 0.943 | 0.026 | 0.971 | 0.984 | 0.997 | 0.625 | 0.736 | 0.981 | 372/675/2169 | 0.455/1.653 | 0.551/1.282 |
| 0.95 | 100 | 0.9676 | 0.9524 | 0.995 | 0.999 | 0.983 | 0.976 | 0.995 | 0.999 | 0.865 | 0.915 | 0.934 | 0.974 | 0.085 | 0.970 | 0.984 | 0.997 | 0.764 | 0.850 | 0.981 | 516/1013/2833 | 0.637/2.174 | 0.796/1.735 |
| 0.98 | 100 | 0.9844 | 0.9813 | 0.995 | 0.999 | 0.990 | 0.990 | 0.995 | 0.998 | 0.922 | 0.955 | 0.966 | 0.988 | 0.189 | 0.971 | 0.984 | 0.997 | 0.888 | 0.931 | 0.981 | 649/980/4094 | 0.849/2.877 | 1.379/2.712 |
| 0.99 | 100 | 0.9918 | 0.9924 | 0.995 | 0.999 | 0.994 | 0.996 | 0.995 | 0.998 | 0.951 | 0.974 | 0.981 | 0.994 | 0.318 | 0.971 | 0.984 | 0.997 | 0.929 | 0.966 | 0.981 | 649/980/5824 | 1.123/3.577 | 1.889/3.746 |
| 0.995 | 100 | 0.9952 | 0.9966 | 0.995 | 0.999 | 0.995 | 0.998 | 0.995 | 0.998 | 0.970 | 0.984 | 0.988 | 0.997 | 0.425 | 0.971 | 0.983 | 0.997 | 0.960 | 0.982 | 0.981 | 649/980/8133 | 1.528/4.563 | 2.556/4.883 |

## Counting pass on the tuning half: fewest distance computations of a compact cell reaching the target, per k_ref (P1.3 confirmation of DP-4; simulator values in K_stage0 9b)

| target | k_ref | k8 | k10 | k16 | k32 | k50 | k100 | k150 | k200 | k256 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.95 | 100 | 1324 | 1360 | 1489 | 1855 | 2075 | 2901 | 3421 | 3872 | 4312 |
| 0.99 | 100 | 2265 | 2325 | 2509 | 2998 | 4378 | 5313 | 6070 | 6723 | 7367 |

EN-6 (HRNN): rank of the fastest timed cell among the timed cells reaching the target, ordered by the counting-pass ndc (1 = fewest); per (k, target) at the reference K:

| k | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| 10 | 1/48 (K256) | 1/38 (K256) | 1/28 (K256) | 1/21 (K256) | 1/11 (K256) |
| 50 | 1/49 (K256) | 1/39 (K256) | 3/29 (K256) | 1/19 (K256) | 1/11 (K256) |
| 100 | 1/48 (K256) | 1/38 (K256) | 1/27 (K256) | 1/14 (K256) | 1/7 (K256) |
| 256 | 1/35 (K256) | 1/28 (K256) | 1/20 (K256) | 1/17 (K256) | 1/11 (K256) |

## HRNN at every K (served below 500): fastest cell reaching the target, ms (ndc); '-' = not reached or k > K

### k = 10

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.220 (2026) | 0.337 (3013) | 0.539 (4525) | 0.642 (5291) | 0.844 (6712) |
| K 10 served | 0.436 (3988) | - | - | - | - |

### k = 50

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.338 (3013) | 0.540 (4525) | 0.788 (6507) | 1.084 (8589) | 1.275 (9957) |
| K 10 served | - | - | - | - | - |

### k = 100

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.413 (3572) | 0.650 (5291) | 1.005 (7748) | 1.290 (9957) | 1.866 (14131) |
| K 10 served | - | - | - | - | - |

### k = 256

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.586 (4731) | 0.845 (6712) | 1.431 (11345) | 1.968 (14681) | 2.634 (19271) |
| K 10 served | - | - | - | - | - |

## check_timing.py

- PASS T1 inputs: query data/hrnn/sift-128-euclidean/query_test.fbin (HRNN ['data/hrnn/sift-128-euclidean/query_test.fbin']); truth per k: k=10 total 44821 nq 5000, k=50 total 246539 nq 5000, k=100 tota
- PASS T2 node: host {'node18'}; scaling_governor ['performance']; boost ['1']; enabled ['[always] madvise never']; defrag ['always defer defer+madvise [madvise] never']; numa_balancing ['1']; load at sta
- PASS T3 placement: node-0 share HRNN min 1.000, arc min 1.000; huge pages HRNN min 0.924, arc min 0.952; arc pinned True; HRNN physcpubind 0 True
- PASS T4 repeat: HRNN pass spread median 0.0021 p95 0.0121 (191 cells); arc round spread median 0.0022 p95 0.0230 (68 cells); round 0 above the best later round: median +0.0034
- PASS T5 warm-up: HRNN first blocks: m values [] (1 = discarded warm-up); arc fastest round histogram {0: 12, 1: 23, 2: 33}
- PASS T6 drift: HRNN sentinel vs first pass [-0.0007]; arc last vs first round median -0.0012
- PASS T7 arc determinism: 68 timed cells, 0 with differing results between rounds / counting pass or recall implementations []
- PASS T7 HRNN determinism: recall of 191 timed cells (passes, sentinel) differs between passes or from the counting pass in 0 cells []; counting pass compared in 0 cells, 191 more counted on the other 
- PASS T8 per-ndc: ns per distance computation (incl. search overhead): arc median 163, HRNN median 125, ratio 1.306; microbenchmark lifted/plain hot 1.214 cold 1.069 (lifted 71.7 ns, plain 67.0 ns cold
- PASS T9 timer: timer pair 53.4 ns = 0.00052 of the fastest mean query (0.1027 ms)
- PASS T11 node load: quiet check 0.00 busy CPUs after 1 tries; HRNN processes: foreign CPUs median -0.02 max 0.00; arc passes: median 0.01 p95 0.02 max 0.07
- all checks passed (WARN = not decidable or informational)
