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
| 0.9 | K256 ef10 th10 m5 | 0.093 | 388 | 0.9173 | 0.150 (554) r 0.9365 | 0.62 [0.62] |
| 0.95 | K256 ef10 th20 m5 | 0.100 | 411 | 0.9569 | 0.220 (804) r 0.9860 | 0.45 [0.57] |
| 0.98 | K256 ef10 th100 m3 | 0.142 | 554 | 0.9802 | 0.220 (804) r 0.9860 | 0.65 [0.67] |
| 0.99 | K256 ef20 th50 m10 | 0.187 | 715 | 0.9901 | 0.343 (1226) r 0.9907 | 0.54 [0.58] |
| 0.995 | K256 ef50 th50 m10 | 0.300 | 1144 | 0.9952 | none reaches | - [-] |

### k = 50 (truth 24,760 members over 500 queries, mean 49.5)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef10 th100 m3 | 0.144 | 554 | 0.9316 | 0.270 (961) r 0.9278 | 0.53 [0.53] |
| 0.95 | K256 ef10 th200 m3 | 0.202 | 748 | 0.9655 | 0.379 (1335) r 0.9761 | 0.53 [0.54] |
| 0.98 | K256 ef20 th256 m3 | 0.272 | 998 | 0.9807 | 0.551 (1905) r 0.9889 | 0.49 [0.62] |
| 0.99 | K256 ef50 th200 m10 | 0.483 | 1731 | 0.9908 | 0.693 (2380) r 0.9918 | 0.70 [0.76] |
| 0.995 | K256 ef50 th256 m20 | 0.795 | 2690 | 0.9962 | 1.091 (3700) r 0.9955 | 0.73 [0.68] |

### k = 100 (truth 49,568 members over 500 queries, mean 99.1)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef10 th200 m3 | 0.204 | 748 | 0.9282 | 0.409 (1411) r 0.9139 | 0.50 [0.50] |
| 0.95 | K256 ef20 th256 m3 | 0.274 | 998 | 0.9541 | 0.559 (1913) r 0.9687 | 0.49 [0.51] |
| 0.98 | K256 ef50 th200 m20 | 0.685 | 2341 | 0.9840 | 0.782 (2651) r 0.9818 | 0.88 [0.75] |
| 0.99 | K256 ef10 th256 m30 | 0.960 | 3105 | 0.9901 | 1.428 (4790) r 0.9915 | 0.67 [0.79] |
| 0.995 | K256 ef200 th256 m50 | 1.964 | 6635 | 0.9951 | 2.203 (7318) r 0.9956 | 0.89 [0.88] |

### k = 256 (truth 127,356 members over 500 queries, mean 254.7)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef20 th256 m10 | 0.442 | 1514 | 0.9123 | 0.816 (2424) r 0.9148 | 0.54 [0.54] |
| 0.95 | K256 ef20 th256 m30 | 0.950 | 3105 | 0.9600 | 1.131 (3329) r 0.9579 | 0.84 [0.75] |
| 0.98 | K256 ef20 th256 m100 | 2.507 | 8040 | 0.9866 | 1.844 (5356) r 0.9823 | 1.36 [1.25] |
| 0.99 | K256 ef100 th256 m150 | 3.448 | 10950 | 0.9907 | 3.627 (10348) r 0.9935 | 0.95 [1.16] |
| 0.995 | none reaches | - | - | - | none reaches | - [-] |

## DP-6 cells (k in {10, 50, 100, 256} x targets 0.9, 0.95, 0.98, 0.99): compact tier at least as fast as the HRNN reference

| k_ref | cells decided | arc at least as fast (best cell) | same [interp] | HRNN does not reach | arc does not reach | min ratio | median ratio | max ratio | information: vs HRNN's fastest over every K incl. plain 500 |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 16 | 1 (6 %) | 2 (12 %) | 0 | 0 | 0.45 | 0.58 | 1.36 | 1 (6 %), median 0.58 |

