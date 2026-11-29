# Stage-1 readout lgf_sift (sift-128-euclidean; n = 1,000,000, d = 128, test queries 5000; W = 64, k_pd = 100, k_ref [100], HRNN K [256, 10], served below 500)

HRNN ms: median over the passes of a cell, warm-up cell of every pass dropped; HRNN reference per (k, target): the smallest served K >= 256 that reaches the target, else the plain K = 500 file. Arc: compact tier only (the job's TIER), fastest timed cell reaching the target (3 rounds, best round per query, mean). ratio = HRNN ms / arc ms (best cells); [interp] = at equal recall on the two Pareto fronts. ndc = distance computations per query on the test half.

## Builds and memory (structure bytes per point beyond the raw vectors)

| index | build s (32 thr) | graph tier B/pt (block incl. code) | compact lists sl_k100 W64 | compact tier total | code in block B | packed code B/pt |
|---|---|---|---|---|---|---|
| arc k_ref 100 (M 16, efC 200) | 179 | 234.5 | 215.5 | 450.0 | 78 | c2m48 26.9 |

| K | build s | build RSS GB | plain file B/pt | plain formula 144+12K | served measured B/pt (compacted block + float32 kdist) | served incl. RkNN graph B/pt | served formula 140+8K | Table 5 140+4K | timed RSS B/pt - 4d |
|---|---|---|---|---|---|---|---|---|---|
| 256 | - | - | 3233 | 3216 | 1164 | 2196 | 2188 | 1164 | 2307 |
| 10 | - | - | 281 | 264 | 180 | 228 | 220 | 180 | 339 |

Served measured = `[compactForServing] elem_size` after compaction minus 4d, plus the `kdist_matrix` bytes per point (from `hrnn_time_K<K>.log`); the kdist matrix is float32 x K, so that column equals the Table 5 convention 140 + 4K. It leaves out the RkNN graph (CSR of n K_knng entries, 4 B each, plus 8 B offsets per point), which compactForServing keeps and every query reads; 'served incl. RkNN graph' adds it (AG-V_p25 N4, 2026-10-12) and equals the J2 1.3 served formula 140 + 8K plus 8.

## Speed per k and target: HRNN reference and the compact tier per k_ref

### k = 10 (truth 44,821 members over 5000 queries, mean 9.0)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef20 th256 m5 | 0.220 | 2026 | 0.9173 | 0.141 (964) r 0.9026 | 1.57 [1.58] |
| 0.95 | K256 ef50 th100 m20 | 0.337 | 3013 | 0.9606 | 0.197 (1292) r 0.9513 | 1.71 [1.57] |
| 0.98 | K256 ef50 th200 m20 | 0.539 | 4525 | 0.9870 | 0.302 (1913) r 0.9807 | 1.78 [1.54] |
| 0.99 | K256 ef50 th256 m20 | 0.642 | 5291 | 0.9924 | 0.443 (2858) r 0.9929 | 1.45 [1.53] |
| 0.995 | K256 ef50 th256 m30 | 0.844 | 6712 | 0.9965 | 0.484 (2981) r 0.9954 | 1.74 [1.67] |

### k = 50 (truth 246,539 members over 5000 queries, mean 49.3)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef50 th100 m20 | 0.338 | 3013 | 0.9101 | 0.314 (2036) r 0.9500 | 1.08 [1.43] |
| 0.95 | K256 ef50 th200 m20 | 0.540 | 4525 | 0.9631 | 0.339 (2042) r 0.9516 | 1.59 [1.52] |
| 0.98 | K256 ef100 th200 m30 | 0.788 | 6507 | 0.9818 | 0.458 (2905) r 0.9806 | 1.72 [1.65] |
| 0.99 | K256 ef100 th200 m50 | 1.084 | 8589 | 0.9920 | 0.661 (4108) r 0.9940 | 1.64 [1.71] |
| 0.995 | K256 ef100 th256 m50 | 1.275 | 9957 | 0.9954 | 0.822 (5065) r 0.9974 | 1.55 [1.78] |

### k = 100 (truth 500,390 members over 5000 queries, mean 100.1)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef50 th256 m10 | 0.413 | 3572 | 0.9060 | 0.304 (1908) r 0.9023 | 1.36 [1.36] |
| 0.95 | K256 ef50 th256 m20 | 0.650 | 5291 | 0.9595 | 0.444 (2715) r 0.9545 | 1.46 [1.45] |
| 0.98 | K256 ef20 th200 m50 | 1.005 | 7748 | 0.9819 | 0.622 (3723) r 0.9802 | 1.62 [1.53] |
| 0.99 | K256 ef100 th256 m50 | 1.290 | 9957 | 0.9912 | 0.874 (5123) r 0.9927 | 1.48 [1.52] |
| 0.995 | K256 ef200 th200 m100 | 1.866 | 14131 | 0.9960 | 1.063 (6156) r 0.9956 | 1.76 [1.69] |

### k = 256 (truth 1,292,660 members over 5000 queries, mean 258.5)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef10 th256 m20 | 0.586 | 4731 | 0.9054 | 0.503 (3002) r 0.9118 | 1.16 [1.19] |
| 0.95 | K256 ef50 th256 m30 | 0.845 | 6712 | 0.9524 | 0.715 (4174) r 0.9588 | 1.18 [1.23] |
| 0.98 | K256 ef200 th256 m50 | 1.431 | 11345 | 0.9813 | 0.963 (5536) r 0.9804 | 1.49 [1.40] |
| 0.99 | K256 ef20 th256 m100 | 1.968 | 14681 | 0.9924 | 1.277 (7211) r 0.9905 | 1.54 [1.51] |
| 0.995 | K256 ef100 th256 m150 | 2.634 | 19271 | 0.9966 | 1.782 (9415) r 0.9950 | 1.48 [1.41] |

## DP-6 cells (k in {10, 50, 100, 256} x targets 0.9, 0.95, 0.98, 0.99): compact tier at least as fast as the HRNN reference

| k_ref | cells decided | arc at least as fast (best cell) | same [interp] | HRNN does not reach | arc does not reach | min ratio | median ratio | max ratio | information: vs HRNN's fastest over every K incl. plain 500 |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 16 | 16 (100 %) | 16 (100 %) | 0 | 0 | 1.08 | 1.51 | 1.78 | 16 (100 %), median 1.51 |

## DP-3: compact-tier time per k_ref relative to the best k_ref at the cell (k in {10, 50, 100, 256} x targets 0.95, 0.99)

| k_ref | k10 t0.95 | k10 t0.99 | k50 t0.95 | k50 t0.99 | k100 t0.95 | k100 t0.99 | k256 t0.95 | k256 t0.99 | worst |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

## Precision, F1 and per-query quantiles (best k_ref per cell; arc from `_pqc.bin` of the timed run, HRNN from its median pass)

### k = 10

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9026 | 0.9173 | 0.997 | 1.000 | 0.956 | 0.968 | 0.998 | 1.000 | 0.000 | 0.500 | 0.692 | 1.000 | 0.593 | 0.929 | 1.000 | 1.000 | 0.000 | 0.556 | 1.000 | 516/148/299 | 0.133/0.302 | 0.201/0.528 |
| 0.95 | 100 | 0.9513 | 0.9606 | 0.997 | 1.000 | 0.980 | 0.985 | 0.998 | 1.000 | 0.333 | 0.714 | 0.833 | 1.000 | 0.764 | 0.929 | 1.000 | 1.000 | 0.500 | 0.750 | 1.000 | 446/153/692 | 0.178/0.463 | 0.321/0.649 |
| 0.98 | 100 | 0.9807 | 0.9870 | 0.997 | 1.000 | 0.991 | 0.995 | 0.997 | 1.000 | 0.667 | 0.875 | 0.957 | 1.000 | 0.890 | 0.923 | 1.000 | 1.000 | 0.714 | 0.909 | 1.000 | 372/158/1383 | 0.272/0.719 | 0.509/1.109 |
| 0.99 | 100 | 0.9929 | 0.9924 | 0.997 | 1.000 | 0.996 | 0.997 | 0.997 | 1.000 | 0.800 | 1.000 | 1.000 | 1.000 | 0.954 | 0.923 | 1.000 | 1.000 | 0.750 | 1.000 | 1.000 | 372/158/2328 | 0.407/0.977 | 0.605/1.356 |
| 0.995 | 100 | 0.9954 | 0.9965 | 0.997 | 1.000 | 0.997 | 0.998 | 0.997 | 1.000 | 0.833 | 1.000 | 1.000 | 1.000 | 0.967 | 0.923 | 1.000 | 1.000 | 0.875 | 1.000 | 1.000 | 372/158/2451 | 0.447/1.037 | 0.796/1.745 |

### k = 50

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9500 | 0.9101 | 0.997 | 1.000 | 0.980 | 0.958 | 0.997 | 1.000 | 0.600 | 0.812 | 0.868 | 0.976 | 0.366 | 0.956 | 0.982 | 1.000 | 0.511 | 0.703 | 1.000 | 446/153/1437 | 0.273/0.898 | 0.322/0.657 |
| 0.95 | 100 | 0.9516 | 0.9631 | 0.997 | 1.000 | 0.981 | 0.984 | 0.997 | 1.000 | 0.600 | 0.812 | 0.875 | 0.978 | 0.385 | 0.956 | 0.982 | 1.000 | 0.700 | 0.841 | 1.000 | 372/158/1512 | 0.296/0.963 | 0.509/1.114 |
| 0.98 | 100 | 0.9806 | 0.9818 | 0.997 | 1.000 | 0.992 | 0.992 | 0.997 | 1.000 | 0.800 | 0.909 | 0.941 | 1.000 | 0.626 | 0.955 | 0.981 | 1.000 | 0.800 | 0.909 | 0.994 | 372/158/2375 | 0.404/1.231 | 0.749/1.540 |
| 0.99 | 100 | 0.9940 | 0.9920 | 0.997 | 1.000 | 0.996 | 0.997 | 0.997 | 1.000 | 0.906 | 0.964 | 0.980 | 1.000 | 0.830 | 0.956 | 0.981 | 1.000 | 0.875 | 0.951 | 0.994 | 446/153/3509 | 0.594/1.727 | 1.038/2.137 |
| 0.995 | 100 | 0.9974 | 0.9954 | 0.997 | 1.000 | 0.997 | 0.998 | 0.997 | 1.000 | 0.941 | 0.983 | 1.000 | 1.000 | 0.910 | 0.956 | 0.981 | 1.000 | 0.917 | 0.969 | 0.993 | 446/153/4466 | 0.741/1.965 | 1.221/2.567 |

### k = 100

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9023 | 0.9060 | 0.994 | 1.000 | 0.959 | 0.956 | 0.994 | 1.000 | 0.500 | 0.718 | 0.788 | 0.930 | 0.073 | 0.944 | 0.974 | 1.000 | 0.600 | 0.722 | 0.987 | 372/158/1378 | 0.262/0.920 | 0.387/0.898 |
| 0.95 | 100 | 0.9545 | 0.9595 | 0.994 | 1.000 | 0.980 | 0.982 | 0.994 | 1.000 | 0.688 | 0.850 | 0.896 | 0.973 | 0.199 | 0.944 | 0.974 | 1.000 | 0.737 | 0.849 | 0.987 | 372/158/2184 | 0.386/1.302 | 0.613/1.382 |
| 0.98 | 100 | 0.9802 | 0.9819 | 0.994 | 1.000 | 0.989 | 0.992 | 0.994 | 1.000 | 0.833 | 0.927 | 0.950 | 0.991 | 0.400 | 0.944 | 0.974 | 1.000 | 0.833 | 0.920 | 0.986 | 446/153/3123 | 0.545/1.747 | 0.955/2.031 |
| 0.99 | 100 | 0.9927 | 0.9912 | 0.994 | 1.000 | 0.994 | 0.996 | 0.993 | 1.000 | 0.926 | 0.966 | 0.977 | 1.000 | 0.626 | 0.944 | 0.974 | 1.000 | 0.900 | 0.953 | 0.986 | 516/148/4458 | 0.768/2.326 | 1.229/2.594 |
| 0.995 | 100 | 0.9956 | 0.9960 | 0.994 | 1.000 | 0.995 | 0.998 | 0.993 | 1.000 | 0.952 | 0.977 | 0.985 | 1.000 | 0.714 | 0.944 | 0.974 | 1.000 | 0.941 | 0.976 | 0.986 | 516/148/5491 | 0.943/2.761 | 1.807/3.426 |

### k = 256

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9118 | 0.9054 | 0.996 | 0.999 | 0.962 | 0.953 | 0.996 | 0.999 | 0.624 | 0.774 | 0.825 | 0.932 | 0.013 | 0.972 | 0.984 | 0.998 | 0.625 | 0.736 | 0.981 | 372/158/2472 | 0.426/1.597 | 0.551/1.282 |
| 0.95 | 100 | 0.9588 | 0.9524 | 0.995 | 0.999 | 0.981 | 0.976 | 0.995 | 0.999 | 0.786 | 0.886 | 0.919 | 0.969 | 0.053 | 0.971 | 0.983 | 0.997 | 0.764 | 0.850 | 0.981 | 372/158/3644 | 0.612/2.211 | 0.796/1.735 |
| 0.98 | 100 | 0.9804 | 0.9813 | 0.995 | 0.999 | 0.990 | 0.990 | 0.995 | 0.998 | 0.895 | 0.943 | 0.958 | 0.986 | 0.147 | 0.971 | 0.983 | 0.997 | 0.888 | 0.931 | 0.981 | 372/158/5006 | 0.834/2.795 | 1.379/2.712 |
| 0.99 | 100 | 0.9905 | 0.9924 | 0.995 | 0.999 | 0.993 | 0.996 | 0.995 | 0.998 | 0.943 | 0.970 | 0.978 | 0.993 | 0.282 | 0.971 | 0.983 | 0.997 | 0.929 | 0.966 | 0.981 | 649/141/6421 | 1.119/3.545 | 1.889/3.746 |
| 0.995 | 100 | 0.9950 | 0.9966 | 0.995 | 0.999 | 0.995 | 0.998 | 0.995 | 0.998 | 0.969 | 0.983 | 0.987 | 0.997 | 0.421 | 0.971 | 0.983 | 0.997 | 0.960 | 0.982 | 0.981 | 516/148/8751 | 1.587/4.689 | 2.556/4.883 |

## Counting pass on the tuning half: fewest distance computations of a compact cell reaching the target, per k_ref (P1.3 confirmation of DP-4; simulator values in K_stage0 9b)

| target | k_ref | k8 | k10 | k16 | k32 | k50 | k100 | k150 | k200 | k256 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.95 | 100 | 1249 | 1293 | 1457 | 1730 | 2010 | 2691 | 3204 | 3661 | 4115 |
| 0.99 | 100 | 2742 | 2833 | 3088 | 3603 | 4063 | 5058 | 5825 | 6466 | 7141 |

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
