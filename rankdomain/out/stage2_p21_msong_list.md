# Stage-1 readout p21_msong (msong_holdout2; n = 990,272, d = 420, test queries 1000; W = 64, k_pd = 100, k_ref [100], HRNN K [50, 100, 256, 500], served below 500)

HRNN ms: median over the passes of a cell, warm-up cell of every pass dropped; HRNN reference per (k, target): the smallest served K >= 256 that reaches the target, else the plain K = 500 file. Arc: compact tier only (the job's TIER), fastest timed cell reaching the target (3 rounds, best round per query, mean). ratio = HRNN ms / arc ms (best cells); [interp] = at equal recall on the two Pareto fronts. ndc = distance computations per query on the test half.

## Builds and memory (structure bytes per point beyond the raw vectors)

| index | build s (32 thr) | graph tier B/pt (block incl. code) | compact lists sl_k100 W64 | compact tier total | code in block B | packed code B/pt |
|---|---|---|---|---|---|---|
| arc k_ref 100 (M 16, efC 200) | 77 | 234.5 | - | - | 78 | c2m48 26.1 |

| K | build s | build RSS GB | plain file B/pt | plain formula 144+12K | served measured B/pt (compacted block + float32 kdist) | served formula 140+8K | Table 5 140+4K | timed RSS B/pt - 4d |
|---|---|---|---|---|---|---|---|---|
| 50 | 158 | 5.1 | 761 | 744 | 340 | 540 | 340 | 658 |
| 100 | 176 | 5.8 | 1361 | 1344 | 540 | 940 | 540 | 1058 |
| 256 | 212 | 7.8 | 3233 | 3216 | 1164 | 2188 | 1164 | 2306 |
| 500 | 280 | 11.0 | 6161 | 6144 | (plain) | 4140 | 2140 | 6262 |

Served measured = `[compactForServing] elem_size` after compaction minus 4d, plus the `kdist_matrix` bytes per point (from `hrnn_time_K<K>.log`); the kdist matrix is float32 x K, so the measured served structure equals the Table 5 convention and is below the J2 1.3 served formula 140 + 8K, which the readout keeps as a column.

## Speed per k and target: HRNN reference and the compact tier per k_ref

### k = 10 (truth 9,818 members over 1000 queries, mean 9.8)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef20 th50 m10 | 0.238 | 1269 | 0.9055 | 0.140 (777) r 0.9152 | 1.71 [1.71] |
| 0.95 | K256 ef20 th100 m10 | 0.367 | 1845 | 0.9571 | 0.184 (950) r 0.9553 | 2.00 [1.98] |
| 0.98 | K256 ef20 th200 m10 | 0.594 | 2831 | 0.9852 | 0.274 (1376) r 0.9853 | 2.17 [2.12] |
| 0.99 | K256 ef50 th256 m10 | 0.773 | 3764 | 0.9922 | 0.353 (1740) r 0.9913 | 2.19 [2.14] |
| 0.995 | K256 ef50 th200 m20 | 1.006 | 4633 | 0.9971 | 0.434 (2109) r 0.9953 | 2.32 [2.24] |

### k = 50 (truth 48,774 members over 1000 queries, mean 48.8)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef20 th100 m10 | 0.371 | 1845 | 0.9059 | 0.196 (1053) r 0.9089 | 1.89 [1.89] |
| 0.95 | K256 ef20 th200 m10 | 0.602 | 2831 | 0.9597 | 0.282 (1389) r 0.9520 | 2.14 [2.11] |
| 0.98 | K256 ef50 th200 m20 | 1.017 | 4633 | 0.9866 | 0.391 (1883) r 0.9802 | 2.61 [2.43] |
| 0.99 | K256 ef50 th256 m20 | 1.203 | 5380 | 0.9906 | 0.519 (2447) r 0.9924 | 2.32 [2.39] |
| 0.995 | K256 ef100 th256 m30 | 1.652 | 7349 | 0.9956 | 0.579 (2728) r 0.9954 | 2.86 [2.87] |

### k = 100 (truth 96,751 members over 1000 queries, mean 96.8)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef20 th256 m5 | 0.469 | 2266 | 0.9076 | 0.247 (1263) r 0.9011 | 1.90 [1.90] |
| 0.95 | K256 ef20 th256 m10 | 0.729 | 3330 | 0.9563 | 0.343 (1737) r 0.9505 | 2.12 [2.01] |
| 0.98 | K256 ef100 th200 m20 | 1.135 | 5254 | 0.9807 | 0.561 (2439) r 0.9814 | 2.02 [2.19] |
| 0.99 | K256 ef50 th256 m30 | 1.560 | 6714 | 0.9913 | 0.813 (4003) r 0.9956 | 1.92 [2.09] |
| 0.995 | K256 ef20 th256 m50 | 2.113 | 8794 | 0.9953 | 0.813 (4003) r 0.9956 | 2.60 [2.63] |

### k = 256 (truth 246,160 members over 1000 queries, mean 246.2)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef20 th256 m10 | 0.715 | 3330 | 0.9170 | 0.402 (1859) r 0.9049 | 1.78 [1.80] |
| 0.95 | K256 ef20 th256 m20 | 1.117 | 4937 | 0.9569 | 0.550 (2520) r 0.9549 | 2.03 [2.06] |
| 0.98 | K256 ef100 th256 m30 | 1.637 | 7349 | 0.9817 | 0.744 (3378) r 0.9803 | 2.20 [2.14] |
| 0.99 | K256 ef100 th256 m50 | 2.200 | 9443 | 0.9904 | 1.203 (5340) r 0.9946 | 1.83 [2.29] |
| 0.995 | K256 ef10 th256 m100 | 3.285 | 13447 | 0.9962 | 1.395 (6140) r 0.9957 | 2.35 [2.50] |

## DP-6 cells (k in {10, 50, 100, 256} x targets 0.9, 0.95, 0.98, 0.99): compact tier at least as fast as the HRNN reference

| k_ref | cells decided | arc at least as fast (best cell) | same [interp] | HRNN does not reach | arc does not reach | min ratio | median ratio | max ratio | information: vs HRNN's fastest over every K incl. plain 500 |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 16 | 16 (100 %) | 16 (100 %) | 0 | 0 | 1.71 | 2.03 | 2.61 | 16 (100 %), median 2.00 |

## DP-3: compact-tier time per k_ref relative to the best k_ref at the cell (k in {10, 50, 100, 256} x targets 0.95, 0.99)

| k_ref | k10 t0.95 | k10 t0.99 | k50 t0.95 | k50 t0.99 | k100 t0.95 | k100 t0.99 | k256 t0.95 | k256 t0.99 | worst |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

## Precision, F1 and per-query quantiles (best k_ref per cell; arc from `_pqc.bin` of the timed run, HRNN from its median pass)

### k = 10

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9152 | 0.9055 | 0.996 | 1.000 | 0.944 | 0.959 | 0.997 | 1.000 | 0.000 | 0.600 | 0.743 | 1.000 | 0.626 | 0.889 | 1.000 | 1.000 | 0.000 | 0.500 | 1.000 | 352/240/186 | 0.135/0.272 | 0.222/0.534 |
| 0.95 | 100 | 0.9553 | 0.9571 | 0.996 | 1.000 | 0.972 | 0.985 | 0.997 | 1.000 | 0.500 | 0.760 | 0.857 | 1.000 | 0.742 | 0.900 | 1.000 | 1.000 | 0.000 | 0.727 | 1.000 | 352/240/359 | 0.174/0.424 | 0.336/0.939 |
| 0.98 | 100 | 0.9853 | 0.9852 | 0.996 | 1.000 | 0.989 | 0.995 | 0.997 | 1.000 | 0.750 | 0.900 | 0.963 | 1.000 | 0.878 | 0.900 | 1.000 | 1.000 | 0.750 | 0.895 | 1.000 | 352/444/580 | 0.262/0.665 | 0.533/1.636 |
| 0.99 | 100 | 0.9913 | 0.9922 | 0.996 | 1.000 | 0.993 | 0.998 | 0.996 | 1.000 | 0.833 | 0.958 | 1.000 | 1.000 | 0.932 | 0.857 | 1.000 | 1.000 | 0.750 | 1.000 | 1.000 | 598/667/475 | 0.346/0.719 | 0.695/2.051 |
| 0.995 | 100 | 0.9953 | 0.9971 | 0.996 | 1.000 | 0.996 | 0.999 | 0.996 | 1.000 | 0.900 | 1.000 | 1.000 | 1.000 | 0.960 | 0.857 | 1.000 | 1.000 | 0.917 | 1.000 | 1.000 | 598/622/889 | 0.421/0.968 | 0.910/2.696 |

### k = 50

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9089 | 0.9059 | 0.998 | 1.000 | 0.943 | 0.959 | 0.997 | 1.000 | 0.455 | 0.706 | 0.780 | 0.938 | 0.304 | 0.929 | 0.981 | 1.000 | 0.333 | 0.667 | 1.000 | 355/372/326 | 0.175/0.492 | 0.341/0.935 |
| 0.95 | 100 | 0.9520 | 0.9597 | 0.997 | 1.000 | 0.975 | 0.985 | 0.997 | 1.000 | 0.636 | 0.826 | 0.875 | 0.980 | 0.445 | 0.929 | 0.980 | 1.000 | 0.600 | 0.800 | 1.000 | 355/451/583 | 0.246/0.869 | 0.541/1.662 |
| 0.98 | 100 | 0.9802 | 0.9866 | 0.997 | 1.000 | 0.988 | 0.996 | 0.997 | 1.000 | 0.800 | 0.909 | 0.938 | 1.000 | 0.623 | 0.929 | 0.981 | 1.000 | 0.800 | 0.917 | 1.000 | 420/516/947 | 0.341/1.247 | 0.921/2.729 |
| 0.99 | 100 | 0.9924 | 0.9906 | 0.997 | 1.000 | 0.994 | 0.997 | 0.997 | 1.000 | 0.900 | 0.956 | 0.974 | 1.000 | 0.773 | 0.929 | 0.980 | 1.000 | 0.800 | 0.941 | 1.000 | 355/451/1641 | 0.440/1.787 | 1.082/3.310 |
| 0.995 | 100 | 0.9954 | 0.9956 | 0.997 | 1.000 | 0.996 | 0.999 | 0.997 | 1.000 | 0.929 | 0.968 | 0.985 | 1.000 | 0.842 | 0.929 | 0.980 | 1.000 | 0.875 | 0.985 | 1.000 | 603/1017/1108 | 0.524/1.693 | 1.501/4.386 |

### k = 100

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9011 | 0.9076 | 0.994 | 1.000 | 0.936 | 0.958 | 0.994 | 1.000 | 0.571 | 0.709 | 0.775 | 0.923 | 0.177 | 0.938 | 0.971 | 1.000 | 0.528 | 0.682 | 0.989 | 356/376/531 | 0.205/0.877 | 0.419/1.331 |
| 0.95 | 100 | 0.9505 | 0.9563 | 0.994 | 1.000 | 0.969 | 0.983 | 0.994 | 1.000 | 0.707 | 0.842 | 0.884 | 0.966 | 0.266 | 0.941 | 0.971 | 1.000 | 0.655 | 0.817 | 0.988 | 422/445/870 | 0.285/1.322 | 0.647/2.024 |
| 0.98 | 100 | 0.9814 | 0.9807 | 0.994 | 1.000 | 0.987 | 0.993 | 0.994 | 1.000 | 0.871 | 0.929 | 0.946 | 0.993 | 0.462 | 0.944 | 0.971 | 1.000 | 0.800 | 0.900 | 0.988 | 356/1084/999 | 0.481/1.886 | 1.047/2.942 |
| 0.99 | 100 | 0.9956 | 0.9913 | 0.993 | 1.000 | 0.995 | 0.997 | 0.993 | 1.000 | 0.941 | 0.975 | 0.984 | 1.000 | 0.741 | 0.944 | 0.971 | 1.000 | 0.867 | 0.947 | 0.988 | 422/1073/2508 | 0.681/2.693 | 1.408/4.216 |
| 0.995 | 100 | 0.9956 | 0.9953 | 0.993 | 1.000 | 0.995 | 0.999 | 0.993 | 1.000 | 0.941 | 0.975 | 0.984 | 1.000 | 0.741 | 0.944 | 0.971 | 1.000 | 0.898 | 0.971 | 0.988 | 422/1073/2508 | 0.681/2.693 | 1.887/5.709 |

### k = 256

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9049 | 0.9170 | 0.996 | 0.999 | 0.942 | 0.959 | 0.996 | 0.999 | 0.663 | 0.775 | 0.810 | 0.920 | 0.052 | 0.974 | 0.983 | 1.000 | 0.595 | 0.745 | 0.981 | 358/463/1037 | 0.317/1.478 | 0.632/1.969 |
| 0.95 | 100 | 0.9549 | 0.9569 | 0.996 | 0.999 | 0.972 | 0.982 | 0.996 | 0.998 | 0.825 | 0.873 | 0.906 | 0.964 | 0.117 | 0.976 | 0.984 | 0.999 | 0.688 | 0.842 | 0.982 | 358/693/1468 | 0.426/2.095 | 1.000/3.116 |
| 0.98 | 100 | 0.9803 | 0.9817 | 0.996 | 0.999 | 0.987 | 0.992 | 0.996 | 0.999 | 0.907 | 0.940 | 0.955 | 0.985 | 0.222 | 0.976 | 0.984 | 0.998 | 0.846 | 0.925 | 0.983 | 610/1042/1726 | 0.599/2.834 | 1.493/4.328 |
| 0.99 | 100 | 0.9946 | 0.9904 | 0.996 | 0.999 | 0.995 | 0.996 | 0.996 | 0.999 | 0.964 | 0.980 | 0.985 | 0.997 | 0.453 | 0.977 | 0.984 | 0.998 | 0.899 | 0.955 | 0.983 | 425/1090/3825 | 0.946/4.858 | 1.981/5.896 |
| 0.995 | 100 | 0.9957 | 0.9962 | 0.996 | 0.999 | 0.996 | 0.998 | 0.996 | 0.999 | 0.971 | 0.984 | 0.988 | 0.998 | 0.490 | 0.977 | 0.984 | 0.998 | 0.934 | 0.980 | 0.983 | 610/1042/4488 | 1.105/5.481 | 2.972/8.607 |

## Counting pass on the tuning half: fewest distance computations of a compact cell reaching the target, per k_ref (P1.3 confirmation of DP-4; simulator values in K_stage0 9b)

| target | k_ref | k8 | k10 | k16 | k32 | k50 | k100 | k150 | k200 | k256 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.95 | 100 | 927 | 948 | 1014 | 1200 | 1363 | 1741 | 2018 | 2231 | 2487 |
| 0.99 | 100 | 1701 | 1716 | 1881 | 2029 | 2383 | 2967 | 3382 | 3729 | 5263 |

EN-6 (HRNN): rank of the fastest timed cell among the timed cells reaching the target, ordered by the counting-pass ndc (1 = fewest); per (k, target) at the reference K:

| k | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| 10 | 1/44 (K256) | 1/36 (K256) | 1/24 (K256) | 1/14 (K256) | 1/8 (K256) |
| 50 | 1/49 (K256) | 1/37 (K256) | 1/26 (K256) | 1/19 (K256) | 1/10 (K256) |
| 100 | 1/51 (K256) | 1/41 (K256) | 1/31 (K256) | 1/17 (K256) | 1/10 (K256) |
| 256 | 1/34 (K256) | 1/30 (K256) | 1/22 (K256) | 1/15 (K256) | 1/11 (K256) |

## HRNN at every K (served below 500): fastest cell reaching the target, ms (ndc); '-' = not reached or k > K

### k = 10

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 50 served | 0.261 (1368) | 0.430 (2206) | 0.727 (3448) | 1.240 (5670) | 1.240 (5670) |
| K 100 served | 0.244 (1312) | 0.369 (1855) | 0.645 (3127) | 0.926 (4486) | 1.128 (5060) |
| K 256 served | 0.238 (1269) | 0.367 (1845) | 0.594 (2831) | 0.773 (3764) | 1.006 (4633) |
| K 500 plain | 0.241 (1298) | 0.360 (1843) | 0.582 (2830) | 0.735 (3566) | 0.992 (4627) |

### k = 50

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 50 served | 0.432 (2206) | 0.727 (3448) | 1.242 (5670) | 1.700 (7575) | - |
| K 100 served | 0.370 (1855) | 0.646 (3127) | 1.130 (5060) | 1.798 (8115) | 2.076 (9209) |
| K 256 served | 0.371 (1845) | 0.602 (2831) | 1.017 (4633) | 1.203 (5380) | 1.652 (7349) |
| K 500 plain | 0.362 (1843) | 0.568 (2918) | 0.855 (4138) | 1.172 (5374) | 1.611 (7344) |

### k = 100

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 50 served | - | - | - | - | - |
| K 100 served | 0.577 (2712) | 0.781 (3573) | 1.439 (6771) | 1.872 (8080) | 2.601 (11151) |
| K 256 served | 0.469 (2266) | 0.729 (3330) | 1.135 (5254) | 1.560 (6714) | 2.113 (8794) |
| K 500 plain | 0.450 (2258) | 0.700 (3330) | 1.147 (5274) | 1.421 (6556) | 1.860 (8204) |

### k = 256

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 50 served | - | - | - | - | - |
| K 100 served | - | - | - | - | - |
| K 256 served | 0.715 (3330) | 1.117 (4937) | 1.637 (7349) | 2.200 (9443) | 3.285 (13447) |
| K 500 plain | 0.700 (3330) | 1.093 (4940) | 1.615 (7344) | 1.972 (8838) | 2.478 (10851) |

## check_timing.py

- PASS T1 inputs: query data/hrnn/msong_holdout2/query_test.fbin (HRNN ['data/hrnn/msong_holdout2/query_test.fbin']); truth per k: k=10 total 9818 nq 1000, k=50 total 48774 nq 1000, k=100 total 96751 nq
- PASS T2 node: host {'node02'}; scaling_governor ['performance']; boost ['1']; enabled ['[always] madvise never']; defrag ['always defer defer+madvise [madvise] never']; numa_balancing ['1']; load at sta
- PASS T3 placement: node-0 share HRNN min 1.000, arc min 1.000; huge pages HRNN min 0.973, arc min 0.981; arc pinned True; HRNN physcpubind 0 True
- PASS T4 repeat: HRNN pass spread median 0.0016 p95 0.0074 (587 cells); arc round spread median 0.0009 p95 0.0059 (68 cells); round 0 above the best later round: median +0.0127
- PASS T5 warm-up: HRNN first blocks: m values [] (1 = discarded warm-up); arc fastest round histogram {0: 4, 1: 36, 2: 28}
- PASS T6 drift: HRNN sentinel vs first pass [0.0101]; arc last vs first round median -0.0119
- PASS T7 arc determinism: 68 timed cells, 0 with differing results between rounds / counting pass or recall implementations []
- PASS T7 HRNN determinism: recall of 587 timed cells (passes, sentinel) differs between passes or from the counting pass in 0 cells []; counting pass compared in 0 cells, 587 more counted on the other 
- PASS T8 per-ndc: ns per distance computation (incl. search overhead): arc median 209, HRNN median 216, ratio 0.964; microbenchmark lifted/plain hot 0.993 cold 1.001 (lifted 152.1 ns, plain 151.9 ns co
- PASS T9 timer: timer pair 53.3 ns = 0.00041 of the fastest mean query (0.1296 ms)
- PASS T11 node load: quiet check 0.01 busy CPUs after 1 tries; HRNN processes: foreign CPUs median 0.00 max 0.00; arc passes: median 0.01 p95 0.04 max 0.18
- all checks passed (WARN = not decidable or informational)
