# Stage-1 readout lg_sift (sift-128-euclidean; n = 1,000,000, d = 128, test queries 5000; W = 64, k_pd = 100, k_ref [100], HRNN K [256, 10], served below 500)

HRNN ms: median over the passes of a cell, warm-up cell of every pass dropped; HRNN reference per (k, target): the smallest served K >= 256 that reaches the target, else the plain K = 500 file. Arc: compact tier only (the job's TIER), fastest timed cell reaching the target (3 rounds, best round per query, mean). ratio = HRNN ms / arc ms (best cells); [interp] = at equal recall on the two Pareto fronts. ndc = distance computations per query on the test half.

## Builds and memory (structure bytes per point beyond the raw vectors)

| index | build s (32 thr) | graph tier B/pt (block incl. code) | compact lists sl_k100 W64 | compact tier total | code in block B | packed code B/pt |
|---|---|---|---|---|---|---|
| arc k_ref 100 (M 16, efC 200) | 48 | 234.5 | - | - | 78 | c2m48 26.9 |

| K | build s | build RSS GB | plain file B/pt | plain formula 144+12K | served measured B/pt (compacted block + float32 kdist) | served incl. RkNN graph B/pt | served formula 140+8K | Table 5 140+4K | timed RSS B/pt - 4d |
|---|---|---|---|---|---|---|---|---|---|
| 256 | - | - | 3233 | 3216 | 1164 | 2196 | 2188 | 1164 | 2307 |
| 10 | 88 | 1.7 | 281 | 264 | 180 | 228 | 220 | 180 | 339 |

Served measured = `[compactForServing] elem_size` after compaction minus 4d, plus the `kdist_matrix` bytes per point (from `hrnn_time_K<K>.log`); the kdist matrix is float32 x K, so that column equals the Table 5 convention 140 + 4K. It leaves out the RkNN graph (CSR of n K_knng entries, 4 B each, plus 8 B offsets per point), which compactForServing keeps and every query reads; 'served incl. RkNN graph' adds it (AG-V_p25 N4, 2026-10-12) and equals the J2 1.3 served formula 140 + 8K plus 8.

## Speed per k and target: HRNN reference and the compact tier per k_ref

### k = 10 (truth 44,821 members over 5000 queries, mean 9.0)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef20 th256 m5 | 0.219 | 2026 | 0.9173 | 0.125 (973) r 0.9034 | 1.75 [1.75] |
| 0.95 | K256 ef50 th100 m20 | 0.335 | 3013 | 0.9606 | 0.185 (1397) r 0.9521 | 1.81 [1.64] |
| 0.98 | K256 ef50 th200 m20 | 0.532 | 4525 | 0.9870 | 0.297 (2078) r 0.9802 | 1.79 [1.53] |
| 0.99 | K256 ef50 th256 m20 | 0.634 | 5291 | 0.9924 | 0.372 (2392) r 0.9904 | 1.70 [1.66] |
| 0.995 | K256 ef50 th256 m30 | 0.828 | 6712 | 0.9965 | 1.774 (11001) r 0.9997 | 0.47 [1.32] |

### k = 50 (truth 246,539 members over 5000 queries, mean 49.3)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef50 th100 m20 | 0.338 | 3013 | 0.9101 | 0.207 (1536) r 0.9058 | 1.63 [1.64] |
| 0.95 | K256 ef50 th200 m20 | 0.536 | 4525 | 0.9631 | 0.289 (2091) r 0.9504 | 1.85 [1.65] |
| 0.98 | K256 ef100 th200 m30 | 0.784 | 6507 | 0.9818 | 0.464 (3135) r 0.9848 | 1.69 [1.72] |
| 0.99 | K256 ef100 th200 m50 | 1.076 | 8589 | 0.9920 | 0.666 (4392) r 0.9955 | 1.62 [1.82] |
| 0.995 | K256 ef100 th256 m50 | 1.262 | 9957 | 0.9954 | 0.666 (4392) r 0.9955 | 1.90 [1.90] |

### k = 100 (truth 500,390 members over 5000 queries, mean 100.1)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef50 th256 m10 | 0.410 | 3572 | 0.9060 | 0.302 (1989) r 0.9048 | 1.35 [1.37] |
| 0.95 | K256 ef50 th256 m20 | 0.646 | 5291 | 0.9595 | 0.484 (2912) r 0.9639 | 1.33 [1.42] |
| 0.98 | K256 ef10 th200 m50 | 0.998 | 7748 | 0.9819 | 0.670 (3971) r 0.9850 | 1.49 [1.46] |
| 0.99 | K256 ef100 th256 m50 | 1.276 | 9957 | 0.9912 | 0.909 (5367) r 0.9941 | 1.40 [1.54] |
| 0.995 | K256 ef200 th200 m100 | 1.849 | 14131 | 0.9960 | 1.090 (6430) r 0.9962 | 1.70 [1.73] |

### k = 256 (truth 1,292,660 members over 5000 queries, mean 258.5)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef20 th256 m20 | 0.577 | 4731 | 0.9054 | 0.629 (3211) r 0.9313 | 0.92 [1.02] |
| 0.95 | K256 ef50 th256 m30 | 0.830 | 6712 | 0.9524 | 0.866 (4354) r 0.9673 | 0.96 [1.09] |
| 0.98 | K256 ef200 th256 m50 | 1.413 | 11345 | 0.9813 | 1.047 (5737) r 0.9858 | 1.35 [1.32] |
| 0.99 | K256 ef20 th256 m100 | 1.937 | 14681 | 0.9924 | 1.372 (7432) r 0.9924 | 1.41 [1.50] |
| 0.995 | K256 ef100 th256 m150 | 2.596 | 19271 | 0.9966 | 1.823 (9744) r 0.9954 | 1.42 [1.39] |

## DP-6 cells (k in {10, 50, 100, 256} x targets 0.9, 0.95, 0.98, 0.99): compact tier at least as fast as the HRNN reference

| k_ref | cells decided | arc at least as fast (best cell) | same [interp] | HRNN does not reach | arc does not reach | min ratio | median ratio | max ratio | information: vs HRNN's fastest over every K incl. plain 500 |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 16 | 14 (88 %) | 16 (100 %) | 0 | 0 | 0.92 | 1.55 | 1.85 | 14 (88 %), median 1.55 |

## DP-3: compact-tier time per k_ref relative to the best k_ref at the cell (k in {10, 50, 100, 256} x targets 0.95, 0.99)

| k_ref | k10 t0.95 | k10 t0.99 | k50 t0.95 | k50 t0.99 | k100 t0.95 | k100 t0.99 | k256 t0.95 | k256 t0.99 | worst |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

## Precision, F1 and per-query quantiles (best k_ref per cell; arc from `_pqc.bin` of the timed run, HRNN from its median pass)

### k = 10

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9034 | 0.9173 | 0.997 | 1.000 | 0.956 | 0.968 | 0.997 | 1.000 | 0.000 | 0.500 | 0.667 | 1.000 | 0.602 | 0.923 | 1.000 | 1.000 | 0.000 | 0.556 | 1.000 | 375/158/440 | 0.115/0.289 | 0.200/0.521 |
| 0.95 | 100 | 0.9521 | 0.9606 | 0.997 | 1.000 | 0.977 | 0.985 | 0.997 | 1.000 | 0.400 | 0.750 | 0.833 | 1.000 | 0.758 | 0.923 | 1.000 | 1.000 | 0.500 | 0.750 | 1.000 | 449/661/287 | 0.183/0.331 | 0.319/0.643 |
| 0.98 | 100 | 0.9802 | 0.9870 | 0.997 | 1.000 | 0.990 | 0.995 | 0.997 | 1.000 | 0.667 | 0.875 | 0.944 | 1.000 | 0.878 | 0.923 | 1.000 | 1.000 | 0.714 | 0.909 | 1.000 | 375/158/1545 | 0.269/0.691 | 0.501/1.093 |
| 0.99 | 100 | 0.9904 | 0.9924 | 0.997 | 1.000 | 0.995 | 0.997 | 0.997 | 1.000 | 0.750 | 0.947 | 1.000 | 1.000 | 0.938 | 0.923 | 1.000 | 1.000 | 0.750 | 1.000 | 1.000 | 519/649/1223 | 0.356/0.737 | 0.598/1.355 |
| 0.995 | 100 | 0.9997 | 0.9965 | 0.997 | 1.000 | 0.998 | 0.998 | 0.997 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.998 | 0.923 | 1.000 | 1.000 | 0.875 | 1.000 | 1.000 | 651/397/9953 | 1.767/2.879 | 0.779/1.725 |

### k = 50

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9058 | 0.9101 | 0.997 | 1.000 | 0.950 | 0.958 | 0.998 | 1.000 | 0.526 | 0.707 | 0.779 | 0.933 | 0.241 | 0.955 | 0.981 | 1.000 | 0.511 | 0.703 | 1.000 | 651/628/258 | 0.196/0.438 | 0.322/0.661 |
| 0.95 | 100 | 0.9504 | 0.9631 | 0.997 | 1.000 | 0.976 | 0.984 | 0.997 | 1.000 | 0.667 | 0.818 | 0.868 | 0.974 | 0.390 | 0.955 | 0.982 | 1.000 | 0.700 | 0.841 | 1.000 | 651/980/460 | 0.271/0.663 | 0.507/1.100 |
| 0.98 | 100 | 0.9848 | 0.9818 | 0.997 | 1.000 | 0.992 | 0.992 | 0.997 | 1.000 | 0.833 | 0.929 | 0.957 | 1.000 | 0.671 | 0.956 | 0.981 | 1.000 | 0.800 | 0.909 | 0.994 | 449/467/2219 | 0.410/1.253 | 0.748/1.521 |
| 0.99 | 100 | 0.9955 | 0.9920 | 0.997 | 1.000 | 0.997 | 0.997 | 0.997 | 1.000 | 0.923 | 0.971 | 0.986 | 1.000 | 0.855 | 0.956 | 0.981 | 1.000 | 0.875 | 0.951 | 0.994 | 519/649/3224 | 0.598/1.637 | 1.031/2.126 |
| 0.995 | 100 | 0.9955 | 0.9954 | 0.997 | 1.000 | 0.997 | 0.998 | 0.997 | 1.000 | 0.923 | 0.971 | 0.986 | 1.000 | 0.855 | 0.956 | 0.981 | 1.000 | 0.917 | 0.969 | 0.993 | 519/649/3224 | 0.598/1.637 | 1.204/2.498 |

### k = 100

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9048 | 0.9060 | 0.994 | 1.000 | 0.951 | 0.956 | 0.994 | 1.000 | 0.623 | 0.744 | 0.798 | 0.923 | 0.105 | 0.947 | 0.974 | 1.000 | 0.600 | 0.722 | 0.987 | 651/980/358 | 0.280/0.711 | 0.384/0.885 |
| 0.95 | 100 | 0.9639 | 0.9595 | 0.994 | 1.000 | 0.982 | 0.982 | 0.994 | 1.000 | 0.778 | 0.880 | 0.917 | 0.977 | 0.255 | 0.944 | 0.974 | 1.000 | 0.737 | 0.849 | 0.987 | 375/433/2105 | 0.412/1.459 | 0.610/1.360 |
| 0.98 | 100 | 0.9850 | 0.9819 | 0.994 | 1.000 | 0.990 | 0.992 | 0.993 | 1.000 | 0.882 | 0.944 | 0.959 | 0.994 | 0.454 | 0.944 | 0.974 | 1.000 | 0.833 | 0.920 | 0.986 | 519/650/2802 | 0.586/1.902 | 0.948/2.012 |
| 0.99 | 100 | 0.9941 | 0.9912 | 0.994 | 1.000 | 0.994 | 0.996 | 0.993 | 1.000 | 0.941 | 0.972 | 0.981 | 1.000 | 0.659 | 0.946 | 0.974 | 1.000 | 0.900 | 0.953 | 0.986 | 519/1011/3836 | 0.813/2.425 | 1.215/2.542 |
| 0.995 | 100 | 0.9962 | 0.9960 | 0.994 | 1.000 | 0.995 | 0.998 | 0.993 | 1.000 | 0.955 | 0.981 | 0.987 | 1.000 | 0.734 | 0.944 | 0.974 | 1.000 | 0.941 | 0.976 | 0.986 | 651/980/4799 | 0.974/2.911 | 1.787/3.409 |

### k = 256

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9313 | 0.9054 | 0.996 | 0.999 | 0.966 | 0.953 | 0.995 | 0.999 | 0.743 | 0.835 | 0.869 | 0.943 | 0.027 | 0.971 | 0.984 | 0.997 | 0.625 | 0.736 | 0.981 | 449/661/2101 | 0.542/1.981 | 0.543/1.257 |
| 0.95 | 100 | 0.9673 | 0.9524 | 0.995 | 0.999 | 0.983 | 0.976 | 0.995 | 0.999 | 0.857 | 0.914 | 0.933 | 0.974 | 0.086 | 0.970 | 0.983 | 0.997 | 0.764 | 0.850 | 0.981 | 449/1023/2882 | 0.749/2.494 | 0.785/1.716 |
| 0.98 | 100 | 0.9858 | 0.9813 | 0.995 | 0.999 | 0.991 | 0.990 | 0.995 | 0.998 | 0.929 | 0.959 | 0.968 | 0.989 | 0.207 | 0.971 | 0.984 | 0.997 | 0.888 | 0.931 | 0.981 | 651/980/4106 | 0.913/3.059 | 1.364/2.674 |
| 0.99 | 100 | 0.9924 | 0.9924 | 0.995 | 0.999 | 0.994 | 0.996 | 0.995 | 0.998 | 0.957 | 0.975 | 0.982 | 0.995 | 0.331 | 0.971 | 0.983 | 0.997 | 0.929 | 0.966 | 0.981 | 651/980/5800 | 1.199/3.967 | 1.866/3.694 |
| 0.995 | 100 | 0.9954 | 0.9966 | 0.995 | 0.999 | 0.995 | 0.998 | 0.995 | 0.998 | 0.971 | 0.984 | 0.988 | 0.997 | 0.435 | 0.971 | 0.983 | 0.997 | 0.960 | 0.982 | 0.981 | 651/980/8112 | 1.617/4.865 | 2.519/4.847 |

## Counting pass on the tuning half: fewest distance computations of a compact cell reaching the target, per k_ref (P1.3 confirmation of DP-4; simulator values in K_stage0 9b)

| target | k_ref | k8 | k10 | k16 | k32 | k50 | k100 | k150 | k200 | k256 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.95 | 100 | 1318 | 1377 | 1488 | 1851 | 2075 | 2896 | 3408 | 3873 | 4317 |
| 0.99 | 100 | 2262 | 2334 | 2676 | 2995 | 4369 | 5318 | 6072 | 6731 | 7377 |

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
| K 256 served | 0.219 (2026) | 0.335 (3013) | 0.532 (4525) | 0.634 (5291) | 0.828 (6712) |
| K 10 served | 0.438 (3988) | - | - | - | - |

### k = 50

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.338 (3013) | 0.536 (4525) | 0.784 (6507) | 1.076 (8589) | 1.262 (9957) |
| K 10 served | - | - | - | - | - |

### k = 100

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.410 (3572) | 0.646 (5291) | 0.998 (7748) | 1.276 (9957) | 1.849 (14131) |
| K 10 served | - | - | - | - | - |

### k = 256

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.577 (4731) | 0.830 (6712) | 1.413 (11345) | 1.937 (14681) | 2.596 (19271) |
| K 10 served | - | - | - | - | - |

## check_timing.py

- PASS T1 inputs: query data/hrnn/sift-128-euclidean/query_test.fbin (HRNN ['data/hrnn/sift-128-euclidean/query_test.fbin']); truth per k: k=10 total 44821 nq 5000, k=50 total 246539 nq 5000, k=100 tota
- PASS T2 node: host {'node37'}; scaling_governor ['performance']; boost ['1']; enabled ['[always] madvise never']; defrag ['always defer defer+madvise [madvise] never']; numa_balancing ['1']; load at sta
- PASS T3 placement: node-0 share HRNN min 1.000, arc min 1.000; huge pages HRNN min 0.927, arc min 0.952; arc pinned True; HRNN physcpubind 0 True
- PASS T4 repeat: HRNN pass spread median 0.0026 p95 0.0097 (191 cells); arc round spread median 0.0045 p95 0.0327 (68 cells); round 0 above the best later round: median +0.0012
- PASS T5 warm-up: HRNN first blocks: m values [] (1 = discarded warm-up); arc fastest round histogram {0: 28, 1: 15, 2: 25}
- PASS T6 drift: HRNN sentinel vs first pass [0.0033]; arc last vs first round median +0.0006
- PASS T7 arc determinism: 68 timed cells, 0 with differing results between rounds / counting pass or recall implementations []
- PASS T7 HRNN determinism: recall of 191 timed cells (passes, sentinel) differs between passes or from the counting pass in 0 cells []; counting pass compared in 0 cells, 191 more counted on the other 
- PASS T8 per-ndc: ns per distance computation (incl. search overhead): arc median 165, HRNN median 124, ratio 1.332; microbenchmark lifted/plain hot 1.157 cold 1.070 (lifted 71.0 ns, plain 66.4 ns cold
- PASS T9 timer: timer pair 53.4 ns = 0.00061 of the fastest mean query (0.0879 ms)
- PASS T11 node load: quiet check 0.01 busy CPUs after 1 tries; HRNN processes: foreign CPUs median -0.01 max 0.00; arc passes: median 0.01 p95 0.02 max 0.04
- all checks passed (WARN = not decidable or informational)
