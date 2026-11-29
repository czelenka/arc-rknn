# Stage-1 readout r2_dbpedia_list (dbpedia_holdout; n = 973,000, d = 1536, test queries 1000; W = 64, k_pd = 100, k_ref [100], HRNN K [256, 500], served below 500)

HRNN ms: median over the passes of a cell, warm-up cell of every pass dropped; HRNN reference per (k, target): the smallest served K >= 256 that reaches the target, else the plain K = 500 file. Arc: compact tier only (the job's TIER), fastest timed cell reaching the target (3 rounds, best round per query, mean). ratio = HRNN ms / arc ms (best cells); [interp] = at equal recall on the two Pareto fronts. ndc = distance computations per query on the test half.

## Builds and memory (structure bytes per point beyond the raw vectors)

| index | build s (32 thr) | graph tier B/pt (block incl. code) | compact lists sl_k100 W64 | compact tier total | code in block B | packed code B/pt |
|---|---|---|---|---|---|---|
| arc k_ref 100 (M 16, efC 200) | 234 | 234.5 | - | - | 78 | c2m48 27.6 |

| K | build s | build RSS GB | plain file B/pt | plain formula 144+12K | served measured B/pt (compacted block + float32 kdist) | served incl. RkNN graph B/pt | served formula 140+8K | Table 5 140+4K | timed RSS B/pt - 4d |
|---|---|---|---|---|---|---|---|---|---|
| 256 | 591 | 15.6 | 3233 | 3216 | 1164 | 2196 | 2188 | 1164 | 2311 |
| 500 | 693 | 18.8 | 6160 | 6144 | (plain) | (plain) | 4140 | 2140 | 6267 |

Served measured = `[compactForServing] elem_size` after compaction minus 4d, plus the `kdist_matrix` bytes per point (from `hrnn_time_K<K>.log`); the kdist matrix is float32 x K, so that column equals the Table 5 convention 140 + 4K. It leaves out the RkNN graph (CSR of n K_knng entries, 4 B each, plus 8 B offsets per point), which compactForServing keeps and every query reads; 'served incl. RkNN graph' adds it (AG-V_p25 N4, 2026-10-12) and equals the J2 1.3 served formula 140 + 8K plus 8.

## Speed per k and target: HRNN reference and the compact tier per k_ref

### k = 100 (truth 99,792 members over 1000 queries, mean 99.8)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef20 th100 m30 | 0.968 | 2649 | 0.9018 | 0.620 (1651) r 0.9047 | 1.56 [1.59] |
| 0.95 | K256 ef100 th100 m50 | 1.694 | 4641 | 0.9536 | 1.020 (2682) r 0.9593 | 1.66 [1.79] |
| 0.98 | K256 ef200 th256 m50 | 3.399 | 9053 | 0.9820 | 1.629 (4263) r 0.9823 | 2.09 [2.22] |
| 0.99 | K256 ef200 th256 m150 | 6.195 | 15802 | 0.9903 | 2.391 (6256) r 0.9908 | 2.59 [2.59] |

### k = 256 (truth 255,618 members over 1000 queries, mean 255.6)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef50 th256 m20 | 1.511 | 4112 | 0.9102 | 1.198 (2893) r 0.9142 | 1.26 [1.42] |
| 0.95 | K256 ef100 th256 m50 | 2.891 | 7649 | 0.9628 | 1.753 (4224) r 0.9531 | 1.65 [1.62] |
| 0.98 | K256 ef200 th256 m100 | 4.849 | 12756 | 0.9811 | 3.214 (7700) r 0.9831 | 1.51 [1.66] |
| 0.99 | K256 ef400 th256 m200 | 8.230 | 21191 | 0.9903 | 4.624 (11041) r 0.9906 | 1.78 [1.79] |

## DP-6 cells (k in {10, 50, 100, 256} x targets 0.9, 0.95, 0.98, 0.99): compact tier at least as fast as the HRNN reference

| k_ref | cells decided | arc at least as fast (best cell) | same [interp] | HRNN does not reach | arc does not reach | min ratio | median ratio | max ratio | information: vs HRNN's fastest over every K incl. plain 500 |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 8 | 8 (100 %) | 8 (100 %) | 0 | 0 | 1.26 | 1.65 | 2.59 | 8 (100 %), median 1.56 |

## DP-3: compact-tier time per k_ref relative to the best k_ref at the cell (k in {10, 50, 100, 256} x targets 0.95, 0.99)

| k_ref | k10 t0.95 | k10 t0.99 | k50 t0.95 | k50 t0.99 | k100 t0.95 | k100 t0.99 | k256 t0.95 | k256 t0.99 | worst |
|---|---|---|---|---|---|---|---|---|---|
| 100 | - | - | - | - | 1.00 | 1.00 | 1.00 | 1.00 | does not reach a cell |

## Precision, F1 and per-query quantiles (best k_ref per cell; arc from `_pqc.bin` of the timed run, HRNN from its median pass)

### k = 100

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9047 | 0.9018 | 0.994 | 0.998 | 0.954 | 0.957 | 0.993 | 0.997 | 0.400 | 0.714 | 0.800 | 0.938 | 0.083 | 0.951 | 0.972 | 1.000 | 0.192 | 0.680 | 0.964 | 475/568/608 | 0.522/1.816 | 0.924/1.862 |
| 0.95 | 100 | 0.9593 | 0.9536 | 0.993 | 0.998 | 0.981 | 0.979 | 0.993 | 0.997 | 0.735 | 0.862 | 0.907 | 0.977 | 0.221 | 0.951 | 0.973 | 1.000 | 0.677 | 0.846 | 0.964 | 673/773/1236 | 0.877/3.399 | 1.632/3.150 |
| 0.98 | 100 | 0.9823 | 0.9820 | 0.993 | 0.997 | 0.990 | 0.992 | 0.993 | 0.997 | 0.850 | 0.936 | 0.958 | 0.991 | 0.413 | 0.953 | 0.973 | 1.000 | 0.804 | 0.928 | 0.963 | 673/773/2817 | 1.434/4.998 | 3.243/6.507 |
| 0.99 | 100 | 0.9908 | 0.9903 | 0.993 | 0.997 | 0.993 | 0.996 | 0.993 | 0.997 | 0.909 | 0.963 | 0.974 | 1.000 | 0.574 | 0.955 | 0.973 | 1.000 | 0.839 | 0.957 | 0.963 | 673/773/4810 | 2.121/6.688 | 5.819/12.411 |

### k = 256

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9142 | 0.9102 | 0.995 | 0.995 | 0.959 | 0.956 | 0.995 | 0.994 | 0.636 | 0.783 | 0.828 | 0.933 | 0.009 | 0.977 | 0.986 | 0.997 | 0.387 | 0.759 | 0.965 | 673/773/1447 | 1.012/4.206 | 1.437/2.868 |
| 0.95 | 100 | 0.9531 | 0.9628 | 0.995 | 0.994 | 0.978 | 0.981 | 0.995 | 0.994 | 0.780 | 0.876 | 0.909 | 0.967 | 0.032 | 0.978 | 0.986 | 0.996 | 0.744 | 0.887 | 0.967 | 673/773/2778 | 1.539/5.710 | 2.717/5.915 |
| 0.98 | 100 | 0.9831 | 0.9811 | 0.995 | 0.994 | 0.990 | 0.990 | 0.995 | 0.993 | 0.913 | 0.949 | 0.964 | 0.988 | 0.117 | 0.978 | 0.985 | 0.996 | 0.849 | 0.938 | 0.968 | 673/773/6254 | 2.840/9.377 | 4.566/9.634 |
| 0.99 | 100 | 0.9906 | 0.9903 | 0.995 | 0.994 | 0.993 | 0.994 | 0.995 | 0.993 | 0.945 | 0.972 | 0.980 | 0.993 | 0.209 | 0.978 | 0.985 | 0.996 | 0.898 | 0.963 | 0.966 | 673/773/9595 | 4.067/12.758 | 7.856/16.133 |

## Counting pass on the tuning half: fewest distance computations of a compact cell reaching the target, per k_ref (P1.3 confirmation of DP-4; simulator values in K_stage0 9b)

| target | k_ref | k8 | k10 | k16 | k32 | k50 | k100 | k150 | k200 | k256 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.95 | 100 | 1244 | 1301 | 1411 | 1535 | 1770 | 2341 | 2822 | 3261 | 3875 |
| 0.99 | 100 | 4061 | 4101 | 4264 | 4480 | 4972 | 6261 | 7389 | 8316 | 10956 |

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
