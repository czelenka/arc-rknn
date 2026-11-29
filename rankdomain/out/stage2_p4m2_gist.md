# Stage-1 readout p4m2_gist (gist-960-euclidean; n = 1,000,000, d = 960, test queries 1000; W = 64, k_pd = 100, k_ref [100], HRNN K [500], served below 500)

HRNN ms: median over the passes of a cell, warm-up cell of every pass dropped; HRNN reference per (k, target): the smallest served K >= 256 that reaches the target, else the plain K = 500 file. Arc: compact tier only (the job's TIER), fastest timed cell reaching the target (3 rounds, best round per query, mean). ratio = HRNN ms / arc ms (best cells); [interp] = at equal recall on the two Pareto fronts. ndc = distance computations per query on the test half.

## Builds and memory (structure bytes per point beyond the raw vectors)

| index | build s (32 thr) | graph tier B/pt (block incl. code) | compact lists sl_k100 W64 | compact tier total | code in block B | packed code B/pt |
|---|---|---|---|---|---|---|
| arc k_ref 100 (M 16, efC 200) | 229 | 238.5 | 153.9 | 392.4 | 82 | c2m48k500 28.6 |

| K | build s | build RSS GB | plain file B/pt | plain formula 144+12K | served measured B/pt (compacted block + float32 kdist) | served incl. RkNN graph B/pt | served formula 140+8K | Table 5 140+4K | timed RSS B/pt - 4d |
|---|---|---|---|---|---|---|---|---|---|
| 500 | - | - | 6161 | 6144 | (plain) | (plain) | 4140 | 2140 | 6264 |

Served measured = `[compactForServing] elem_size` after compaction minus 4d, plus the `kdist_matrix` bytes per point (from `hrnn_time_K<K>.log`); the kdist matrix is float32 x K, so that column equals the Table 5 convention 140 + 4K. It leaves out the RkNN graph (CSR of n K_knng entries, 4 B each, plus 8 B offsets per point), which compactForServing keeps and every query reads; 'served incl. RkNN graph' adds it (AG-V_p25 N4, 2026-10-12) and equals the J2 1.3 served formula 140 + 8K plus 8.

## Speed per k and target: HRNN reference and the compact tier per k_ref

### k = 500 (truth 503,934 members over 1000 queries, mean 503.9)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K500 ef50 th500 m20 | 10.069 | 32159 | 0.9062 | 4.116 (12053) r 0.9109 | 2.45 [2.48] |
| 0.95 | K500 ef400 th500 m30 | 14.112 | 45229 | 0.9505 | 5.678 (16543) r 0.9584 | 2.49 [2.57] |
| 0.98 | K500 ef50 th500 m100 | 26.471 | 81963 | 0.9835 | 8.406 (25256) r 0.9892 | 3.15 [3.49] |
| 0.99 | K500 ef20 th500 m150 | 33.002 | 101440 | 0.9909 | 10.924 (32792) r 0.9940 | 3.02 [3.49] |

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
| 0.9 | 100 | 0.9109 | 0.9062 | 0.996 | 0.970 | 0.971 | 0.936 | 0.996 | 0.966 | 0.375 | 0.725 | 0.800 | 0.944 | 0.069 | 0.957 | 0.984 | 0.998 | 0.594 | 0.737 | 0.833 | 494/143/11417 | 2.643/21.641 | 8.057/33.772 |
| 0.95 | 100 | 0.9584 | 0.9505 | 0.996 | 0.968 | 0.985 | 0.959 | 0.996 | 0.964 | 0.732 | 0.862 | 0.909 | 0.975 | 0.130 | 0.960 | 0.984 | 0.998 | 0.727 | 0.857 | 0.818 | 494/231/15818 | 3.648/30.834 | 12.233/38.985 |
| 0.98 | 100 | 0.9892 | 0.9835 | 0.996 | 0.966 | 0.994 | 0.977 | 0.996 | 0.960 | 0.900 | 0.960 | 0.977 | 0.994 | 0.313 | 0.963 | 0.984 | 0.998 | 0.800 | 0.934 | 0.800 | 494/231/24531 | 6.068/37.214 | 23.858/66.986 |
| 0.99 | 100 | 0.9940 | 0.9909 | 0.996 | 0.966 | 0.995 | 0.980 | 0.996 | 0.959 | 0.933 | 0.980 | 0.987 | 0.997 | 0.409 | 0.964 | 0.985 | 0.998 | 0.833 | 0.966 | 0.774 | 612/98/32081 | 7.881/44.483 | 30.774/77.414 |

## Counting pass on the tuning half: fewest distance computations of a compact cell reaching the target, per k_ref (P1.3 confirmation of DP-4; simulator values in K_stage0 9b)

| target | k_ref | k500 |
|---|---|---|
| 0.95 | 100 | 15777 |
| 0.99 | 100 | 24242 |

EN-6 (HRNN): rank of the fastest timed cell among the timed cells reaching the target, ordered by the counting-pass ndc (1 = fewest); per (k, target) at the reference K:

| k | 0.9 | 0.95 | 0.98 | 0.99 |
|---|---|---|---|---|
| 500 | 1/35 (K500) | 1/25 (K500) | 1/16 (K500) | 1/9 (K500) |

## HRNN at every K (served below 500): fastest cell reaching the target, ms (ndc); '-' = not reached or k > K

### k = 500

| index | 0.9 | 0.95 | 0.98 | 0.99 |
|---|---|---|---|---|
| K 500 plain | 10.069 (32159) | 14.112 (45229) | 26.471 (81963) | 33.002 (101440) |

## check_timing.py

- PASS T1 inputs: query data/hrnn/gist-960-euclidean/query_test.fbin (HRNN ['data/hrnn/gist-960-euclidean/query_test.fbin']); truth per k: k=500 total 503934 nq 1000 vs arc [503934]; inputs.md5 present
- PASS T2 node: host {'node31'}; scaling_governor ['performance']; boost ['1']; enabled ['[always] madvise never']; defrag ['always defer defer+madvise [madvise] never']; numa_balancing ['1']; load at sta
- PASS T3 placement: node-0 share HRNN min 1.000, arc min 1.000; huge pages HRNN min 0.994, arc min 0.986; arc pinned True; HRNN physcpubind 0 True
- PASS T4 repeat: HRNN pass spread median 0.0009 p95 0.0045 (35 cells); arc round spread median 0.0008 p95 0.0057 (14 cells); round 0 above the best later round: median +0.0011
- PASS T5 warm-up: HRNN first blocks: m values [] (1 = discarded warm-up); arc fastest round histogram {0: 4, 1: 3, 2: 7}
- PASS T6 drift: HRNN sentinel vs first pass [0.0005]; arc last vs first round median -0.0010
- PASS T7 arc determinism: 14 timed cells, 0 with differing results between rounds / counting pass or recall implementations []
- PASS T7 HRNN determinism: recall of 35 timed cells (passes, sentinel) differs between passes or from the counting pass in 0 cells []; counting pass compared in 0 cells, 35 more counted on the other qu
- PASS T8 per-ndc: ns per distance computation (incl. search overhead): arc median 334, HRNN median 320, ratio 1.043; microbenchmark lifted/plain hot 1.025 cold 1.022 (lifted 254.1 ns, plain 248.5 ns co
- PASS T9 timer: timer pair 53.6 ns = 0.00016 of the fastest mean query (0.3340 ms)
- PASS T11 node load: quiet check 0.00 busy CPUs after 1 tries; HRNN processes: foreign CPUs median -0.11 max 0.00; arc passes: median 0.01 p95 0.01 max 0.03
- all checks passed (WARN = not decidable or informational)
