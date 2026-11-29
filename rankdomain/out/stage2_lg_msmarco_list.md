# Stage-1 readout lg_msmarco (msmarco_holdout; n = 999,000, d = 1024, test queries 500; W = 64, k_pd = 100, k_ref [100], HRNN K [256, 10], served below 500)

HRNN ms: median over the passes of a cell, warm-up cell of every pass dropped; HRNN reference per (k, target): the smallest served K >= 256 that reaches the target, else the plain K = 500 file. Arc: compact tier only (the job's TIER), fastest timed cell reaching the target (3 rounds, best round per query, mean). ratio = HRNN ms / arc ms (best cells); [interp] = at equal recall on the two Pareto fronts. ndc = distance computations per query on the test half.

## Builds and memory (structure bytes per point beyond the raw vectors)

| index | build s (32 thr) | graph tier B/pt (block incl. code) | compact lists sl_k100 W64 | compact tier total | code in block B | packed code B/pt |
|---|---|---|---|---|---|---|
| arc k_ref 100 (M 16, efC 200) | 140 | 234.5 | - | - | 78 | c2m48 30.4 |

| K | build s | build RSS GB | plain file B/pt | plain formula 144+12K | served measured B/pt (compacted block + float32 kdist) | served incl. RkNN graph B/pt | served formula 140+8K | Table 5 140+4K | timed RSS B/pt - 4d |
|---|---|---|---|---|---|---|---|---|---|
| 256 | 513 | 12.2 | 3233 | 3216 | 1164 | 2196 | 2188 | 1164 | 2306 |
| 10 | 368 | 8.4 | 281 | 264 | 180 | 228 | 220 | 180 | 338 |

Served measured = `[compactForServing] elem_size` after compaction minus 4d, plus the `kdist_matrix` bytes per point (from `hrnn_time_K<K>.log`); the kdist matrix is float32 x K, so that column equals the Table 5 convention 140 + 4K. It leaves out the RkNN graph (CSR of n K_knng entries, 4 B each, plus 8 B offsets per point), which compactForServing keeps and every query reads; 'served incl. RkNN graph' adds it (AG-V_p25 N4, 2026-10-12) and equals the J2 1.3 served formula 140 + 8K plus 8.

## Speed per k and target: HRNN reference and the compact tier per k_ref

### k = 10 (truth 4,864 members over 500 queries, mean 9.7)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef10 th10 m5 | 0.093 | 388 | 0.9173 | 0.117 (446) r 0.9714 | 0.80 [0.80] |
| 0.95 | K256 ef10 th20 m5 | 0.100 | 411 | 0.9569 | 0.117 (446) r 0.9714 | 0.86 [0.83] |
| 0.98 | K256 ef10 th100 m3 | 0.142 | 554 | 0.9802 | 0.126 (471) r 0.9882 | 1.12 [1.14] |
| 0.99 | K256 ef20 th50 m10 | 0.187 | 715 | 0.9901 | 0.243 (861) r 0.9920 | 0.77 [0.91] |
| 0.995 | K256 ef50 th50 m10 | 0.300 | 1144 | 0.9952 | none reaches | - [-] |

### k = 50 (truth 24,760 members over 500 queries, mean 49.5)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef10 th100 m3 | 0.144 | 554 | 0.9316 | 0.115 (446) r 0.9273 | 1.25 [1.25] |
| 0.95 | K256 ef10 th200 m3 | 0.202 | 748 | 0.9655 | 0.133 (491) r 0.9543 | 1.52 [1.33] |
| 0.98 | K256 ef20 th256 m3 | 0.272 | 998 | 0.9807 | 0.177 (650) r 0.9841 | 1.54 [1.55] |
| 0.99 | K256 ef50 th200 m10 | 0.483 | 1731 | 0.9908 | 0.247 (873) r 0.9920 | 1.95 [1.88] |
| 0.995 | K256 ef50 th256 m20 | 0.795 | 2690 | 0.9962 | 0.365 (1255) r 0.9973 | 2.18 [2.24] |

### k = 100 (truth 49,568 members over 500 queries, mean 99.1)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef10 th200 m3 | 0.204 | 748 | 0.9282 | 0.146 (546) r 0.9142 | 1.40 [1.40] |
| 0.95 | K256 ef20 th256 m3 | 0.274 | 998 | 0.9541 | 0.184 (662) r 0.9538 | 1.48 [1.44] |
| 0.98 | K256 ef50 th200 m20 | 0.685 | 2341 | 0.9840 | 0.321 (1105) r 0.9827 | 2.14 [1.82] |
| 0.99 | K256 ef10 th256 m30 | 0.960 | 3105 | 0.9901 | 0.757 (2501) r 0.9956 | 1.27 [1.67] |
| 0.995 | K256 ef200 th256 m50 | 1.964 | 6635 | 0.9951 | 0.757 (2501) r 0.9956 | 2.59 [2.50] |

### k = 256 (truth 127,356 members over 500 queries, mean 254.7)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef20 th256 m10 | 0.442 | 1514 | 0.9123 | 0.360 (1117) r 0.9132 | 1.23 [1.36] |
| 0.95 | K256 ef20 th256 m30 | 0.950 | 3105 | 0.9600 | 0.594 (1823) r 0.9529 | 1.60 [1.40] |
| 0.98 | K256 ef20 th256 m100 | 2.507 | 8040 | 0.9866 | 1.616 (4611) r 0.9893 | 1.55 [1.61] |
| 0.99 | K256 ef100 th256 m150 | 3.448 | 10950 | 0.9907 | 2.020 (5757) r 0.9920 | 1.71 [1.95] |
| 0.995 | none reaches | - | - | - | 4.593 (13620) r 0.9962 | - [-] |

## DP-6 cells (k in {10, 50, 100, 256} x targets 0.9, 0.95, 0.98, 0.99): compact tier at least as fast as the HRNN reference

| k_ref | cells decided | arc at least as fast (best cell) | same [interp] | HRNN does not reach | arc does not reach | min ratio | median ratio | max ratio | information: vs HRNN's fastest over every K incl. plain 500 |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 16 | 13 (81 %) | 13 (81 %) | 0 | 0 | 0.77 | 1.44 | 2.14 | 13 (81 %), median 1.44 |

## DP-3: compact-tier time per k_ref relative to the best k_ref at the cell (k in {10, 50, 100, 256} x targets 0.95, 0.99)

| k_ref | k10 t0.95 | k10 t0.99 | k50 t0.95 | k50 t0.99 | k100 t0.95 | k100 t0.99 | k256 t0.95 | k256 t0.99 | worst |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

## Precision, F1 and per-query quantiles (best k_ref per cell; arc from `_pqc.bin` of the timed run, HRNN from its median pass)

### k = 10

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9714 | 0.9173 | 0.999 | 1.000 | 0.989 | 0.962 | 0.998 | 1.000 | 0.125 | 0.875 | 1.000 | 1.000 | 0.904 | 0.923 | 1.000 | 1.000 | 0.000 | 0.636 | 1.000 | 336/111/0 | 0.114/0.184 | 0.092/0.149 |
| 0.95 | 100 | 0.9714 | 0.9569 | 0.999 | 1.000 | 0.989 | 0.984 | 0.998 | 1.000 | 0.125 | 0.875 | 1.000 | 1.000 | 0.904 | 0.923 | 1.000 | 1.000 | 0.000 | 0.727 | 1.000 | 336/111/0 | 0.114/0.184 | 0.098/0.164 |
| 0.98 | 100 | 0.9882 | 0.9802 | 0.999 | 1.000 | 0.994 | 0.992 | 0.998 | 1.000 | 0.667 | 0.923 | 1.000 | 1.000 | 0.932 | 0.923 | 1.000 | 1.000 | 0.000 | 1.000 | 1.000 | 336/111/24 | 0.121/0.224 | 0.136/0.250 |
| 0.99 | 100 | 0.9920 | 0.9901 | 0.999 | 1.000 | 0.996 | 0.996 | 0.998 | 1.000 | 0.786 | 1.000 | 1.000 | 1.000 | 0.954 | 0.923 | 1.000 | 1.000 | 0.538 | 1.000 | 1.000 | 336/358/167 | 0.232/0.443 | 0.181/0.295 |

### k = 50

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9273 | 0.9316 | 0.997 | 1.000 | 0.951 | 0.969 | 0.997 | 0.999 | 0.056 | 0.731 | 0.818 | 0.974 | 0.419 | 0.952 | 0.977 | 1.000 | 0.059 | 0.700 | 0.977 | 336/111/0 | 0.113/0.177 | 0.137/0.255 |
| 0.95 | 100 | 0.9543 | 0.9655 | 0.997 | 0.999 | 0.965 | 0.987 | 0.997 | 0.999 | 0.660 | 0.820 | 0.878 | 0.982 | 0.457 | 0.947 | 0.976 | 1.000 | 0.105 | 0.850 | 0.974 | 336/111/44 | 0.125/0.250 | 0.187/0.428 |
| 0.98 | 100 | 0.9841 | 0.9807 | 0.997 | 0.999 | 0.990 | 0.992 | 0.997 | 0.999 | 0.773 | 0.918 | 0.958 | 1.000 | 0.754 | 0.952 | 0.976 | 1.000 | 0.643 | 0.900 | 0.974 | 336/293/21 | 0.169/0.320 | 0.256/0.568 |
| 0.99 | 100 | 0.9920 | 0.9908 | 0.997 | 0.999 | 0.994 | 0.995 | 0.997 | 0.999 | 0.917 | 0.960 | 0.975 | 1.000 | 0.828 | 0.952 | 0.976 | 1.000 | 0.843 | 0.943 | 0.974 | 336/293/244 | 0.227/0.581 | 0.453/0.950 |
| 0.995 | 100 | 0.9973 | 0.9962 | 0.997 | 0.999 | 0.997 | 0.998 | 0.997 | 0.999 | 0.957 | 0.975 | 0.992 | 1.000 | 0.896 | 0.952 | 0.976 | 1.000 | 0.920 | 0.972 | 0.974 | 336/293/626 | 0.336/0.878 | 0.744/1.875 |

### k = 100

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9142 | 0.9282 | 0.994 | 0.999 | 0.946 | 0.967 | 0.994 | 0.999 | 0.033 | 0.682 | 0.788 | 0.961 | 0.258 | 0.958 | 0.977 | 1.000 | 0.039 | 0.731 | 0.980 | 336/210/0 | 0.147/0.231 | 0.189/0.442 |
| 0.95 | 100 | 0.9538 | 0.9541 | 0.994 | 0.999 | 0.973 | 0.979 | 0.994 | 0.999 | 0.538 | 0.821 | 0.875 | 0.981 | 0.334 | 0.958 | 0.977 | 1.000 | 0.613 | 0.788 | 0.979 | 336/293/33 | 0.175/0.348 | 0.255/0.576 |
| 0.98 | 100 | 0.9827 | 0.9840 | 0.993 | 0.999 | 0.987 | 0.993 | 0.994 | 0.999 | 0.846 | 0.923 | 0.952 | 0.996 | 0.498 | 0.958 | 0.976 | 1.000 | 0.833 | 0.929 | 0.971 | 388/481/235 | 0.290/0.816 | 0.641/1.577 |
| 0.99 | 100 | 0.9956 | 0.9901 | 0.993 | 0.999 | 0.994 | 0.996 | 0.994 | 0.999 | 0.957 | 0.977 | 0.985 | 1.000 | 0.704 | 0.953 | 0.975 | 1.000 | 0.885 | 0.947 | 0.970 | 443/457/1601 | 0.652/1.838 | 0.894/2.400 |
| 0.995 | 100 | 0.9956 | 0.9951 | 0.993 | 0.999 | 0.994 | 0.998 | 0.994 | 0.999 | 0.957 | 0.977 | 0.985 | 1.000 | 0.704 | 0.953 | 0.975 | 1.000 | 0.923 | 0.971 | 0.971 | 443/457/1601 | 0.652/1.838 | 1.882/3.660 |

### k = 256

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9132 | 0.9123 | 0.996 | 0.997 | 0.949 | 0.955 | 0.995 | 0.996 | 0.635 | 0.763 | 0.828 | 0.932 | 0.026 | 0.973 | 0.984 | 0.997 | 0.621 | 0.728 | 0.966 | 443/457/216 | 0.299/1.121 | 0.400/1.059 |
| 0.95 | 100 | 0.9529 | 0.9600 | 0.995 | 0.997 | 0.973 | 0.981 | 0.995 | 0.996 | 0.718 | 0.870 | 0.897 | 0.966 | 0.048 | 0.973 | 0.984 | 0.996 | 0.720 | 0.855 | 0.971 | 443/457/922 | 0.463/1.962 | 0.882/2.387 |
| 0.98 | 100 | 0.9893 | 0.9866 | 0.994 | 0.996 | 0.992 | 0.993 | 0.994 | 0.996 | 0.935 | 0.971 | 0.977 | 0.992 | 0.226 | 0.972 | 0.983 | 0.995 | 0.849 | 0.944 | 0.972 | 443/457/3711 | 1.509/3.699 | 2.429/4.716 |
| 0.99 | 100 | 0.9920 | 0.9907 | 0.994 | 0.996 | 0.993 | 0.995 | 0.994 | 0.996 | 0.946 | 0.976 | 0.982 | 0.994 | 0.282 | 0.972 | 0.983 | 0.995 | 0.882 | 0.965 | 0.972 | 388/481/4888 | 1.909/4.446 | 3.403/6.154 |
| 0.995 | 100 | 0.9962 | - | 0.994 | - | 0.995 | - | 0.994 | - | 0.976 | 0.987 | 0.990 | 0.998 | 0.472 | 0.972 | 0.982 | 0.995 | - | - | - | 546/426/12648 | 4.375/9.095 | -/- |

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
| 256 | 1/34 (K256) | 1/27 (K256) | 1/17 (K256) | 1/11 (K256) | - |

## HRNN at every K (served below 500): fastest cell reaching the target, ms (ndc); '-' = not reached or k > K

### k = 10

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.093 (388) | 0.100 (411) | 0.142 (554) | 0.187 (715) | 0.300 (1144) |
| K 10 served | 0.095 (392) | 0.153 (594) | 0.307 (1151) | 0.546 (2011) | 1.628 (5741) |

### k = 50

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.144 (554) | 0.202 (748) | 0.272 (998) | 0.483 (1731) | 0.795 (2690) |
| K 10 served | - | - | - | - | - |

### k = 100

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.204 (748) | 0.274 (998) | 0.685 (2341) | 0.960 (3105) | 1.964 (6635) |
| K 10 served | - | - | - | - | - |

### k = 256

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.442 (1514) | 0.950 (3105) | 2.507 (8040) | 3.448 (10950) | - |
| K 10 served | - | - | - | - | - |

## check_timing.py

- PASS T1 inputs: query data/hrnn/msmarco_holdout/query_test.fbin (HRNN ['data/hrnn/msmarco_holdout/query_test.fbin']); truth per k: k=10 total 4864 nq 500, k=50 total 24760 nq 500, k=100 total 49568 nq
- PASS T2 node: host {'node35'}; scaling_governor ['performance']; boost ['1']; enabled ['[always] madvise never']; defrag ['always defer defer+madvise [madvise] never']; numa_balancing ['1']; load at sta
- PASS T3 placement: node-0 share HRNN min 1.000, arc min 1.000; huge pages HRNN min 0.986, arc min 0.986; arc pinned True; HRNN physcpubind 0 True
- PASS T4 repeat: HRNN pass spread median 0.0026 p95 0.0082 (202 cells); arc round spread median 0.0018 p95 0.0067 (65 cells); round 0 above the best later round: median +0.0065
- PASS T5 warm-up: HRNN first blocks: m values [] (1 = discarded warm-up); arc fastest round histogram {0: 2, 1: 31, 2: 32}
- FAIL T6 drift: HRNN sentinel vs first pass [0.0508]; arc last vs first round median -0.0057
- PASS T7 arc determinism: 65 timed cells, 0 with differing results between rounds / counting pass or recall implementations []
- PASS T7 HRNN determinism: recall of 202 timed cells (passes, sentinel) differs between passes or from the counting pass in 0 cells []; counting pass compared in 0 cells, 202 more counted on the other 
- PASS T8 per-ndc: ns per distance computation (incl. search overhead): arc median 307, HRNN median 280, ratio 1.095; microbenchmark lifted/plain hot 1.011 cold 1.017 (lifted 260.7 ns, plain 256.4 ns co
- PASS T9 timer: timer pair 53.3 ns = 0.00055 of the fastest mean query (0.0974 ms)
- PASS T11 node load: quiet check 0.00 busy CPUs after 1 tries; HRNN processes: foreign CPUs median 0.01 max 0.08; arc passes: median 0.00 p95 0.10 max 0.22
- FAILED: T6 drift
