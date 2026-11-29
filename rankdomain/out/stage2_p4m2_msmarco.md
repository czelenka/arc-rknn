# Stage-1 readout p4m2_msmarco (msmarco_holdout; n = 999,000, d = 1024, test queries 500; W = 64, k_pd = 100, k_ref [100], HRNN K [500], served below 500)

HRNN ms: median over the passes of a cell, warm-up cell of every pass dropped; HRNN reference per (k, target): the smallest served K >= 256 that reaches the target, else the plain K = 500 file. Arc: compact tier only (the job's TIER), fastest timed cell reaching the target (3 rounds, best round per query, mean). ratio = HRNN ms / arc ms (best cells); [interp] = at equal recall on the two Pareto fronts. ndc = distance computations per query on the test half.

## Builds and memory (structure bytes per point beyond the raw vectors)

| index | build s (32 thr) | graph tier B/pt (block incl. code) | compact lists sl_k100 W64 | compact tier total | code in block B | packed code B/pt |
|---|---|---|---|---|---|---|
| arc k_ref 100 (M 16, efC 200) | 141 | 238.5 | 231.4 | 469.9 | 82 | c2m48k500 31.9 |

| K | build s | build RSS GB | plain file B/pt | plain formula 144+12K | served measured B/pt (compacted block + float32 kdist) | served incl. RkNN graph B/pt | served formula 140+8K | Table 5 140+4K | timed RSS B/pt - 4d |
|---|---|---|---|---|---|---|---|---|---|
| 500 | - | - | 6160 | 6144 | (plain) | (plain) | 4140 | 2140 | 6262 |

Served measured = `[compactForServing] elem_size` after compaction minus 4d, plus the `kdist_matrix` bytes per point (from `hrnn_time_K<K>.log`); the kdist matrix is float32 x K, so that column equals the Table 5 convention 140 + 4K. It leaves out the RkNN graph (CSR of n K_knng entries, 4 B each, plus 8 B offsets per point), which compactForServing keeps and every query reads; 'served incl. RkNN graph' adds it (AG-V_p25 N4, 2026-10-12) and equals the J2 1.3 served formula 140 + 8K plus 8.

## Speed per k and target: HRNN reference and the compact tier per k_ref

### k = 500 (truth 249,119 members over 500 queries, mean 498.2)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K500 ef10 th500 m10 | 0.707 | 2244 | 0.9099 | 1.461 (3987) r 0.9242 | 0.48 [0.51] |
| 0.95 | K500 ef50 th500 m20 | 1.291 | 4124 | 0.9512 | 2.131 (5781) r 0.9670 | 0.61 [0.69] |
| 0.98 | K500 ef10 th500 m100 | 4.114 | 12515 | 0.9884 | 3.549 (9535) r 0.9870 | 1.16 [0.96] |
| 0.99 | K500 ef50 th500 m150 | 5.585 | 16736 | 0.9927 | 5.570 (14851) r 0.9937 | 1.00 [1.17] |

## DP-6 cells (k in {10, 50, 100, 256} x targets 0.9, 0.95, 0.98, 0.99): compact tier at least as fast as the HRNN reference

| k_ref | cells decided | arc at least as fast (best cell) | same [interp] | HRNN does not reach | arc does not reach | min ratio | median ratio | max ratio | information: vs HRNN's fastest over every K incl. plain 500 |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 0 | 0 (0 %) | 0 (0 %) | 0 | 0 | - | - | - | 0 (0 %), median - |

## DP-3: compact-tier time per k_ref relative to the best k_ref at the cell (k in {10, 50, 100, 256} x targets 0.95, 0.99)

| k_ref | k10 t0.95 | k10 t0.99 | k50 t0.95 | k50 t0.99 | k100 t0.95 | k100 t0.99 | k256 t0.95 | k256 t0.99 | worst |
|---|---|---|---|---|---|---|---|---|---|
| 100 | - | - | - | - | - | - | - | - | does not reach a cell |

## Precision, F1 and per-query quantiles (best k_ref per cell; arc from `_pqc.bin` of the timed run, HRNN from its median pass)

### k = 500

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9242 | 0.9099 | 0.995 | 0.995 | 0.964 | 0.953 | 0.995 | 0.995 | 0.407 | 0.838 | 0.871 | 0.944 | 0.000 | 0.980 | 0.987 | 0.996 | 0.517 | 0.739 | 0.971 | 397/66/3525 | 1.373/3.471 | 0.623/1.885 |
| 0.95 | 100 | 0.9670 | 0.9512 | 0.995 | 0.995 | 0.982 | 0.975 | 0.995 | 0.994 | 0.862 | 0.930 | 0.941 | 0.971 | 0.014 | 0.980 | 0.987 | 0.996 | 0.732 | 0.844 | 0.969 | 451/59/5271 | 2.004/4.749 | 1.189/3.197 |
| 0.98 | 100 | 0.9870 | 0.9884 | 0.995 | 0.993 | 0.992 | 0.992 | 0.995 | 0.991 | 0.944 | 0.969 | 0.974 | 0.990 | 0.060 | 0.980 | 0.987 | 0.995 | 0.904 | 0.960 | 0.961 | 557/25/8953 | 3.360/7.258 | 4.044/7.680 |
| 0.99 | 100 | 0.9937 | 0.9927 | 0.995 | 0.992 | 0.994 | 0.993 | 0.995 | 0.989 | 0.974 | 0.983 | 0.987 | 0.995 | 0.164 | 0.979 | 0.987 | 0.995 | 0.918 | 0.974 | 0.937 | 557/49/14245 | 5.385/11.200 | 5.545/9.945 |

## Counting pass on the tuning half: fewest distance computations of a compact cell reaching the target, per k_ref (P1.3 confirmation of DP-4; simulator values in K_stage0 9b)

| target | k_ref | k500 |
|---|---|---|
| 0.95 | 100 | 5930 |
| 0.99 | 100 | 15232 |

EN-6 (HRNN): rank of the fastest timed cell among the timed cells reaching the target, ordered by the counting-pass ndc (1 = fewest); per (k, target) at the reference K:

| k | 0.9 | 0.95 | 0.98 | 0.99 |
|---|---|---|---|---|
| 500 | 1/36 (K500) | 1/29 (K500) | 1/17 (K500) | 1/11 (K500) |

## HRNN at every K (served below 500): fastest cell reaching the target, ms (ndc); '-' = not reached or k > K

### k = 500

| index | 0.9 | 0.95 | 0.98 | 0.99 |
|---|---|---|---|---|
| K 500 plain | 0.707 (2244) | 1.291 (4124) | 4.114 (12515) | 5.585 (16736) |

## check_timing.py

- PASS T1 inputs: query data/hrnn/msmarco_holdout/query_test.fbin (HRNN ['data/hrnn/msmarco_holdout/query_test.fbin']); truth per k: k=500 total 249119 nq 500 vs arc [249119]; inputs.md5 present
- PASS T2 node: host {'node40'}; scaling_governor ['performance']; boost ['1']; enabled ['[always] madvise never']; defrag ['always defer defer+madvise [madvise] never']; numa_balancing ['1']; load at sta
- PASS T3 placement: node-0 share HRNN min 1.000, arc min 1.000; huge pages HRNN min 0.994, arc min 0.987; arc pinned True; HRNN physcpubind 0 True
- PASS T4 repeat: HRNN pass spread median 0.0019 p95 0.0044 (36 cells); arc round spread median 0.0005 p95 0.0016 (14 cells); round 0 above the best later round: median +0.0021
- PASS T5 warm-up: HRNN first blocks: m values [] (1 = discarded warm-up); arc fastest round histogram {0: 1, 1: 4, 2: 9}
- PASS T6 drift: HRNN sentinel vs first pass [0.0067]; arc last vs first round median -0.0021
- PASS T7 arc determinism: 14 timed cells, 0 with differing results between rounds / counting pass or recall implementations []
- PASS T7 HRNN determinism: recall of 36 timed cells (passes, sentinel) differs between passes or from the counting pass in 0 cells []; counting pass compared in 0 cells, 36 more counted on the other qu
- PASS T8 per-ndc: ns per distance computation (incl. search overhead): arc median 371, HRNN median 321, ratio 1.153; microbenchmark lifted/plain hot 1.018 cold 1.010 (lifted 272.3 ns, plain 269.8 ns co
- PASS T9 timer: timer pair 53.4 ns = 0.00027 of the fastest mean query (0.1954 ms)
- PASS T11 node load: quiet check 0.01 busy CPUs after 1 tries; HRNN processes: foreign CPUs median 0.09 max 0.18; arc passes: median 0.01 p95 0.03 max 0.14
- all checks passed (WARN = not decidable or informational)
