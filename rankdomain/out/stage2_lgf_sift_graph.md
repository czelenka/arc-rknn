# Stage-1 readout lgf_sift (sift-128-euclidean; n = 1,000,000, d = 128, test queries 5000; W = 64, k_pd = 100, k_ref [100], HRNN K [256, 10], served below 500)

HRNN ms: median over the passes of a cell, warm-up cell of every pass dropped; HRNN reference per (k, target): the smallest served K >= 256 that reaches the target, else the plain K = 500 file. Arc: compact tier only (the job's TIER), fastest timed cell reaching the target (3 rounds, best round per query, mean). ratio = HRNN ms / arc ms (best cells); [interp] = at equal recall on the two Pareto fronts. ndc = distance computations per query on the test half.

## Builds and memory (structure bytes per point beyond the raw vectors)

| index | build s (32 thr) | graph tier B/pt (block incl. code) | compact lists sl_k100 W64 | compact tier total | code in block B | packed code B/pt |
|---|---|---|---|---|---|---|
| arc k_ref 100 (M 16, efC 200) | 179 | 234.5 | - | - | 78 | c2m48 26.9 |

| K | build s | build RSS GB | plain file B/pt | plain formula 144+12K | served measured B/pt (compacted block + float32 kdist) | served incl. RkNN graph B/pt | served formula 140+8K | Table 5 140+4K | timed RSS B/pt - 4d |
|---|---|---|---|---|---|---|---|---|---|
| 256 | - | - | 3233 | 3216 | 1164 | 2196 | 2188 | 1164 | 2307 |
| 10 | - | - | 281 | 264 | 180 | 228 | 220 | 180 | 339 |

Served measured = `[compactForServing] elem_size` after compaction minus 4d, plus the `kdist_matrix` bytes per point (from `hrnn_time_K<K>.log`); the kdist matrix is float32 x K, so that column equals the Table 5 convention 140 + 4K. It leaves out the RkNN graph (CSR of n K_knng entries, 4 B each, plus 8 B offsets per point), which compactForServing keeps and every query reads; 'served incl. RkNN graph' adds it (AG-V_p25 N4, 2026-10-12) and equals the J2 1.3 served formula 140 + 8K plus 8.

## Speed per k and target: HRNN reference and the compact tier per k_ref

### k = 10 (truth 44,821 members over 5000 queries, mean 9.0)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef20 th256 m5 | 0.220 | 2026 | 0.9173 | 0.159 (1195) r 0.9163 | 1.39 [1.39] |
| 0.95 | K256 ef50 th100 m20 | 0.337 | 3013 | 0.9606 | 0.256 (1853) r 0.9660 | 1.32 [1.36] |
| 0.98 | K256 ef50 th200 m20 | 0.539 | 4525 | 0.9870 | 0.338 (2411) r 0.9820 | 1.59 [1.39] |
| 0.99 | K256 ef50 th256 m20 | 0.642 | 5291 | 0.9924 | 0.567 (3842) r 0.9951 | 1.13 [1.43] |
| 0.995 | K256 ef50 th256 m30 | 0.844 | 6712 | 0.9965 | 0.567 (3842) r 0.9951 | 1.49 [1.41] |

### k = 50 (truth 246,539 members over 5000 queries, mean 49.3)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef50 th100 m20 | 0.338 | 3013 | 0.9101 | 0.297 (2069) r 0.9363 | 1.14 [1.14] |
| 0.95 | K256 ef50 th200 m20 | 0.540 | 4525 | 0.9631 | 0.439 (2999) r 0.9725 | 1.23 [1.37] |
| 0.98 | K256 ef100 th200 m30 | 0.788 | 6507 | 0.9818 | 0.556 (3717) r 0.9840 | 1.42 [1.46] |
| 0.99 | K256 ef100 th200 m50 | 1.084 | 8589 | 0.9920 | 0.835 (5394) r 0.9938 | 1.30 [1.48] |
| 0.995 | K256 ef100 th256 m50 | 1.275 | 9957 | 0.9954 | 0.989 (6314) r 0.9959 | 1.29 [1.36] |

### k = 100 (truth 500,390 members over 5000 queries, mean 100.1)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef50 th256 m10 | 0.413 | 3572 | 0.9060 | 0.434 (2799) r 0.9427 | 0.95 [0.95] |
| 0.95 | K256 ef50 th256 m20 | 0.650 | 5291 | 0.9595 | 0.629 (3932) r 0.9730 | 1.03 [1.30] |
| 0.98 | K256 ef20 th200 m50 | 1.005 | 7748 | 0.9819 | 0.775 (4775) r 0.9825 | 1.30 [1.28] |
| 0.99 | K256 ef100 th256 m50 | 1.290 | 9957 | 0.9912 | 1.120 (6699) r 0.9920 | 1.15 [1.22] |
| 0.995 | K256 ef200 th200 m100 | 1.866 | 14131 | 0.9960 | 1.624 (9497) r 0.9960 | 1.15 [1.17] |

### k = 256 (truth 1,292,660 members over 5000 queries, mean 258.5)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef10 th256 m20 | 0.586 | 4731 | 0.9054 | 0.514 (3204) r 0.9078 | 1.14 [1.14] |
| 0.95 | K256 ef50 th256 m30 | 0.845 | 6712 | 0.9524 | 0.719 (4381) r 0.9509 | 1.18 [1.16] |
| 0.98 | K256 ef200 th256 m50 | 1.431 | 11345 | 0.9813 | 1.187 (6998) r 0.9828 | 1.20 [1.20] |
| 0.99 | K256 ef20 th256 m100 | 1.968 | 14681 | 0.9924 | 1.623 (9354) r 0.9909 | 1.21 [1.22] |
| 0.995 | K256 ef100 th256 m150 | 2.634 | 19271 | 0.9966 | none reaches | - [-] |

## DP-6 cells (k in {10, 50, 100, 256} x targets 0.9, 0.95, 0.98, 0.99): compact tier at least as fast as the HRNN reference

| k_ref | cells decided | arc at least as fast (best cell) | same [interp] | HRNN does not reach | arc does not reach | min ratio | median ratio | max ratio | information: vs HRNN's fastest over every K incl. plain 500 |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 16 | 15 (94 %) | 15 (94 %) | 0 | 0 | 0.95 | 1.21 | 1.59 | 15 (94 %), median 1.21 |

## DP-3: compact-tier time per k_ref relative to the best k_ref at the cell (k in {10, 50, 100, 256} x targets 0.95, 0.99)

| k_ref | k10 t0.95 | k10 t0.99 | k50 t0.95 | k50 t0.99 | k100 t0.95 | k100 t0.99 | k256 t0.95 | k256 t0.99 | worst |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

## Precision, F1 and per-query quantiles (best k_ref per cell; arc from `_pqc.bin` of the timed run, HRNN from its median pass)

### k = 10

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9163 | 0.9173 | 0.997 | 1.000 | 0.971 | 0.968 | 0.997 | 1.000 | 0.000 | 0.500 | 0.750 | 1.000 | 0.665 | 0.923 | 1.000 | 1.000 | 0.000 | 0.556 | 1.000 | 0/0/0 | 0.146/0.357 | 0.201/0.528 |
| 0.95 | 100 | 0.9660 | 0.9606 | 0.997 | 1.000 | 0.988 | 0.985 | 0.997 | 1.000 | 0.333 | 0.800 | 0.909 | 1.000 | 0.838 | 0.923 | 1.000 | 1.000 | 0.500 | 0.750 | 1.000 | 0/0/0 | 0.235/0.527 | 0.321/0.649 |
| 0.98 | 100 | 0.9820 | 0.9870 | 0.997 | 1.000 | 0.993 | 0.995 | 0.997 | 1.000 | 0.600 | 0.897 | 1.000 | 1.000 | 0.906 | 0.923 | 1.000 | 1.000 | 0.714 | 0.909 | 1.000 | 0/0/0 | 0.315/0.678 | 0.509/1.109 |
| 0.99 | 100 | 0.9951 | 0.9924 | 0.997 | 1.000 | 0.997 | 0.997 | 0.997 | 1.000 | 0.857 | 1.000 | 1.000 | 1.000 | 0.969 | 0.923 | 1.000 | 1.000 | 0.750 | 1.000 | 1.000 | 0/0/0 | 0.537/1.056 | 0.605/1.356 |
| 0.995 | 100 | 0.9951 | 0.9965 | 0.997 | 1.000 | 0.997 | 0.998 | 0.997 | 1.000 | 0.857 | 1.000 | 1.000 | 1.000 | 0.969 | 0.923 | 1.000 | 1.000 | 0.875 | 1.000 | 1.000 | 0/0/0 | 0.537/1.056 | 0.796/1.745 |

### k = 50

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9363 | 0.9101 | 0.997 | 1.000 | 0.976 | 0.958 | 0.997 | 1.000 | 0.500 | 0.780 | 0.846 | 0.964 | 0.288 | 0.955 | 0.982 | 1.000 | 0.511 | 0.703 | 1.000 | 0/0/0 | 0.270/0.735 | 0.322/0.657 |
| 0.95 | 100 | 0.9725 | 0.9631 | 0.997 | 1.000 | 0.989 | 0.984 | 0.997 | 1.000 | 0.750 | 0.889 | 0.923 | 1.000 | 0.520 | 0.956 | 0.981 | 1.000 | 0.700 | 0.841 | 1.000 | 0/0/0 | 0.403/1.016 | 0.509/1.114 |
| 0.98 | 100 | 0.9840 | 0.9818 | 0.997 | 1.000 | 0.993 | 0.992 | 0.997 | 1.000 | 0.833 | 0.923 | 0.952 | 1.000 | 0.650 | 0.956 | 0.981 | 1.000 | 0.800 | 0.909 | 0.994 | 0/0/0 | 0.511/1.275 | 0.749/1.540 |
| 0.99 | 100 | 0.9938 | 0.9920 | 0.997 | 1.000 | 0.996 | 0.997 | 0.997 | 1.000 | 0.900 | 0.963 | 0.981 | 1.000 | 0.827 | 0.956 | 0.981 | 1.000 | 0.875 | 0.951 | 0.994 | 0/0/0 | 0.771/1.875 | 1.038/2.137 |
| 0.995 | 100 | 0.9959 | 0.9954 | 0.997 | 1.000 | 0.997 | 0.998 | 0.997 | 1.000 | 0.917 | 0.975 | 0.989 | 1.000 | 0.876 | 0.956 | 0.981 | 1.000 | 0.917 | 0.969 | 0.993 | 0/0/0 | 0.920/2.045 | 1.221/2.567 |

### k = 100

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9427 | 0.9060 | 0.994 | 1.000 | 0.976 | 0.956 | 0.994 | 1.000 | 0.643 | 0.824 | 0.875 | 0.962 | 0.139 | 0.941 | 0.974 | 1.000 | 0.600 | 0.722 | 0.987 | 0/0/0 | 0.389/1.115 | 0.387/0.898 |
| 0.95 | 100 | 0.9730 | 0.9595 | 0.994 | 1.000 | 0.987 | 0.982 | 0.993 | 1.000 | 0.818 | 0.908 | 0.933 | 0.984 | 0.292 | 0.943 | 0.974 | 1.000 | 0.737 | 0.849 | 0.987 | 0/0/0 | 0.570/1.586 | 0.613/1.382 |
| 0.98 | 100 | 0.9825 | 0.9819 | 0.994 | 1.000 | 0.990 | 0.992 | 0.993 | 1.000 | 0.868 | 0.933 | 0.955 | 0.991 | 0.403 | 0.944 | 0.974 | 1.000 | 0.833 | 0.920 | 0.986 | 0/0/0 | 0.714/1.895 | 0.955/2.031 |
| 0.99 | 100 | 0.9920 | 0.9912 | 0.994 | 1.000 | 0.994 | 0.996 | 0.993 | 1.000 | 0.923 | 0.964 | 0.976 | 1.000 | 0.600 | 0.944 | 0.974 | 1.000 | 0.900 | 0.953 | 0.986 | 0/0/0 | 1.030/2.540 | 1.229/2.594 |
| 0.995 | 100 | 0.9960 | 0.9960 | 0.994 | 1.000 | 0.995 | 0.998 | 0.993 | 1.000 | 0.950 | 0.979 | 0.987 | 1.000 | 0.734 | 0.944 | 0.974 | 1.000 | 0.941 | 0.976 | 0.986 | 0/0/0 | 1.496/3.494 | 1.807/3.426 |

### k = 256

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9078 | 0.9054 | 0.996 | 0.999 | 0.961 | 0.953 | 0.996 | 0.999 | 0.600 | 0.779 | 0.829 | 0.928 | 0.009 | 0.970 | 0.984 | 0.997 | 0.625 | 0.736 | 0.981 | 0/0/0 | 0.453/1.436 | 0.551/1.282 |
| 0.95 | 100 | 0.9509 | 0.9524 | 0.995 | 0.999 | 0.979 | 0.976 | 0.995 | 0.999 | 0.778 | 0.872 | 0.902 | 0.963 | 0.031 | 0.970 | 0.984 | 0.997 | 0.764 | 0.850 | 0.981 | 0/0/0 | 0.647/1.958 | 0.796/1.735 |
| 0.98 | 100 | 0.9828 | 0.9813 | 0.995 | 0.999 | 0.991 | 0.990 | 0.995 | 0.998 | 0.912 | 0.950 | 0.963 | 0.987 | 0.154 | 0.971 | 0.983 | 0.997 | 0.888 | 0.931 | 0.981 | 0/0/0 | 1.076/2.968 | 1.379/2.712 |
| 0.99 | 100 | 0.9909 | 0.9924 | 0.995 | 0.999 | 0.994 | 0.996 | 0.995 | 0.998 | 0.947 | 0.971 | 0.979 | 0.993 | 0.280 | 0.971 | 0.984 | 0.997 | 0.929 | 0.966 | 0.981 | 0/0/0 | 1.473/3.821 | 1.889/3.746 |

## Counting pass on the tuning half: fewest distance computations of a compact cell reaching the target, per k_ref (P1.3 confirmation of DP-4; simulator values in K_stage0 9b)

| target | k_ref | k8 | k10 | k16 | k32 | k50 | k100 | k150 | k200 | k256 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.95 | 100 | 1767 | 1848 | 2091 | 2555 | 2996 | 3916 | 4638 | 3864 | 4381 |
| 0.99 | 100 | 3723 | 3836 | 4162 | 4798 | 5384 | 6671 | 7643 | 8460 | 9272 |

EN-6 (HRNN): rank of the fastest timed cell among the timed cells reaching the target, ordered by the counting-pass ndc (1 = fewest); per (k, target) at the reference K:

| k | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| 10 | 1/48 (K256) | 1/38 (K256) | 1/28 (K256) | 1/21 (K256) | 1/11 (K256) |
| 50 | 1/49 (K256) | 1/39 (K256) | 3/29 (K256) | 1/19 (K256) | 1/11 (K256) |
| 100 | 1/48 (K256) | 1/38 (K256) | 1/27 (K256) | 1/14 (K256) | 1/7 (K256) |
| 256 | 1/35 (K256) | 1/28 (K256) | 1/20 (K256) | 1/17 (K256) | 1/11 (K256) |

## HRNN at every K (served below 500): fastest cell reaching the target, ms (ndc); '-' = not reached or k > K

### k = 10

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.220 (2026) | 0.337 (3013) | 0.539 (4525) | 0.642 (5291) | 0.844 (6712) |
| K 10 served | 0.436 (3988) | - | - | - | - |

### k = 50

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.338 (3013) | 0.540 (4525) | 0.788 (6507) | 1.084 (8589) | 1.275 (9957) |
| K 10 served | - | - | - | - | - |

### k = 100

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.413 (3572) | 0.650 (5291) | 1.005 (7748) | 1.290 (9957) | 1.866 (14131) |
| K 10 served | - | - | - | - | - |

### k = 256

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.586 (4731) | 0.845 (6712) | 1.431 (11345) | 1.968 (14681) | 2.634 (19271) |
| K 10 served | - | - | - | - | - |

## check_timing.py

- PASS T1 inputs: query data/hrnn/sift-128-euclidean/query_test.fbin (HRNN ['data/hrnn/sift-128-euclidean/query_test.fbin']); truth per k: k=10 total 44821 nq 5000, k=50 total 246539 nq 5000, k=100 tota
- PASS T2 node: host {'node18'}; scaling_governor ['performance']; boost ['1']; enabled ['[always] madvise never']; defrag ['always defer defer+madvise [madvise] never']; numa_balancing ['1']; load at sta
- PASS T3 placement: node-0 share HRNN min 1.000, arc min 1.000; huge pages HRNN min 0.924, arc min 0.952; arc pinned True; HRNN physcpubind 0 True
- PASS T4 repeat: HRNN pass spread median 0.0021 p95 0.0121 (191 cells); arc round spread median 0.0022 p95 0.0230 (68 cells); round 0 above the best later round: median +0.0034
- PASS T5 warm-up: HRNN first blocks: m values [] (1 = discarded warm-up); arc fastest round histogram {0: 12, 1: 23, 2: 33}
- PASS T6 drift: HRNN sentinel vs first pass [-0.0007]; arc last vs first round median -0.0012
- PASS T7 arc determinism: 68 timed cells, 0 with differing results between rounds / counting pass or recall implementations []
- PASS T7 HRNN determinism: recall of 191 timed cells (passes, sentinel) differs between passes or from the counting pass in 0 cells []; counting pass compared in 0 cells, 191 more counted on the other 
- PASS T8 per-ndc: ns per distance computation (incl. search overhead): arc median 163, HRNN median 125, ratio 1.306; microbenchmark lifted/plain hot 1.214 cold 1.069 (lifted 71.7 ns, plain 67.0 ns cold
- PASS T9 timer: timer pair 53.4 ns = 0.00052 of the fastest mean query (0.1027 ms)
- PASS T11 node load: quiet check 0.00 busy CPUs after 1 tries; HRNN processes: foreign CPUs median -0.02 max 0.00; arc passes: median 0.01 p95 0.02 max 0.07
- all checks passed (WARN = not decidable or informational)
