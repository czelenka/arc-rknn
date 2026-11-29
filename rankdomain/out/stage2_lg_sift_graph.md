# Stage-1 readout lg_sift (sift-128-euclidean; n = 1,000,000, d = 128, test queries 5000; W = 64, k_pd = 100, k_ref [100], HRNN K [256, 10], served below 500)

HRNN ms: median over the passes of a cell, warm-up cell of every pass dropped; HRNN reference per (k, target): the smallest served K >= 256 that reaches the target, else the plain K = 500 file. Arc: compact tier only (the job's TIER), fastest timed cell reaching the target (3 rounds, best round per query, mean). ratio = HRNN ms / arc ms (best cells); [interp] = at equal recall on the two Pareto fronts. ndc = distance computations per query on the test half.

## Builds and memory (structure bytes per point beyond the raw vectors)

| index | build s (32 thr) | graph tier B/pt (block incl. code) | compact lists sl_k100 W64 | compact tier total | code in block B | packed code B/pt |
|---|---|---|---|---|---|---|
| arc k_ref 100 (M 16, efC 200) | 48 | 234.5 | - | - | 78 | c2m48 26.9 |

| K | build s | build RSS GB | plain file B/pt | plain formula 144+12K | served measured B/pt (compacted block + float32 kdist) | served incl. RkNN graph B/pt | served formula 140+8K | Table 5 140+4K | timed RSS B/pt - 4d |
|---|---|---|---|---|---|---|---|---|---|
| 256 | - | - | 3233 | 3216 | 1164 | 2196 | 2188 | 1164 | 2307 |
| 10 | 88 | 1.7 | 281 | 264 | 180 | 228 | 220 | 180 | 339 |

Served measured = `[compactForServing] elem_size` after compaction minus 4d, plus the `kdist_matrix` bytes per point (from `hrnn_time_K<K>.log`); the kdist matrix is float32 x K, so that column equals the Table 5 convention 140 + 4K. It leaves out the RkNN graph (CSR of n K_knng entries, 4 B each, plus 8 B offsets per point), which compactForServing keeps and every query reads; 'served incl. RkNN graph' adds it (AG-V_p25 N4, 2026-10-12) and equals the J2 1.3 served formula 140 + 8K plus 8.

## Speed per k and target: HRNN reference and the compact tier per k_ref

### k = 10 (truth 44,821 members over 5000 queries, mean 9.0)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef20 th256 m5 | 0.219 | 2026 | 0.9173 | 0.141 (1192) r 0.9164 | 1.55 [1.55] |
| 0.95 | K256 ef50 th100 m20 | 0.335 | 3013 | 0.9606 | 0.231 (1853) r 0.9673 | 1.45 [1.51] |
| 0.98 | K256 ef50 th200 m20 | 0.532 | 4525 | 0.9870 | 0.314 (2414) r 0.9828 | 1.69 [1.52] |
| 0.99 | K256 ef50 th256 m20 | 0.634 | 5291 | 0.9924 | 0.519 (3844) r 0.9957 | 1.22 [1.55] |
| 0.995 | K256 ef50 th256 m30 | 0.828 | 6712 | 0.9965 | 0.519 (3844) r 0.9957 | 1.60 [1.56] |

### k = 50 (truth 246,539 members over 5000 queries, mean 49.3)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef50 th100 m20 | 0.338 | 3013 | 0.9101 | 0.270 (2068) r 0.9359 | 1.25 [1.25] |
| 0.95 | K256 ef50 th200 m20 | 0.536 | 4525 | 0.9631 | 0.403 (2994) r 0.9712 | 1.33 [1.47] |
| 0.98 | K256 ef100 th200 m30 | 0.784 | 6507 | 0.9818 | 0.510 (3709) r 0.9828 | 1.54 [1.55] |
| 0.99 | K256 ef100 th200 m50 | 1.076 | 8589 | 0.9920 | 0.771 (5391) r 0.9935 | 1.40 [1.54] |
| 0.995 | K256 ef100 th256 m50 | 1.262 | 9957 | 0.9954 | 0.916 (6320) r 0.9956 | 1.38 [1.42] |

### k = 100 (truth 500,390 members over 5000 queries, mean 100.1)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef50 th256 m10 | 0.410 | 3572 | 0.9060 | 0.423 (2791) r 0.9424 | 0.97 [0.97] |
| 0.95 | K256 ef50 th256 m20 | 0.646 | 5291 | 0.9595 | 0.605 (3927) r 0.9724 | 1.07 [1.33] |
| 0.98 | K256 ef10 th200 m50 | 0.998 | 7748 | 0.9819 | 0.742 (4765) r 0.9820 | 1.35 [1.27] |
| 0.99 | K256 ef100 th256 m50 | 1.276 | 9957 | 0.9912 | 1.052 (6692) r 0.9918 | 1.21 [1.26] |
| 0.995 | K256 ef200 th200 m100 | 1.849 | 14131 | 0.9960 | 1.520 (9514) r 0.9959 | 1.22 [1.23] |

### k = 256 (truth 1,292,660 members over 5000 queries, mean 258.5)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef20 th256 m20 | 0.577 | 4731 | 0.9054 | 0.541 (3225) r 0.9051 | 1.07 [1.07] |
| 0.95 | K256 ef50 th256 m30 | 0.830 | 6712 | 0.9524 | 0.851 (4390) r 0.9510 | 0.98 [1.01] |
| 0.98 | K256 ef200 th256 m50 | 1.413 | 11345 | 0.9813 | 1.253 (7118) r 0.9818 | 1.13 [1.07] |
| 0.99 | K256 ef20 th256 m100 | 1.937 | 14681 | 0.9924 | 1.708 (9536) r 0.9901 | 1.13 [1.10] |
| 0.995 | K256 ef100 th256 m150 | 2.596 | 19271 | 0.9966 | none reaches | - [-] |

## DP-6 cells (k in {10, 50, 100, 256} x targets 0.9, 0.95, 0.98, 0.99): compact tier at least as fast as the HRNN reference

| k_ref | cells decided | arc at least as fast (best cell) | same [interp] | HRNN does not reach | arc does not reach | min ratio | median ratio | max ratio | information: vs HRNN's fastest over every K incl. plain 500 |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 16 | 14 (88 %) | 15 (94 %) | 0 | 0 | 0.97 | 1.24 | 1.69 | 14 (88 %), median 1.24 |

## DP-3: compact-tier time per k_ref relative to the best k_ref at the cell (k in {10, 50, 100, 256} x targets 0.95, 0.99)

| k_ref | k10 t0.95 | k10 t0.99 | k50 t0.95 | k50 t0.99 | k100 t0.95 | k100 t0.99 | k256 t0.95 | k256 t0.99 | worst |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

## Precision, F1 and per-query quantiles (best k_ref per cell; arc from `_pqc.bin` of the timed run, HRNN from its median pass)

### k = 10

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9164 | 0.9173 | 0.997 | 1.000 | 0.971 | 0.968 | 0.997 | 1.000 | 0.000 | 0.500 | 0.750 | 1.000 | 0.666 | 0.923 | 1.000 | 1.000 | 0.000 | 0.556 | 1.000 | 0/0/0 | 0.129/0.325 | 0.200/0.521 |
| 0.95 | 100 | 0.9673 | 0.9606 | 0.997 | 1.000 | 0.988 | 0.985 | 0.997 | 1.000 | 0.500 | 0.800 | 0.909 | 1.000 | 0.841 | 0.923 | 1.000 | 1.000 | 0.500 | 0.750 | 1.000 | 0/0/0 | 0.212/0.476 | 0.319/0.643 |
| 0.98 | 100 | 0.9828 | 0.9870 | 0.997 | 1.000 | 0.993 | 0.995 | 0.997 | 1.000 | 0.667 | 0.900 | 1.000 | 1.000 | 0.908 | 0.923 | 1.000 | 1.000 | 0.714 | 0.909 | 1.000 | 0/0/0 | 0.290/0.634 | 0.501/1.093 |
| 0.99 | 100 | 0.9957 | 0.9924 | 0.997 | 1.000 | 0.997 | 0.997 | 0.997 | 1.000 | 0.857 | 1.000 | 1.000 | 1.000 | 0.971 | 0.923 | 1.000 | 1.000 | 0.750 | 1.000 | 1.000 | 0/0/0 | 0.490/0.980 | 0.598/1.355 |
| 0.995 | 100 | 0.9957 | 0.9965 | 0.997 | 1.000 | 0.997 | 0.998 | 0.997 | 1.000 | 0.857 | 1.000 | 1.000 | 1.000 | 0.971 | 0.923 | 1.000 | 1.000 | 0.875 | 1.000 | 1.000 | 0/0/0 | 0.490/0.980 | 0.779/1.725 |

### k = 50

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9359 | 0.9101 | 0.997 | 1.000 | 0.976 | 0.958 | 0.997 | 1.000 | 0.500 | 0.769 | 0.846 | 0.965 | 0.281 | 0.952 | 0.981 | 1.000 | 0.511 | 0.703 | 1.000 | 0/0/0 | 0.246/0.686 | 0.322/0.661 |
| 0.95 | 100 | 0.9712 | 0.9631 | 0.997 | 1.000 | 0.989 | 0.984 | 0.997 | 1.000 | 0.727 | 0.882 | 0.923 | 1.000 | 0.509 | 0.956 | 0.981 | 1.000 | 0.700 | 0.841 | 1.000 | 0/0/0 | 0.371/0.950 | 0.507/1.100 |
| 0.98 | 100 | 0.9828 | 0.9818 | 0.997 | 1.000 | 0.992 | 0.992 | 0.997 | 1.000 | 0.824 | 0.917 | 0.949 | 1.000 | 0.644 | 0.957 | 0.981 | 1.000 | 0.800 | 0.909 | 0.994 | 0/0/0 | 0.469/1.162 | 0.748/1.521 |
| 0.99 | 100 | 0.9935 | 0.9920 | 0.997 | 1.000 | 0.996 | 0.997 | 0.997 | 1.000 | 0.900 | 0.962 | 0.980 | 1.000 | 0.819 | 0.956 | 0.981 | 1.000 | 0.875 | 0.951 | 0.994 | 0/0/0 | 0.712/1.673 | 1.031/2.126 |
| 0.995 | 100 | 0.9956 | 0.9954 | 0.997 | 1.000 | 0.997 | 0.998 | 0.997 | 1.000 | 0.917 | 0.972 | 0.988 | 1.000 | 0.870 | 0.956 | 0.981 | 1.000 | 0.917 | 0.969 | 0.993 | 0/0/0 | 0.854/1.891 | 1.204/2.498 |

### k = 100

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9424 | 0.9060 | 0.994 | 1.000 | 0.975 | 0.956 | 0.994 | 1.000 | 0.667 | 0.826 | 0.872 | 0.962 | 0.135 | 0.941 | 0.974 | 1.000 | 0.600 | 0.722 | 0.987 | 0/0/0 | 0.378/1.124 | 0.384/0.885 |
| 0.95 | 100 | 0.9724 | 0.9595 | 0.994 | 1.000 | 0.986 | 0.982 | 0.994 | 1.000 | 0.808 | 0.904 | 0.933 | 0.983 | 0.288 | 0.944 | 0.974 | 1.000 | 0.737 | 0.849 | 0.987 | 0/0/0 | 0.543/1.537 | 0.610/1.360 |
| 0.98 | 100 | 0.9820 | 0.9819 | 0.994 | 1.000 | 0.990 | 0.992 | 0.993 | 1.000 | 0.857 | 0.933 | 0.955 | 0.991 | 0.398 | 0.944 | 0.974 | 1.000 | 0.833 | 0.920 | 0.986 | 0/0/0 | 0.676/1.886 | 0.948/2.012 |
| 0.99 | 100 | 0.9918 | 0.9912 | 0.994 | 1.000 | 0.993 | 0.996 | 0.993 | 1.000 | 0.923 | 0.962 | 0.975 | 1.000 | 0.596 | 0.946 | 0.974 | 1.000 | 0.900 | 0.953 | 0.986 | 0/0/0 | 0.960/2.479 | 1.215/2.542 |
| 0.995 | 100 | 0.9959 | 0.9960 | 0.994 | 1.000 | 0.995 | 0.998 | 0.993 | 1.000 | 0.952 | 0.978 | 0.986 | 1.000 | 0.733 | 0.944 | 0.974 | 1.000 | 0.941 | 0.976 | 0.986 | 0/0/0 | 1.394/3.343 | 1.787/3.409 |

### k = 256

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9051 | 0.9054 | 0.996 | 0.999 | 0.960 | 0.953 | 0.996 | 0.999 | 0.594 | 0.767 | 0.822 | 0.925 | 0.009 | 0.971 | 0.984 | 0.998 | 0.625 | 0.736 | 0.981 | 0/0/0 | 0.476/1.560 | 0.543/1.257 |
| 0.95 | 100 | 0.9510 | 0.9524 | 0.995 | 0.999 | 0.978 | 0.976 | 0.995 | 0.999 | 0.763 | 0.873 | 0.902 | 0.963 | 0.030 | 0.971 | 0.984 | 0.997 | 0.764 | 0.850 | 0.981 | 0/0/0 | 0.764/2.279 | 0.785/1.716 |
| 0.98 | 100 | 0.9818 | 0.9813 | 0.995 | 0.999 | 0.990 | 0.990 | 0.995 | 0.998 | 0.907 | 0.947 | 0.961 | 0.986 | 0.143 | 0.971 | 0.984 | 0.997 | 0.888 | 0.931 | 0.981 | 0/0/0 | 1.133/3.108 | 1.364/2.674 |
| 0.99 | 100 | 0.9901 | 0.9924 | 0.995 | 0.999 | 0.993 | 0.996 | 0.995 | 0.998 | 0.944 | 0.969 | 0.978 | 0.993 | 0.262 | 0.971 | 0.983 | 0.997 | 0.929 | 0.966 | 0.981 | 0/0/0 | 1.554/4.058 | 1.866/3.694 |

## Counting pass on the tuning half: fewest distance computations of a compact cell reaching the target, per k_ref (P1.3 confirmation of DP-4; simulator values in K_stage0 9b)

| target | k_ref | k8 | k10 | k16 | k32 | k50 | k100 | k150 | k200 | k256 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.95 | 100 | 1763 | 1851 | 2091 | 2553 | 2986 | 3927 | 4645 | 3872 | 4385 |
| 0.99 | 100 | 3719 | 3834 | 4146 | 4798 | 5391 | 6672 | 7643 | 8442 | 9238 |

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
| K 256 served | 0.219 (2026) | 0.335 (3013) | 0.532 (4525) | 0.634 (5291) | 0.828 (6712) |
| K 10 served | 0.438 (3988) | - | - | - | - |

### k = 50

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.338 (3013) | 0.536 (4525) | 0.784 (6507) | 1.076 (8589) | 1.262 (9957) |
| K 10 served | - | - | - | - | - |

### k = 100

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.410 (3572) | 0.646 (5291) | 0.998 (7748) | 1.276 (9957) | 1.849 (14131) |
| K 10 served | - | - | - | - | - |

### k = 256

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.577 (4731) | 0.830 (6712) | 1.413 (11345) | 1.937 (14681) | 2.596 (19271) |
| K 10 served | - | - | - | - | - |

## check_timing.py

- PASS T1 inputs: query data/hrnn/sift-128-euclidean/query_test.fbin (HRNN ['data/hrnn/sift-128-euclidean/query_test.fbin']); truth per k: k=10 total 44821 nq 5000, k=50 total 246539 nq 5000, k=100 tota
- PASS T2 node: host {'node37'}; scaling_governor ['performance']; boost ['1']; enabled ['[always] madvise never']; defrag ['always defer defer+madvise [madvise] never']; numa_balancing ['1']; load at sta
- PASS T3 placement: node-0 share HRNN min 1.000, arc min 1.000; huge pages HRNN min 0.927, arc min 0.952; arc pinned True; HRNN physcpubind 0 True
- PASS T4 repeat: HRNN pass spread median 0.0026 p95 0.0097 (191 cells); arc round spread median 0.0045 p95 0.0327 (68 cells); round 0 above the best later round: median +0.0012
- PASS T5 warm-up: HRNN first blocks: m values [] (1 = discarded warm-up); arc fastest round histogram {0: 28, 1: 15, 2: 25}
- PASS T6 drift: HRNN sentinel vs first pass [0.0033]; arc last vs first round median +0.0006
- PASS T7 arc determinism: 68 timed cells, 0 with differing results between rounds / counting pass or recall implementations []
- PASS T7 HRNN determinism: recall of 191 timed cells (passes, sentinel) differs between passes or from the counting pass in 0 cells []; counting pass compared in 0 cells, 191 more counted on the other 
- PASS T8 per-ndc: ns per distance computation (incl. search overhead): arc median 165, HRNN median 124, ratio 1.332; microbenchmark lifted/plain hot 1.157 cold 1.070 (lifted 71.0 ns, plain 66.4 ns cold
- PASS T9 timer: timer pair 53.4 ns = 0.00061 of the fastest mean query (0.0879 ms)
- PASS T11 node load: quiet check 0.01 busy CPUs after 1 tries; HRNN processes: foreign CPUs median -0.01 max 0.00; arc passes: median 0.01 p95 0.02 max 0.04
- all checks passed (WARN = not decidable or informational)
