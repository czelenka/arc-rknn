# Stage-1 readout p21_dbpedia (dbpedia_holdout; n = 973,000, d = 1536, test queries 1000; W = 64, k_pd = 100, k_ref [100], HRNN K [50, 100, 256, 500], served below 500)

HRNN ms: median over the passes of a cell, warm-up cell of every pass dropped; HRNN reference per (k, target): the smallest served K >= 256 that reaches the target, else the plain K = 500 file. Arc: compact tier only (the job's TIER), fastest timed cell reaching the target (3 rounds, best round per query, mean). ratio = HRNN ms / arc ms (best cells); [interp] = at equal recall on the two Pareto fronts. ndc = distance computations per query on the test half.

## Builds and memory (structure bytes per point beyond the raw vectors)

| index | build s (32 thr) | graph tier B/pt (block incl. code) | compact lists sl_k100 W64 | compact tier total | code in block B | packed code B/pt |
|---|---|---|---|---|---|---|
| arc k_ref 100 (M 16, efC 200) | 234 | 234.5 | 232.3 | 466.8 | 78 | c2m48 27.6 |

| K | build s | build RSS GB | plain file B/pt | plain formula 144+12K | served measured B/pt (compacted block + float32 kdist) | served formula 140+8K | Table 5 140+4K | timed RSS B/pt - 4d |
|---|---|---|---|---|---|---|---|---|
| 50 | 481 | 12.9 | 761 | 744 | 340 | 540 | 340 | 663 |
| 100 | 516 | 13.6 | 1361 | 1344 | 540 | 940 | 540 | 1063 |
| 256 | 591 | 15.6 | 3233 | 3216 | 1164 | 2188 | 1164 | 2311 |
| 500 | 693 | 18.8 | 6160 | 6144 | (plain) | 4140 | 2140 | 6267 |

Served measured = `[compactForServing] elem_size` after compaction minus 4d, plus the `kdist_matrix` bytes per point (from `hrnn_time_K<K>.log`); the kdist matrix is float32 x K, so the measured served structure equals the Table 5 convention and is below the J2 1.3 served formula 140 + 8K, which the readout keeps as a column.

## Speed per k and target: HRNN reference and the compact tier per k_ref

### k = 10 (truth 9,763 members over 1000 queries, mean 9.8)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef20 th256 m5 | 0.588 | 1732 | 0.9076 | 0.324 (905) r 0.9016 | 1.81 [1.83] |
| 0.95 | K256 ef100 th100 m20 | 1.104 | 3242 | 0.9606 | 0.610 (1656) r 0.9620 | 1.81 [1.77] |
| 0.98 | K256 ef200 th100 m100 | 2.876 | 7955 | 0.9892 | 0.987 (2643) r 0.9822 | 2.91 [2.21] |
| 0.99 | K256 ef200 th200 m50 | 2.915 | 8033 | 0.9906 | 2.256 (5951) r 0.9937 | 1.29 [1.57] |
| 0.995 | K256 ef800 th256 m150 | 8.540 | 22804 | 0.9950 | 3.916 (10243) r 0.9971 | 2.18 [2.87] |

### k = 50 (truth 49,601 members over 1000 queries, mean 49.6)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef20 th200 m10 | 0.739 | 2086 | 0.9006 | 0.632 (1708) r 0.9376 | 1.17 [1.51] |
| 0.95 | K256 ef50 th256 m20 | 1.490 | 4112 | 0.9581 | 0.935 (2499) r 0.9664 | 1.59 [1.81] |
| 0.98 | K256 ef200 th100 m100 | 2.879 | 7955 | 0.9832 | 1.427 (3782) r 0.9848 | 2.02 [2.02] |
| 0.99 | K256 ef400 th200 m100 | 5.042 | 13654 | 0.9907 | 2.188 (5764) r 0.9927 | 2.30 [2.52] |
| 0.995 | K256 ef800 th256 m150 | 8.546 | 22804 | 0.9952 | 2.849 (7489) r 0.9958 | 3.00 [3.13] |

### k = 100 (truth 99,792 members over 1000 queries, mean 99.8)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef20 th100 m30 | 0.954 | 2649 | 0.9018 | 0.894 (2359) r 0.9406 | 1.07 [1.22] |
| 0.95 | K256 ef100 th100 m50 | 1.667 | 4641 | 0.9536 | 1.288 (3390) r 0.9676 | 1.29 [1.54] |
| 0.98 | K256 ef200 th256 m50 | 3.349 | 9053 | 0.9820 | 1.864 (4889) r 0.9834 | 1.80 [1.91] |
| 0.99 | K256 ef200 th256 m150 | 6.127 | 15802 | 0.9903 | 2.732 (7147) r 0.9904 | 2.24 [2.19] |
| 0.995 | K500 ef800 th256 m200 | 9.686 | 25717 | 0.9952 | 5.308 (13784) r 0.9959 | 1.82 [2.11] |

### k = 256 (truth 255,618 members over 1000 queries, mean 255.6)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef50 th256 m20 | 1.494 | 4112 | 0.9102 | 1.601 (3904) r 0.9388 | 0.93 [1.02] |
| 0.95 | K256 ef100 th256 m50 | 2.858 | 7649 | 0.9628 | 2.267 (5511) r 0.9657 | 1.26 [1.39] |
| 0.98 | K256 ef200 th256 m100 | 4.813 | 12756 | 0.9811 | 3.158 (7659) r 0.9805 | 1.52 [1.50] |
| 0.99 | K256 ef400 th256 m200 | 8.132 | 21191 | 0.9903 | 5.408 (13012) r 0.9917 | 1.50 [1.58] |
| 0.995 | K500 ef800 th500 m200 | 13.444 | 35179 | 0.9958 | none reaches | - [-] |

## DP-6 cells (k in {10, 50, 100, 256} x targets 0.9, 0.95, 0.98, 0.99): compact tier at least as fast as the HRNN reference

| k_ref | cells decided | arc at least as fast (best cell) | same [interp] | HRNN does not reach | arc does not reach | min ratio | median ratio | max ratio | information: vs HRNN's fastest over every K incl. plain 500 |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 16 | 15 (94 %) | 16 (100 %) | 0 | 0 | 0.93 | 1.56 | 2.91 | 15 (94 %), median 1.37 |

## DP-3: compact-tier time per k_ref relative to the best k_ref at the cell (k in {10, 50, 100, 256} x targets 0.95, 0.99)

| k_ref | k10 t0.95 | k10 t0.99 | k50 t0.95 | k50 t0.99 | k100 t0.95 | k100 t0.99 | k256 t0.95 | k256 t0.99 | worst |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

## Precision, F1 and per-query quantiles (best k_ref per cell; arc from `_pqc.bin` of the timed run, HRNN from its median pass)

### k = 10

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9016 | 0.9076 | 0.997 | 0.998 | 0.964 | 0.968 | 0.998 | 0.997 | 0.000 | 0.500 | 0.667 | 1.000 | 0.650 | 0.909 | 1.000 | 1.000 | 0.000 | 0.500 | 0.938 | 673/64/168 | 0.311/0.614 | 0.560/1.212 |
| 0.95 | 100 | 0.9620 | 0.9606 | 0.997 | 0.998 | 0.987 | 0.987 | 0.998 | 0.997 | 0.200 | 0.750 | 0.900 | 1.000 | 0.849 | 0.909 | 1.000 | 1.000 | 0.333 | 0.750 | 0.929 | 542/115/999 | 0.564/1.410 | 1.081/1.817 |
| 0.98 | 100 | 0.9822 | 0.9892 | 0.998 | 0.998 | 0.994 | 0.996 | 0.998 | 0.997 | 0.500 | 0.900 | 1.000 | 1.000 | 0.919 | 0.909 | 1.000 | 1.000 | 0.667 | 1.000 | 0.929 | 673/105/1864 | 0.926/2.259 | 2.768/5.335 |
| 0.99 | 100 | 0.9937 | 0.9906 | 0.998 | 0.998 | 0.997 | 0.997 | 0.998 | 0.997 | 0.800 | 1.000 | 1.000 | 1.000 | 0.970 | 0.909 | 1.000 | 1.000 | 0.714 | 1.000 | 0.929 | 673/105/5173 | 2.177/4.139 | 2.804/5.421 |
| 0.995 | 100 | 0.9971 | 0.9950 | 0.998 | 0.998 | 0.998 | 0.998 | 0.998 | 0.997 | 0.933 | 1.000 | 1.000 | 1.000 | 0.988 | 0.909 | 1.000 | 1.000 | 0.857 | 1.000 | 0.917 | 673/105/9465 | 3.816/6.597 | 8.282/15.433 |

### k = 50

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9376 | 0.9006 | 0.998 | 0.999 | 0.975 | 0.962 | 0.998 | 0.998 | 0.500 | 0.750 | 0.842 | 0.971 | 0.308 | 0.960 | 0.981 | 1.000 | 0.146 | 0.595 | 0.960 | 542/115/1051 | 0.562/2.055 | 0.709/1.500 |
| 0.95 | 100 | 0.9664 | 0.9581 | 0.998 | 0.998 | 0.987 | 0.985 | 0.998 | 0.998 | 0.667 | 0.857 | 0.909 | 0.991 | 0.489 | 0.958 | 0.981 | 1.000 | 0.300 | 0.818 | 0.960 | 673/105/1721 | 0.843/2.681 | 1.416/2.844 |
| 0.98 | 100 | 0.9848 | 0.9832 | 0.998 | 0.998 | 0.994 | 0.993 | 0.998 | 0.998 | 0.800 | 0.923 | 0.955 | 1.000 | 0.690 | 0.958 | 0.981 | 1.000 | 0.750 | 0.920 | 0.960 | 673/105/3004 | 1.276/3.917 | 2.771/5.311 |
| 0.99 | 100 | 0.9927 | 0.9907 | 0.998 | 0.998 | 0.996 | 0.997 | 0.998 | 0.998 | 0.889 | 0.952 | 0.975 | 1.000 | 0.828 | 0.960 | 0.981 | 1.000 | 0.842 | 0.944 | 0.960 | 673/105/4986 | 2.002/5.189 | 4.816/9.287 |
| 0.995 | 100 | 0.9958 | 0.9952 | 0.998 | 0.998 | 0.997 | 0.998 | 0.998 | 0.998 | 0.909 | 0.971 | 0.991 | 1.000 | 0.890 | 0.960 | 0.981 | 1.000 | 0.912 | 0.977 | 0.957 | 542/115/6832 | 2.648/6.116 | 8.257/15.483 |

### k = 100

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9406 | 0.9018 | 0.993 | 0.998 | 0.974 | 0.957 | 0.993 | 0.997 | 0.583 | 0.808 | 0.868 | 0.964 | 0.136 | 0.952 | 0.973 | 1.000 | 0.192 | 0.680 | 0.964 | 673/105/1581 | 0.797/2.736 | 0.908/1.836 |
| 0.95 | 100 | 0.9676 | 0.9536 | 0.993 | 0.998 | 0.985 | 0.979 | 0.993 | 0.997 | 0.750 | 0.885 | 0.925 | 0.983 | 0.283 | 0.953 | 0.973 | 1.000 | 0.677 | 0.846 | 0.964 | 673/105/2612 | 1.146/4.033 | 1.608/3.102 |
| 0.98 | 100 | 0.9834 | 0.9820 | 0.993 | 0.997 | 0.990 | 0.992 | 0.993 | 0.997 | 0.868 | 0.933 | 0.957 | 0.992 | 0.428 | 0.952 | 0.973 | 1.000 | 0.804 | 0.928 | 0.963 | 673/105/4110 | 1.661/5.386 | 3.188/6.425 |
| 0.99 | 100 | 0.9904 | 0.9903 | 0.993 | 0.997 | 0.993 | 0.996 | 0.993 | 0.997 | 0.909 | 0.958 | 0.973 | 1.000 | 0.581 | 0.955 | 0.973 | 1.000 | 0.839 | 0.957 | 0.963 | 673/64/6409 | 2.478/6.727 | 5.759/12.265 |
| 0.995 | 100 | 0.9959 | 0.9952 | 0.993 | 0.997 | 0.995 | 0.997 | 0.993 | 0.997 | 0.950 | 0.977 | 0.986 | 1.000 | 0.760 | 0.952 | 0.974 | 1.000 | 0.935 | 0.976 | 0.968 | 673/105/13005 | 4.870/12.045 | 9.342/18.092 |

### k = 256

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9388 | 0.9102 | 0.995 | 0.995 | 0.972 | 0.956 | 0.995 | 0.994 | 0.644 | 0.837 | 0.887 | 0.954 | 0.009 | 0.979 | 0.985 | 0.996 | 0.387 | 0.759 | 0.965 | 673/105/3126 | 1.412/5.131 | 1.419/2.841 |
| 0.95 | 100 | 0.9657 | 0.9628 | 0.995 | 0.994 | 0.984 | 0.981 | 0.995 | 0.994 | 0.811 | 0.914 | 0.934 | 0.976 | 0.035 | 0.978 | 0.985 | 0.996 | 0.744 | 0.887 | 0.967 | 673/44/4794 | 2.013/7.158 | 2.690/5.843 |
| 0.98 | 100 | 0.9805 | 0.9811 | 0.995 | 0.994 | 0.990 | 0.990 | 0.995 | 0.993 | 0.896 | 0.946 | 0.960 | 0.987 | 0.096 | 0.978 | 0.985 | 0.996 | 0.849 | 0.938 | 0.968 | 400/82/7177 | 2.781/8.832 | 4.526/9.557 |
| 0.99 | 100 | 0.9917 | 0.9903 | 0.995 | 0.994 | 0.994 | 0.994 | 0.995 | 0.993 | 0.956 | 0.976 | 0.982 | 0.994 | 0.250 | 0.978 | 0.985 | 0.996 | 0.898 | 0.963 | 0.966 | 400/82/12530 | 4.838/13.773 | 7.753/15.958 |

## Counting pass on the tuning half: fewest distance computations of a compact cell reaching the target, per k_ref (P1.3 confirmation of DP-4; simulator values in K_stage0 9b)

| target | k_ref | k8 | k10 | k16 | k32 | k50 | k100 | k150 | k200 | k256 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.95 | 100 | 1582 | 1631 | 1783 | 2121 | 2478 | 3355 | 4149 | 4809 | 5467 |
| 0.99 | 100 | 5848 | 5947 | 6204 | 5146 | 5734 | 7193 | 8380 | 9488 | 12942 |

EN-6 (HRNN): rank of the fastest timed cell among the timed cells reaching the target, ordered by the counting-pass ndc (1 = fewest); per (k, target) at the reference K:

| k | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| 10 | 1/43 (K256) | 1/33 (K256) | 1/23 (K256) | 1/14 (K256) | 1/3 (K256) |
| 50 | 1/45 (K256) | 3/35 (K256) | 1/24 (K256) | 2/13 (K256) | 1/3 (K256) |
| 100 | 1/44 (K256) | 1/32 (K256) | 1/20 (K256) | 1/7 (K256) | 1/2 (K500) |
| 256 | 1/30 (K256) | 1/19 (K256) | 1/13 (K256) | 1/2 (K256) | 1/1 (K500) |

## HRNN at every K (served below 500): fastest cell reaching the target, ms (ndc); '-' = not reached or k > K

### k = 10

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 50 served | 0.599 (1801) | 1.095 (3225) | 2.953 (8415) | - | - |
| K 100 served | 0.481 (1432) | 1.046 (2994) | 2.868 (7943) | 5.949 (16387) | - |
| K 256 served | 0.588 (1732) | 1.104 (3242) | 2.876 (7955) | 2.915 (8033) | 8.540 (22804) |
| K 500 plain | 0.490 (1481) | 1.010 (2951) | 2.333 (6475) | 4.156 (11497) | 7.681 (20737) |

### k = 50

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 50 served | 0.935 (2690) | 1.631 (4618) | 3.759 (10447) | - | - |
| K 100 served | 0.856 (2495) | 1.388 (3858) | 2.869 (7943) | 5.019 (13594) | - |
| K 256 served | 0.739 (2086) | 1.490 (4112) | 2.879 (7955) | 5.042 (13654) | 8.546 (22804) |
| K 500 plain | 0.728 (2100) | 1.259 (3576) | 2.579 (7126) | 4.568 (12609) | 8.152 (21458) |

### k = 100

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 50 served | - | - | - | - | - |
| K 100 served | 0.942 (2654) | 1.649 (4641) | 3.530 (9586) | - | - |
| K 256 served | 0.954 (2649) | 1.667 (4641) | 3.349 (9053) | 6.127 (15802) | - |
| K 500 plain | 0.934 (2655) | 1.587 (4411) | 3.130 (8438) | 4.897 (13052) | 9.686 (25717) |

### k = 256

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 50 served | - | - | - | - | - |
| K 100 served | - | - | - | - | - |
| K 256 served | 1.494 (4112) | 2.858 (7649) | 4.813 (12756) | 8.132 (21191) | - |
| K 500 plain | 1.473 (4013) | 2.322 (6329) | 4.397 (11614) | 7.248 (18876) | 13.444 (35179) |

## check_timing.py

- PASS T1 inputs: query data/hrnn/dbpedia_holdout/query_test.fbin (HRNN ['data/hrnn/dbpedia_holdout/query_test.fbin']); truth per k: k=10 total 9763 nq 1000, k=50 total 49601 nq 1000, k=100 total 99792 
- PASS T2 node: host {'node43'}; scaling_governor ['performance']; boost ['1']; enabled ['[always] madvise never']; defrag ['always defer defer+madvise [madvise] never']; numa_balancing ['1']; load at sta
- PASS T3 placement: node-0 share HRNN min 1.000, arc min 1.000; huge pages HRNN min 0.991, arc min 0.991; arc pinned True; HRNN physcpubind 0 True
- PASS T4 repeat: HRNN pass spread median 0.0009 p95 0.0041 (505 cells); arc round spread median 0.0006 p95 0.0019 (64 cells); round 0 above the best later round: median +0.0018
- PASS T5 warm-up: HRNN first blocks: m values [] (1 = discarded warm-up); arc fastest round histogram {0: 5, 1: 21, 2: 38}
- PASS T6 drift: HRNN sentinel vs first pass [0.0068]; arc last vs first round median -0.0018
- PASS T7 arc determinism: 64 timed cells, 0 with differing results between rounds / counting pass or recall implementations []
- PASS T7 HRNN determinism: recall of 505 timed cells (passes, sentinel) differs between passes or from the counting pass in 0 cells []; counting pass compared in 0 cells, 505 more counted on the other 
- PASS T8 per-ndc: ns per distance computation (incl. search overhead): arc median 381, HRNN median 363, ratio 1.050; microbenchmark lifted/plain hot 1.039 cold 1.020 (lifted 328.6 ns, plain 322.2 ns co
- PASS T9 timer: timer pair 53.0 ns = 0.00020 of the fastest mean query (0.2670 ms)
- PASS T11 node load: quiet check 0.00 busy CPUs after 1 tries; HRNN processes: foreign CPUs median 0.00 max 0.00; arc passes: median 0.01 p95 0.02 max 0.07
- all checks passed (WARN = not decidable or informational)
