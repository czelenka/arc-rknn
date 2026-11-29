# Stage-1 readout r2_dbpedia_list (dbpedia_holdout; n = 973,000, d = 1536, test queries 1000; W = 64, k_pd = 100, k_ref [100], HRNN K [256, 500], served below 500)

HRNN ms: median over the passes of a cell, warm-up cell of every pass dropped; HRNN reference per (k, target): the smallest served K >= 256 that reaches the target, else the plain K = 500 file. Arc: compact tier only (the job's TIER), fastest timed cell reaching the target (3 rounds, best round per query, mean). ratio = HRNN ms / arc ms (best cells); [interp] = at equal recall on the two Pareto fronts. ndc = distance computations per query on the test half.

## Builds and memory (structure bytes per point beyond the raw vectors)

| index | build s (32 thr) | graph tier B/pt (block incl. code) | compact lists sl_k100 W64 | compact tier total | code in block B | packed code B/pt |
|---|---|---|---|---|---|---|
| arc k_ref 100 (M 16, efC 200) | 234 | 234.5 | 232.3 | 466.8 | 78 | c2m48 27.6 |

| K | build s | build RSS GB | plain file B/pt | plain formula 144+12K | served measured B/pt (compacted block + float32 kdist) | served incl. RkNN graph B/pt | served formula 140+8K | Table 5 140+4K | timed RSS B/pt - 4d |
|---|---|---|---|---|---|---|---|---|---|
| 256 | 591 | 15.6 | 3233 | 3216 | 1164 | 2196 | 2188 | 1164 | 2311 |
| 500 | 693 | 18.8 | 6160 | 6144 | (plain) | (plain) | 4140 | 2140 | 6267 |

Served measured = `[compactForServing] elem_size` after compaction minus 4d, plus the `kdist_matrix` bytes per point (from `hrnn_time_K<K>.log`); the kdist matrix is float32 x K, so that column equals the Table 5 convention 140 + 4K. It leaves out the RkNN graph (CSR of n K_knng entries, 4 B each, plus 8 B offsets per point), which compactForServing keeps and every query reads; 'served incl. RkNN graph' adds it (AG-V_p25 N4, 2026-10-12) and equals the J2 1.3 served formula 140 + 8K plus 8.

## Speed per k and target: HRNN reference and the compact tier per k_ref

### k = 100 (truth 99,792 members over 1000 queries, mean 99.8)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef20 th100 m30 | 0.968 | 2649 | 0.9018 | 0.894 (2359) r 0.9406 | 1.08 [1.24] |
| 0.95 | K256 ef100 th100 m50 | 1.694 | 4641 | 0.9536 | 1.289 (3396) r 0.9677 | 1.31 [1.57] |
| 0.98 | K256 ef200 th256 m50 | 3.399 | 9053 | 0.9820 | 1.860 (4890) r 0.9834 | 1.83 [1.94] |
| 0.99 | K256 ef200 th256 m150 | 6.195 | 15802 | 0.9903 | 2.728 (7146) r 0.9904 | 2.27 [2.22] |

### k = 256 (truth 255,618 members over 1000 queries, mean 255.6)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef50 th256 m20 | 1.511 | 4112 | 0.9102 | 1.255 (3119) r 0.9134 | 1.20 [1.24] |
| 0.95 | K256 ef100 th256 m50 | 2.891 | 7649 | 0.9628 | 1.796 (4353) r 0.9503 | 1.61 [1.47] |
| 0.98 | K256 ef200 th256 m100 | 4.849 | 12756 | 0.9811 | 3.176 (7659) r 0.9805 | 1.53 [1.50] |
| 0.99 | K256 ef400 th256 m200 | 8.230 | 21191 | 0.9903 | 5.451 (13012) r 0.9917 | 1.51 [1.58] |

## DP-6 cells (k in {10, 50, 100, 256} x targets 0.9, 0.95, 0.98, 0.99): compact tier at least as fast as the HRNN reference

| k_ref | cells decided | arc at least as fast (best cell) | same [interp] | HRNN does not reach | arc does not reach | min ratio | median ratio | max ratio | information: vs HRNN's fastest over every K incl. plain 500 |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 8 | 8 (100 %) | 8 (100 %) | 0 | 0 | 1.08 | 1.52 | 2.27 | 8 (100 %), median 1.34 |

## DP-3: compact-tier time per k_ref relative to the best k_ref at the cell (k in {10, 50, 100, 256} x targets 0.95, 0.99)

| k_ref | k10 t0.95 | k10 t0.99 | k50 t0.95 | k50 t0.99 | k100 t0.95 | k100 t0.99 | k256 t0.95 | k256 t0.99 | worst |
|---|---|---|---|---|---|---|---|---|---|
| 100 | - | - | - | - | 1.00 | 1.00 | 1.00 | 1.00 | does not reach a cell |

## Precision, F1 and per-query quantiles (best k_ref per cell; arc from `_pqc.bin` of the timed run, HRNN from its median pass)

### k = 100

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9406 | 0.9018 | 0.993 | 0.998 | 0.974 | 0.957 | 0.993 | 0.997 | 0.583 | 0.808 | 0.868 | 0.964 | 0.136 | 0.952 | 0.973 | 1.000 | 0.192 | 0.680 | 0.964 | 673/105/1581 | 0.796/2.726 | 0.924/1.862 |
| 0.95 | 100 | 0.9677 | 0.9536 | 0.993 | 0.998 | 0.985 | 0.979 | 0.993 | 0.997 | 0.750 | 0.886 | 0.925 | 0.983 | 0.285 | 0.953 | 0.973 | 1.000 | 0.677 | 0.846 | 0.964 | 673/64/2659 | 1.152/4.009 | 1.632/3.150 |
| 0.98 | 100 | 0.9834 | 0.9820 | 0.993 | 0.997 | 0.990 | 0.992 | 0.993 | 0.997 | 0.868 | 0.933 | 0.957 | 0.992 | 0.428 | 0.952 | 0.973 | 1.000 | 0.804 | 0.928 | 0.963 | 673/64/4153 | 1.665/5.287 | 3.243/6.507 |
| 0.99 | 100 | 0.9904 | 0.9903 | 0.993 | 0.997 | 0.993 | 0.996 | 0.993 | 0.997 | 0.909 | 0.958 | 0.973 | 1.000 | 0.581 | 0.955 | 0.973 | 1.000 | 0.839 | 0.957 | 0.963 | 673/105/6368 | 2.474/6.690 | 5.819/12.411 |

### k = 256

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9134 | 0.9102 | 0.995 | 0.995 | 0.960 | 0.956 | 0.995 | 0.994 | 0.541 | 0.792 | 0.837 | 0.934 | 0.005 | 0.978 | 0.986 | 0.997 | 0.387 | 0.759 | 0.965 | 542/71/2505 | 1.115/4.059 | 1.437/2.868 |
| 0.95 | 100 | 0.9503 | 0.9628 | 0.995 | 0.994 | 0.977 | 0.981 | 0.995 | 0.994 | 0.767 | 0.875 | 0.906 | 0.964 | 0.017 | 0.979 | 0.985 | 0.996 | 0.744 | 0.887 | 0.967 | 542/71/3740 | 1.612/5.573 | 2.717/5.915 |
| 0.98 | 100 | 0.9805 | 0.9811 | 0.995 | 0.994 | 0.990 | 0.990 | 0.995 | 0.993 | 0.896 | 0.946 | 0.960 | 0.987 | 0.096 | 0.978 | 0.985 | 0.996 | 0.849 | 0.938 | 0.968 | 400/82/7177 | 2.802/8.935 | 4.566/9.634 |
| 0.99 | 100 | 0.9917 | 0.9903 | 0.995 | 0.994 | 0.994 | 0.994 | 0.995 | 0.993 | 0.956 | 0.976 | 0.982 | 0.994 | 0.250 | 0.978 | 0.985 | 0.996 | 0.898 | 0.963 | 0.966 | 400/57/12555 | 4.868/13.916 | 7.856/16.133 |

## Counting pass on the tuning half: fewest distance computations of a compact cell reaching the target, per k_ref (P1.3 confirmation of DP-4; simulator values in K_stage0 9b)

| target | k_ref | k8 | k10 | k16 | k32 | k50 | k100 | k150 | k200 | k256 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.95 | 100 | 1582 | 1631 | 1783 | 2121 | 2478 | 3355 | 4149 | 4809 | 5467 |
| 0.99 | 100 | 5848 | 5947 | 6204 | 5146 | 5734 | 7193 | 8380 | 9488 | 12942 |

EN-6 (HRNN): rank of the fastest timed cell among the timed cells reaching the target, ordered by the counting-pass ndc (1 = fewest); per (k, target) at the reference K:

| k | 0.9 | 0.95 | 0.98 | 0.99 |
|---|---|---|---|---|
| 100 | 1/38 (K256) | 1/26 (K256) | 1/14 (K256) | 1/1 (K256) |
| 256 | 1/29 (K256) | 1/18 (K256) | 1/12 (K256) | 1/1 (K256) |

## HRNN at every K (served below 500): fastest cell reaching the target, ms (ndc); '-' = not reached or k > K

### k = 100

| index | 0.9 | 0.95 | 0.98 | 0.99 |
|---|---|---|---|---|
| K 256 served | 0.968 (2649) | 1.694 (4641) | 3.399 (9053) | 6.195 (15802) |
| K 500 plain | 0.950 (2655) | 1.615 (4411) | 3.173 (8438) | 4.984 (13052) |

### k = 256

| index | 0.9 | 0.95 | 0.98 | 0.99 |
|---|---|---|---|---|
| K 256 served | 1.511 (4112) | 2.891 (7649) | 4.849 (12756) | 8.230 (21191) |
| K 500 plain | 1.492 (4013) | 2.360 (6329) | 4.459 (11614) | 7.391 (18876) |

## check_timing.py

- PASS T1 inputs: query data/hrnn/dbpedia_holdout/query_test.fbin (HRNN ['data/hrnn/dbpedia_holdout/query_test.fbin']); truth per k: k=100 total 99792 nq 1000, k=256 total 255618 nq 1000 vs arc [99792, 
- PASS T2 node: host {'node30'}; scaling_governor ['performance']; boost ['1']; enabled ['[always] madvise never']; defrag ['always defer defer+madvise [madvise] never']; numa_balancing ['1']; load at sta
- PASS T3 placement: node-0 share HRNN min 1.000, arc min 1.000; huge pages HRNN min 0.992, arc min 0.991; arc pinned True; HRNN physcpubind 0 True
- PASS T4 repeat: HRNN pass spread median 0.0039 p95 0.0074 (142 cells); arc round spread median 0.0042 p95 0.0067 (47 cells); round 0 above the best later round: median +0.0032
- PASS T5 warm-up: HRNN first blocks: m values [] (1 = discarded warm-up); arc fastest round histogram {0: 7, 1: 10, 2: 30}
- PASS T6 drift: HRNN sentinel vs first pass [0.0048]; arc last vs first round median -0.0020
- PASS T7 arc determinism: 47 timed cells, 0 with differing results between rounds / counting pass or recall implementations []
- PASS T7 HRNN determinism: recall of 142 timed cells (passes, sentinel) differs between passes or from the counting pass in 0 cells []; counting pass compared in 0 cells, 142 more counted on the other 
- PASS T8 per-ndc: ns per distance computation (incl. search overhead): arc median 411, HRNN median 378, ratio 1.087; microbenchmark lifted/plain hot 1.029 cold 1.048 (lifted 347.7 ns, plain 331.8 ns co
- FAIL T9 timer: timer pair 2177.2 ns = 0.00784 of the fastest mean query (0.2776 ms)
- PASS T11 node load: quiet check 0.00 busy CPUs after 1 tries; HRNN processes: foreign CPUs median 0.00 max 0.00; arc passes: median 0.00 p95 0.01 max 0.03
- FAILED: T9 timer
