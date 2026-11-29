# Stage-1 readout p21_msmarco_list2 (msmarco_holdout; n = 999,000, d = 1024, test queries 500; W = 64, k_pd = 100, k_ref [100], HRNN K [50, 100, 256, 500], served below 500)

HRNN ms: median over the passes of a cell, warm-up cell of every pass dropped; HRNN reference per (k, target): the smallest served K >= 256 that reaches the target, else the plain K = 500 file. Arc: compact tier only (the job's TIER), fastest timed cell reaching the target (3 rounds, best round per query, mean). ratio = HRNN ms / arc ms (best cells); [interp] = at equal recall on the two Pareto fronts. ndc = distance computations per query on the test half.

## Builds and memory (structure bytes per point beyond the raw vectors)

| index | build s (32 thr) | graph tier B/pt (block incl. code) | compact lists sl_k100 W64 | compact tier total | code in block B | packed code B/pt |
|---|---|---|---|---|---|---|
| arc k_ref 100 (M 16, efC 200) | 140 | 234.5 | - | - | 78 | c2m48 30.4 |

| K | build s | build RSS GB | plain file B/pt | plain formula 144+12K | served measured B/pt (compacted block + float32 kdist) | served formula 140+8K | Table 5 140+4K | timed RSS B/pt - 4d |
|---|---|---|---|---|---|---|---|---|
| 50 | 396 | 9.4 | 761 | 744 | 340 | 540 | 340 | 658 |
| 100 | 430 | 10.2 | 1361 | 1344 | 540 | 940 | 540 | 1058 |
| 256 | 513 | 12.2 | 3233 | 3216 | 1164 | 2188 | 1164 | 2306 |
| 500 | - | - | 6160 | 6144 | (plain) | 4140 | 2140 | 6262 |

Served measured = `[compactForServing] elem_size` after compaction minus 4d, plus the `kdist_matrix` bytes per point (from `hrnn_time_K<K>.log`); the kdist matrix is float32 x K, so the measured served structure equals the Table 5 convention and is below the J2 1.3 served formula 140 + 8K, which the readout keeps as a column.

## Speed per k and target: HRNN reference and the compact tier per k_ref

### k = 10 (truth 4,864 members over 500 queries, mean 9.7)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef10 th10 m5 | 0.092 | 388 | 0.9173 | 0.119 (446) r 0.9714 | 0.77 [0.77] |
| 0.95 | K256 ef10 th20 m5 | 0.099 | 411 | 0.9569 | 0.119 (446) r 0.9714 | 0.84 [0.81] |
| 0.98 | K256 ef10 th100 m3 | 0.141 | 554 | 0.9802 | 0.129 (471) r 0.9882 | 1.10 [1.11] |
| 0.99 | K256 ef20 th50 m10 | 0.187 | 715 | 0.9901 | 0.248 (861) r 0.9920 | 0.75 [0.89] |
| 0.995 | K256 ef50 th50 m10 | 0.298 | 1144 | 0.9952 | none reaches | - [-] |

### k = 50 (truth 24,760 members over 500 queries, mean 49.5)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef10 th100 m3 | 0.143 | 554 | 0.9316 | 0.118 (446) r 0.9273 | 1.21 [1.21] |
| 0.95 | K256 ef10 th200 m3 | 0.202 | 748 | 0.9655 | 0.136 (491) r 0.9543 | 1.49 [1.30] |
| 0.98 | K256 ef20 th256 m3 | 0.271 | 998 | 0.9807 | 0.181 (650) r 0.9841 | 1.50 [1.51] |
| 0.99 | K256 ef50 th200 m10 | 0.482 | 1731 | 0.9908 | 0.253 (870) r 0.9908 | 1.91 [1.83] |
| 0.995 | K256 ef50 th256 m20 | 0.791 | 2690 | 0.9962 | 0.373 (1255) r 0.9973 | 2.12 [2.19] |

### k = 100 (truth 49,568 members over 500 queries, mean 99.1)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef10 th200 m3 | 0.203 | 748 | 0.9282 | 0.150 (546) r 0.9142 | 1.36 [1.36] |
| 0.95 | K256 ef20 th256 m3 | 0.274 | 998 | 0.9541 | 0.189 (662) r 0.9538 | 1.45 [1.40] |
| 0.98 | K256 ef50 th200 m20 | 0.683 | 2341 | 0.9840 | 0.329 (1105) r 0.9827 | 2.08 [1.77] |
| 0.99 | K256 ef20 th256 m30 | 0.957 | 3105 | 0.9901 | 0.776 (2501) r 0.9956 | 1.23 [1.62] |
| 0.995 | K256 ef200 th256 m50 | 1.957 | 6635 | 0.9951 | 0.776 (2501) r 0.9956 | 2.52 [2.43] |

### k = 256 (truth 127,356 members over 500 queries, mean 254.7)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef20 th256 m10 | 0.440 | 1514 | 0.9123 | 0.366 (1117) r 0.9132 | 1.20 [1.33] |
| 0.95 | K256 ef20 th256 m30 | 0.946 | 3105 | 0.9600 | 0.607 (1823) r 0.9529 | 1.56 [1.36] |
| 0.98 | K256 ef50 th256 m100 | 2.495 | 8040 | 0.9866 | 1.630 (4611) r 0.9894 | 1.53 [1.59] |
| 0.99 | K256 ef20 th256 m150 | 3.432 | 10950 | 0.9907 | 2.042 (5765) r 0.9921 | 1.68 [1.93] |
| 0.995 | K500 ef20 th500 m100 | 3.988 | 12515 | 0.9956 | 4.662 (13620) r 0.9962 | 0.86 [0.97] |

## DP-6 cells (k in {10, 50, 100, 256} x targets 0.9, 0.95, 0.98, 0.99): compact tier at least as fast as the HRNN reference

| k_ref | cells decided | arc at least as fast (best cell) | same [interp] | HRNN does not reach | arc does not reach | min ratio | median ratio | max ratio | information: vs HRNN's fastest over every K incl. plain 500 |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 16 | 13 (81 %) | 13 (81 %) | 0 | 0 | 0.75 | 1.40 | 2.08 | 9 (56 %), median 1.09 |

## DP-3: compact-tier time per k_ref relative to the best k_ref at the cell (k in {10, 50, 100, 256} x targets 0.95, 0.99)

| k_ref | k10 t0.95 | k10 t0.99 | k50 t0.95 | k50 t0.99 | k100 t0.95 | k100 t0.99 | k256 t0.95 | k256 t0.99 | worst |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

## Precision, F1 and per-query quantiles (best k_ref per cell; arc from `_pqc.bin` of the timed run, HRNN from its median pass)

### k = 10

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9714 | 0.9173 | 0.999 | 1.000 | 0.989 | 0.962 | 0.998 | 1.000 | 0.125 | 0.875 | 1.000 | 1.000 | 0.904 | 0.923 | 1.000 | 1.000 | 0.000 | 0.636 | 1.000 | 336/111/0 | 0.116/0.186 | 0.090/0.149 |
| 0.95 | 100 | 0.9714 | 0.9569 | 0.999 | 1.000 | 0.989 | 0.984 | 0.998 | 1.000 | 0.125 | 0.875 | 1.000 | 1.000 | 0.904 | 0.923 | 1.000 | 1.000 | 0.000 | 0.727 | 1.000 | 336/111/0 | 0.116/0.186 | 0.097/0.161 |
| 0.98 | 100 | 0.9882 | 0.9802 | 0.999 | 1.000 | 0.994 | 0.992 | 0.998 | 1.000 | 0.667 | 0.923 | 1.000 | 1.000 | 0.932 | 0.923 | 1.000 | 1.000 | 0.000 | 1.000 | 1.000 | 336/111/24 | 0.125/0.223 | 0.135/0.252 |
| 0.99 | 100 | 0.9920 | 0.9901 | 0.999 | 1.000 | 0.996 | 0.996 | 0.998 | 1.000 | 0.786 | 1.000 | 1.000 | 1.000 | 0.954 | 0.923 | 1.000 | 1.000 | 0.538 | 1.000 | 1.000 | 336/358/167 | 0.236/0.455 | 0.181/0.298 |

### k = 50

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9273 | 0.9316 | 0.997 | 1.000 | 0.951 | 0.969 | 0.997 | 0.999 | 0.056 | 0.731 | 0.818 | 0.974 | 0.419 | 0.952 | 0.977 | 1.000 | 0.059 | 0.700 | 0.977 | 336/111/0 | 0.117/0.181 | 0.137/0.256 |
| 0.95 | 100 | 0.9543 | 0.9655 | 0.997 | 0.999 | 0.965 | 0.987 | 0.997 | 0.999 | 0.660 | 0.820 | 0.878 | 0.982 | 0.457 | 0.947 | 0.976 | 1.000 | 0.105 | 0.850 | 0.974 | 336/111/44 | 0.127/0.258 | 0.187/0.428 |
| 0.98 | 100 | 0.9841 | 0.9807 | 0.997 | 0.999 | 0.990 | 0.992 | 0.997 | 0.999 | 0.773 | 0.918 | 0.958 | 1.000 | 0.754 | 0.952 | 0.976 | 1.000 | 0.643 | 0.900 | 0.974 | 336/293/21 | 0.173/0.330 | 0.255/0.571 |
| 0.99 | 100 | 0.9908 | 0.9908 | 0.997 | 0.999 | 0.993 | 0.995 | 0.997 | 0.999 | 0.818 | 0.958 | 0.974 | 1.000 | 0.826 | 0.952 | 0.976 | 1.000 | 0.843 | 0.943 | 0.974 | 388/275/206 | 0.235/0.557 | 0.453/0.937 |
| 0.995 | 100 | 0.9973 | 0.9962 | 0.997 | 0.999 | 0.997 | 0.998 | 0.997 | 0.999 | 0.957 | 0.975 | 0.992 | 1.000 | 0.896 | 0.952 | 0.976 | 1.000 | 0.920 | 0.972 | 0.974 | 336/293/626 | 0.344/0.903 | 0.736/1.866 |

### k = 100

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9142 | 0.9282 | 0.994 | 0.999 | 0.946 | 0.967 | 0.994 | 0.999 | 0.033 | 0.682 | 0.788 | 0.961 | 0.258 | 0.958 | 0.977 | 1.000 | 0.039 | 0.731 | 0.980 | 336/210/0 | 0.151/0.238 | 0.189/0.437 |
| 0.95 | 100 | 0.9538 | 0.9541 | 0.994 | 0.999 | 0.973 | 0.979 | 0.994 | 0.999 | 0.538 | 0.821 | 0.875 | 0.981 | 0.334 | 0.958 | 0.977 | 1.000 | 0.613 | 0.788 | 0.979 | 336/293/33 | 0.178/0.365 | 0.256/0.576 |
| 0.98 | 100 | 0.9827 | 0.9840 | 0.993 | 0.999 | 0.987 | 0.993 | 0.994 | 0.999 | 0.846 | 0.923 | 0.952 | 0.996 | 0.498 | 0.958 | 0.976 | 1.000 | 0.833 | 0.929 | 0.971 | 388/481/235 | 0.298/0.833 | 0.639/1.571 |
| 0.99 | 100 | 0.9956 | 0.9901 | 0.993 | 0.999 | 0.994 | 0.996 | 0.994 | 0.999 | 0.957 | 0.977 | 0.985 | 1.000 | 0.704 | 0.953 | 0.975 | 1.000 | 0.885 | 0.947 | 0.970 | 443/457/1601 | 0.667/1.901 | 0.891/2.388 |
| 0.995 | 100 | 0.9956 | 0.9951 | 0.993 | 0.999 | 0.994 | 0.998 | 0.994 | 0.999 | 0.957 | 0.977 | 0.985 | 1.000 | 0.704 | 0.953 | 0.975 | 1.000 | 0.923 | 0.971 | 0.971 | 443/457/1601 | 0.667/1.901 | 1.872/3.606 |

### k = 256

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9132 | 0.9123 | 0.996 | 0.997 | 0.949 | 0.955 | 0.995 | 0.996 | 0.635 | 0.763 | 0.828 | 0.932 | 0.026 | 0.973 | 0.984 | 0.997 | 0.621 | 0.728 | 0.966 | 443/457/216 | 0.306/1.133 | 0.398/1.047 |
| 0.95 | 100 | 0.9529 | 0.9600 | 0.995 | 0.997 | 0.973 | 0.981 | 0.995 | 0.996 | 0.718 | 0.870 | 0.897 | 0.966 | 0.048 | 0.973 | 0.984 | 0.996 | 0.720 | 0.855 | 0.971 | 443/457/922 | 0.471/1.988 | 0.880/2.372 |
| 0.98 | 100 | 0.9894 | 0.9866 | 0.994 | 0.996 | 0.992 | 0.993 | 0.994 | 0.996 | 0.935 | 0.971 | 0.978 | 0.992 | 0.226 | 0.972 | 0.983 | 0.995 | 0.849 | 0.944 | 0.972 | 546/426/3638 | 1.525/3.734 | 2.412/4.705 |
| 0.99 | 100 | 0.9921 | 0.9907 | 0.994 | 0.996 | 0.993 | 0.995 | 0.994 | 0.996 | 0.949 | 0.977 | 0.982 | 0.994 | 0.284 | 0.972 | 0.983 | 0.995 | 0.882 | 0.965 | 0.972 | 443/457/4864 | 1.919/4.502 | 3.376/6.135 |
| 0.995 | 100 | 0.9962 | 0.9956 | 0.994 | 0.998 | 0.995 | 0.998 | 0.994 | 0.998 | 0.976 | 0.987 | 0.990 | 0.998 | 0.472 | 0.972 | 0.982 | 0.995 | 0.925 | 0.979 | 0.984 | 546/426/12648 | 4.455/9.220 | 3.913/7.489 |

## Counting pass on the tuning half: fewest distance computations of a compact cell reaching the target, per k_ref (P1.3 confirmation of DP-4; simulator values in K_stage0 9b)

| target | k_ref | k8 | k10 | k16 | k32 | k50 | k100 | k150 | k200 | k256 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.95 | 100 | 447 | 447 | 447 | 475 | 525 | 662 | 948 | 1519 | 1961 |
| 0.99 | 100 | 511 | 860 | 602 | 679 | 865 | 2565 | 3183 | 4089 | 5935 |

EN-6 (HRNN): rank of the fastest timed cell among the timed cells reaching the target, ordered by the counting-pass ndc (1 = fewest); per (k, target) at the reference K:

| k | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| 10 | 1/41 (K256) | 1/38 (K256) | 1/29 (K256) | 1/21 (K256) | 1/5 (K256) |
| 50 | 1/45 (K256) | 1/38 (K256) | 1/29 (K256) | 1/18 (K256) | 1/9 (K256) |
| 100 | 1/48 (K256) | 1/43 (K256) | 3/29 (K256) | 1/21 (K256) | 1/10 (K256) |
| 256 | 1/34 (K256) | 1/27 (K256) | 1/17 (K256) | 1/11 (K256) | 1/10 (K500) |

## HRNN at every K (served below 500): fastest cell reaching the target, ms (ndc); '-' = not reached or k > K

### k = 10

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 50 served | 0.093 (392) | 0.101 (415) | 0.188 (719) | 0.277 (1070) | 0.355 (1325) |
| K 100 served | 0.094 (392) | 0.102 (416) | 0.182 (706) | 0.271 (1006) | 0.357 (1329) |
| K 256 served | 0.092 (388) | 0.099 (411) | 0.141 (554) | 0.187 (715) | 0.298 (1144) |
| K 500 plain | 0.094 (389) | 0.096 (400) | 0.114 (457) | 0.163 (636) | 0.315 (1190) |

### k = 50

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 50 served | 0.190 (719) | 0.338 (1217) | 0.930 (3269) | 1.322 (4583) | - |
| K 100 served | 0.145 (558) | 0.204 (769) | 0.468 (1683) | 0.761 (2627) | 1.368 (4614) |
| K 256 served | 0.143 (554) | 0.202 (748) | 0.271 (998) | 0.482 (1731) | 0.791 (2690) |
| K 500 plain | 0.145 (553) | 0.165 (616) | 0.260 (935) | 0.407 (1450) | 0.600 (2103) |

### k = 100

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 50 served | - | - | - | - | - |
| K 100 served | 0.255 (919) | 0.499 (1720) | 1.369 (4614) | 1.923 (6403) | - |
| K 256 served | 0.203 (748) | 0.274 (998) | 0.683 (2341) | 0.957 (3105) | 1.957 (6635) |
| K 500 plain | 0.203 (743) | 0.236 (850) | 0.409 (1450) | 0.719 (2385) | 1.252 (4124) |

### k = 256

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 50 served | - | - | - | - | - |
| K 100 served | - | - | - | - | - |
| K 256 served | 0.440 (1514) | 0.946 (3105) | 2.495 (8040) | 3.432 (10950) | - |
| K 500 plain | 0.376 (1312) | 0.508 (1739) | 1.254 (4124) | 2.342 (7529) | 3.988 (12515) |

## check_timing.py

- PASS T1 inputs: query data/hrnn/msmarco_holdout/query_test.fbin (HRNN ['data/hrnn/msmarco_holdout/query_test.fbin']); truth per k: k=10 total 4864 nq 500, k=50 total 24760 nq 500, k=100 total 49568 nq
- PASS T2 node: host {'node01'}; scaling_governor ['performance']; boost ['1']; enabled ['[always] madvise never']; defrag ['always defer defer+madvise [madvise] never']; numa_balancing ['1']; load at sta
- PASS T3 placement: node-0 share HRNN min 1.000, arc min 1.000; huge pages HRNN min 0.986, arc min 0.987; arc pinned True; HRNN physcpubind 0 True
- PASS T4 repeat: HRNN pass spread median 0.0020 p95 0.0084 (549 cells); arc round spread median 0.0014 p95 0.0066 (65 cells); round 0 above the best later round: median +0.0021
- PASS T5 warm-up: HRNN first blocks: m values [] (1 = discarded warm-up); arc fastest round histogram {0: 9, 1: 24, 2: 32}
- FAIL T6 drift: HRNN sentinel vs first pass [0.0584]; arc last vs first round median -0.0021
- PASS T7 arc determinism: 65 timed cells, 0 with differing results between rounds / counting pass or recall implementations []
- PASS T7 HRNN determinism: recall of 549 timed cells (passes, sentinel) differs between passes or from the counting pass in 0 cells []; counting pass compared in 0 cells, 549 more counted on the other 
- PASS T8 per-ndc: ns per distance computation (incl. search overhead): arc median 313, HRNN median 282, ratio 1.110; microbenchmark lifted/plain hot 1.009 cold 1.013 (lifted 260.2 ns, plain 256.8 ns co
- PASS T9 timer: timer pair 52.9 ns = 0.00054 of the fastest mean query (0.0984 ms)
- PASS T11 node load: quiet check 0.00 busy CPUs after 1 tries; HRNN processes: foreign CPUs median -0.01 max 0.00; arc passes: median 0.01 p95 0.10 max 0.17
- FAILED: T6 drift
