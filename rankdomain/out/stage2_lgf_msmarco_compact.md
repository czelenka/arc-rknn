# Stage-1 readout lgf_msmarco (msmarco_holdout; n = 999,000, d = 1024, test queries 500; W = 64, k_pd = 100, k_ref [100], HRNN K [256, 10], served below 500)

HRNN ms: median over the passes of a cell, warm-up cell of every pass dropped; HRNN reference per (k, target): the smallest served K >= 256 that reaches the target, else the plain K = 500 file. Arc: compact tier only (the job's TIER), fastest timed cell reaching the target (3 rounds, best round per query, mean). ratio = HRNN ms / arc ms (best cells); [interp] = at equal recall on the two Pareto fronts. ndc = distance computations per query on the test half.

## Builds and memory (structure bytes per point beyond the raw vectors)

| index | build s (32 thr) | graph tier B/pt (block incl. code) | compact lists sl_k100 W64 | compact tier total | code in block B | packed code B/pt |
|---|---|---|---|---|---|---|
| arc k_ref 100 (M 16, efC 200) | 140 | 234.5 | 231.4 | 465.9 | 78 | c2m48 30.4 |

| K | build s | build RSS GB | plain file B/pt | plain formula 144+12K | served measured B/pt (compacted block + float32 kdist) | served incl. RkNN graph B/pt | served formula 140+8K | Table 5 140+4K | timed RSS B/pt - 4d |
|---|---|---|---|---|---|---|---|---|---|
| 256 | 513 | 12.2 | 3233 | 3216 | 1164 | 2196 | 2188 | 1164 | 2306 |
| 10 | - | - | 281 | 264 | 180 | 228 | 220 | 180 | 338 |

Served measured = `[compactForServing] elem_size` after compaction minus 4d, plus the `kdist_matrix` bytes per point (from `hrnn_time_K<K>.log`); the kdist matrix is float32 x K, so that column equals the Table 5 convention 140 + 4K. It leaves out the RkNN graph (CSR of n K_knng entries, 4 B each, plus 8 B offsets per point), which compactForServing keeps and every query reads; 'served incl. RkNN graph' adds it (AG-V_p25 N4, 2026-10-12) and equals the J2 1.3 served formula 140 + 8K plus 8.

## Speed per k and target: HRNN reference and the compact tier per k_ref

### k = 10 (truth 4,864 members over 500 queries, mean 9.7)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef10 th10 m5 | 0.094 | 388 | 0.9173 | 0.102 (377) r 0.9653 | 0.93 [0.93] |
| 0.95 | K256 ef10 th20 m5 | 0.101 | 411 | 0.9569 | 0.102 (377) r 0.9653 | 0.99 [0.96] |
| 0.98 | K256 ef10 th100 m3 | 0.143 | 554 | 0.9802 | 0.112 (406) r 0.9813 | 1.28 [1.28] |
| 0.99 | K256 ef20 th50 m10 | 0.188 | 715 | 0.9901 | 0.337 (1090) r 0.9921 | 0.56 [0.76] |
| 0.995 | K256 ef50 th50 m10 | 0.302 | 1144 | 0.9952 | none reaches | - [-] |

### k = 50 (truth 24,760 members over 500 queries, mean 49.5)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef10 th100 m3 | 0.145 | 554 | 0.9316 | 0.121 (434) r 0.9212 | 1.19 [1.19] |
| 0.95 | K256 ef10 th200 m3 | 0.202 | 748 | 0.9655 | 0.179 (609) r 0.9559 | 1.13 [0.99] |
| 0.98 | K256 ef20 th256 m3 | 0.273 | 998 | 0.9807 | 0.434 (1397) r 0.9936 | 0.63 [0.80] |
| 0.99 | K256 ef50 th200 m10 | 0.485 | 1731 | 0.9908 | 0.434 (1397) r 0.9936 | 1.12 [1.13] |
| 0.995 | K256 ef50 th256 m20 | 0.795 | 2690 | 0.9962 | 0.693 (2195) r 0.9976 | 1.15 [1.39] |

### k = 100 (truth 49,568 members over 500 queries, mean 99.1)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef10 th200 m3 | 0.206 | 748 | 0.9282 | 0.260 (862) r 0.9158 | 0.79 [0.85] |
| 0.95 | K256 ef20 th256 m3 | 0.276 | 998 | 0.9541 | 0.421 (1353) r 0.9625 | 0.66 [0.70] |
| 0.98 | K256 ef50 th200 m20 | 0.691 | 2341 | 0.9840 | 0.647 (2057) r 0.9852 | 1.07 [0.96] |
| 0.99 | K256 ef20 th256 m30 | 0.969 | 3105 | 0.9901 | 0.972 (3068) r 0.9933 | 1.00 [1.15] |
| 0.995 | K256 ef200 th256 m50 | 1.978 | 6635 | 0.9951 | 1.919 (5941) r 0.9971 | 1.03 [1.33] |

### k = 256 (truth 127,356 members over 500 queries, mean 254.7)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef20 th256 m10 | 0.445 | 1514 | 0.9123 | 0.844 (2561) r 0.9453 | 0.53 [0.59] |
| 0.95 | K256 ef10 th256 m30 | 0.956 | 3105 | 0.9600 | 1.231 (3701) r 0.9760 | 0.78 [0.92] |
| 0.98 | K256 ef100 th256 m100 | 2.519 | 8040 | 0.9866 | 1.740 (5206) r 0.9869 | 1.45 [1.53] |
| 0.99 | K256 ef20 th256 m150 | 3.465 | 10950 | 0.9907 | 2.444 (7274) r 0.9924 | 1.42 [1.57] |
| 0.995 | none reaches | - | - | - | 4.398 (12930) r 0.9958 | - [-] |

## DP-6 cells (k in {10, 50, 100, 256} x targets 0.9, 0.95, 0.98, 0.99): compact tier at least as fast as the HRNN reference

| k_ref | cells decided | arc at least as fast (best cell) | same [interp] | HRNN does not reach | arc does not reach | min ratio | median ratio | max ratio | information: vs HRNN's fastest over every K incl. plain 500 |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 16 | 7 (44 %) | 6 (38 %) | 0 | 0 | 0.53 | 1.00 | 1.45 | 7 (44 %), median 1.00 |

## DP-3: compact-tier time per k_ref relative to the best k_ref at the cell (k in {10, 50, 100, 256} x targets 0.95, 0.99)

| k_ref | k10 t0.95 | k10 t0.99 | k50 t0.95 | k50 t0.99 | k100 t0.95 | k100 t0.99 | k256 t0.95 | k256 t0.99 | worst |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

## Precision, F1 and per-query quantiles (best k_ref per cell; arc from `_pqc.bin` of the timed run, HRNN from its median pass)

### k = 10

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9653 | 0.9173 | 0.999 | 1.000 | 0.986 | 0.962 | 0.998 | 1.000 | 0.000 | 0.857 | 0.923 | 1.000 | 0.876 | 0.923 | 1.000 | 1.000 | 0.000 | 0.636 | 1.000 | 336/42/0 | 0.098/0.187 | 0.092/0.151 |
| 0.95 | 100 | 0.9653 | 0.9569 | 0.999 | 1.000 | 0.986 | 0.984 | 0.998 | 1.000 | 0.000 | 0.857 | 0.923 | 1.000 | 0.876 | 0.923 | 1.000 | 1.000 | 0.000 | 0.727 | 1.000 | 336/42/0 | 0.098/0.187 | 0.099/0.164 |
| 0.98 | 100 | 0.9813 | 0.9802 | 0.999 | 1.000 | 0.991 | 0.992 | 0.998 | 1.000 | 0.500 | 0.889 | 1.000 | 1.000 | 0.906 | 0.923 | 1.000 | 1.000 | 0.000 | 1.000 | 1.000 | 336/42/29 | 0.108/0.195 | 0.137/0.259 |
| 0.99 | 100 | 0.9921 | 0.9901 | 0.999 | 1.000 | 0.996 | 0.996 | 0.998 | 1.000 | 0.800 | 1.000 | 1.000 | 1.000 | 0.952 | 0.923 | 1.000 | 1.000 | 0.538 | 1.000 | 1.000 | 388/66/636 | 0.327/0.624 | 0.183/0.298 |

### k = 50

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9212 | 0.9316 | 0.998 | 1.000 | 0.940 | 0.969 | 0.997 | 0.999 | 0.480 | 0.736 | 0.800 | 0.957 | 0.305 | 0.950 | 0.976 | 1.000 | 0.059 | 0.700 | 0.977 | 336/74/24 | 0.114/0.265 | 0.138/0.271 |
| 0.95 | 100 | 0.9559 | 0.9655 | 0.997 | 0.999 | 0.973 | 0.987 | 0.997 | 0.999 | 0.617 | 0.849 | 0.889 | 0.976 | 0.417 | 0.952 | 0.976 | 1.000 | 0.105 | 0.850 | 0.974 | 388/36/186 | 0.159/0.463 | 0.187/0.433 |
| 0.98 | 100 | 0.9936 | 0.9807 | 0.997 | 0.999 | 0.995 | 0.992 | 0.997 | 0.999 | 0.920 | 0.958 | 0.975 | 1.000 | 0.794 | 0.947 | 0.976 | 1.000 | 0.643 | 0.900 | 0.974 | 443/58/896 | 0.380/1.149 | 0.256/0.569 |
| 0.99 | 100 | 0.9936 | 0.9908 | 0.997 | 0.999 | 0.995 | 0.995 | 0.997 | 0.999 | 0.920 | 0.958 | 0.975 | 1.000 | 0.794 | 0.947 | 0.976 | 1.000 | 0.843 | 0.943 | 0.974 | 443/58/896 | 0.380/1.149 | 0.453/0.941 |
| 0.995 | 100 | 0.9976 | 0.9962 | 0.997 | 0.999 | 0.997 | 0.998 | 0.997 | 0.999 | 0.955 | 0.979 | 1.000 | 1.000 | 0.906 | 0.947 | 0.976 | 1.000 | 0.920 | 0.972 | 0.974 | 546/49/1600 | 0.640/1.529 | 0.743/1.875 |

### k = 100

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9158 | 0.9282 | 0.995 | 0.999 | 0.954 | 0.967 | 0.994 | 0.999 | 0.558 | 0.755 | 0.818 | 0.942 | 0.124 | 0.955 | 0.976 | 1.000 | 0.039 | 0.731 | 0.980 | 388/66/408 | 0.209/0.841 | 0.191/0.438 |
| 0.95 | 100 | 0.9625 | 0.9541 | 0.994 | 0.999 | 0.980 | 0.979 | 0.994 | 0.999 | 0.800 | 0.867 | 0.911 | 0.978 | 0.228 | 0.953 | 0.976 | 1.000 | 0.613 | 0.788 | 0.979 | 546/49/757 | 0.364/1.046 | 0.258/0.595 |
| 0.98 | 100 | 0.9852 | 0.9840 | 0.994 | 0.999 | 0.990 | 0.993 | 0.994 | 0.999 | 0.886 | 0.941 | 0.962 | 0.993 | 0.432 | 0.953 | 0.975 | 1.000 | 0.833 | 0.929 | 0.971 | 546/49/1461 | 0.595/1.604 | 0.647/1.588 |
| 0.99 | 100 | 0.9933 | 0.9901 | 0.993 | 0.999 | 0.993 | 0.996 | 0.994 | 0.999 | 0.942 | 0.969 | 0.978 | 1.000 | 0.626 | 0.953 | 0.976 | 1.000 | 0.885 | 0.947 | 0.970 | 443/58/2567 | 0.874/2.106 | 0.901/2.415 |
| 0.995 | 100 | 0.9971 | 0.9951 | 0.993 | 0.999 | 0.995 | 0.998 | 0.994 | 0.999 | 0.962 | 0.984 | 0.989 | 1.000 | 0.784 | 0.953 | 0.976 | 1.000 | 0.923 | 0.971 | 0.971 | 443/58/5440 | 1.815/3.717 | 1.894/3.653 |

### k = 256

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9453 | 0.9123 | 0.995 | 0.997 | 0.973 | 0.955 | 0.995 | 0.996 | 0.640 | 0.832 | 0.893 | 0.961 | 0.024 | 0.971 | 0.984 | 0.996 | 0.621 | 0.728 | 0.966 | 546/49/1966 | 0.775/2.137 | 0.401/1.063 |
| 0.95 | 100 | 0.9760 | 0.9600 | 0.995 | 0.997 | 0.986 | 0.981 | 0.994 | 0.996 | 0.907 | 0.935 | 0.949 | 0.981 | 0.104 | 0.971 | 0.983 | 0.996 | 0.720 | 0.855 | 0.971 | 336/42/3323 | 1.139/3.161 | 0.890/2.399 |
| 0.98 | 100 | 0.9869 | 0.9866 | 0.994 | 0.996 | 0.991 | 0.993 | 0.994 | 0.996 | 0.923 | 0.961 | 0.972 | 0.991 | 0.176 | 0.972 | 0.984 | 0.995 | 0.849 | 0.944 | 0.972 | 336/53/4817 | 1.605/3.920 | 2.433/4.746 |
| 0.99 | 100 | 0.9924 | 0.9907 | 0.994 | 0.996 | 0.994 | 0.995 | 0.994 | 0.996 | 0.949 | 0.976 | 0.983 | 0.994 | 0.294 | 0.972 | 0.983 | 0.995 | 0.882 | 0.965 | 0.972 | 336/42/6896 | 2.303/5.100 | 3.409/6.158 |
| 0.995 | 100 | 0.9958 | - | 0.994 | - | 0.995 | - | 0.994 | - | 0.973 | 0.986 | 0.989 | 0.997 | 0.452 | 0.972 | 0.982 | 0.995 | - | - | - | 336/42/12553 | 4.166/8.669 | -/- |

## Counting pass on the tuning half: fewest distance computations of a compact cell reaching the target, per k_ref (P1.3 confirmation of DP-4; simulator values in K_stage0 9b)

| target | k_ref | k8 | k10 | k16 | k32 | k50 | k100 | k150 | k200 | k256 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.95 | 100 | 378 | 378 | 378 | 463 | 599 | 1389 | 1857 | 2272 | 3877 |
| 0.99 | 100 | 464 | 1105 | 643 | 1152 | 1433 | 3117 | 4901 | 5651 | 7544 |

EN-6 (HRNN): rank of the fastest timed cell among the timed cells reaching the target, ordered by the counting-pass ndc (1 = fewest); per (k, target) at the reference K:

| k | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| 10 | 1/41 (K256) | 1/38 (K256) | 1/29 (K256) | 1/21 (K256) | 1/5 (K256) |
| 50 | 1/45 (K256) | 1/38 (K256) | 1/29 (K256) | 1/18 (K256) | 1/9 (K256) |
| 100 | 1/48 (K256) | 1/43 (K256) | 3/29 (K256) | 1/21 (K256) | 1/10 (K256) |
| 256 | 1/34 (K256) | 1/27 (K256) | 1/17 (K256) | 1/11 (K256) | - |

## HRNN at every K (served below 500): fastest cell reaching the target, ms (ndc); '-' = not reached or k > K

### k = 10

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.094 (388) | 0.101 (411) | 0.143 (554) | 0.188 (715) | 0.302 (1144) |
| K 10 served | 0.096 (392) | 0.154 (594) | 0.308 (1151) | 0.549 (2011) | 1.638 (5741) |

### k = 50

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.145 (554) | 0.202 (748) | 0.273 (998) | 0.485 (1731) | 0.795 (2690) |
| K 10 served | - | - | - | - | - |

### k = 100

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.206 (748) | 0.276 (998) | 0.691 (2341) | 0.969 (3105) | 1.978 (6635) |
| K 10 served | - | - | - | - | - |

### k = 256

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.445 (1514) | 0.956 (3105) | 2.519 (8040) | 3.465 (10950) | - |
| K 10 served | - | - | - | - | - |

## check_timing.py

- PASS T1 inputs: query data/hrnn/msmarco_holdout/query_test.fbin (HRNN ['data/hrnn/msmarco_holdout/query_test.fbin']); truth per k: k=10 total 4864 nq 500, k=50 total 24760 nq 500, k=100 total 49568 nq
- PASS T2 node: host {'node26'}; scaling_governor ['performance']; boost ['1']; enabled ['[always] madvise never']; defrag ['always defer defer+madvise [madvise] never']; numa_balancing ['1']; load at sta
- PASS T3 placement: node-0 share HRNN min 1.000, arc min 1.000; huge pages HRNN min 0.985, arc min 0.987; arc pinned True; HRNN physcpubind 0 True
- PASS T4 repeat: HRNN pass spread median 0.0028 p95 0.0096 (202 cells); arc round spread median 0.0006 p95 0.0049 (65 cells); round 0 above the best later round: median +0.0057
- PASS T5 warm-up: HRNN first blocks: m values [] (1 = discarded warm-up); arc fastest round histogram {1: 35, 2: 30}
- FAIL T6 drift: HRNN sentinel vs first pass [0.0355]; arc last vs first round median -0.0050
- PASS T7 arc determinism: 65 timed cells, 0 with differing results between rounds / counting pass or recall implementations []
- PASS T7 HRNN determinism: recall of 202 timed cells (passes, sentinel) differs between passes or from the counting pass in 0 cells []; counting pass compared in 0 cells, 202 more counted on the other 
- PASS T8 per-ndc: ns per distance computation (incl. search overhead): arc median 314, HRNN median 281, ratio 1.117; microbenchmark lifted/plain hot 1.009 cold 1.047 (lifted 280.9 ns, plain 268.2 ns co
- PASS T9 timer: timer pair 53.4 ns = 0.00053 of the fastest mean query (0.1017 ms)
- PASS T11 node load: quiet check 0.01 busy CPUs after 1 tries; HRNN processes: foreign CPUs median 0.00 max 0.06; arc passes: median 0.00 p95 0.11 max 0.23
- FAILED: T6 drift
