# Stage-1 readout p25_sift (sift-128-euclidean; n = 1,000,000, d = 128, test queries 5000; W = 64, k_pd = 100, k_ref [100], HRNN K [500], served at every K)

HRNN ms: median over the passes of a cell, warm-up cell of every pass dropped; HRNN reference per (k, target): the smallest served K >= 256 that reaches the target, else the plain K = 500 file. Arc: compact tier only (the job's TIER), fastest timed cell reaching the target (3 rounds, best round per query, mean). ratio = HRNN ms / arc ms (best cells); [interp] = at equal recall on the two Pareto fronts. ndc = distance computations per query on the test half.

## Builds and memory (structure bytes per point beyond the raw vectors)

| index | build s (32 thr) | graph tier B/pt (block incl. code) | compact lists sl_k100 W64 | compact tier total | code in block B | packed code B/pt |
|---|---|---|---|---|---|---|
| arc k_ref 100 (M 16, efC 200) | 49 | 238.5 | 215.5 | 454.0 | 82 | c2m48k500 28.2 |

| K | build s | build RSS GB | plain file B/pt | plain formula 144+12K | served measured B/pt (compacted block + float32 kdist) | served incl. RkNN graph B/pt | served formula 140+8K | Table 5 140+4K | timed RSS B/pt - 4d |
|---|---|---|---|---|---|---|---|---|---|
| 500 | - | - | 6161 | 6144 | 2140 | 4148 | 4140 | 2140 | 4259 |

Served measured = `[compactForServing] elem_size` after compaction minus 4d, plus the `kdist_matrix` bytes per point (from `hrnn_time_K<K>.log`); the kdist matrix is float32 x K, so that column equals the Table 5 convention 140 + 4K. It leaves out the RkNN graph (CSR of n K_knng entries, 4 B each, plus 8 B offsets per point), which compactForServing keeps and every query reads; 'served incl. RkNN graph' adds it (AG-V_p25 N4, 2026-10-12) and equals the J2 1.3 served formula 140 + 8K plus 8.

## Speed per k and target: HRNN reference and the compact tier per k_ref

### k = 500 (truth 2,532,211 members over 5000 queries, mean 506.4)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.95 | K500 ef100 th500 m20 | 1.154 | 9042 | 0.9538 | 1.196 (5813) r 0.9615 | 0.96 [0.98] |
| 0.99 | K500 ef50 th500 m100 | 3.091 | 21951 | 0.9963 | 2.025 (9627) r 0.9906 | 1.53 [1.19] |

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
| 0.95 | 100 | 0.9615 | 0.9538 | 0.996 | 0.996 | 0.982 | 0.974 | 0.996 | 0.995 | 0.839 | 0.908 | 0.927 | 0.969 | 0.018 | 0.982 | 0.989 | 0.997 | 0.810 | 0.865 | 0.970 | 375/158/5280 | 1.008/3.685 | 1.085/2.475 |
| 0.99 | 100 | 0.9906 | 0.9963 | 0.996 | 0.993 | 0.994 | 0.995 | 0.996 | 0.991 | 0.955 | 0.975 | 0.981 | 0.993 | 0.142 | 0.982 | 0.989 | 0.997 | 0.965 | 0.983 | 0.944 | 652/86/8888 | 1.766/5.933 | 2.976/6.113 |

## Counting pass on the tuning half: fewest distance computations of a compact cell reaching the target, per k_ref (P1.3 confirmation of DP-4; simulator values in K_stage0 9b)

| target | k_ref | k10 | k100 | k256 | k500 |
|---|---|---|---|---|---|
| 0.95 | 100 | 1262 | 2679 | 4125 | 5737 |
| 0.99 | 100 | 2828 | 5047 | 7127 | 9518 |

EN-6 (HRNN): rank of the fastest timed cell among the timed cells reaching the target, ordered by the counting-pass ndc (1 = fewest); per (k, target) at the reference K:

| k | 0.95 | 0.99 |
|---|---|---|
| 500 | 1/21 (K500) | 1/11 (K500) |

## HRNN at every K (served below 500): fastest cell reaching the target, ms (ndc); '-' = not reached or k > K

### k = 500

| index | 0.95 | 0.99 |
|---|---|---|
| K 500 served | 1.154 (9042) | 3.091 (21951) |

## check_timing.py

- PASS T1 inputs: query data/hrnn/sift-128-euclidean/query_test.fbin (HRNN ['data/hrnn/sift-128-euclidean/query_test.fbin']); truth per k: k=500 total 2532211 nq 5000 vs arc [2532211]; inputs.md5 presen
- PASS T2 node: host {'node43'}; scaling_governor ['performance']; boost ['1']; enabled ['[always] madvise never']; defrag ['always defer defer+madvise [madvise] never']; numa_balancing ['1']; load at sta
- PASS T3 placement: node-0 share HRNN min 1.000, arc min 1.000; huge pages HRNN min 0.987, arc min 0.951; arc pinned True; HRNN physcpubind 0 True
- PASS T4 repeat: HRNN pass spread median 0.0051 p95 0.0076 (21 cells); arc round spread median 0.0095 p95 0.0545 (8 cells); round 0 above the best later round: median -0.0013
- PASS T5 warm-up: HRNN first blocks: m values [] (1 = discarded warm-up); arc fastest round histogram {0: 5, 2: 3}
- PASS T6 drift: HRNN sentinel vs first pass [0.0044]; arc last vs first round median +0.0027
- PASS T7 arc determinism: 8 timed cells, 0 with differing results between rounds / counting pass or recall implementations []
- PASS T7 HRNN determinism: recall of 21 timed cells (passes, sentinel) differs between passes or from the counting pass in 0 cells []; counting pass compared in 0 cells, 21 more counted on the other qu
- WARN T8 per-ndc: ns per distance computation (incl. search overhead): arc median 209, HRNN median 140, ratio 1.500; microbenchmark lifted/plain hot 1.133 cold 1.066 (lifted 70.5 ns, plain 66.2 ns cold
- PASS T9 timer: timer pair 53.3 ns = 0.00046 of the fastest mean query (0.1150 ms)
- PASS T11 node load: quiet check 0.01 busy CPUs after 1 tries; HRNN processes: foreign CPUs median 0.02 max 0.04; arc passes: median 0.01 p95 0.02 max 0.03
- all checks passed (WARN = not decidable or informational)