## DP-3: compact-tier time per k_ref relative to the best k_ref at the cell (k in {10, 50, 100, 256} x targets 0.95, 0.99)

| k_ref | k10 t0.95 | k10 t0.99 | k50 t0.95 | k50 t0.99 | k100 t0.95 | k100 t0.99 | k256 t0.95 | k256 t0.99 | worst |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

## Precision, F1 and per-query quantiles (best k_ref per cell; arc from `_pqc.bin` of the timed run, HRNN from its median pass)

### k = 10

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9365 | 0.9173 | 0.998 | 1.000 | 0.970 | 0.962 | 0.998 | 1.000 | 0.000 | 0.333 | 0.875 | 1.000 | 0.846 | 0.923 | 1.000 | 1.000 | 0.000 | 0.636 | 1.000 | 0/0/0 | 0.145/0.262 | 0.092/0.149 |
| 0.95 | 100 | 0.9860 | 0.9569 | 0.999 | 1.000 | 0.993 | 0.984 | 0.998 | 1.000 | 0.667 | 0.917 | 1.000 | 1.000 | 0.930 | 0.923 | 1.000 | 1.000 | 0.000 | 0.727 | 1.000 | 0/0/0 | 0.214/0.426 | 0.098/0.164 |
| 0.98 | 100 | 0.9860 | 0.9802 | 0.999 | 1.000 | 0.993 | 0.992 | 0.998 | 1.000 | 0.667 | 0.917 | 1.000 | 1.000 | 0.930 | 0.923 | 1.000 | 1.000 | 0.000 | 1.000 | 1.000 | 0/0/0 | 0.214/0.426 | 0.136/0.250 |
| 0.99 | 100 | 0.9907 | 0.9901 | 0.999 | 1.000 | 0.994 | 0.996 | 0.998 | 1.000 | 0.800 | 0.929 | 1.000 | 1.000 | 0.942 | 0.923 | 1.000 | 1.000 | 0.538 | 1.000 | 1.000 | 0/0/0 | 0.342/0.559 | 0.181/0.295 |

### k = 50

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9278 | 0.9316 | 0.997 | 1.000 | 0.968 | 0.969 | 0.997 | 0.999 | 0.000 | 0.789 | 0.895 | 0.974 | 0.375 | 0.955 | 0.976 | 1.000 | 0.059 | 0.700 | 0.977 | 0/0/0 | 0.253/0.570 | 0.137/0.255 |
| 0.95 | 100 | 0.9761 | 0.9655 | 0.997 | 0.999 | 0.988 | 0.987 | 0.997 | 0.999 | 0.778 | 0.913 | 0.941 | 1.000 | 0.571 | 0.947 | 0.975 | 1.000 | 0.105 | 0.850 | 0.974 | 0/0/0 | 0.352/0.786 | 0.187/0.428 |
| 0.98 | 100 | 0.9889 | 0.9807 | 0.997 | 0.999 | 0.994 | 0.992 | 0.997 | 0.999 | 0.900 | 0.943 | 0.966 | 1.000 | 0.747 | 0.947 | 0.976 | 1.000 | 0.643 | 0.900 | 0.974 | 0/0/0 | 0.507/1.214 | 0.256/0.568 |
| 0.99 | 100 | 0.9918 | 0.9908 | 0.997 | 0.999 | 0.995 | 0.995 | 0.997 | 0.999 | 0.900 | 0.962 | 0.975 | 1.000 | 0.802 | 0.952 | 0.976 | 1.000 | 0.843 | 0.943 | 0.974 | 0/0/0 | 0.642/1.352 | 0.453/0.950 |
| 0.995 | 100 | 0.9955 | 0.9962 | 0.997 | 0.999 | 0.997 | 0.998 | 0.997 | 0.999 | 0.944 | 0.978 | 0.995 | 1.000 | 0.900 | 0.952 | 0.976 | 1.000 | 0.920 | 0.972 | 0.974 | 0/0/0 | 1.022/2.077 | 0.744/1.875 |

