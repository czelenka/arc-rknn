# Stage-1 readout k10_dbpedia (dbpedia_holdout; n = 973,000, d = 1536, test queries 1000; W = 64, k_pd = 100, k_ref [100], HRNN K [50, 10], served below 500)

HRNN ms: median over the passes of a cell, warm-up cell of every pass dropped; HRNN reference per (k, target): the smallest served K >= 256 that reaches the target, else the plain K = 500 file. Arc: compact tier only (the job's TIER), fastest timed cell reaching the target (3 rounds, best round per query, mean). ratio = HRNN ms / arc ms (best cells); [interp] = at equal recall on the two Pareto fronts. ndc = distance computations per query on the test half.

## Builds and memory (structure bytes per point beyond the raw vectors)

| index | build s (32 thr) | graph tier B/pt (block incl. code) | compact lists sl_k100 W64 | compact tier total | code in block B | packed code B/pt |
|---|---|---|---|---|---|---|
| arc k_ref 100 (M 16, efC 200) | 234 | 234.5 | 232.3 | 466.8 | 78 | c2m48 27.6 |

| K | build s | build RSS GB | plain file B/pt | plain formula 144+12K | served measured B/pt (compacted block + float32 kdist) | served incl. RkNN graph B/pt | served formula 140+8K | Table 5 140+4K | timed RSS B/pt - 4d |
|---|---|---|---|---|---|---|---|---|---|
| 50 | 481 | 12.9 | 761 | 744 | 340 | 548 | 540 | 340 | 663 |
| 10 | 442 | 11.9 | 281 | 264 | 180 | 228 | 220 | 180 | 343 |

Served measured = `[compactForServing] elem_size` after compaction minus 4d, plus the `kdist_matrix` bytes per point (from `hrnn_time_K<K>.log`); the kdist matrix is float32 x K, so that column equals the Table 5 convention 140 + 4K. It leaves out the RkNN graph (CSR of n K_knng entries, 4 B each, plus 8 B offsets per point), which compactForServing keeps and every query reads; 'served incl. RkNN graph' adds it (AG-V_p25 N4, 2026-10-12) and equals the J2 1.3 served formula 140 + 8K plus 8.

## Speed per k and target: HRNN reference and the compact tier per k_ref

### k = 10 (truth 9,763 members over 1000 queries, mean 9.8)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | none reaches | - | - | - | 0.326 (905) r 0.9016 | - [-] |
| 0.95 | none reaches | - | - | - | 0.609 (1658) r 0.9633 | - [-] |
| 0.98 | none reaches | - | - | - | 0.984 (2643) r 0.9822 | - [-] |
| 0.99 | none reaches | - | - | - | 2.244 (5951) r 0.9937 | - [-] |
| 0.995 | none reaches | - | - | - | 3.888 (10249) r 0.9971 | - [-] |

### k = 50 (truth 49,601 members over 1000 queries, mean 49.6)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | none reaches | - | - | - | 0.630 (1708) r 0.9376 | - [-] |
| 0.95 | none reaches | - | - | - | 0.931 (2499) r 0.9664 | - [-] |
| 0.98 | none reaches | - | - | - | 1.417 (3782) r 0.9848 | - [-] |
| 0.99 | none reaches | - | - | - | 2.173 (5764) r 0.9927 | - [-] |
| 0.995 | none reaches | - | - | - | 2.828 (7489) r 0.9958 | - [-] |

### k = 100 (truth 99,792 members over 1000 queries, mean 99.8)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | none reaches | - | - | - | 0.890 (2359) r 0.9406 | - [-] |
| 0.95 | none reaches | - | - | - | 1.283 (3390) r 0.9676 | - [-] |
| 0.98 | none reaches | - | - | - | 1.851 (4890) r 0.9834 | - [-] |
| 0.99 | none reaches | - | - | - | 2.712 (7146) r 0.9904 | - [-] |
| 0.995 | none reaches | - | - | - | 5.275 (13784) r 0.9959 | - [-] |

### k = 256 (truth 255,618 members over 1000 queries, mean 255.6)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | none reaches | - | - | - | 1.607 (3904) r 0.9388 | - [-] |
| 0.95 | none reaches | - | - | - | 2.277 (5511) r 0.9657 | - [-] |
| 0.98 | none reaches | - | - | - | 3.171 (7659) r 0.9805 | - [-] |
| 0.99 | none reaches | - | - | - | 5.427 (13012) r 0.9917 | - [-] |
| 0.995 | none reaches | - | - | - | none reaches | - [-] |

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
| 0.9 | 100 | 0.9016 | - | 0.997 | - | 0.964 | - | 0.998 | - | 0.000 | 0.500 | 0.667 | 1.000 | 0.650 | 0.909 | 1.000 | 1.000 | - | - | - | 673/64/168 | 0.313/0.617 | -/- |
| 0.95 | 100 | 0.9633 | - | 0.997 | - | 0.987 | - | 0.998 | - | 0.250 | 0.750 | 0.900 | 1.000 | 0.853 | 0.909 | 1.000 | 1.000 | - | - | - | 475/122/1061 | 0.560/1.386 | -/- |
| 0.98 | 100 | 0.9822 | - | 0.998 | - | 0.994 | - | 0.998 | - | 0.500 | 0.900 | 1.000 | 1.000 | 0.919 | 0.909 | 1.000 | 1.000 | - | - | - | 673/105/1864 | 0.928/2.245 | -/- |
| 0.99 | 100 | 0.9937 | - | 0.998 | - | 0.997 | - | 0.998 | - | 0.800 | 1.000 | 1.000 | 1.000 | 0.970 | 0.909 | 1.000 | 1.000 | - | - | - | 673/105/5173 | 2.173/4.109 | -/- |
| 0.995 | 100 | 0.9971 | - | 0.998 | - | 0.998 | - | 0.998 | - | 0.933 | 1.000 | 1.000 | 1.000 | 0.988 | 0.909 | 1.000 | 1.000 | - | - | - | 673/64/9512 | 3.788/6.504 | -/- |

### k = 50

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9376 | - | 0.998 | - | 0.975 | - | 0.998 | - | 0.500 | 0.750 | 0.842 | 0.971 | 0.308 | 0.960 | 0.981 | 1.000 | - | - | - | 542/115/1051 | 0.562/2.032 | -/- |
| 0.95 | 100 | 0.9664 | - | 0.998 | - | 0.987 | - | 0.998 | - | 0.667 | 0.857 | 0.909 | 0.991 | 0.489 | 0.958 | 0.981 | 1.000 | - | - | - | 673/105/1721 | 0.840/2.653 | -/- |
| 0.98 | 100 | 0.9848 | - | 0.998 | - | 0.994 | - | 0.998 | - | 0.800 | 0.923 | 0.955 | 1.000 | 0.690 | 0.958 | 0.981 | 1.000 | - | - | - | 673/105/3004 | 1.272/3.880 | -/- |
| 0.99 | 100 | 0.9927 | - | 0.998 | - | 0.996 | - | 0.998 | - | 0.889 | 0.952 | 0.975 | 1.000 | 0.828 | 0.960 | 0.981 | 1.000 | - | - | - | 673/105/4986 | 1.987/5.140 | -/- |
| 0.995 | 100 | 0.9958 | - | 0.998 | - | 0.997 | - | 0.998 | - | 0.909 | 0.971 | 0.991 | 1.000 | 0.890 | 0.960 | 0.981 | 1.000 | - | - | - | 542/115/6832 | 2.629/6.108 | -/- |

### k = 100

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9406 | - | 0.993 | - | 0.974 | - | 0.993 | - | 0.583 | 0.808 | 0.868 | 0.964 | 0.136 | 0.952 | 0.973 | 1.000 | - | - | - | 673/105/1581 | 0.797/2.704 | -/- |
| 0.95 | 100 | 0.9676 | - | 0.993 | - | 0.985 | - | 0.993 | - | 0.750 | 0.885 | 0.925 | 0.983 | 0.283 | 0.953 | 0.973 | 1.000 | - | - | - | 673/105/2612 | 1.141/3.978 | -/- |
| 0.98 | 100 | 0.9834 | - | 0.993 | - | 0.990 | - | 0.993 | - | 0.868 | 0.933 | 0.957 | 0.992 | 0.428 | 0.952 | 0.973 | 1.000 | - | - | - | 673/64/4153 | 1.645/5.245 | -/- |
| 0.99 | 100 | 0.9904 | - | 0.993 | - | 0.993 | - | 0.993 | - | 0.909 | 0.958 | 0.973 | 1.000 | 0.581 | 0.955 | 0.973 | 1.000 | - | - | - | 673/105/6368 | 2.466/6.633 | -/- |
| 0.995 | 100 | 0.9959 | - | 0.993 | - | 0.995 | - | 0.993 | - | 0.950 | 0.977 | 0.986 | 1.000 | 0.760 | 0.952 | 0.974 | 1.000 | - | - | - | 673/105/13005 | 4.853/12.032 | -/- |

### k = 256

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9388 | - | 0.995 | - | 0.972 | - | 0.995 | - | 0.644 | 0.837 | 0.887 | 0.954 | 0.009 | 0.979 | 0.985 | 0.996 | - | - | - | 673/105/3126 | 1.415/5.165 | -/- |
| 0.95 | 100 | 0.9657 | - | 0.995 | - | 0.984 | - | 0.995 | - | 0.811 | 0.914 | 0.934 | 0.976 | 0.035 | 0.978 | 0.985 | 0.996 | - | - | - | 673/64/4773 | 2.018/7.175 | -/- |
| 0.98 | 100 | 0.9805 | - | 0.995 | - | 0.990 | - | 0.995 | - | 0.896 | 0.946 | 0.960 | 0.987 | 0.096 | 0.978 | 0.985 | 0.996 | - | - | - | 400/82/7177 | 2.778/8.929 | -/- |
| 0.99 | 100 | 0.9917 | - | 0.995 | - | 0.994 | - | 0.995 | - | 0.956 | 0.976 | 0.982 | 0.994 | 0.250 | 0.978 | 0.985 | 0.996 | - | - | - | 400/82/12530 | 4.860/13.752 | -/- |

## Counting pass on the tuning half: fewest distance computations of a compact cell reaching the target, per k_ref (P1.3 confirmation of DP-4; simulator values in K_stage0 9b)

| target | k_ref | k8 | k10 | k16 | k32 | k50 | k100 | k150 | k200 | k256 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.95 | 100 | 1582 | 1631 | 1783 | 2121 | 2478 | 3355 | 4149 | 4809 | 5467 |
| 0.99 | 100 | 5848 | 5947 | 6204 | 5146 | 5734 | 7193 | 8380 | 9488 | 12942 |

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
| K 50 served | 0.606 (1801) | 1.108 (3225) | 2.985 (8415) | - | - |
| K 10 served | 0.894 (2643) | 2.474 (7049) | - | - | - |

### k = 50

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 50 served | 0.947 (2690) | 1.649 (4618) | 3.799 (10447) | - | - |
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

- PASS T1 inputs: query data/hrnn/dbpedia_holdout/query_test.fbin (HRNN ['data/hrnn/dbpedia_holdout/query_test.fbin']); truth per k: k=10 total 9763 nq 1000, k=50 total 49601 nq 1000 vs arc [9763, 49601
- PASS T2 node: host {'node28'}; scaling_governor ['performance']; boost ['1']; enabled ['[always] madvise never']; defrag ['always defer defer+madvise [madvise] never']; numa_balancing ['1']; load at sta
- WARN T2 load: 1-min load 20.27 at start: other processes on the node
- PASS T3 placement: node-0 share HRNN min 1.000, arc min 1.000; huge pages HRNN min 0.990, arc min 0.990; arc pinned True; HRNN physcpubind 0 True
- PASS T4 repeat: HRNN pass spread median 0.0023 p95 0.0058 (58 cells); arc round spread median 0.0008 p95 0.0030 (64 cells); round 0 above the best later round: median +0.0011
- PASS T5 warm-up: HRNN first blocks: m values [] (1 = discarded warm-up); arc fastest round histogram {0: 12, 1: 27, 2: 25}
- PASS T6 drift: HRNN sentinel vs first pass [0.0011]; arc last vs first round median -0.0009
- PASS T7 arc determinism: 64 timed cells, 0 with differing results between rounds / counting pass or recall implementations []
- PASS T7 HRNN determinism: recall of 58 timed cells (passes, sentinel) differs between passes or from the counting pass in 0 cells []; counting pass compared in 0 cells, 58 more counted on the other qu
- PASS T8 per-ndc: ns per distance computation (incl. search overhead): arc median 379, HRNN median 348, ratio 1.087; microbenchmark lifted/plain hot 1.020 cold 1.038 (lifted 335.4 ns, plain 323.0 ns co
- FAIL T9 timer: timer pair 2176.4 ns = 0.00811 of the fastest mean query (0.2683 ms)
- PASS T11 node load: quiet check 0.00 busy CPUs after 1 tries; HRNN processes: foreign CPUs median -0.01 max 0.00; arc passes: median 0.00 p95 0.02 max 0.05
- FAILED: T9 timer
