# Stage-1 readout s1_gistm (gist-960-euclidean; n = 1,000,000, d = 960, test queries 1000; W = 64, k_pd = 100, k_ref [32, 100, 256], HRNN K [50, 100, 256, 500], served below 500)

HRNN ms: median over the passes of a cell, warm-up cell of every pass dropped; HRNN reference per (k, target): the smallest served K >= 256 that reaches the target, else the plain K = 500 file. Arc: compact tier only (the job's TIER), fastest timed cell reaching the target (3 rounds, best round per query, mean). ratio = HRNN ms / arc ms (best cells); [interp] = at equal recall on the two Pareto fronts. ndc = distance computations per query on the test half.

## Builds and memory (structure bytes per point beyond the raw vectors)

| index | build s (32 thr) | graph tier B/pt (block incl. code) | compact lists sl_k100 W64 | compact tier total | code in block B | packed code B/pt |
|---|---|---|---|---|---|---|
| arc k_ref 32 (M 16, efC 200) | 230 | 234.5 | 153.9 | 388.4 | 78 | c2m48 27.2 |
| arc k_ref 100 (M 16, efC 200) | 230 | 234.5 | 153.9 | 388.4 | 78 | c2m48 27.2 |
| arc k_ref 256 (M 16, efC 200) | 226 | 234.5 | 153.9 | 388.4 | 78 | c2m48 27.2 |

| K | build s | build RSS GB | plain file B/pt | plain formula 144+12K | served measured B/pt (compacted block + float32 kdist) | served formula 140+8K | Table 5 140+4K | timed RSS B/pt - 4d |
|---|---|---|---|---|---|---|---|---|
| 50 | 511 | 9.0 | 761 | 744 | 340 | 540 | 340 | 660 |
| 100 | 540 | 9.7 | 1361 | 1344 | 540 | 940 | 540 | 1060 |
| 256 | 623 | 11.7 | 3233 | 3216 | 1164 | 2188 | 1164 | 2308 |
| 500 | - | - | 6161 | 6144 | (plain) | 4140 | 2140 | 6264 |

Served measured = `[compactForServing] elem_size` after compaction minus 4d, plus the `kdist_matrix` bytes per point (from `hrnn_time_K<K>.log`); the kdist matrix is float32 x K, so the measured served structure equals the Table 5 convention and is below the J2 1.3 served formula 140 + 8K, which the readout keeps as a column.

## Speed per k and target: HRNN reference and the compact tier per k_ref

### k = 10 (truth 9,925 members over 1000 queries, mean 9.9)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 32 ms (ndc) | ratio [interp] k_ref 32 | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 | k_ref 256 ms (ndc) | ratio [interp] k_ref 256 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | K256 ef50 th256 m10 | 3.893 | 12572 | 0.9082 | 1.217 (4093) r 0.9292 | 3.20 [3.31] | 1.176 (3982) r 0.9136 | 3.31 [3.34] | 1.126 (3795) r 0.9005 | 3.46 [3.42] |
| 0.95 | K256 ef200 th200 m20 | 5.807 | 19065 | 0.9513 | 1.611 (5395) r 0.9591 | 3.61 [3.93] | 1.585 (5335) r 0.9545 | 3.66 [3.75] | 1.738 (5619) r 0.9656 | 3.34 [3.69] |
| 0.98 | K256 ef200 th256 m30 | 8.813 | 28513 | 0.9824 | 2.641 (8715) r 0.9857 | 3.34 [3.65] | 2.833 (9064) r 0.9880 | 3.11 [3.84] | 2.818 (8994) r 0.9886 | 3.13 [3.61] |
| 0.99 | K256 ef400 th200 m50 | 11.050 | 35891 | 0.9908 | 4.293 (13927) r 0.9949 | 2.57 [3.32] | 3.453 (10987) r 0.9918 | 3.20 [3.57] | 3.437 (10919) r 0.9932 | 3.21 [3.74] |
| 0.995 | K256 ef400 th256 m50 | 12.784 | 41257 | 0.9958 | 4.631 (14599) r 0.9951 | 2.76 [2.83] | 4.629 (14607) r 0.9970 | 2.76 [3.07] | 4.607 (14508) r 0.9959 | 2.77 [3.01] |

### k = 50 (truth 49,912 members over 1000 queries, mean 49.9)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 32 ms (ndc) | ratio [interp] k_ref 32 | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 | k_ref 256 ms (ndc) | ratio [interp] k_ref 256 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | K256 ef100 th200 m20 | 5.508 | 17854 | 0.9072 | 2.061 (6565) r 0.9433 | 2.67 [2.85] | 1.963 (6532) r 0.9395 | 2.81 [2.97] | 1.933 (6381) r 0.9231 | 2.85 [2.95] |
| 0.95 | K256 ef100 th256 m30 | 8.516 | 27297 | 0.9513 | 2.634 (8330) r 0.9679 | 3.23 [3.68] | 2.482 (8196) r 0.9625 | 3.43 [3.82] | 3.161 (9922) r 0.9734 | 2.69 [3.41] |
| 0.98 | K256 ef400 th256 m50 | 12.809 | 41257 | 0.9849 | 4.037 (12302) r 0.9869 | 3.17 [3.71] | 3.720 (12129) r 0.9847 | 3.44 [3.52] | 4.479 (14420) r 0.9867 | 2.86 [3.20] |
| 0.99 | K256 ef400 th200 m100 | 16.540 | 52595 | 0.9919 | 5.857 (18118) r 0.9961 | 2.82 [3.49] | 5.560 (17911) r 0.9951 | 2.97 [3.61] | 4.682 (14556) r 0.9910 | 3.53 [3.49] |
| 0.995 | K256 ef800 th256 m100 | 20.382 | 64917 | 0.9962 | 5.857 (18118) r 0.9961 | 3.48 [3.44] | 5.560 (17911) r 0.9951 | 3.67 [3.50] | 5.895 (18213) r 0.9963 | 3.46 [3.38] |

### k = 100 (truth 99,911 members over 1000 queries, mean 99.9)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 32 ms (ndc) | ratio [interp] k_ref 32 | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 | k_ref 256 ms (ndc) | ratio [interp] k_ref 256 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | K256 ef100 th256 m20 | 6.643 | 21058 | 0.9065 | 2.840 (8484) r 0.9418 | 2.34 [3.35] | 2.747 (8619) r 0.9463 | 2.42 [3.23] | 2.611 (8323) r 0.9329 | 2.54 [3.04] |
| 0.95 | K256 ef200 th200 m50 | 10.561 | 33349 | 0.9560 | 4.034 (12416) r 0.9787 | 2.62 [3.42] | 4.795 (14862) r 0.9852 | 2.20 [3.50] | 4.689 (14826) r 0.9798 | 2.25 [3.12] |
| 0.98 | K256 ef400 th200 m100 | 16.862 | 52595 | 0.9861 | 5.819 (17087) r 0.9891 | 2.90 [3.58] | 4.795 (14862) r 0.9852 | 3.52 [3.37] | 4.698 (14873) r 0.9800 | 3.59 [3.24] |
| 0.99 | K256 ef400 th256 m100 | 19.405 | 60223 | 0.9918 | 6.975 (21210) r 0.9949 | 2.78 [3.20] | 5.876 (17172) r 0.9901 | 3.30 [3.24] | 7.156 (21002) r 0.9940 | 2.71 [3.13] |
| 0.995 | K256 ef400 th256 m150 | 24.320 | 74541 | 0.9966 | none reaches | - [-] | none reaches | - [-] | none reaches | - [-] |

### k = 256 (truth 257,570 members over 1000 queries, mean 257.6)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 32 ms (ndc) | ratio [interp] k_ref 32 | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 | k_ref 256 ms (ndc) | ratio [interp] k_ref 256 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | K256 ef100 th256 m30 | 8.538 | 27297 | 0.9059 | 3.016 (8875) r 0.9060 | 2.83 [2.85] | 2.972 (8760) r 0.9006 | 2.87 [2.88] | 2.914 (8830) r 0.9020 | 2.93 [2.94] |
| 0.95 | K256 ef400 th256 m50 | 12.800 | 41257 | 0.9516 | 4.230 (12351) r 0.9505 | 3.03 [2.98] | 4.246 (12383) r 0.9513 | 3.01 [2.98] | 4.137 (12472) r 0.9509 | 3.09 [3.04] |
| 0.98 | K256 ef10 th256 m150 | 22.969 | 71784 | 0.9812 | 5.691 (17173) r 0.9822 | 4.04 [3.72] | 7.001 (20128) r 0.9852 | 3.28 [3.16] | 6.787 (20274) r 0.9852 | 3.38 [3.25] |
| 0.99 | K256 ef400 th256 m200 | 27.758 | 86312 | 0.9901 | 7.642 (22945) r 0.9914 | 3.63 [3.76] | 9.123 (27081) r 0.9938 | 3.04 [3.40] | 9.098 (27095) r 0.9937 | 3.05 [3.42] |
| 0.995 | K500 ef400 th500 m150 | 33.639 | 104234 | 0.9956 | none reaches | - [-] | none reaches | - [-] | none reaches | - [-] |

## DP-6 cells (k in {10, 50, 100, 256} x targets 0.9, 0.95, 0.98, 0.99): compact tier at least as fast as the HRNN reference

| k_ref | cells decided | arc at least as fast (best cell) | same [interp] | HRNN does not reach | arc does not reach | min ratio | median ratio | max ratio | information: vs HRNN's fastest over every K incl. plain 500 |
|---|---|---|---|---|---|---|---|---|---|
| 32 | 16 | 16 (100 %) | 16 (100 %) | 0 | 0 | 2.34 | 2.96 | 4.04 | 16 (100 %), median 2.89 |
| 100 | 16 | 16 (100 %) | 16 (100 %) | 0 | 0 | 2.20 | 3.16 | 3.66 | 16 (100 %), median 2.96 |
| 256 | 16 | 16 (100 %) | 16 (100 %) | 0 | 0 | 2.25 | 3.07 | 3.59 | 16 (100 %), median 2.86 |

## DP-3: compact-tier time per k_ref relative to the best k_ref at the cell (k in {10, 50, 100, 256} x targets 0.95, 0.99)

| k_ref | k10 t0.95 | k10 t0.99 | k50 t0.95 | k50 t0.99 | k100 t0.95 | k100 t0.99 | k256 t0.95 | k256 t0.99 | worst |
|---|---|---|---|---|---|---|---|---|---|
| 32 | 1.02 | 1.25 | 1.06 | 1.25 | 1.00 | 1.19 | 1.02 | 1.00 | 1.25 |
| 100 | 1.00 | 1.00 | 1.00 | 1.19 | 1.19 | 1.00 | 1.03 | 1.19 | 1.19 |
| 256 | 1.10 | 1.00 | 1.27 | 1.00 | 1.16 | 1.22 | 1.00 | 1.19 | 1.27 |

## Precision, F1 and per-query quantiles (best k_ref per cell; arc from `_pqc.bin` of the timed run, HRNN from its median pass)

### k = 10

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 256 | 0.9005 | 0.9082 | 0.997 | 0.992 | 0.948 | 0.948 | 0.998 | 0.993 | 0.000 | 0.500 | 0.667 | 1.000 | 0.619 | 0.927 | 1.000 | 1.000 | 0.000 | 0.538 | 0.750 | 490/97/3208 | 0.850/4.129 | 2.923/14.160 |
| 0.95 | 100 | 0.9545 | 0.9513 | 0.997 | 0.992 | 0.977 | 0.973 | 0.998 | 0.993 | 0.308 | 0.750 | 0.857 | 1.000 | 0.749 | 0.923 | 1.000 | 1.000 | 0.000 | 0.750 | 0.800 | 484/233/4618 | 1.204/6.467 | 4.783/18.723 |
| 0.98 | 32 | 0.9857 | 0.9824 | 0.997 | 0.992 | 0.992 | 0.988 | 0.998 | 0.993 | 0.600 | 0.926 | 0.982 | 1.000 | 0.892 | 0.929 | 1.000 | 1.000 | 0.667 | 0.909 | 0.750 | 485/97/8133 | 2.184/8.111 | 7.472/28.053 |
| 0.99 | 256 | 0.9932 | 0.9908 | 0.997 | 0.992 | 0.994 | 0.992 | 0.998 | 0.993 | 0.857 | 0.963 | 1.000 | 1.000 | 0.931 | 0.923 | 1.000 | 1.000 | 0.800 | 0.958 | 0.750 | 490/231/10198 | 2.920/10.484 | 9.627/31.000 |
| 0.995 | 256 | 0.9959 | 0.9958 | 0.997 | 0.992 | 0.996 | 0.994 | 0.998 | 0.993 | 0.917 | 1.000 | 1.000 | 1.000 | 0.959 | 0.923 | 1.000 | 1.000 | 0.889 | 1.000 | 0.750 | 607/233/13669 | 4.087/13.687 | 11.187/35.450 |

### k = 50

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 256 | 0.9231 | 0.9072 | 0.997 | 0.987 | 0.972 | 0.948 | 0.997 | 0.983 | 0.000 | 0.667 | 0.800 | 0.975 | 0.423 | 0.963 | 0.985 | 1.000 | 0.333 | 0.667 | 0.750 | 490/231/5659 | 1.298/9.821 | 4.430/17.914 |
| 0.95 | 100 | 0.9625 | 0.9513 | 0.997 | 0.985 | 0.985 | 0.973 | 0.997 | 0.982 | 0.571 | 0.833 | 0.897 | 1.000 | 0.562 | 0.963 | 0.984 | 1.000 | 0.500 | 0.786 | 0.750 | 484/233/7479 | 1.717/10.430 | 7.013/27.767 |
| 0.98 | 100 | 0.9847 | 0.9849 | 0.997 | 0.985 | 0.993 | 0.985 | 0.997 | 0.982 | 0.800 | 0.931 | 0.964 | 1.000 | 0.730 | 0.963 | 0.984 | 1.000 | 0.778 | 0.926 | 0.750 | 484/233/11412 | 2.673/14.790 | 11.206/35.823 |
| 0.99 | 256 | 0.9910 | 0.9919 | 0.997 | 0.985 | 0.995 | 0.988 | 0.997 | 0.982 | 0.857 | 0.963 | 0.981 | 1.000 | 0.824 | 0.963 | 0.984 | 1.000 | 0.875 | 0.957 | 0.778 | 490/231/13835 | 3.473/18.050 | 14.720/41.349 |
| 0.995 | 100 | 0.9951 | 0.9962 | 0.997 | 0.984 | 0.996 | 0.990 | 0.997 | 0.982 | 0.875 | 0.979 | 0.992 | 1.000 | 0.866 | 0.963 | 0.984 | 1.000 | 0.929 | 0.979 | 0.750 | 484/233/17194 | 4.256/19.578 | 18.756/48.871 |

### k = 100

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 256 | 0.9329 | 0.9065 | 0.994 | 0.982 | 0.975 | 0.947 | 0.993 | 0.980 | 0.333 | 0.714 | 0.846 | 0.972 | 0.339 | 0.909 | 0.971 | 1.000 | 0.333 | 0.706 | 0.800 | 490/231/7601 | 1.739/13.361 | 5.359/21.540 |
| 0.95 | 32 | 0.9787 | 0.9560 | 0.994 | 0.981 | 0.990 | 0.971 | 0.993 | 0.980 | 0.714 | 0.909 | 0.950 | 1.000 | 0.544 | 0.909 | 0.971 | 1.000 | 0.500 | 0.833 | 0.800 | 595/235/11586 | 2.842/18.163 | 8.955/31.534 |
| 0.98 | 256 | 0.9800 | 0.9861 | 0.994 | 0.980 | 0.991 | 0.983 | 0.993 | 0.979 | 0.667 | 0.933 | 0.963 | 1.000 | 0.581 | 0.909 | 0.971 | 1.000 | 0.867 | 0.938 | 0.800 | 490/142/14241 | 3.348/20.072 | 15.028/41.932 |
| 0.99 | 100 | 0.9901 | 0.9918 | 0.993 | 0.980 | 0.993 | 0.986 | 0.993 | 0.979 | 0.875 | 0.960 | 0.979 | 1.000 | 0.678 | 0.909 | 0.971 | 1.000 | 0.880 | 0.960 | 0.800 | 607/236/16329 | 4.211/22.525 | 17.459/48.522 |

### k = 256

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 256 | 0.9020 | 0.9059 | 0.995 | 0.968 | 0.967 | 0.939 | 0.995 | 0.965 | 0.333 | 0.667 | 0.774 | 0.939 | 0.113 | 0.944 | 0.981 | 1.000 | 0.500 | 0.714 | 0.778 | 490/231/8109 | 1.886/17.554 | 7.012/27.833 |
| 0.95 | 256 | 0.9509 | 0.9516 | 0.995 | 0.966 | 0.983 | 0.961 | 0.995 | 0.964 | 0.571 | 0.804 | 0.885 | 0.974 | 0.218 | 0.938 | 0.981 | 1.000 | 0.667 | 0.850 | 0.789 | 607/233/11633 | 2.765/22.045 | 11.211/35.723 |
| 0.98 | 32 | 0.9822 | 0.9812 | 0.995 | 0.965 | 0.991 | 0.976 | 0.995 | 0.962 | 0.800 | 0.933 | 0.959 | 0.992 | 0.372 | 0.941 | 0.980 | 1.000 | 0.750 | 0.932 | 0.750 | 485/233/16455 | 3.965/26.020 | 21.094/56.128 |
| 0.99 | 32 | 0.9914 | 0.9901 | 0.995 | 0.965 | 0.994 | 0.979 | 0.995 | 0.962 | 0.909 | 0.966 | 0.979 | 0.998 | 0.494 | 0.938 | 0.980 | 1.000 | 0.857 | 0.961 | 0.750 | 485/233/22227 | 5.563/30.471 | 26.001/63.021 |

## Counting pass on the tuning half: fewest distance computations of a compact cell reaching the target, per k_ref (P1.3 confirmation of DP-4; simulator values in K_stage0 9b)

| target | k_ref | k8 | k10 | k16 | k32 | k50 | k100 | k150 | k200 | k256 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.95 | 32 | 5015 | 5211 | 5828 | 6999 | 6629 | 8136 | 9600 | 10718 | 11745 |
| 0.95 | 100 | 5246 | 5101 | 5677 | 6900 | 7862 | 8283 | 9598 | 10709 | 11809 |
| 0.95 | 256 | 5220 | 5451 | 5968 | 6796 | 7846 | 8261 | 9664 | 10811 | 11895 |
| 0.99 | 32 | 10013 | 10297 | 11000 | 12567 | 11931 | 16294 | 18566 | 20111 | 21829 |
| 0.99 | 100 | 8742 | 8887 | 10921 | 12562 | 13802 | 16517 | 18444 | 19975 | 25800 |
| 0.99 | 256 | 10446 | 10694 | 11347 | 12619 | 13865 | 16609 | 18833 | 20210 | 25932 |

EN-6 (HRNN): rank of the fastest timed cell among the timed cells reaching the target, ordered by the counting-pass ndc (1 = fewest); per (k, target) at the reference K:

| k | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| 10 | 1/47 (K256) | 1/37 (K256) | 1/27 (K256) | 1/20 (K256) | 1/7 (K256) |
| 50 | 1/49 (K256) | 1/38 (K256) | 1/30 (K256) | 1/21 (K256) | 1/8 (K256) |
| 100 | 1/41 (K256) | 1/31 (K256) | 1/22 (K256) | 1/13 (K256) | 1/4 (K256) |
| 256 | 1/32 (K256) | 1/23 (K256) | 1/14 (K256) | 1/2 (K256) | 1/3 (K500) |

## HRNN at every K (served below 500): fastest cell reaching the target, ms (ndc); '-' = not reached or k > K

### k = 10

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 50 served | 5.180 (17601) | 8.810 (28185) | - | - | - |
| K 100 served | 4.439 (14276) | 6.473 (20804) | 12.603 (41057) | 15.641 (50088) | - |
| K 256 served | 3.893 (12572) | 5.807 (19065) | 8.813 (28513) | 11.050 (35891) | 12.784 (41257) |
| K 500 plain | 3.728 (12362) | 6.190 (20107) | 8.745 (28254) | 11.156 (35890) | 12.702 (40969) |

### k = 50

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 50 served | 7.621 (25075) | 12.784 (41460) | - | - | - |
| K 100 served | 6.474 (20804) | 10.577 (33759) | 15.645 (50088) | - | - |
| K 256 served | 5.508 (17854) | 8.516 (27297) | 12.809 (41257) | 16.540 (52595) | 20.382 (64917) |
| K 500 plain | 5.469 (17704) | 8.731 (28254) | 12.696 (40969) | 16.368 (52296) | 18.037 (57401) |

### k = 100

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 50 served | - | - | - | - | - |
| K 100 served | 7.518 (24795) | 11.270 (36222) | 18.244 (57800) | - | - |
| K 256 served | 6.643 (21058) | 10.561 (33349) | 16.862 (52595) | 19.405 (60223) | 24.320 (74541) |
| K 500 plain | 6.340 (20483) | 9.676 (31166) | 13.368 (42710) | 18.033 (57401) | 25.766 (80471) |

### k = 256

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 50 served | - | - | - | - | - |
| K 100 served | - | - | - | - | - |
| K 256 served | 8.538 (27297) | 12.800 (41257) | 22.969 (71784) | 27.758 (86312) | - |
| K 500 plain | 8.383 (26962) | 12.642 (40969) | 17.953 (57401) | 26.561 (83343) | 33.639 (104234) |

## check_timing.py

- PASS T1 inputs: query data/hrnn/gist-960-euclidean/query_test.fbin (HRNN ['data/hrnn/gist-960-euclidean/query_test.fbin']); truth per k: k=10 total 9925 nq 1000, k=50 total 49912 nq 1000, k=100 total 
- PASS T2 node: host {'node43'}; scaling_governor ['performance']; boost ['1']; enabled ['[always] madvise never']; defrag ['always defer defer+madvise [madvise] never']; numa_balancing ['1']; load at sta
- PASS T3 placement: node-0 share HRNN min 1.000, arc min 1.000; huge pages HRNN min 0.986, arc min 0.986; arc pinned True; HRNN physcpubind 0 True
- PASS T4 repeat: HRNN pass spread median 0.0045 p95 0.0103 (495 cells); arc round spread median 0.0006 p95 0.0034 (63 cells); round 0 above the best later round: median +0.0004
- PASS T5 warm-up: HRNN first blocks: m values [] (1 = discarded warm-up); arc fastest round histogram {0: 18, 1: 19, 2: 26}
- PASS T6 drift: HRNN sentinel vs first pass [0.0076]; arc last vs first round median -0.0002
- PASS T7 arc determinism: 63 timed cells, 0 with differing results between rounds / counting pass or recall implementations []
- PASS T7 HRNN determinism: recall of 495 timed cells (passes, sentinel) differs between passes or from the counting pass in 0 cells []; counting pass compared in 0 cells, 495 more counted on the other 
- PASS T8 per-ndc: ns per distance computation (incl. search overhead): arc median 314, HRNN median 313, ratio 1.005; microbenchmark lifted/plain hot 1.011 cold 1.019 (lifted 253.1 ns, plain 248.4 ns co
- PASS T9 timer: timer pair 53.0 ns = 0.00018 of the fastest mean query (0.2871 ms)
- PASS T11 node load: quiet check 0.00 busy CPUs after 1 tries; HRNN processes: foreign CPUs median 0.00 max 0.00; arc passes: median 0.01 p95 0.02 max 0.07
- all checks passed (WARN = not decidable or informational)
