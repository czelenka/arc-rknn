# Stage-1 readout lgf_gist (gist-960-euclidean; n = 1,000,000, d = 960, test queries 1000; W = 64, k_pd = 100, k_ref [100], HRNN K [256, 10], served below 500)

HRNN ms: median over the passes of a cell, warm-up cell of every pass dropped; HRNN reference per (k, target): the smallest served K >= 256 that reaches the target, else the plain K = 500 file. Arc: compact tier only (the job's TIER), fastest timed cell reaching the target (3 rounds, best round per query, mean). ratio = HRNN ms / arc ms (best cells); [interp] = at equal recall on the two Pareto fronts. ndc = distance computations per query on the test half.

## Builds and memory (structure bytes per point beyond the raw vectors)

| index | build s (32 thr) | graph tier B/pt (block incl. code) | compact lists sl_k100 W64 | compact tier total | code in block B | packed code B/pt |
|---|---|---|---|---|---|---|
| arc k_ref 100 (M 16, efC 200) | 230 | 234.5 | - | - | 78 | c2m48 27.2 |

| K | build s | build RSS GB | plain file B/pt | plain formula 144+12K | served measured B/pt (compacted block + float32 kdist) | served incl. RkNN graph B/pt | served formula 140+8K | Table 5 140+4K | timed RSS B/pt - 4d |
|---|---|---|---|---|---|---|---|---|---|
| 256 | 623 | 11.7 | 3233 | 3216 | 1164 | 2196 | 2188 | 1164 | 2308 |
| 10 | - | - | 281 | 264 | 180 | 228 | 220 | 180 | 340 |

Served measured = `[compactForServing] elem_size` after compaction minus 4d, plus the `kdist_matrix` bytes per point (from `hrnn_time_K<K>.log`); the kdist matrix is float32 x K, so that column equals the Table 5 convention 140 + 4K. It leaves out the RkNN graph (CSR of n K_knng entries, 4 B each, plus 8 B offsets per point), which compactForServing keeps and every query reads; 'served incl. RkNN graph' adds it (AG-V_p25 N4, 2026-10-12) and equals the J2 1.3 served formula 140 + 8K plus 8.

## Speed per k and target: HRNN reference and the compact tier per k_ref

### k = 10 (truth 9,925 members over 1000 queries, mean 9.9)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef50 th256 m10 | 3.945 | 12572 | 0.9082 | 1.495 (4898) r 0.9465 | 2.64 [3.83] |
| 0.95 | K256 ef200 th200 m20 | 5.867 | 19065 | 0.9513 | 2.145 (6973) r 0.9752 | 2.73 [3.70] |
| 0.98 | K256 ef200 th256 m30 | 8.895 | 28513 | 0.9824 | 3.022 (10031) r 0.9884 | 2.94 [3.62] |
| 0.99 | K256 ef400 th200 m50 | 11.165 | 35891 | 0.9908 | 3.910 (12467) r 0.9932 | 2.86 [3.32] |
| 0.995 | K256 ef400 th256 m50 | 12.916 | 41257 | 0.9958 | 5.269 (16673) r 0.9982 | 2.45 [2.92] |

### k = 50 (truth 49,912 members over 1000 queries, mean 49.9)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef100 th200 m20 | 5.596 | 17854 | 0.9072 | 1.492 (5026) r 0.9005 | 3.75 [3.75] |
| 0.95 | K256 ef100 th256 m30 | 8.661 | 27297 | 0.9513 | 3.304 (10884) r 0.9810 | 2.62 [3.83] |
| 0.98 | K256 ef400 th256 m50 | 12.997 | 41257 | 0.9849 | 3.304 (10884) r 0.9810 | 3.93 [3.76] |
| 0.99 | K256 ef400 th200 m100 | 16.788 | 52595 | 0.9919 | 4.134 (13525) r 0.9916 | 4.06 [3.99] |
| 0.995 | K256 ef800 th256 m100 | 20.675 | 64917 | 0.9962 | 6.091 (19632) r 0.9962 | 3.39 [3.53] |

### k = 100 (truth 99,911 members over 1000 queries, mean 99.9)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef100 th256 m20 | 6.687 | 21058 | 0.9065 | 2.036 (6539) r 0.9043 | 3.28 [3.31] |
| 0.95 | K256 ef200 th200 m50 | 10.601 | 33349 | 0.9560 | 2.968 (9440) r 0.9528 | 3.57 [3.55] |
| 0.98 | K256 ef400 th200 m100 | 16.907 | 52595 | 0.9861 | 5.173 (16244) r 0.9904 | 3.27 [3.77] |
| 0.99 | K256 ef400 th256 m100 | 19.466 | 60223 | 0.9918 | 5.173 (16244) r 0.9904 | 3.76 [3.70] |
| 0.995 | K256 ef400 th256 m150 | 24.380 | 74541 | 0.9966 | 7.272 (22674) r 0.9960 | 3.35 [3.50] |

### k = 256 (truth 257,570 members over 1000 queries, mean 257.6)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef100 th256 m30 | 8.603 | 27297 | 0.9059 | 3.058 (9662) r 0.9149 | 2.81 [2.89] |
| 0.95 | K256 ef400 th256 m50 | 12.909 | 41257 | 0.9516 | 4.263 (13386) r 0.9618 | 3.03 [3.21] |
| 0.98 | K256 ef10 th256 m150 | 23.174 | 71784 | 0.9812 | 5.185 (15995) r 0.9800 | 4.47 [4.04] |
| 0.99 | K256 ef400 th256 m200 | 27.988 | 86312 | 0.9901 | 6.971 (21422) r 0.9910 | 4.02 [4.01] |
| 0.995 | none reaches | - | - | - | 9.388 (28714) r 0.9950 | - [-] |

## DP-6 cells (k in {10, 50, 100, 256} x targets 0.9, 0.95, 0.98, 0.99): compact tier at least as fast as the HRNN reference

| k_ref | cells decided | arc at least as fast (best cell) | same [interp] | HRNN does not reach | arc does not reach | min ratio | median ratio | max ratio | information: vs HRNN's fastest over every K incl. plain 500 |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 16 | 16 (100 %) | 16 (100 %) | 0 | 0 | 2.62 | 3.28 | 4.47 | 16 (100 %), median 3.28 |

## DP-3: compact-tier time per k_ref relative to the best k_ref at the cell (k in {10, 50, 100, 256} x targets 0.95, 0.99)

| k_ref | k10 t0.95 | k10 t0.99 | k50 t0.95 | k50 t0.99 | k100 t0.95 | k100 t0.99 | k256 t0.95 | k256 t0.99 | worst |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

## Precision, F1 and per-query quantiles (best k_ref per cell; arc from `_pqc.bin` of the timed run, HRNN from its median pass)

### k = 10

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9465 | 0.9082 | 0.997 | 0.992 | 0.969 | 0.948 | 0.998 | 0.993 | 0.000 | 0.700 | 0.833 | 1.000 | 0.721 | 0.923 | 1.000 | 1.000 | 0.000 | 0.538 | 0.750 | 484/479/3936 | 1.172/5.675 | 2.962/14.371 |
| 0.95 | 100 | 0.9752 | 0.9513 | 0.997 | 0.992 | 0.985 | 0.973 | 0.998 | 0.993 | 0.500 | 0.857 | 0.931 | 1.000 | 0.835 | 0.917 | 1.000 | 1.000 | 0.000 | 0.750 | 0.800 | 880/1020/5074 | 1.849/7.027 | 4.823/18.918 |
| 0.98 | 100 | 0.9884 | 0.9824 | 0.997 | 0.992 | 0.991 | 0.988 | 0.998 | 0.993 | 0.769 | 0.938 | 0.982 | 1.000 | 0.892 | 0.917 | 1.000 | 1.000 | 0.667 | 0.909 | 0.750 | 607/1601/7823 | 2.625/9.653 | 7.533/28.349 |
| 0.99 | 100 | 0.9932 | 0.9908 | 0.997 | 0.992 | 0.995 | 0.992 | 0.998 | 0.993 | 0.857 | 0.982 | 1.000 | 1.000 | 0.944 | 0.923 | 1.000 | 1.000 | 0.800 | 0.958 | 0.750 | 484/557/11426 | 3.372/12.099 | 9.713/31.439 |
| 0.995 | 100 | 0.9982 | 0.9958 | 0.997 | 0.992 | 0.997 | 0.994 | 0.998 | 0.993 | 0.938 | 1.000 | 1.000 | 1.000 | 0.975 | 0.923 | 1.000 | 1.000 | 0.889 | 1.000 | 0.750 | 704/1612/14358 | 4.845/14.213 | 11.265/35.816 |

### k = 50

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9005 | 0.9072 | 0.997 | 0.987 | 0.958 | 0.948 | 0.997 | 0.983 | 0.250 | 0.625 | 0.725 | 0.960 | 0.370 | 0.965 | 0.985 | 1.000 | 0.333 | 0.667 | 0.750 | 484/890/3652 | 1.001/7.850 | 4.481/18.116 |
| 0.95 | 100 | 0.9810 | 0.9513 | 0.997 | 0.985 | 0.990 | 0.973 | 0.997 | 0.982 | 0.750 | 0.912 | 0.953 | 1.000 | 0.686 | 0.963 | 0.984 | 1.000 | 0.500 | 0.786 | 0.750 | 484/1544/8857 | 2.386/13.570 | 7.118/28.165 |
| 0.98 | 100 | 0.9810 | 0.9849 | 0.997 | 0.985 | 0.990 | 0.985 | 0.997 | 0.982 | 0.750 | 0.912 | 0.953 | 1.000 | 0.686 | 0.963 | 0.984 | 1.000 | 0.778 | 0.926 | 0.750 | 484/1544/8857 | 2.386/13.570 | 11.363/36.272 |
| 0.99 | 100 | 0.9916 | 0.9919 | 0.997 | 0.985 | 0.994 | 0.988 | 0.997 | 0.982 | 0.857 | 0.959 | 0.976 | 1.000 | 0.770 | 0.963 | 0.984 | 1.000 | 0.875 | 0.957 | 0.778 | 704/1612/11209 | 3.141/16.142 | 14.977/41.988 |
| 0.995 | 100 | 0.9962 | 0.9962 | 0.997 | 0.984 | 0.997 | 0.990 | 0.997 | 0.982 | 0.921 | 0.981 | 0.995 | 1.000 | 0.878 | 0.963 | 0.984 | 1.000 | 0.929 | 0.979 | 0.750 | 484/1544/17605 | 4.864/21.611 | 19.002/49.866 |

### k = 100

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9043 | 0.9065 | 0.994 | 0.982 | 0.962 | 0.947 | 0.993 | 0.980 | 0.333 | 0.640 | 0.762 | 0.946 | 0.261 | 0.909 | 0.971 | 1.000 | 0.333 | 0.706 | 0.800 | 484/297/5758 | 1.313/10.252 | 5.377/21.591 |
| 0.95 | 100 | 0.9528 | 0.9560 | 0.994 | 0.981 | 0.980 | 0.971 | 0.993 | 0.980 | 0.500 | 0.833 | 0.889 | 0.982 | 0.392 | 0.909 | 0.971 | 1.000 | 0.500 | 0.833 | 0.800 | 484/557/8400 | 1.940/14.798 | 9.035/31.631 |
| 0.98 | 100 | 0.9904 | 0.9861 | 0.993 | 0.980 | 0.992 | 0.983 | 0.993 | 0.979 | 0.857 | 0.955 | 0.975 | 1.000 | 0.660 | 0.909 | 0.971 | 1.000 | 0.867 | 0.938 | 0.800 | 607/1601/14037 | 3.701/22.545 | 15.118/42.220 |
| 0.99 | 100 | 0.9904 | 0.9918 | 0.993 | 0.980 | 0.992 | 0.986 | 0.993 | 0.979 | 0.857 | 0.955 | 0.975 | 1.000 | 0.660 | 0.909 | 0.971 | 1.000 | 0.880 | 0.960 | 0.800 | 607/1601/14037 | 3.701/22.545 | 17.508/48.467 |
| 0.995 | 100 | 0.9960 | 0.9966 | 0.993 | 0.980 | 0.994 | 0.988 | 0.993 | 0.979 | 0.929 | 0.983 | 0.990 | 1.000 | 0.757 | 0.909 | 0.971 | 1.000 | 0.950 | 0.981 | 0.812 | 704/1612/20358 | 5.500/28.770 | 22.423/57.871 |

### k = 256

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9149 | 0.9059 | 0.996 | 0.968 | 0.968 | 0.939 | 0.995 | 0.965 | 0.467 | 0.697 | 0.803 | 0.947 | 0.142 | 0.933 | 0.981 | 1.000 | 0.500 | 0.714 | 0.778 | 484/557/8621 | 1.905/17.265 | 7.086/27.971 |
| 0.95 | 100 | 0.9618 | 0.9516 | 0.995 | 0.966 | 0.984 | 0.961 | 0.995 | 0.964 | 0.667 | 0.857 | 0.917 | 0.979 | 0.255 | 0.933 | 0.981 | 1.000 | 0.667 | 0.850 | 0.789 | 484/1544/11358 | 2.816/23.103 | 11.283/35.811 |
| 0.98 | 100 | 0.9800 | 0.9812 | 0.995 | 0.965 | 0.989 | 0.976 | 0.995 | 0.962 | 0.833 | 0.933 | 0.955 | 0.990 | 0.361 | 0.933 | 0.980 | 1.000 | 0.750 | 0.932 | 0.750 | 704/1612/13679 | 3.518/24.964 | 21.191/57.055 |
| 0.99 | 100 | 0.9910 | 0.9901 | 0.995 | 0.965 | 0.993 | 0.979 | 0.995 | 0.962 | 0.909 | 0.966 | 0.977 | 0.997 | 0.483 | 0.933 | 0.980 | 1.000 | 0.857 | 0.961 | 0.750 | 704/1612/19106 | 4.991/31.054 | 26.165/62.967 |
| 0.995 | 100 | 0.9950 | - | 0.995 | - | 0.995 | - | 0.995 | - | 0.952 | 0.978 | 0.986 | 1.000 | 0.552 | 0.938 | 0.980 | 1.000 | - | - | - | 880/1620/26214 | 7.017/39.532 | -/- |

## Counting pass on the tuning half: fewest distance computations of a compact cell reaching the target, per k_ref (P1.3 confirmation of DP-4; simulator values in K_stage0 9b)

| target | k_ref | k8 | k10 | k16 | k32 | k50 | k100 | k150 | k200 | k256 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.95 | 100 | 4581 | 4758 | 5232 | 6221 | 7000 | 9034 | 10454 | 11654 | 12827 |
| 0.99 | 100 | 9765 | 9812 | 10481 | 12036 | 13025 | 15555 | 17283 | 18962 | 20563 |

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