### k = 100

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9139 | 0.9282 | 0.994 | 0.999 | 0.963 | 0.967 | 0.992 | 0.999 | 0.000 | 0.784 | 0.872 | 0.960 | 0.130 | 0.952 | 0.977 | 1.000 | 0.039 | 0.731 | 0.980 | 0/0/0 | 0.383/0.958 | 0.189/0.442 |
| 0.95 | 100 | 0.9687 | 0.9541 | 0.994 | 0.999 | 0.982 | 0.979 | 0.992 | 0.999 | 0.802 | 0.903 | 0.924 | 0.980 | 0.260 | 0.941 | 0.975 | 1.000 | 0.613 | 0.788 | 0.979 | 0/0/0 | 0.532/1.150 | 0.255/0.576 |
| 0.98 | 100 | 0.9818 | 0.9840 | 0.993 | 0.999 | 0.988 | 0.993 | 0.992 | 0.999 | 0.857 | 0.936 | 0.957 | 0.992 | 0.422 | 0.941 | 0.975 | 1.000 | 0.833 | 0.929 | 0.971 | 0/0/0 | 0.738/1.592 | 0.641/1.577 |
| 0.99 | 100 | 0.9915 | 0.9901 | 0.993 | 0.999 | 0.993 | 0.996 | 0.992 | 0.999 | 0.935 | 0.970 | 0.979 | 1.000 | 0.620 | 0.941 | 0.975 | 1.000 | 0.885 | 0.947 | 0.970 | 0/0/0 | 1.350/2.878 | 0.894/2.400 |
| 0.995 | 100 | 0.9956 | 0.9951 | 0.993 | 0.999 | 0.995 | 0.998 | 0.993 | 0.999 | 0.944 | 0.976 | 0.985 | 1.000 | 0.726 | 0.953 | 0.976 | 1.000 | 0.923 | 0.971 | 0.971 | 0/0/0 | 2.075/4.041 | 1.882/3.660 |

### k = 256

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9148 | 0.9123 | 0.995 | 0.997 | 0.961 | 0.955 | 0.995 | 0.996 | 0.000 | 0.811 | 0.869 | 0.942 | 0.010 | 0.970 | 0.984 | 0.996 | 0.621 | 0.728 | 0.966 | 0/0/0 | 0.759/1.898 | 0.400/1.059 |
| 0.95 | 100 | 0.9579 | 0.9600 | 0.995 | 0.997 | 0.979 | 0.981 | 0.994 | 0.996 | 0.811 | 0.901 | 0.925 | 0.971 | 0.036 | 0.971 | 0.984 | 0.996 | 0.720 | 0.855 | 0.971 | 0/0/0 | 1.058/2.377 | 0.882/2.387 |
| 0.98 | 100 | 0.9823 | 0.9866 | 0.994 | 0.996 | 0.989 | 0.993 | 0.994 | 0.996 | 0.918 | 0.952 | 0.964 | 0.988 | 0.152 | 0.971 | 0.982 | 0.995 | 0.849 | 0.944 | 0.972 | 0/0/0 | 1.751/4.071 | 2.429/4.716 |
| 0.99 | 100 | 0.9935 | 0.9907 | 0.994 | 0.996 | 0.994 | 0.995 | 0.994 | 0.996 | 0.961 | 0.978 | 0.986 | 0.995 | 0.340 | 0.972 | 0.982 | 0.995 | 0.882 | 0.965 | 0.972 | 0/0/0 | 3.506/7.225 | 3.403/6.154 |

## Counting pass on the tuning half: fewest distance computations of a compact cell reaching the target, per k_ref (P1.3 confirmation of DP-4; simulator values in K_stage0 9b)

| target | k_ref | k8 | k10 | k16 | k32 | k50 | k100 | k150 | k200 | k256 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.95 | 100 | 779 | 808 | 892 | 1123 | 1372 | 1948 | 2446 | 2913 | 3398 |
| 0.99 | 100 | 1206 | - | 1751 | 2109 | 2428 | 4775 | 5809 | 7801 | 10699 |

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
