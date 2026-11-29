# Stage-1 readout p21_msong (msong_holdout2; n = 990,272, d = 420, test queries 1000; W = 64, k_pd = 100, k_ref [100], HRNN K [50, 100, 256, 500], served below 500)

HRNN ms: median over the passes of a cell, warm-up cell of every pass dropped; HRNN reference per (k, target): the smallest served K >= 256 that reaches the target, else the plain K = 500 file. Arc: compact tier only (the job's TIER), fastest timed cell reaching the target (3 rounds, best round per query, mean). ratio = HRNN ms / arc ms (best cells); [interp] = at equal recall on the two Pareto fronts. ndc = distance computations per query on the test half.

## Builds and memory (structure bytes per point beyond the raw vectors)

| index | build s (32 thr) | graph tier B/pt (block incl. code) | compact lists sl_k100 W64 | compact tier total | code in block B | packed code B/pt |
|---|---|---|---|---|---|---|
| arc k_ref 100 (M 16, efC 200) | 77 | 234.5 | 201.3 | 435.8 | 78 | c2m48 26.1 |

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
| 0.9 | K256 ef20 th50 m10 | 0.238 | 1269 | 0.9055 | 0.130 (680) r 0.9110 | 1.84 [1.84] |
| 0.95 | K256 ef20 th100 m10 | 0.367 | 1845 | 0.9571 | 0.202 (1071) r 0.9610 | 1.82 [1.86] |
| 0.98 | K256 ef20 th200 m10 | 0.594 | 2831 | 0.9852 | 0.295 (1519) r 0.9827 | 2.02 [2.03] |
| 0.99 | K256 ef50 th256 m10 | 0.773 | 3764 | 0.9922 | 0.325 (1592) r 0.9901 | 2.38 [2.22] |
| 0.995 | K256 ef50 th200 m20 | 1.006 | 4633 | 0.9971 | 0.451 (2261) r 0.9951 | 2.23 [2.15] |

### k = 50 (truth 48,774 members over 1000 queries, mean 48.8)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef20 th100 m10 | 0.371 | 1845 | 0.9059 | 0.223 (1167) r 0.9259 | 1.67 [1.68] |
| 0.95 | K256 ef20 th200 m10 | 0.602 | 2831 | 0.9597 | 0.310 (1588) r 0.9651 | 1.94 [2.11] |
| 0.98 | K256 ef50 th200 m20 | 1.017 | 4633 | 0.9866 | 0.435 (2183) r 0.9869 | 2.34 [2.44] |
| 0.99 | K256 ef50 th256 m20 | 1.203 | 5380 | 0.9906 | 0.617 (3043) r 0.9962 | 1.95 [2.39] |
| 0.995 | K256 ef100 th256 m30 | 1.652 | 7349 | 0.9956 | 0.617 (3043) r 0.9962 | 2.68 [2.75] |

### k = 100 (truth 96,751 members over 1000 queries, mean 96.8)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef20 th256 m5 | 0.469 | 2266 | 0.9076 | 0.305 (1518) r 0.9328 | 1.54 [1.65] |
| 0.95 | K256 ef20 th256 m10 | 0.729 | 3330 | 0.9563 | 0.419 (2057) r 0.9693 | 1.74 [1.92] |
| 0.98 | K256 ef100 th200 m20 | 1.135 | 5254 | 0.9807 | 0.558 (2716) r 0.9867 | 2.03 [2.23] |
| 0.99 | K256 ef50 th256 m30 | 1.560 | 6714 | 0.9913 | 0.762 (3665) r 0.9942 | 2.05 [2.16] |
| 0.995 | K256 ef20 th256 m50 | 2.113 | 8794 | 0.9953 | 0.920 (4395) r 0.9965 | 2.30 [2.59] |

### k = 256 (truth 246,160 members over 1000 queries, mean 246.2)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef20 th256 m10 | 0.715 | 3330 | 0.9170 | 0.544 (2231) r 0.9233 | 1.31 [1.37] |
| 0.95 | K256 ef20 th256 m20 | 1.117 | 4937 | 0.9569 | 0.681 (3027) r 0.9723 | 1.64 [1.78] |
| 0.98 | K256 ef100 th256 m30 | 1.637 | 7349 | 0.9817 | 0.887 (3906) r 0.9874 | 1.84 [2.00] |
| 0.99 | K256 ef100 th256 m50 | 2.200 | 9443 | 0.9904 | 1.148 (5001) r 0.9937 | 1.92 [2.18] |
| 0.995 | K256 ef10 th256 m100 | 3.285 | 13447 | 0.9962 | 1.343 (5803) r 0.9954 | 2.45 [2.41] |

## DP-6 cells (k in {10, 50, 100, 256} x targets 0.9, 0.95, 0.98, 0.99): compact tier at least as fast as the HRNN reference

| k_ref | cells decided | arc at least as fast (best cell) | same [interp] | HRNN does not reach | arc does not reach | min ratio | median ratio | max ratio | information: vs HRNN's fastest over every K incl. plain 500 |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 16 | 16 (100 %) | 16 (100 %) | 0 | 0 | 1.31 | 1.88 | 2.38 | 16 (100 %), median 1.83 |

## DP-3: compact-tier time per k_ref relative to the best k_ref at the cell (k in {10, 50, 100, 256} x targets 0.95, 0.99)

| k_ref | k10 t0.95 | k10 t0.99 | k50 t0.95 | k50 t0.99 | k100 t0.95 | k100 t0.99 | k256 t0.95 | k256 t0.99 | worst |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

## Precision, F1 and per-query quantiles (best k_ref per cell; arc from `_pqc.bin` of the timed run, HRNN from its median pass)

### k = 10

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9110 | 0.9055 | 0.996 | 1.000 | 0.946 | 0.959 | 0.997 | 1.000 | 0.000 | 0.600 | 0.733 | 1.000 | 0.617 | 0.900 | 1.000 | 1.000 | 0.000 | 0.500 | 1.000 | 352/173/155 | 0.124/0.266 | 0.222/0.534 |
| 0.95 | 100 | 0.9610 | 0.9571 | 0.996 | 1.000 | 0.978 | 0.985 | 0.997 | 1.000 | 0.500 | 0.800 | 0.875 | 1.000 | 0.763 | 0.900 | 1.000 | 1.000 | 0.000 | 0.727 | 1.000 | 352/110/609 | 0.180/0.538 | 0.336/0.939 |
| 0.98 | 100 | 0.9827 | 0.9852 | 0.996 | 1.000 | 0.990 | 0.995 | 0.996 | 1.000 | 0.667 | 0.909 | 0.963 | 1.000 | 0.879 | 0.882 | 1.000 | 1.000 | 0.750 | 0.895 | 1.000 | 352/173/994 | 0.267/0.793 | 0.533/1.636 |
| 0.99 | 100 | 0.9901 | 0.9922 | 0.996 | 1.000 | 0.994 | 0.998 | 0.996 | 1.000 | 0.750 | 0.962 | 1.000 | 1.000 | 0.930 | 0.882 | 1.000 | 1.000 | 0.750 | 1.000 | 1.000 | 352/77/1164 | 0.294/0.926 | 0.695/2.051 |
| 0.995 | 100 | 0.9951 | 0.9971 | 0.996 | 1.000 | 0.995 | 0.999 | 0.996 | 1.000 | 0.875 | 1.000 | 1.000 | 1.000 | 0.953 | 0.882 | 1.000 | 1.000 | 0.917 | 1.000 | 1.000 | 352/173/1736 | 0.412/1.243 | 0.910/2.696 |

### k = 50

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9259 | 0.9059 | 0.998 | 1.000 | 0.964 | 0.959 | 0.997 | 1.000 | 0.500 | 0.739 | 0.813 | 0.957 | 0.320 | 0.941 | 0.981 | 1.000 | 0.333 | 0.667 | 1.000 | 355/177/636 | 0.186/0.711 | 0.341/0.935 |
| 0.95 | 100 | 0.9651 | 0.9597 | 0.997 | 1.000 | 0.983 | 0.985 | 0.997 | 1.000 | 0.692 | 0.858 | 0.910 | 1.000 | 0.504 | 0.929 | 0.979 | 1.000 | 0.600 | 0.800 | 1.000 | 355/177/1057 | 0.256/1.107 | 0.541/1.662 |
| 0.98 | 100 | 0.9869 | 0.9866 | 0.997 | 1.000 | 0.992 | 0.996 | 0.997 | 1.000 | 0.867 | 0.932 | 0.957 | 1.000 | 0.710 | 0.929 | 0.980 | 1.000 | 0.800 | 0.917 | 1.000 | 355/177/1652 | 0.360/1.526 | 0.921/2.729 |
| 0.99 | 100 | 0.9962 | 0.9906 | 0.997 | 1.000 | 0.997 | 0.997 | 0.996 | 1.000 | 0.935 | 0.977 | 0.989 | 1.000 | 0.869 | 0.929 | 0.980 | 1.000 | 0.800 | 0.941 | 1.000 | 355/177/2512 | 0.513/2.049 | 1.082/3.310 |
| 0.995 | 100 | 0.9962 | 0.9956 | 0.997 | 1.000 | 0.997 | 0.999 | 0.996 | 1.000 | 0.935 | 0.977 | 0.989 | 1.000 | 0.869 | 0.929 | 0.980 | 1.000 | 0.875 | 0.985 | 1.000 | 355/177/2512 | 0.513/2.049 | 1.501/4.386 |

### k = 100

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9328 | 0.9076 | 0.994 | 1.000 | 0.966 | 0.958 | 0.994 | 1.000 | 0.583 | 0.795 | 0.847 | 0.953 | 0.190 | 0.941 | 0.970 | 1.000 | 0.528 | 0.682 | 0.989 | 356/179/983 | 0.243/1.191 | 0.419/1.331 |
| 0.95 | 100 | 0.9693 | 0.9563 | 0.994 | 1.000 | 0.983 | 0.983 | 0.994 | 1.000 | 0.786 | 0.891 | 0.921 | 0.983 | 0.344 | 0.944 | 0.971 | 1.000 | 0.655 | 0.817 | 0.988 | 356/179/1522 | 0.329/1.610 | 0.647/2.024 |
| 0.98 | 100 | 0.9867 | 0.9807 | 0.994 | 1.000 | 0.991 | 0.993 | 0.993 | 1.000 | 0.889 | 0.944 | 0.960 | 1.000 | 0.524 | 0.944 | 0.971 | 1.000 | 0.800 | 0.900 | 0.988 | 356/179/2181 | 0.447/2.141 | 1.047/2.942 |
| 0.99 | 100 | 0.9942 | 0.9913 | 0.994 | 1.000 | 0.994 | 0.997 | 0.993 | 1.000 | 0.929 | 0.972 | 0.981 | 1.000 | 0.696 | 0.935 | 0.971 | 1.000 | 0.867 | 0.947 | 0.988 | 486/169/3010 | 0.630/2.574 | 1.408/4.216 |
| 0.995 | 100 | 0.9965 | 0.9953 | 0.993 | 1.000 | 0.995 | 0.999 | 0.993 | 1.000 | 0.955 | 0.977 | 0.987 | 1.000 | 0.767 | 0.935 | 0.971 | 1.000 | 0.898 | 0.971 | 0.988 | 422/174/3800 | 0.775/3.090 | 1.887/5.709 |

### k = 256

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9233 | 0.9170 | 0.996 | 0.999 | 0.960 | 0.959 | 0.996 | 0.999 | 0.667 | 0.803 | 0.854 | 0.939 | 0.044 | 0.975 | 0.984 | 1.000 | 0.595 | 0.745 | 0.981 | 358/181/1692 | 0.418/2.266 | 0.632/1.969 |
| 0.95 | 100 | 0.9723 | 0.9569 | 0.996 | 0.999 | 0.985 | 0.982 | 0.996 | 0.998 | 0.850 | 0.915 | 0.940 | 0.980 | 0.155 | 0.975 | 0.984 | 0.998 | 0.688 | 0.842 | 0.982 | 358/181/2487 | 0.521/2.737 | 1.000/3.116 |
| 0.98 | 100 | 0.9874 | 0.9817 | 0.996 | 0.999 | 0.992 | 0.992 | 0.996 | 0.999 | 0.925 | 0.960 | 0.970 | 0.991 | 0.298 | 0.977 | 0.984 | 0.998 | 0.846 | 0.925 | 0.983 | 358/181/3367 | 0.684/3.368 | 1.493/4.328 |
| 0.99 | 100 | 0.9937 | 0.9904 | 0.996 | 0.999 | 0.995 | 0.996 | 0.996 | 0.999 | 0.960 | 0.978 | 0.984 | 0.996 | 0.422 | 0.977 | 0.984 | 0.998 | 0.899 | 0.955 | 0.983 | 358/181/4462 | 0.899/4.299 | 1.981/5.896 |
| 0.995 | 100 | 0.9954 | 0.9962 | 0.996 | 0.999 | 0.995 | 0.998 | 0.996 | 0.999 | 0.966 | 0.982 | 0.987 | 0.998 | 0.491 | 0.977 | 0.984 | 0.998 | 0.934 | 0.980 | 0.983 | 489/171/5143 | 1.074/4.869 | 2.972/8.607 |

## Counting pass on the tuning half: fewest distance computations of a compact cell reaching the target, per k_ref (P1.3 confirmation of DP-4; simulator values in K_stage0 9b)

| target | k_ref | k8 | k10 | k16 | k32 | k50 | k100 | k150 | k200 | k256 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.95 | 100 | 1006 | 1029 | 1078 | 1375 | 1575 | 2016 | 2357 | 2658 | 2987 |
| 0.99 | 100 | 1579 | 1557 | 1671 | 1916 | 2192 | 3608 | 4092 | 4495 | 4918 |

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
