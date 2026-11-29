# Stage-1 readout p23_sift10m_hm (sift10m; n = 10,000,000, d = 128, test queries 5000; W = 64, k_pd = 100, k_ref [100], HRNN K [256, 500], served at every K)

HRNN ms: median over the passes of a cell, warm-up cell of every pass dropped; HRNN reference per (k, target): the smallest served K >= 256 that reaches the target, else the plain K = 500 file. Arc: compact tier only (the job's TIER), fastest timed cell reaching the target (3 rounds, best round per query, mean). ratio = HRNN ms / arc ms (best cells); [interp] = at equal recall on the two Pareto fronts. ndc = distance computations per query on the test half.

## Builds and memory (structure bytes per point beyond the raw vectors)

| index | build s (32 thr) | graph tier B/pt (block incl. code) | compact lists sl_k100 W64 | compact tier total | code in block B | packed code B/pt |
|---|---|---|---|---|---|---|
| arc k_ref 100 (M 16, efC 200) | 406 | 234.5 | 222.2 | 456.8 | 78 | c2m48 26.8 |

| K | build s | build RSS GB | plain file B/pt | plain formula 144+12K | served measured B/pt (compacted block + float32 kdist) | served incl. RkNN graph B/pt | served formula 140+8K | Table 5 140+4K | timed RSS B/pt - 4d |
|---|---|---|---|---|---|---|---|---|---|
| 256 | 1387 | 54.1 | 3233 | 3216 | 1164 | 2196 | 2188 | 1164 | 2296 |
| 500 | 2170 | 103.2 | 8160 | 6144 | 2140 | 6148 | 4140 | 2140 | 6248 |

Served measured = `[compactForServing] elem_size` after compaction minus 4d, plus the `kdist_matrix` bytes per point (from `hrnn_time_K<K>.log`); the kdist matrix is float32 x K, so that column equals the Table 5 convention 140 + 4K. It leaves out the RkNN graph (CSR of n K_knng entries, 4 B each, plus 8 B offsets per point), which compactForServing keeps and every query reads; 'served incl. RkNN graph' adds it (AG-V_p25 N4, 2026-10-12) and equals the J2 1.3 served formula 140 + 8K plus 8.

## Speed per k and target: HRNN reference and the compact tier per k_ref

### k = 10 (truth 48,483 members over 5000 queries, mean 9.7)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.95 | K256 ef100 th100 m30 | 0.609 | 5051 | 0.9559 | 0.401 (2442) r 0.9547 | 1.52 [1.54] |
| 0.99 | K256 ef200 th256 m30 | 1.285 | 10172 | 0.9904 | 0.860 (5041) r 0.9933 | 1.49 [1.55] |

### k = 100 (truth 493,781 members over 5000 queries, mean 98.8)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.95 | K256 ef100 th256 m30 | 1.142 | 8582 | 0.9566 | 0.932 (5258) r 0.9667 | 1.23 [1.27] |
| 0.99 | K256 ef10 th256 m100 | 2.649 | 17876 | 0.9902 | 1.613 (8993) r 0.9912 | 1.64 [1.67] |

### k = 256 (truth 1,265,476 members over 5000 queries, mean 253.1)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.95 | K256 ef100 th256 m50 | 1.596 | 11632 | 0.9561 | 1.560 (7970) r 0.9711 | 1.02 [1.06] |
| 0.99 | K256 ef200 th256 m150 | 3.684 | 24926 | 0.9906 | 2.540 (12765) r 0.9902 | 1.45 [1.43] |

## DP-6 cells (k in {10, 50, 100, 256} x targets 0.9, 0.95, 0.98, 0.99): compact tier at least as fast as the HRNN reference

| k_ref | cells decided | arc at least as fast (best cell) | same [interp] | HRNN does not reach | arc does not reach | min ratio | median ratio | max ratio | information: vs HRNN's fastest over every K incl. plain 500 |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 6 | 6 (100 %) | 6 (100 %) | 0 | 0 | 1.02 | 1.47 | 1.64 | 6 (100 %), median 1.40 |

## DP-3: compact-tier time per k_ref relative to the best k_ref at the cell (k in {10, 50, 100, 256} x targets 0.95, 0.99)

| k_ref | k10 t0.95 | k10 t0.99 | k50 t0.95 | k50 t0.99 | k100 t0.95 | k100 t0.99 | k256 t0.95 | k256 t0.99 | worst |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 1.00 | 1.00 | - | - | 1.00 | 1.00 | 1.00 | 1.00 | does not reach a cell |

## Precision, F1 and per-query quantiles (best k_ref per cell; arc from `_pqc.bin` of the timed run, HRNN from its median pass)

### k = 10

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.95 | 100 | 0.9547 | 0.9559 | 0.997 | 1.000 | 0.984 | 0.984 | 0.997 | 1.000 | 0.400 | 0.714 | 0.842 | 1.000 | 0.785 | 0.917 | 1.000 | 1.000 | 0.500 | 0.750 | 1.000 | 434/174/1833 | 0.371/0.859 | 0.600/0.953 |
| 0.99 | 100 | 0.9933 | 0.9904 | 0.997 | 1.000 | 0.997 | 0.997 | 0.997 | 1.000 | 0.833 | 1.000 | 1.000 | 1.000 | 0.963 | 0.917 | 1.000 | 1.000 | 0.750 | 1.000 | 1.000 | 752/159/4131 | 0.802/1.673 | 1.258/2.065 |

### k = 100

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.95 | 100 | 0.9667 | 0.9566 | 0.993 | 0.999 | 0.986 | 0.982 | 0.993 | 0.998 | 0.762 | 0.882 | 0.920 | 0.981 | 0.247 | 0.952 | 0.973 | 1.000 | 0.750 | 0.850 | 0.968 | 752/159/4347 | 0.862/2.200 | 1.118/1.952 |
| 0.99 | 100 | 0.9912 | 0.9902 | 0.993 | 0.999 | 0.993 | 0.996 | 0.993 | 0.998 | 0.909 | 0.960 | 0.975 | 1.000 | 0.602 | 0.950 | 0.973 | 1.000 | 0.889 | 0.950 | 0.966 | 752/159/8083 | 1.499/3.681 | 2.583/4.595 |

### k = 256

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.95 | 100 | 0.9711 | 0.9561 | 0.996 | 0.997 | 0.987 | 0.980 | 0.996 | 0.996 | 0.850 | 0.914 | 0.939 | 0.980 | 0.060 | 0.975 | 0.985 | 0.997 | 0.778 | 0.865 | 0.966 | 752/159/7060 | 1.444/3.780 | 1.559/2.768 |
| 0.99 | 100 | 0.9902 | 0.9906 | 0.996 | 0.996 | 0.994 | 0.994 | 0.995 | 0.995 | 0.938 | 0.968 | 0.977 | 0.994 | 0.254 | 0.974 | 0.985 | 0.997 | 0.910 | 0.961 | 0.964 | 752/159/11855 | 2.350/6.020 | 3.596/6.411 |

## Counting pass on the tuning half: fewest distance computations of a compact cell reaching the target, per k_ref (P1.3 confirmation of DP-4; simulator values in K_stage0 9b)

| target | k_ref | k10 | k100 | k256 |
|---|---|---|---|---|
| 0.95 | 100 | 2472 | 5320 | 8123 |
| 0.99 | 100 | 5074 | 9098 | 12989 |

EN-6 (HRNN): rank of the fastest timed cell among the timed cells reaching the target, ordered by the counting-pass ndc (1 = fewest); per (k, target) at the reference K:

| k | 0.95 | 0.99 |
|---|---|---|
| 10 | 1/21 (K256) | 2/7 (K256) |
| 100 | 1/21 (K256) | 1/11 (K256) |
| 256 | 1/20 (K256) | 1/10 (K256) |

## HRNN at every K (served below 500): fastest cell reaching the target, ms (ndc); '-' = not reached or k > K

### k = 10

| index | 0.95 | 0.99 |
|---|---|---|
| K 256 served | 0.609 (5051) | 1.285 (10172) |
| K 500 served | 0.543 (4368) | 1.269 (9485) |

### k = 100

| index | 0.95 | 0.99 |
|---|---|---|
| K 256 served | 1.142 (8582) | 2.649 (17876) |
| K 500 served | 1.135 (8584) | 2.642 (17881) |

### k = 256

| index | 0.95 | 0.99 |
|---|---|---|
| K 256 served | 1.596 (11632) | 3.684 (24926) |
| K 500 served | 1.617 (11633) | 3.733 (24932) |

## check_timing.py

- PASS T1 inputs: query data/hrnn/sift10m/query_test.fbin (HRNN ['data/hrnn/sift10m/query_test.fbin']); truth per k: k=10 total 48483 nq 5000, k=100 total 493781 nq 5000, k=256 total 1265476 nq 5000 vs 
- PASS T2 node: host {'node39'}; scaling_governor ['performance']; boost ['1']; enabled ['[always] madvise never']; defrag ['always defer defer+madvise [madvise] never']; numa_balancing ['1']; load at sta
- PASS T3 placement: node-0 share HRNN min 1.000, arc min 1.000; huge pages HRNN min 0.986, arc min 0.968; arc pinned True; HRNN physcpubind 0 True
- PASS T4 repeat: HRNN pass spread median 0.0009 p95 0.0022 (125 cells); arc round spread median 0.0019 p95 0.0052 (24 cells); round 0 above the best later round: median +0.0040
- PASS T5 warm-up: HRNN first blocks: m values [] (1 = discarded warm-up); arc fastest round histogram {1: 15, 2: 9}
- PASS T6 drift: HRNN sentinel vs first pass [0.0025]; arc last vs first round median -0.0026
- PASS T7 arc determinism: 24 timed cells, 0 with differing results between rounds / counting pass or recall implementations []
- PASS T7 HRNN determinism: recall of 125 timed cells (passes, sentinel) differs between passes or from the counting pass in 0 cells []; counting pass compared in 0 cells, 125 more counted on the other 
- PASS T8 per-ndc: ns per distance computation (incl. search overhead): arc median 183, HRNN median 140, ratio 1.308; microbenchmark lifted/plain hot 1.167 cold 1.070 (lifted 78.7 ns, plain 73.6 ns cold
- PASS T9 timer: timer pair 53.4 ns = 0.00045 of the fastest mean query (0.1197 ms)
- PASS T11 node load: quiet check 0.00 busy CPUs after 1 tries; HRNN processes: foreign CPUs median 0.00 max 0.01; arc passes: median 0.01 p95 0.02 max 0.04
- all checks passed (WARN = not decidable or informational)
