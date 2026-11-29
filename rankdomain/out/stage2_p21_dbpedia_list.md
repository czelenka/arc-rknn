# Stage-1 readout p21_dbpedia (dbpedia_holdout; n = 973,000, d = 1536, test queries 1000; W = 64, k_pd = 100, k_ref [100], HRNN K [50, 100, 256, 500], served below 500)

HRNN ms: median over the passes of a cell, warm-up cell of every pass dropped; HRNN reference per (k, target): the smallest served K >= 256 that reaches the target, else the plain K = 500 file. Arc: compact tier only (the job's TIER), fastest timed cell reaching the target (3 rounds, best round per query, mean). ratio = HRNN ms / arc ms (best cells); [interp] = at equal recall on the two Pareto fronts. ndc = distance computations per query on the test half.

## Builds and memory (structure bytes per point beyond the raw vectors)

| index | build s (32 thr) | graph tier B/pt (block incl. code) | compact lists sl_k100 W64 | compact tier total | code in block B | packed code B/pt |
|---|---|---|---|---|---|---|
| arc k_ref 100 (M 16, efC 200) | 234 | 234.5 | - | - | 78 | c2m48 27.6 |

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
| 0.9 | K256 ef20 th256 m5 | 0.588 | 1732 | 0.9076 | 0.404 (1174) r 0.9049 | 1.46 [1.76] |
| 0.95 | K256 ef100 th100 m20 | 1.104 | 3242 | 0.9606 | 0.869 (2262) r 0.9793 | 1.27 [1.98] |
| 0.98 | K256 ef200 th100 m100 | 2.876 | 7955 | 0.9892 | 0.894 (2315) r 0.9807 | 3.22 [2.36] |
| 0.99 | K256 ef200 th200 m50 | 2.915 | 8033 | 0.9906 | 1.611 (4166) r 0.9921 | 1.81 [1.96] |
| 0.995 | K256 ef800 th256 m150 | 8.540 | 22804 | 0.9950 | 3.177 (8349) r 0.9967 | 2.69 [3.47] |

### k = 50 (truth 49,601 members over 1000 queries, mean 49.6)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef20 th200 m10 | 0.739 | 2086 | 0.9006 | 0.662 (1796) r 0.9492 | 1.12 [1.58] |
| 0.95 | K256 ef50 th256 m20 | 1.490 | 4112 | 0.9581 | 0.667 (1807) r 0.9503 | 2.23 [2.04] |
| 0.98 | K256 ef200 th100 m100 | 2.879 | 7955 | 0.9832 | 1.483 (3944) r 0.9878 | 1.94 [1.99] |
| 0.99 | K256 ef400 th200 m100 | 5.042 | 13654 | 0.9907 | 1.895 (5032) r 0.9938 | 2.66 [2.98] |
| 0.995 | K256 ef800 th256 m150 | 8.546 | 22804 | 0.9952 | 3.003 (7917) r 0.9967 | 2.85 [3.55] |

### k = 100 (truth 99,792 members over 1000 queries, mean 99.8)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef20 th100 m30 | 0.954 | 2649 | 0.9018 | 0.616 (1646) r 0.9035 | 1.55 [1.57] |
| 0.95 | K256 ef100 th100 m50 | 1.667 | 4641 | 0.9536 | 1.891 (4982) r 0.9861 | 0.88 [1.77] |
| 0.98 | K256 ef200 th256 m50 | 3.349 | 9053 | 0.9820 | 1.891 (4982) r 0.9861 | 1.77 [1.93] |
| 0.99 | K256 ef200 th256 m150 | 6.127 | 15802 | 0.9903 | 2.380 (6256) r 0.9908 | 2.57 [2.57] |
| 0.995 | K500 ef800 th256 m200 | 9.686 | 25717 | 0.9952 | 6.142 (14934) r 0.9965 | 1.58 [2.27] |

### k = 256 (truth 255,618 members over 1000 queries, mean 255.6)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef50 th256 m20 | 1.494 | 4112 | 0.9102 | 1.566 (3911) r 0.9489 | 0.95 [1.43] |
| 0.95 | K256 ef100 th256 m50 | 2.858 | 7649 | 0.9628 | 3.168 (7700) r 0.9831 | 0.90 [1.63] |
| 0.98 | K256 ef200 th256 m100 | 4.813 | 12756 | 0.9811 | 3.168 (7700) r 0.9831 | 1.52 [1.55] |
| 0.99 | K256 ef400 th256 m200 | 8.132 | 21191 | 0.9903 | 4.566 (11041) r 0.9906 | 1.78 [1.80] |
| 0.995 | K500 ef800 th500 m200 | 13.444 | 35179 | 0.9958 | 8.132 (20065) r 0.9952 | 1.65 [1.49] |

## DP-6 cells (k in {10, 50, 100, 256} x targets 0.9, 0.95, 0.98, 0.99): compact tier at least as fast as the HRNN reference

| k_ref | cells decided | arc at least as fast (best cell) | same [interp] | HRNN does not reach | arc does not reach | min ratio | median ratio | max ratio | information: vs HRNN's fastest over every K incl. plain 500 |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 16 | 13 (81 %) | 16 (100 %) | 0 | 0 | 0.88 | 1.66 | 3.22 | 13 (81 %), median 1.55 |

## DP-3: compact-tier time per k_ref relative to the best k_ref at the cell (k in {10, 50, 100, 256} x targets 0.95, 0.99)

| k_ref | k10 t0.95 | k10 t0.99 | k50 t0.95 | k50 t0.99 | k100 t0.95 | k100 t0.99 | k256 t0.95 | k256 t0.99 | worst |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

## Precision, F1 and per-query quantiles (best k_ref per cell; arc from `_pqc.bin` of the timed run, HRNN from its median pass)

### k = 10

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9049 | 0.9076 | 0.997 | 0.998 | 0.967 | 0.968 | 0.998 | 0.997 | 0.000 | 0.500 | 0.667 | 1.000 | 0.675 | 0.909 | 1.000 | 1.000 | 0.000 | 0.500 | 0.938 | 673/501/0 | 0.401/0.644 | 0.560/1.212 |
| 0.95 | 100 | 0.9793 | 0.9606 | 0.998 | 0.998 | 0.993 | 0.987 | 0.998 | 0.997 | 0.500 | 0.857 | 1.000 | 1.000 | 0.908 | 0.909 | 1.000 | 1.000 | 0.333 | 0.750 | 0.929 | 475/825/962 | 0.832/1.699 | 1.081/1.817 |
| 0.98 | 100 | 0.9807 | 0.9892 | 0.998 | 0.998 | 0.993 | 0.996 | 0.998 | 0.997 | 0.500 | 0.875 | 1.000 | 1.000 | 0.911 | 0.909 | 1.000 | 1.000 | 0.667 | 1.000 | 0.929 | 673/773/868 | 0.858/1.743 | 2.768/5.335 |
| 0.99 | 100 | 0.9921 | 0.9906 | 0.998 | 0.998 | 0.996 | 0.997 | 0.998 | 0.997 | 0.750 | 1.000 | 1.000 | 1.000 | 0.960 | 0.909 | 1.000 | 1.000 | 0.714 | 1.000 | 0.929 | 542/255/3369 | 1.534/3.242 | 2.804/5.421 |
| 0.995 | 100 | 0.9967 | 0.9950 | 0.998 | 0.998 | 0.998 | 0.998 | 0.998 | 0.997 | 0.889 | 1.000 | 1.000 | 1.000 | 0.986 | 0.909 | 1.000 | 1.000 | 0.857 | 1.000 | 0.917 | 673/236/7439 | 3.075/5.864 | 8.282/15.433 |

### k = 50

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9492 | 0.9006 | 0.998 | 0.999 | 0.979 | 0.962 | 0.998 | 0.998 | 0.556 | 0.787 | 0.870 | 0.978 | 0.371 | 0.960 | 0.981 | 1.000 | 0.146 | 0.595 | 0.960 | 542/358/896 | 0.580/1.890 | 0.709/1.500 |
| 0.95 | 100 | 0.9503 | 0.9581 | 0.998 | 0.998 | 0.979 | 0.985 | 0.998 | 0.998 | 0.562 | 0.788 | 0.871 | 0.977 | 0.366 | 0.960 | 0.981 | 1.000 | 0.300 | 0.818 | 0.960 | 673/335/799 | 0.589/1.881 | 1.416/2.844 |
| 0.98 | 100 | 0.9878 | 0.9832 | 0.998 | 0.998 | 0.994 | 0.993 | 0.998 | 0.998 | 0.825 | 0.944 | 0.963 | 1.000 | 0.740 | 0.960 | 0.981 | 1.000 | 0.750 | 0.920 | 0.960 | 673/501/2770 | 1.315/4.219 | 2.771/5.311 |
| 0.99 | 100 | 0.9938 | 0.9907 | 0.998 | 0.998 | 0.996 | 0.997 | 0.998 | 0.998 | 0.900 | 0.961 | 0.978 | 1.000 | 0.821 | 0.960 | 0.981 | 1.000 | 0.842 | 0.944 | 0.960 | 673/773/3586 | 1.713/4.900 | 4.816/9.287 |
| 0.995 | 100 | 0.9967 | 0.9952 | 0.998 | 0.998 | 0.998 | 0.998 | 0.998 | 0.998 | 0.933 | 0.978 | 1.000 | 1.000 | 0.913 | 0.960 | 0.981 | 1.000 | 0.912 | 0.977 | 0.957 | 673/773/6471 | 2.770/6.658 | 8.257/15.483 |

### k = 100

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9035 | 0.9018 | 0.994 | 0.998 | 0.954 | 0.957 | 0.993 | 0.997 | 0.357 | 0.714 | 0.800 | 0.937 | 0.081 | 0.951 | 0.971 | 1.000 | 0.192 | 0.680 | 0.964 | 475/373/798 | 0.516/1.867 | 0.908/1.836 |
| 0.95 | 100 | 0.9861 | 0.9536 | 0.993 | 0.998 | 0.991 | 0.979 | 0.993 | 0.997 | 0.878 | 0.947 | 0.966 | 0.995 | 0.488 | 0.953 | 0.973 | 1.000 | 0.677 | 0.846 | 0.964 | 673/773/3536 | 1.651/5.448 | 1.608/3.102 |
| 0.98 | 100 | 0.9861 | 0.9820 | 0.993 | 0.997 | 0.991 | 0.992 | 0.993 | 0.997 | 0.878 | 0.947 | 0.966 | 0.995 | 0.488 | 0.953 | 0.973 | 1.000 | 0.804 | 0.928 | 0.963 | 673/773/3536 | 1.651/5.448 | 3.188/6.425 |
| 0.99 | 100 | 0.9908 | 0.9903 | 0.993 | 0.997 | 0.993 | 0.996 | 0.993 | 0.997 | 0.909 | 0.963 | 0.974 | 1.000 | 0.574 | 0.955 | 0.973 | 1.000 | 0.839 | 0.957 | 0.963 | 673/773/4810 | 2.117/6.715 | 5.759/12.265 |
| 0.995 | 100 | 0.9965 | 0.9952 | 0.993 | 0.997 | 0.995 | 0.997 | 0.993 | 0.997 | 0.957 | 0.980 | 0.987 | 1.000 | 0.771 | 0.952 | 0.974 | 1.000 | 0.935 | 0.976 | 0.968 | 673/501/13761 | 5.687/14.133 | 9.342/18.092 |

### k = 256

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9489 | 0.9102 | 0.995 | 0.995 | 0.975 | 0.956 | 0.995 | 0.994 | 0.786 | 0.869 | 0.903 | 0.962 | 0.020 | 0.979 | 0.986 | 0.996 | 0.387 | 0.759 | 0.965 | 542/805/2564 | 1.394/4.967 | 1.419/2.841 |
| 0.95 | 100 | 0.9831 | 0.9628 | 0.995 | 0.994 | 0.990 | 0.981 | 0.995 | 0.994 | 0.913 | 0.949 | 0.964 | 0.988 | 0.117 | 0.978 | 0.985 | 0.996 | 0.744 | 0.887 | 0.967 | 673/773/6254 | 2.795/9.274 | 2.690/5.843 |
| 0.98 | 100 | 0.9831 | 0.9811 | 0.995 | 0.994 | 0.990 | 0.990 | 0.995 | 0.993 | 0.913 | 0.949 | 0.964 | 0.988 | 0.117 | 0.978 | 0.985 | 0.996 | 0.849 | 0.938 | 0.968 | 673/773/6254 | 2.795/9.274 | 4.526/9.557 |
| 0.99 | 100 | 0.9906 | 0.9903 | 0.995 | 0.994 | 0.993 | 0.994 | 0.995 | 0.993 | 0.945 | 0.972 | 0.980 | 0.993 | 0.209 | 0.978 | 0.985 | 0.996 | 0.898 | 0.963 | 0.966 | 673/773/9595 | 4.033/12.557 | 7.753/15.958 |
| 0.995 | 100 | 0.9952 | 0.9958 | 0.995 | 0.996 | 0.995 | 0.997 | 0.995 | 0.996 | 0.975 | 0.986 | 0.989 | 0.996 | 0.365 | 0.978 | 0.985 | 0.996 | 0.956 | 0.982 | 0.978 | 673/773/18618 | 7.456/19.096 | 12.902/26.379 |

## Counting pass on the tuning half: fewest distance computations of a compact cell reaching the target, per k_ref (P1.3 confirmation of DP-4; simulator values in K_stage0 9b)

| target | k_ref | k8 | k10 | k16 | k32 | k50 | k100 | k150 | k200 | k256 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.95 | 100 | 1244 | 1301 | 1411 | 1535 | 1770 | 2341 | 2822 | 3261 | 3875 |
| 0.99 | 100 | 4061 | 4101 | 4264 | 4480 | 4972 | 6261 | 7389 | 8316 | 10956 |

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
