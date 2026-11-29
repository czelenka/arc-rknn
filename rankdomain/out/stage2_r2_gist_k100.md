# Stage-1 readout r2_gist_k100 (gist-960-euclidean; n = 1,000,000, d = 960, test queries 1000; W = 64, k_pd = 100, k_ref [100], HRNN K [256, 500], served below 500)

HRNN ms: median over the passes of a cell, warm-up cell of every pass dropped; HRNN reference per (k, target): the smallest served K >= 256 that reaches the target, else the plain K = 500 file. Arc: compact tier only (the job's TIER), fastest timed cell reaching the target (3 rounds, best round per query, mean). ratio = HRNN ms / arc ms (best cells); [interp] = at equal recall on the two Pareto fronts. ndc = distance computations per query on the test half.

## Builds and memory (structure bytes per point beyond the raw vectors)

| index | build s (32 thr) | graph tier B/pt (block incl. code) | compact lists sl_k100 W64 | compact tier total | code in block B | packed code B/pt |
|---|---|---|---|---|---|---|
| arc k_ref 100 (M 16, efC 200) | 230 | 234.5 | 153.9 | 388.4 | 78 | c2m48 27.2 |

| K | build s | build RSS GB | plain file B/pt | plain formula 144+12K | served measured B/pt (compacted block + float32 kdist) | served incl. RkNN graph B/pt | served formula 140+8K | Table 5 140+4K | timed RSS B/pt - 4d |
|---|---|---|---|---|---|---|---|---|---|
| 256 | 623 | 11.7 | 3233 | 3216 | 1164 | 2196 | 2188 | 1164 | 2308 |
| 500 | - | - | 6161 | 6144 | (plain) | (plain) | 4140 | 2140 | 6264 |

Served measured = `[compactForServing] elem_size` after compaction minus 4d, plus the `kdist_matrix` bytes per point (from `hrnn_time_K<K>.log`); the kdist matrix is float32 x K, so that column equals the Table 5 convention 140 + 4K. It leaves out the RkNN graph (CSR of n K_knng entries, 4 B each, plus 8 B offsets per point), which compactForServing keeps and every query reads; 'served incl. RkNN graph' adds it (AG-V_p25 N4, 2026-10-12) and equals the J2 1.3 served formula 140 + 8K plus 8.

## Speed per k and target: HRNN reference and the compact tier per k_ref

### k = 100 (truth 99,911 members over 1000 queries, mean 99.9)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef100 th256 m20 | 6.690 | 21058 | 0.9065 | 2.056 (6556) r 0.9096 | 3.25 [3.37] |
| 0.95 | K256 ef200 th200 m50 | 10.609 | 33349 | 0.9560 | 2.863 (9072) r 0.9521 | 3.71 [3.68] |
| 0.98 | K256 ef400 th200 m100 | 16.923 | 52595 | 0.9861 | 4.320 (13619) r 0.9810 | 3.92 [3.64] |
| 0.99 | K256 ef400 th256 m100 | 19.495 | 60223 | 0.9918 | 5.817 (17172) r 0.9901 | 3.35 [3.29] |

## DP-6 cells (k in {10, 50, 100, 256} x targets 0.9, 0.95, 0.98, 0.99): compact tier at least as fast as the HRNN reference

| k_ref | cells decided | arc at least as fast (best cell) | same [interp] | HRNN does not reach | arc does not reach | min ratio | median ratio | max ratio | information: vs HRNN's fastest over every K incl. plain 500 |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 4 | 4 (100 %) | 4 (100 %) | 0 | 0 | 3.25 | 3.53 | 3.92 | 4 (100 %), median 3.13 |

## DP-3: compact-tier time per k_ref relative to the best k_ref at the cell (k in {10, 50, 100, 256} x targets 0.95, 0.99)

| k_ref | k10 t0.95 | k10 t0.99 | k50 t0.95 | k50 t0.99 | k100 t0.95 | k100 t0.99 | k256 t0.95 | k256 t0.99 | worst |
|---|---|---|---|---|---|---|---|---|---|
| 100 | - | - | - | - | 1.00 | 1.00 | - | - | does not reach a cell |

## Precision, F1 and per-query quantiles (best k_ref per cell; arc from `_pqc.bin` of the timed run, HRNN from its median pass)

### k = 100

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9096 | 0.9065 | 0.994 | 0.982 | 0.968 | 0.947 | 0.993 | 0.980 | 0.154 | 0.667 | 0.789 | 0.954 | 0.256 | 0.909 | 0.972 | 1.000 | 0.333 | 0.706 | 0.800 | 484/233/5839 | 1.331/10.601 | 5.375/22.157 |
| 0.95 | 100 | 0.9521 | 0.9560 | 0.994 | 0.981 | 0.981 | 0.971 | 0.993 | 0.980 | 0.500 | 0.818 | 0.879 | 0.983 | 0.391 | 0.909 | 0.972 | 1.000 | 0.500 | 0.833 | 0.800 | 484/233/8355 | 1.944/13.427 | 9.028/32.006 |
| 0.98 | 100 | 0.9810 | 0.9861 | 0.994 | 0.980 | 0.990 | 0.983 | 0.993 | 0.979 | 0.667 | 0.937 | 0.961 | 1.000 | 0.587 | 0.909 | 0.971 | 1.000 | 0.867 | 0.938 | 0.800 | 484/233/12902 | 2.984/19.110 | 15.160/42.452 |
| 0.99 | 100 | 0.9901 | 0.9918 | 0.993 | 0.980 | 0.993 | 0.986 | 0.993 | 0.979 | 0.875 | 0.960 | 0.979 | 1.000 | 0.678 | 0.909 | 0.971 | 1.000 | 0.880 | 0.960 | 0.800 | 607/236/16329 | 4.207/22.158 | 17.475/48.746 |

## Counting pass on the tuning half: fewest distance computations of a compact cell reaching the target, per k_ref (P1.3 confirmation of DP-4; simulator values in K_stage0 9b)

| target | k_ref | k8 | k10 | k16 | k32 | k50 | k100 | k150 | k200 | k256 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.95 | 100 | 5246 | 5101 | 5677 | 6900 | 7862 | 8283 | 9598 | 10709 | 11809 |
| 0.99 | 100 | 8742 | 8887 | 10921 | 12562 | 13802 | 16517 | 18444 | 19975 | 25800 |

EN-6 (HRNN): rank of the fastest timed cell among the timed cells reaching the target, ordered by the counting-pass ndc (1 = fewest); per (k, target) at the reference K:

| k | 0.9 | 0.95 | 0.98 | 0.99 |
|---|---|---|---|---|
| 100 | 1/29 (K256) | 1/19 (K256) | 1/10 (K256) | 1/1 (K256) |

## HRNN at every K (served below 500): fastest cell reaching the target, ms (ndc); '-' = not reached or k > K

### k = 100

| index | 0.9 | 0.95 | 0.98 | 0.99 |
|---|---|---|---|---|
| K 256 served | 6.690 (21058) | 10.609 (33349) | 16.923 (52595) | 19.495 (60223) |
| K 500 plain | 6.409 (20483) | 9.777 (31166) | 13.514 (42710) | 18.226 (57401) |

## check_timing.py

- PASS T1 inputs: query data/hrnn/gist-960-euclidean/query_test.fbin (HRNN ['data/hrnn/gist-960-euclidean/query_test.fbin']); truth per k: k=100 total 99911 nq 1000 vs arc [99911]; inputs.md5 present
- PASS T2 node: host {'node25'}; scaling_governor ['performance']; boost ['1']; enabled ['[always] madvise never']; defrag ['always defer defer+madvise [madvise] never']; numa_balancing ['1']; load at sta
- PASS T3 placement: node-0 share HRNN min 1.000, arc min 1.000; huge pages HRNN min 0.990, arc min 0.986; arc pinned True; HRNN physcpubind 0 True
- PASS T4 repeat: HRNN pass spread median 0.0006 p95 0.0041 (61 cells); arc round spread median 0.0008 p95 0.0022 (47 cells); round 0 above the best later round: median +0.0010
- PASS T5 warm-up: HRNN first blocks: m values [] (1 = discarded warm-up); arc fastest round histogram {0: 12, 1: 15, 2: 20}
- PASS T6 drift: HRNN sentinel vs first pass [0.0015]; arc last vs first round median -0.0004
- PASS T7 arc determinism: 47 timed cells, 0 with differing results between rounds / counting pass or recall implementations []
- PASS T7 HRNN determinism: recall of 61 timed cells (passes, sentinel) differs between passes or from the counting pass in 0 cells []; counting pass compared in 0 cells, 61 more counted on the other qu
- PASS T8 per-ndc: ns per distance computation (incl. search overhead): arc median 330, HRNN median 317, ratio 1.043; microbenchmark lifted/plain hot 1.044 cold 1.018 (lifted 254.3 ns, plain 249.7 ns co
- PASS T9 timer: timer pair 53.4 ns = 0.00018 of the fastest mean query (0.2986 ms)
- PASS T11 node load: quiet check 0.00 busy CPUs after 1 tries; HRNN processes: foreign CPUs median 0.00 max 0.00; arc passes: median 0.01 p95 0.01 max 0.15
- all checks passed (WARN = not decidable or informational)
