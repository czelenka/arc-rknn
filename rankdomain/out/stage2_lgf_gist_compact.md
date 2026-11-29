# Stage-1 readout lgf_gist (gist-960-euclidean; n = 1,000,000, d = 960, test queries 1000; W = 64, k_pd = 100, k_ref [100], HRNN K [256, 10], served below 500)

HRNN ms: median over the passes of a cell, warm-up cell of every pass dropped; HRNN reference per (k, target): the smallest served K >= 256 that reaches the target, else the plain K = 500 file. Arc: compact tier only (the job's TIER), fastest timed cell reaching the target (3 rounds, best round per query, mean). ratio = HRNN ms / arc ms (best cells); [interp] = at equal recall on the two Pareto fronts. ndc = distance computations per query on the test half.

## Builds and memory (structure bytes per point beyond the raw vectors)

| index | build s (32 thr) | graph tier B/pt (block incl. code) | compact lists sl_k100 W64 | compact tier total | code in block B | packed code B/pt |
|---|---|---|---|---|---|---|
| arc k_ref 100 (M 16, efC 200) | 230 | 234.5 | 153.9 | 388.4 | 78 | c2m48 27.2 |

| K | build s | build RSS GB | plain file B/pt | plain formula 144+12K | served measured B/pt (compacted block + float32 kdist) | served incl. RkNN graph B/pt | served formula 140+8K | Table 5 140+4K | timed RSS B/pt - 4d |
|---|---|---|---|---|---|---|---|---|---|
| 256 | 623 | 11.7 | 3233 | 3216 | 1164 | 2196 | 2188 | 1164 | 2308 |
| 10 | - | - | 281 | 264 | 180 | 228 | 220 | 180 | 340 |

Served measured = `[compactForServing] elem_size` after compaction minus 4d, plus the `kdist_matrix` bytes per point (from `hrnn_time_K<K>.log`); the kdist matrix is float32 x K, so that column equals the Table 5 convention 140 + 4K. It leaves out the RkNN graph (CSR of n K_knng entries, 4 B each, plus 8 B offsets per point), which compactForServing keeps and every query reads; 'served incl. RkNN graph' adds it (AG-V_p25 N4, 2026-10-12) and equals the J2 1.3 served formula 140 + 8K plus 8.

## Speed per k and target: HRNN reference and the compact tier per k_ref

### k = 10 (truth 9,925 members over 1000 queries, mean 9.9)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef50 th256 m10 | 3.945 | 12572 | 0.9082 | 1.204 (3982) r 0.9136 | 3.28 [3.30] |
| 0.95 | K256 ef200 th200 m20 | 5.867 | 19065 | 0.9513 | 1.624 (5335) r 0.9545 | 3.61 [3.69] |
| 0.98 | K256 ef200 th256 m30 | 8.895 | 28513 | 0.9824 | 2.859 (9064) r 0.9880 | 3.11 [3.84] |
| 0.99 | K256 ef400 th200 m50 | 11.165 | 35891 | 0.9908 | 3.485 (10987) r 0.9918 | 3.20 [3.58] |
| 0.995 | K256 ef400 th256 m50 | 12.916 | 41257 | 0.9958 | 4.674 (14607) r 0.9970 | 2.76 [3.07] |

### k = 50 (truth 49,912 members over 1000 queries, mean 49.9)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef100 th200 m20 | 5.596 | 17854 | 0.9072 | 2.010 (6532) r 0.9395 | 2.78 [2.95] |
| 0.95 | K256 ef100 th256 m30 | 8.661 | 27297 | 0.9513 | 2.538 (8196) r 0.9625 | 3.41 [3.83] |
| 0.98 | K256 ef400 th256 m50 | 12.997 | 41257 | 0.9849 | 3.800 (12129) r 0.9847 | 3.42 [3.49] |
| 0.99 | K256 ef400 th200 m100 | 16.788 | 52595 | 0.9919 | 5.676 (17911) r 0.9951 | 2.96 [3.58] |
| 0.995 | K256 ef800 th256 m100 | 20.675 | 64917 | 0.9962 | 5.676 (17911) r 0.9951 | 3.64 [3.48] |

### k = 100 (truth 99,911 members over 1000 queries, mean 99.9)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef100 th256 m20 | 6.687 | 21058 | 0.9065 | 2.686 (8443) r 0.9432 | 2.49 [3.24] |
| 0.95 | K256 ef200 th200 m50 | 10.601 | 33349 | 0.9560 | 4.805 (14862) r 0.9852 | 2.21 [3.51] |
| 0.98 | K256 ef400 th200 m100 | 16.907 | 52595 | 0.9861 | 4.805 (14862) r 0.9852 | 3.52 [3.37] |
| 0.99 | K256 ef400 th256 m100 | 19.466 | 60223 | 0.9918 | 5.574 (17172) r 0.9901 | 3.49 [3.40] |
| 0.995 | K256 ef400 th256 m150 | 24.380 | 74541 | 0.9966 | none reaches | - [-] |

### k = 256 (truth 257,570 members over 1000 queries, mean 257.6)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef100 th256 m30 | 8.603 | 27297 | 0.9059 | 2.801 (8760) r 0.9006 | 3.07 [3.07] |
| 0.95 | K256 ef400 th256 m50 | 12.909 | 41257 | 0.9516 | 3.999 (12383) r 0.9513 | 3.23 [3.19] |
| 0.98 | K256 ef10 th256 m150 | 23.174 | 71784 | 0.9812 | 6.591 (20128) r 0.9852 | 3.52 [3.39] |
| 0.99 | K256 ef400 th256 m200 | 27.988 | 86312 | 0.9901 | 8.915 (26982) r 0.9935 | 3.14 [3.53] |
| 0.995 | none reaches | - | - | - | none reaches | - [-] |

## DP-6 cells (k in {10, 50, 100, 256} x targets 0.9, 0.95, 0.98, 0.99): compact tier at least as fast as the HRNN reference

| k_ref | cells decided | arc at least as fast (best cell) | same [interp] | HRNN does not reach | arc does not reach | min ratio | median ratio | max ratio | information: vs HRNN's fastest over every K incl. plain 500 |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 16 | 16 (100 %) | 16 (100 %) | 0 | 0 | 2.21 | 3.22 | 3.61 | 16 (100 %), median 3.22 |

## DP-3: compact-tier time per k_ref relative to the best k_ref at the cell (k in {10, 50, 100, 256} x targets 0.95, 0.99)

| k_ref | k10 t0.95 | k10 t0.99 | k50 t0.95 | k50 t0.99 | k100 t0.95 | k100 t0.99 | k256 t0.95 | k256 t0.99 | worst |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

## Precision, F1 and per-query quantiles (best k_ref per cell; arc from `_pqc.bin` of the timed run, HRNN from its median pass)

### k = 10

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9136 | 0.9082 | 0.997 | 0.992 | 0.958 | 0.948 | 0.997 | 0.993 | 0.000 | 0.500 | 0.727 | 1.000 | 0.642 | 0.923 | 1.000 | 1.000 | 0.000 | 0.538 | 0.750 | 484/143/3355 | 0.903/4.656 | 2.962/14.371 |
| 0.95 | 100 | 0.9545 | 0.9513 | 0.997 | 0.992 | 0.977 | 0.973 | 0.998 | 0.993 | 0.308 | 0.750 | 0.857 | 1.000 | 0.749 | 0.923 | 1.000 | 1.000 | 0.000 | 0.750 | 0.800 | 484/233/4618 | 1.241/6.592 | 4.823/18.918 |
| 0.98 | 100 | 0.9880 | 0.9824 | 0.997 | 0.992 | 0.992 | 0.988 | 0.998 | 0.993 | 0.750 | 0.933 | 0.982 | 1.000 | 0.895 | 0.923 | 1.000 | 1.000 | 0.667 | 0.909 | 0.750 | 704/144/8216 | 2.398/9.460 | 7.533/28.349 |
| 0.99 | 100 | 0.9918 | 0.9908 | 0.997 | 0.992 | 0.994 | 0.992 | 0.998 | 0.993 | 0.800 | 0.968 | 1.000 | 1.000 | 0.935 | 0.923 | 1.000 | 1.000 | 0.800 | 0.958 | 0.750 | 607/145/10235 | 2.986/10.997 | 9.713/31.439 |
| 0.995 | 100 | 0.9970 | 0.9958 | 0.997 | 0.992 | 0.997 | 0.994 | 0.998 | 0.993 | 0.923 | 1.000 | 1.000 | 1.000 | 0.964 | 0.923 | 1.000 | 1.000 | 0.889 | 1.000 | 0.750 | 704/235/13668 | 4.152/12.878 | 11.265/35.816 |

### k = 50

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9395 | 0.9072 | 0.997 | 0.987 | 0.977 | 0.948 | 0.997 | 0.983 | 0.500 | 0.714 | 0.837 | 0.987 | 0.472 | 0.963 | 0.985 | 1.000 | 0.333 | 0.667 | 0.750 | 484/233/5815 | 1.375/9.087 | 4.481/18.116 |
| 0.95 | 100 | 0.9625 | 0.9513 | 0.997 | 0.985 | 0.985 | 0.973 | 0.997 | 0.982 | 0.571 | 0.833 | 0.897 | 1.000 | 0.562 | 0.963 | 0.984 | 1.000 | 0.500 | 0.786 | 0.750 | 484/233/7479 | 1.762/10.605 | 7.118/28.165 |
| 0.98 | 100 | 0.9847 | 0.9849 | 0.997 | 0.985 | 0.993 | 0.985 | 0.997 | 0.982 | 0.800 | 0.931 | 0.964 | 1.000 | 0.730 | 0.963 | 0.984 | 1.000 | 0.778 | 0.926 | 0.750 | 484/233/11412 | 2.736/15.115 | 11.363/36.272 |
| 0.99 | 100 | 0.9951 | 0.9919 | 0.997 | 0.985 | 0.996 | 0.988 | 0.997 | 0.982 | 0.875 | 0.979 | 0.992 | 1.000 | 0.866 | 0.963 | 0.984 | 1.000 | 0.875 | 0.957 | 0.778 | 484/233/17194 | 4.356/20.025 | 14.977/41.988 |
| 0.995 | 100 | 0.9951 | 0.9962 | 0.997 | 0.984 | 0.996 | 0.990 | 0.997 | 0.982 | 0.875 | 0.979 | 0.992 | 1.000 | 0.866 | 0.963 | 0.984 | 1.000 | 0.929 | 0.979 | 0.750 | 484/233/17194 | 4.356/20.025 | 19.002/49.866 |

### k = 100

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9432 | 0.9065 | 0.994 | 0.982 | 0.979 | 0.947 | 0.993 | 0.980 | 0.500 | 0.786 | 0.853 | 0.979 | 0.355 | 0.909 | 0.971 | 1.000 | 0.333 | 0.706 | 0.800 | 484/233/7726 | 1.812/13.334 | 5.377/21.591 |
| 0.95 | 100 | 0.9852 | 0.9560 | 0.994 | 0.981 | 0.992 | 0.971 | 0.993 | 0.980 | 0.792 | 0.947 | 0.967 | 1.000 | 0.623 | 0.909 | 0.971 | 1.000 | 0.500 | 0.833 | 0.800 | 484/233/14145 | 3.403/20.448 | 9.035/31.631 |
| 0.98 | 100 | 0.9852 | 0.9861 | 0.994 | 0.980 | 0.992 | 0.983 | 0.993 | 0.979 | 0.792 | 0.947 | 0.967 | 1.000 | 0.623 | 0.909 | 0.971 | 1.000 | 0.867 | 0.938 | 0.800 | 484/233/14145 | 3.403/20.448 | 15.118/42.220 |
| 0.99 | 100 | 0.9901 | 0.9918 | 0.993 | 0.980 | 0.993 | 0.986 | 0.993 | 0.979 | 0.875 | 0.960 | 0.979 | 1.000 | 0.678 | 0.909 | 0.971 | 1.000 | 0.880 | 0.960 | 0.800 | 607/236/16329 | 4.001/21.317 | 17.508/48.467 |

### k = 256

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9006 | 0.9059 | 0.996 | 0.968 | 0.966 | 0.939 | 0.995 | 0.965 | 0.381 | 0.667 | 0.767 | 0.938 | 0.105 | 0.944 | 0.981 | 1.000 | 0.500 | 0.714 | 0.778 | 484/233/8043 | 1.755/14.875 | 7.086/27.971 |
| 0.95 | 100 | 0.9513 | 0.9516 | 0.995 | 0.966 | 0.982 | 0.961 | 0.995 | 0.964 | 0.600 | 0.812 | 0.890 | 0.973 | 0.211 | 0.944 | 0.981 | 1.000 | 0.667 | 0.850 | 0.789 | 484/233/11666 | 2.694/21.861 | 11.283/35.811 |
| 0.98 | 100 | 0.9852 | 0.9812 | 0.995 | 0.965 | 0.992 | 0.976 | 0.995 | 0.962 | 0.824 | 0.941 | 0.967 | 0.995 | 0.413 | 0.944 | 0.981 | 1.000 | 0.750 | 0.932 | 0.750 | 484/233/19411 | 4.516/30.704 | 21.191/57.055 |
| 0.99 | 100 | 0.9935 | 0.9901 | 0.995 | 0.965 | 0.995 | 0.979 | 0.995 | 0.962 | 0.938 | 0.976 | 0.982 | 1.000 | 0.521 | 0.938 | 0.980 | 1.000 | 0.857 | 0.961 | 0.750 | 607/236/26139 | 6.512/38.528 | 26.165/62.967 |

## Counting pass on the tuning half: fewest distance computations of a compact cell reaching the target, per k_ref (P1.3 confirmation of DP-4; simulator values in K_stage0 9b)

| target | k_ref | k8 | k10 | k16 | k32 | k50 | k100 | k150 | k200 | k256 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.95 | 100 | 5246 | 5101 | 5677 | 6900 | 7862 | 8283 | 9598 | 10709 | 11809 |
| 0.99 | 100 | 8742 | 8887 | 10921 | 12562 | 13802 | 16517 | 18444 | 19975 | 25800 |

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
| K 256 served | 3.945 (12572) | 5.867 (19065) | 8.895 (28513) | 11.165 (35891) | 12.916 (41257) |
| K 10 served | - | - | - | - | - |

### k = 50

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 5.596 (17854) | 8.661 (27297) | 12.997 (41257) | 16.788 (52595) | 20.675 (64917) |
| K 10 served | - | - | - | - | - |

### k = 100

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 6.687 (21058) | 10.601 (33349) | 16.907 (52595) | 19.466 (60223) | 24.380 (74541) |
| K 10 served | - | - | - | - | - |

### k = 256

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 8.603 (27297) | 12.909 (41257) | 23.174 (71784) | 27.988 (86312) | - |
| K 10 served | - | - | - | - | - |

## check_timing.py

- PASS T1 inputs: query data/hrnn/gist-960-euclidean/query_test.fbin (HRNN ['data/hrnn/gist-960-euclidean/query_test.fbin']); truth per k: k=10 total 9925 nq 1000, k=50 total 49912 nq 1000, k=100 total 
- PASS T2 node: host {'node20'}; scaling_governor ['performance']; boost ['1']; enabled ['[always] madvise never']; defrag ['always defer defer+madvise [madvise] never']; numa_balancing ['1']; load at sta
- PASS T3 placement: node-0 share HRNN min 1.000, arc min 1.000; huge pages HRNN min 0.985, arc min 0.986; arc pinned True; HRNN physcpubind 0 True
- PASS T4 repeat: HRNN pass spread median 0.0017 p95 0.0030 (175 cells); arc round spread median 0.0006 p95 0.0022 (63 cells); round 0 above the best later round: median +0.0011
- PASS T5 warm-up: HRNN first blocks: m values [] (1 = discarded warm-up); arc fastest round histogram {0: 1, 1: 15, 2: 47}
- PASS T6 drift: HRNN sentinel vs first pass [0.0016]; arc last vs first round median -0.0010
- PASS T7 arc determinism: 63 timed cells, 0 with differing results between rounds / counting pass or recall implementations []
- PASS T7 HRNN determinism: recall of 175 timed cells (passes, sentinel) differs between passes or from the counting pass in 0 cells []; counting pass compared in 0 cells, 175 more counted on the other 
- PASS T8 per-ndc: ns per distance computation (incl. search overhead): arc median 317, HRNN median 319, ratio 0.993; microbenchmark lifted/plain hot 1.008 cold 1.030 (lifted 257.6 ns, plain 250.2 ns co
- PASS T9 timer: timer pair 53.3 ns = 0.00018 of the fastest mean query (0.3028 ms)
- PASS T11 node load: quiet check 0.00 busy CPUs after 1 tries; HRNN processes: foreign CPUs median -0.04 max 0.00; arc passes: median 0.01 p95 0.01 max 0.04
- all checks passed (WARN = not decidable or informational)
