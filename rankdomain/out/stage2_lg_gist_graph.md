# Stage-1 readout lg_gist (gist-960-euclidean; n = 1,000,000, d = 960, test queries 1000; W = 64, k_pd = 100, k_ref [100], HRNN K [256, 10], served below 500)

HRNN ms: median over the passes of a cell, warm-up cell of every pass dropped; HRNN reference per (k, target): the smallest served K >= 256 that reaches the target, else the plain K = 500 file. Arc: compact tier only (the job's TIER), fastest timed cell reaching the target (3 rounds, best round per query, mean). ratio = HRNN ms / arc ms (best cells); [interp] = at equal recall on the two Pareto fronts. ndc = distance computations per query on the test half.

## Builds and memory (structure bytes per point beyond the raw vectors)

| index | build s (32 thr) | graph tier B/pt (block incl. code) | compact lists sl_k100 W64 | compact tier total | code in block B | packed code B/pt |
|---|---|---|---|---|---|---|
| arc k_ref 100 (M 16, efC 200) | 230 | 234.5 | - | - | 78 | c2m48 27.2 |

| K | build s | build RSS GB | plain file B/pt | plain formula 144+12K | served measured B/pt (compacted block + float32 kdist) | served incl. RkNN graph B/pt | served formula 140+8K | Table 5 140+4K | timed RSS B/pt - 4d |
|---|---|---|---|---|---|---|---|---|---|
| 256 | 623 | 11.7 | 3233 | 3216 | 1164 | 2196 | 2188 | 1164 | 2308 |
| 10 | 479 | 8.0 | 281 | 264 | 180 | 228 | 220 | 180 | 340 |

Served measured = `[compactForServing] elem_size` after compaction minus 4d, plus the `kdist_matrix` bytes per point (from `hrnn_time_K<K>.log`); the kdist matrix is float32 x K, so that column equals the Table 5 convention 140 + 4K. It leaves out the RkNN graph (CSR of n K_knng entries, 4 B each, plus 8 B offsets per point), which compactForServing keeps and every query reads; 'served incl. RkNN graph' adds it (AG-V_p25 N4, 2026-10-12) and equals the J2 1.3 served formula 140 + 8K plus 8.

## Speed per k and target: HRNN reference and the compact tier per k_ref

### k = 10 (truth 9,925 members over 1000 queries, mean 9.9)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef50 th256 m10 | 3.925 | 12572 | 0.9082 | 1.916 (6906) r 0.9303 | 2.05 [2.02] |
| 0.95 | K256 ef200 th200 m20 | 5.849 | 19065 | 0.9513 | 2.578 (9207) r 0.9519 | 2.27 [2.31] |
| 0.98 | K256 ef200 th256 m30 | 8.868 | 28513 | 0.9824 | none reaches | - [-] |
| 0.99 | K256 ef400 th200 m50 | 11.134 | 35891 | 0.9908 | none reaches | - [-] |
| 0.995 | K256 ef400 th256 m50 | 12.884 | 41257 | 0.9958 | none reaches | - [-] |

### k = 50 (truth 49,912 members over 1000 queries, mean 49.9)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef100 th200 m20 | 5.579 | 17854 | 0.9072 | 2.490 (8846) r 0.9000 | 2.24 [2.24] |
| 0.95 | K256 ef100 th256 m30 | 8.629 | 27297 | 0.9513 | none reaches | - [-] |
| 0.98 | K256 ef400 th256 m50 | 12.959 | 41257 | 0.9849 | none reaches | - [-] |
| 0.99 | K256 ef400 th200 m100 | 16.739 | 52595 | 0.9919 | none reaches | - [-] |
| 0.995 | K256 ef800 th256 m100 | 20.608 | 64917 | 0.9962 | none reaches | - [-] |

### k = 100 (truth 99,911 members over 1000 queries, mean 99.9)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef100 th256 m20 | 6.666 | 21058 | 0.9065 | 3.461 (11425) r 0.9011 | 1.93 [1.93] |
| 0.95 | K256 ef200 th200 m50 | 10.576 | 33349 | 0.9560 | none reaches | - [-] |
| 0.98 | K256 ef400 th200 m100 | 16.873 | 52595 | 0.9861 | none reaches | - [-] |
| 0.99 | K256 ef400 th256 m100 | 19.431 | 60223 | 0.9918 | none reaches | - [-] |
| 0.995 | K256 ef400 th256 m150 | 24.319 | 74541 | 0.9966 | none reaches | - [-] |

### k = 256 (truth 257,570 members over 1000 queries, mean 257.6)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef100 th256 m30 | 8.581 | 27297 | 0.9059 | 5.422 (16209) r 0.9131 | 1.58 [1.58] |
| 0.95 | K256 ef400 th256 m50 | 12.880 | 41257 | 0.9516 | none reaches | - [-] |
| 0.98 | K256 ef50 th256 m150 | 23.113 | 71784 | 0.9812 | none reaches | - [-] |
| 0.99 | K256 ef400 th256 m200 | 27.914 | 86312 | 0.9901 | none reaches | - [-] |
| 0.995 | none reaches | - | - | - | none reaches | - [-] |

## DP-6 cells (k in {10, 50, 100, 256} x targets 0.9, 0.95, 0.98, 0.99): compact tier at least as fast as the HRNN reference

| k_ref | cells decided | arc at least as fast (best cell) | same [interp] | HRNN does not reach | arc does not reach | min ratio | median ratio | max ratio | information: vs HRNN's fastest over every K incl. plain 500 |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 16 | 5 (31 %) | 5 (31 %) | 0 | 11 | 1.58 | 2.05 | 2.27 | 5 (31 %), median 2.05 |

## DP-3: compact-tier time per k_ref relative to the best k_ref at the cell (k in {10, 50, 100, 256} x targets 0.95, 0.99)

| k_ref | k10 t0.95 | k10 t0.99 | k50 t0.95 | k50 t0.99 | k100 t0.95 | k100 t0.99 | k256 t0.95 | k256 t0.99 | worst |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 1.00 | - | - | - | - | - | - | - | does not reach a cell |

## Precision, F1 and per-query quantiles (best k_ref per cell; arc from `_pqc.bin` of the timed run, HRNN from its median pass)

### k = 10

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9303 | 0.9082 | 0.997 | 0.992 | 0.976 | 0.948 | 0.998 | 0.993 | 0.000 | 0.600 | 0.800 | 1.000 | 0.693 | 0.911 | 1.000 | 1.000 | 0.000 | 0.538 | 0.750 | 0/0/0 | 1.591/5.718 | 2.947/14.275 |
| 0.95 | 100 | 0.9519 | 0.9513 | 0.997 | 0.992 | 0.983 | 0.973 | 0.998 | 0.993 | 0.000 | 0.714 | 0.857 | 1.000 | 0.756 | 0.917 | 1.000 | 1.000 | 0.000 | 0.750 | 0.800 | 0/0/0 | 2.220/7.091 | 4.815/18.874 |

### k = 50

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9000 | 0.9072 | 0.997 | 0.987 | 0.974 | 0.948 | 0.997 | 0.983 | 0.000 | 0.500 | 0.733 | 0.963 | 0.343 | 0.963 | 0.985 | 1.000 | 0.333 | 0.667 | 0.750 | 0/0/0 | 1.932/8.904 | 4.477/18.182 |

### k = 100

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9011 | 0.9065 | 0.994 | 0.982 | 0.974 | 0.947 | 0.993 | 0.980 | 0.000 | 0.545 | 0.750 | 0.956 | 0.225 | 0.900 | 0.970 | 1.000 | 0.333 | 0.706 | 0.800 | 0/0/0 | 2.530/13.636 | 5.356/21.536 |

### k = 256

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9131 | 0.9059 | 0.995 | 0.968 | 0.979 | 0.939 | 0.995 | 0.965 | 0.333 | 0.667 | 0.797 | 0.955 | 0.098 | 0.941 | 0.981 | 1.000 | 0.500 | 0.714 | 0.778 | 0/0/0 | 4.035/21.658 | 7.065/27.929 |

## Counting pass on the tuning half: fewest distance computations of a compact cell reaching the target, per k_ref (P1.3 confirmation of DP-4; simulator values in K_stage0 9b)

| target | k_ref | k8 | k10 | k16 | k32 | k50 | k100 | k150 | k200 | k256 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.95 | 100 | - | - | - | - | - | - | - | - | - |
| 0.99 | 100 | - | - | - | - | - | - | - | - | - |

EN-6 (HRNN): rank of the fastest timed cell among the timed cells reaching the target, ordered by the counting-pass ndc (1 = fewest); per (k, target) at the reference K:

| k | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| 10 | 1/47 (K256) | 1/37 (K256) | 1/27 (K256) | 1/20 (K256) | 1/7 (K256) |
| 50 | 1/49 (K256) | 1/38 (K256) | 1/30 (K256) | 1/21 (K256) | 1/8 (K256) |
| 100 | 1/41 (K256) | 1/31 (K256) | 1/22 (K256) | 1/13 (K256) | 1/4 (K256) |
| 256 | 1/32 (K256) | 1/23 (K256) | 1/14 (K256) | 1/2 (K256) | - |

## HRNN at every K (served below 500): fastest cell reaching the target, ms (ndc); '-' = not reached or k > K

### k = 10

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 3.925 (12572) | 5.849 (19065) | 8.868 (28513) | 11.134 (35891) | 12.884 (41257) |
| K 10 served | - | - | - | - | - |

### k = 50

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 5.579 (17854) | 8.629 (27297) | 12.959 (41257) | 16.739 (52595) | 20.608 (64917) |
| K 10 served | - | - | - | - | - |

### k = 100

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 6.666 (21058) | 10.576 (33349) | 16.873 (52595) | 19.431 (60223) | 24.319 (74541) |
| K 10 served | - | - | - | - | - |

### k = 256

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 8.581 (27297) | 12.880 (41257) | 23.113 (71784) | 27.914 (86312) | - |
| K 10 served | - | - | - | - | - |

## check_timing.py

- PASS T1 inputs: query data/hrnn/gist-960-euclidean/query_test.fbin (HRNN ['data/hrnn/gist-960-euclidean/query_test.fbin']); truth per k: k=10 total 9925 nq 1000, k=50 total 49912 nq 1000, k=100 total 
- PASS T2 node: host {'node27'}; scaling_governor ['performance']; boost ['1']; enabled ['[always] madvise never']; defrag ['always defer defer+madvise [madvise] never']; numa_balancing ['1']; load at sta
- WARN T2 load: 1-min load 23.95 at start: other processes on the node
- PASS T3 placement: node-0 share HRNN min 1.000, arc min 1.000; huge pages HRNN min 0.985, arc min 0.986; arc pinned True; HRNN physcpubind 0 True
- PASS T4 repeat: HRNN pass spread median 0.0006 p95 0.0037 (175 cells); arc round spread median 0.0007 p95 0.0020 (63 cells); round 0 above the best later round: median +0.0005
- PASS T5 warm-up: HRNN first blocks: m values [] (1 = discarded warm-up); arc fastest round histogram {0: 18, 1: 28, 2: 17}
- PASS T6 drift: HRNN sentinel vs first pass [0.0033]; arc last vs first round median -0.0000
- PASS T7 arc determinism: 63 timed cells, 0 with differing results between rounds / counting pass or recall implementations []
- PASS T7 HRNN determinism: recall of 175 timed cells (passes, sentinel) differs between passes or from the counting pass in 0 cells []; counting pass compared in 0 cells, 175 more counted on the other 
- PASS T8 per-ndc: ns per distance computation (incl. search overhead): arc median 317, HRNN median 318, ratio 0.997; microbenchmark lifted/plain hot 1.057 cold 1.021 (lifted 255.3 ns, plain 250.0 ns co
- PASS T9 timer: timer pair 53.4 ns = 0.00018 of the fastest mean query (0.2925 ms)
- PASS T11 node load: quiet check 0.00 busy CPUs after 1 tries; HRNN processes: foreign CPUs median -0.03 max 0.00; arc passes: median 0.01 p95 0.02 max 0.06
- all checks passed (WARN = not decidable or informational)
