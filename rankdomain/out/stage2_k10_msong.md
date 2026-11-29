# Stage-1 readout k10_msong (msong_holdout2; n = 990,272, d = 420, test queries 1000; W = 64, k_pd = 100, k_ref [100], HRNN K [50, 10], served below 500)

HRNN ms: median over the passes of a cell, warm-up cell of every pass dropped; HRNN reference per (k, target): the smallest served K >= 256 that reaches the target, else the plain K = 500 file. Arc: compact tier only (the job's TIER), fastest timed cell reaching the target (3 rounds, best round per query, mean). ratio = HRNN ms / arc ms (best cells); [interp] = at equal recall on the two Pareto fronts. ndc = distance computations per query on the test half.

## Builds and memory (structure bytes per point beyond the raw vectors)

| index | build s (32 thr) | graph tier B/pt (block incl. code) | compact lists sl_k100 W64 | compact tier total | code in block B | packed code B/pt |
|---|---|---|---|---|---|---|
| arc k_ref 100 (M 16, efC 200) | 77 | 234.5 | 201.3 | 435.8 | 78 | c2m48 26.1 |

| K | build s | build RSS GB | plain file B/pt | plain formula 144+12K | served measured B/pt (compacted block + float32 kdist) | served incl. RkNN graph B/pt | served formula 140+8K | Table 5 140+4K | timed RSS B/pt - 4d |
|---|---|---|---|---|---|---|---|---|---|
| 50 | 158 | 5.1 | 761 | 744 | 340 | 548 | 540 | 340 | 658 |
| 10 | 139 | 3.9 | 281 | 264 | 180 | 228 | 220 | 180 | 338 |

Served measured = `[compactForServing] elem_size` after compaction minus 4d, plus the `kdist_matrix` bytes per point (from `hrnn_time_K<K>.log`); the kdist matrix is float32 x K, so that column equals the Table 5 convention 140 + 4K. It leaves out the RkNN graph (CSR of n K_knng entries, 4 B each, plus 8 B offsets per point), which compactForServing keeps and every query reads; 'served incl. RkNN graph' adds it (AG-V_p25 N4, 2026-10-12) and equals the J2 1.3 served formula 140 + 8K plus 8.

## Speed per k and target: HRNN reference and the compact tier per k_ref

### k = 10 (truth 9,818 members over 1000 queries, mean 9.8)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | none reaches | - | - | - | 0.129 (680) r 0.9110 | - [-] |
| 0.95 | none reaches | - | - | - | 0.199 (1071) r 0.9610 | - [-] |
| 0.98 | none reaches | - | - | - | 0.289 (1519) r 0.9827 | - [-] |
| 0.99 | none reaches | - | - | - | 0.325 (1592) r 0.9901 | - [-] |
| 0.995 | none reaches | - | - | - | 0.442 (2261) r 0.9951 | - [-] |

### k = 50 (truth 48,774 members over 1000 queries, mean 48.8)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | none reaches | - | - | - | 0.219 (1167) r 0.9259 | - [-] |
| 0.95 | none reaches | - | - | - | 0.304 (1588) r 0.9651 | - [-] |
| 0.98 | none reaches | - | - | - | 0.427 (2183) r 0.9869 | - [-] |
| 0.99 | none reaches | - | - | - | 0.606 (3043) r 0.9962 | - [-] |
| 0.995 | none reaches | - | - | - | 0.606 (3043) r 0.9962 | - [-] |

### k = 100 (truth 96,751 members over 1000 queries, mean 96.8)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | none reaches | - | - | - | 0.300 (1518) r 0.9328 | - [-] |
| 0.95 | none reaches | - | - | - | 0.411 (2057) r 0.9693 | - [-] |
| 0.98 | none reaches | - | - | - | 0.548 (2716) r 0.9867 | - [-] |
| 0.99 | none reaches | - | - | - | 0.748 (3665) r 0.9942 | - [-] |
| 0.995 | none reaches | - | - | - | 0.902 (4395) r 0.9965 | - [-] |

### k = 256 (truth 246,160 members over 1000 queries, mean 246.2)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | none reaches | - | - | - | 0.544 (2231) r 0.9233 | - [-] |
| 0.95 | none reaches | - | - | - | 0.674 (3027) r 0.9723 | - [-] |
| 0.98 | none reaches | - | - | - | 0.880 (3906) r 0.9874 | - [-] |
| 0.99 | none reaches | - | - | - | 1.140 (5001) r 0.9937 | - [-] |
| 0.995 | none reaches | - | - | - | 1.330 (5803) r 0.9954 | - [-] |

## DP-6 cells (k in {10, 50, 100, 256} x targets 0.9, 0.95, 0.98, 0.99): compact tier at least as fast as the HRNN reference

| k_ref | cells decided | arc at least as fast (best cell) | same [interp] | HRNN does not reach | arc does not reach | min ratio | median ratio | max ratio | information: vs HRNN's fastest over every K incl. plain 500 |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 16 | 16 (100 %) | 16 (100 %) | 16 | 0 | - | - | - | 16 (100 %), median - |

## DP-3: compact-tier time per k_ref relative to the best k_ref at the cell (k in {10, 50, 100, 256} x targets 0.95, 0.99)

| k_ref | k10 t0.95 | k10 t0.99 | k50 t0.95 | k50 t0.99 | k100 t0.95 | k100 t0.99 | k256 t0.95 | k256 t0.99 | worst |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

## Precision, F1 and per-query quantiles (best k_ref per cell; arc from `_pqc.bin` of the timed run, HRNN from its median pass)

### k = 10

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9110 | - | 0.996 | - | 0.946 | - | 0.997 | - | 0.000 | 0.600 | 0.733 | 1.000 | 0.617 | 0.900 | 1.000 | 1.000 | - | - | - | 352/173/155 | 0.124/0.266 | -/- |
| 0.95 | 100 | 0.9610 | - | 0.996 | - | 0.978 | - | 0.997 | - | 0.500 | 0.800 | 0.875 | 1.000 | 0.763 | 0.900 | 1.000 | 1.000 | - | - | - | 352/110/609 | 0.176/0.526 | -/- |
| 0.98 | 100 | 0.9827 | - | 0.996 | - | 0.990 | - | 0.996 | - | 0.667 | 0.909 | 0.963 | 1.000 | 0.879 | 0.882 | 1.000 | 1.000 | - | - | - | 352/173/994 | 0.262/0.786 | -/- |
| 0.99 | 100 | 0.9901 | - | 0.996 | - | 0.994 | - | 0.996 | - | 0.750 | 0.962 | 1.000 | 1.000 | 0.930 | 0.882 | 1.000 | 1.000 | - | - | - | 352/77/1164 | 0.294/0.920 | -/- |
| 0.995 | 100 | 0.9951 | - | 0.996 | - | 0.995 | - | 0.996 | - | 0.875 | 1.000 | 1.000 | 1.000 | 0.953 | 0.882 | 1.000 | 1.000 | - | - | - | 352/173/1736 | 0.403/1.213 | -/- |

### k = 50

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9259 | - | 0.998 | - | 0.964 | - | 0.997 | - | 0.500 | 0.739 | 0.813 | 0.957 | 0.320 | 0.941 | 0.981 | 1.000 | - | - | - | 355/177/636 | 0.183/0.696 | -/- |
| 0.95 | 100 | 0.9651 | - | 0.997 | - | 0.983 | - | 0.997 | - | 0.692 | 0.858 | 0.910 | 1.000 | 0.504 | 0.929 | 0.979 | 1.000 | - | - | - | 355/177/1057 | 0.252/1.103 | -/- |
| 0.98 | 100 | 0.9869 | - | 0.997 | - | 0.992 | - | 0.997 | - | 0.867 | 0.932 | 0.957 | 1.000 | 0.710 | 0.929 | 0.980 | 1.000 | - | - | - | 355/177/1652 | 0.353/1.482 | -/- |
| 0.99 | 100 | 0.9962 | - | 0.997 | - | 0.997 | - | 0.996 | - | 0.935 | 0.977 | 0.989 | 1.000 | 0.869 | 0.929 | 0.980 | 1.000 | - | - | - | 355/177/2512 | 0.505/2.024 | -/- |
| 0.995 | 100 | 0.9962 | - | 0.997 | - | 0.997 | - | 0.996 | - | 0.935 | 0.977 | 0.989 | 1.000 | 0.869 | 0.929 | 0.980 | 1.000 | - | - | - | 355/177/2512 | 0.505/2.024 | -/- |

### k = 100

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9328 | - | 0.994 | - | 0.966 | - | 0.994 | - | 0.583 | 0.795 | 0.847 | 0.953 | 0.190 | 0.941 | 0.970 | 1.000 | - | - | - | 356/179/983 | 0.239/1.202 | -/- |
| 0.95 | 100 | 0.9693 | - | 0.994 | - | 0.983 | - | 0.994 | - | 0.786 | 0.891 | 0.921 | 0.983 | 0.344 | 0.944 | 0.971 | 1.000 | - | - | - | 356/179/1522 | 0.324/1.570 | -/- |
| 0.98 | 100 | 0.9867 | - | 0.994 | - | 0.991 | - | 0.993 | - | 0.889 | 0.944 | 0.960 | 1.000 | 0.524 | 0.944 | 0.971 | 1.000 | - | - | - | 356/179/2181 | 0.437/2.103 | -/- |
| 0.99 | 100 | 0.9942 | - | 0.994 | - | 0.994 | - | 0.993 | - | 0.929 | 0.972 | 0.981 | 1.000 | 0.696 | 0.935 | 0.971 | 1.000 | - | - | - | 486/169/3010 | 0.621/2.525 | -/- |
| 0.995 | 100 | 0.9965 | - | 0.993 | - | 0.995 | - | 0.993 | - | 0.955 | 0.977 | 0.987 | 1.000 | 0.767 | 0.935 | 0.971 | 1.000 | - | - | - | 422/174/3800 | 0.758/3.026 | -/- |

### k = 256

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9233 | - | 0.996 | - | 0.960 | - | 0.996 | - | 0.667 | 0.803 | 0.854 | 0.939 | 0.044 | 0.975 | 0.984 | 1.000 | - | - | - | 358/181/1692 | 0.417/2.260 | -/- |
| 0.95 | 100 | 0.9723 | - | 0.996 | - | 0.985 | - | 0.996 | - | 0.850 | 0.915 | 0.940 | 0.980 | 0.155 | 0.975 | 0.984 | 0.998 | - | - | - | 358/181/2487 | 0.517/2.731 | -/- |
| 0.98 | 100 | 0.9874 | - | 0.996 | - | 0.992 | - | 0.996 | - | 0.925 | 0.960 | 0.970 | 0.991 | 0.298 | 0.977 | 0.984 | 0.998 | - | - | - | 358/181/3367 | 0.674/3.375 | -/- |
| 0.99 | 100 | 0.9937 | - | 0.996 | - | 0.995 | - | 0.996 | - | 0.960 | 0.978 | 0.984 | 0.996 | 0.422 | 0.977 | 0.984 | 0.998 | - | - | - | 358/181/4462 | 0.892/4.282 | -/- |
| 0.995 | 100 | 0.9954 | - | 0.996 | - | 0.995 | - | 0.996 | - | 0.966 | 0.982 | 0.987 | 0.998 | 0.491 | 0.977 | 0.984 | 0.998 | - | - | - | 489/171/5143 | 1.067/4.853 | -/- |

## Counting pass on the tuning half: fewest distance computations of a compact cell reaching the target, per k_ref (P1.3 confirmation of DP-4; simulator values in K_stage0 9b)

| target | k_ref | k8 | k10 | k16 | k32 | k50 | k100 | k150 | k200 | k256 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.95 | 100 | 1006 | 1029 | 1078 | 1375 | 1575 | 2016 | 2357 | 2658 | 2987 |
| 0.99 | 100 | 1579 | 1557 | 1671 | 1916 | 2192 | 3608 | 4092 | 4495 | 4918 |

EN-6 (HRNN): rank of the fastest timed cell among the timed cells reaching the target, ordered by the counting-pass ndc (1 = fewest); per (k, target) at the reference K:

| k | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| 10 | - | - | - | - | - |
| 50 | - | - | - | - | - |
| 100 | - | - | - | - | - |
| 256 | - | - | - | - | - |

## HRNN at every K (served below 500): fastest cell reaching the target, ms (ndc); '-' = not reached or k > K

### k = 10

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 50 served | 0.260 (1368) | 0.428 (2206) | 0.725 (3448) | 1.234 (5670) | 1.234 (5670) |
| K 10 served | 0.551 (2874) | 0.984 (4933) | - | - | - |

### k = 50

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 50 served | 0.431 (2206) | 0.726 (3448) | 1.236 (5670) | 1.691 (7575) | - |
| K 10 served | - | - | - | - | - |

### k = 100

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 50 served | - | - | - | - | - |
| K 10 served | - | - | - | - | - |

### k = 256

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 50 served | - | - | - | - | - |
| K 10 served | - | - | - | - | - |

## check_timing.py

- PASS T1 inputs: query data/hrnn/msong_holdout2/query_test.fbin (HRNN ['data/hrnn/msong_holdout2/query_test.fbin']); truth per k: k=10 total 9818 nq 1000, k=50 total 48774 nq 1000 vs arc [9818, 48774];
- PASS T2 node: host {'node08'}; scaling_governor ['performance']; boost ['1']; enabled ['[always] madvise never']; defrag ['always defer defer+madvise [madvise] never']; numa_balancing ['1']; load at sta
- WARN T2 load: 1-min load 25.54 at start: other processes on the node
- PASS T3 placement: node-0 share HRNN min 1.000, arc min 1.000; huge pages HRNN min 0.970, arc min 0.973; arc pinned True; HRNN physcpubind 0 True
- PASS T4 repeat: HRNN pass spread median 0.0026 p95 0.0063 (97 cells); arc round spread median 0.0015 p95 0.0044 (68 cells); round 0 above the best later round: median +0.0024
- PASS T5 warm-up: HRNN first blocks: m values [] (1 = discarded warm-up); arc fastest round histogram {0: 4, 1: 14, 2: 50}
- PASS T6 drift: HRNN sentinel vs first pass [0.0137]; arc last vs first round median -0.0020
- PASS T7 arc determinism: 68 timed cells, 0 with differing results between rounds / counting pass or recall implementations []
- PASS T7 HRNN determinism: recall of 97 timed cells (passes, sentinel) differs between passes or from the counting pass in 0 cells []; counting pass compared in 0 cells, 97 more counted on the other qu
- PASS T8 per-ndc: ns per distance computation (incl. search overhead): arc median 205, HRNN median 208, ratio 0.983; microbenchmark lifted/plain hot 0.997 cold 1.006 (lifted 151.7 ns, plain 150.8 ns co
- PASS T9 timer: timer pair 53.3 ns = 0.00041 of the fastest mean query (0.1293 ms)
- PASS T11 node load: quiet check 0.00 busy CPUs after 1 tries; HRNN processes: foreign CPUs median 0.00 max 0.05; arc passes: median 0.01 p95 0.04 max 0.12
- all checks passed (WARN = not decidable or informational)
