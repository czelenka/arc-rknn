# Stage-1 readout lgf_t2i (t2i_holdout2; n = 998,000, d = 200, test queries 1000; W = 64, k_pd = 100, k_ref [100], HRNN K [256, 10], served below 500)

HRNN ms: median over the passes of a cell, warm-up cell of every pass dropped; HRNN reference per (k, target): the smallest served K >= 256 that reaches the target, else the plain K = 500 file. Arc: compact tier only (the job's TIER), fastest timed cell reaching the target (3 rounds, best round per query, mean). ratio = HRNN ms / arc ms (best cells); [interp] = at equal recall on the two Pareto fronts. ndc = distance computations per query on the test half.

## Builds and memory (structure bytes per point beyond the raw vectors)

| index | build s (32 thr) | graph tier B/pt (block incl. code) | compact lists sl_k100 W64 | compact tier total | code in block B | packed code B/pt |
|---|---|---|---|---|---|---|
| arc k_ref 100 (M 16, efC 200) | 51 | 234.5 | - | - | 78 | c2m48 26.2 |

| K | build s | build RSS GB | plain file B/pt | plain formula 144+12K | served measured B/pt (compacted block + float32 kdist) | served incl. RkNN graph B/pt | served formula 140+8K | Table 5 140+4K | timed RSS B/pt - 4d |
|---|---|---|---|---|---|---|---|---|---|
| 256 | 144 | 6.1 | 3233 | 3216 | 1164 | 2196 | 2188 | 1164 | 2305 |
| 10 | - | - | 281 | 264 | 180 | 228 | 220 | 180 | 337 |

Served measured = `[compactForServing] elem_size` after compaction minus 4d, plus the `kdist_matrix` bytes per point (from `hrnn_time_K<K>.log`); the kdist matrix is float32 x K, so that column equals the Table 5 convention 140 + 4K. It leaves out the RkNN graph (CSR of n K_knng entries, 4 B each, plus 8 B offsets per point), which compactForServing keeps and every query reads; 'served incl. RkNN graph' adds it (AG-V_p25 N4, 2026-10-12) and equals the J2 1.3 served formula 140 + 8K plus 8.

## Speed per k and target: HRNN reference and the compact tier per k_ref

### k = 10 (truth 10,423 members over 1000 queries, mean 10.4)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef10 th200 m3 | 0.132 | 925 | 0.9073 | 0.092 (611) r 0.9263 | 1.43 [1.43] |
| 0.95 | K256 ef10 th256 m5 | 0.202 | 1314 | 0.9512 | 0.117 (758) r 0.9547 | 1.73 [1.78] |
| 0.98 | K256 ef50 th100 m30 | 0.377 | 2301 | 0.9847 | 0.205 (1220) r 0.9865 | 1.83 [1.82] |
| 0.99 | K256 ef10 th200 m30 | 0.512 | 2945 | 0.9910 | 0.249 (1531) r 0.9924 | 2.05 [2.15] |
| 0.995 | K256 ef100 th256 m30 | 0.726 | 4224 | 0.9964 | 1.192 (6463) r 1.0000 | 0.61 [1.57] |

### k = 50 (truth 51,346 members over 1000 queries, mean 51.3)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef20 th200 m5 | 0.195 | 1281 | 0.9091 | 0.124 (784) r 0.9064 | 1.57 [1.57] |
| 0.95 | K256 ef20 th256 m10 | 0.321 | 1959 | 0.9626 | 0.178 (1081) r 0.9548 | 1.80 [1.59] |
| 0.98 | K256 ef20 th200 m30 | 0.518 | 2945 | 0.9823 | 0.335 (1990) r 0.9923 | 1.55 [2.03] |
| 0.99 | K256 ef100 th256 m30 | 0.731 | 4224 | 0.9906 | 0.335 (1990) r 0.9923 | 2.18 [2.23] |
| 0.995 | K256 ef20 th200 m100 | 1.161 | 6207 | 0.9959 | 0.479 (2812) r 0.9978 | 2.43 [2.66] |

### k = 100 (truth 102,256 members over 1000 queries, mean 102.3)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef10 th200 m10 | 0.258 | 1554 | 0.9167 | 0.166 (993) r 0.9061 | 1.55 [1.55] |
| 0.95 | K256 ef10 th200 m20 | 0.404 | 2318 | 0.9601 | 0.225 (1353) r 0.9574 | 1.79 [1.59] |
| 0.98 | K256 ef50 th256 m30 | 0.652 | 3658 | 0.9823 | 0.415 (2423) r 0.9902 | 1.57 [1.75] |
| 0.99 | K256 ef100 th256 m50 | 0.951 | 5186 | 0.9916 | 0.415 (2423) r 0.9902 | 2.29 [2.15] |
| 0.995 | K256 ef200 th200 m100 | 1.340 | 7198 | 0.9951 | 0.572 (3316) r 0.9961 | 2.34 [2.45] |

### k = 256 (truth 262,216 members over 1000 queries, mean 262.2)

| target | HRNN ref (K, cfg) | HRNN ms | HRNN ndc | HRNN recall | k_ref 100 ms (ndc) | ratio [interp] k_ref 100 |
|---|---|---|---|---|---|---|
| 0.9 | K256 ef50 th256 m10 | 0.375 | 2337 | 0.9055 | 0.263 (1482) r 0.9083 | 1.43 [1.47] |
| 0.95 | K256 ef20 th256 m30 | 0.599 | 3391 | 0.9601 | 0.369 (2013) r 0.9552 | 1.62 [1.46] |
| 0.98 | K256 ef100 th256 m50 | 0.934 | 5186 | 0.9815 | 0.643 (3465) r 0.9874 | 1.45 [1.55] |
| 0.99 | K256 ef20 th256 m100 | 1.328 | 7039 | 0.9904 | 0.866 (4606) r 0.9935 | 1.53 [1.78] |
| 0.995 | K256 ef400 th256 m150 | 2.104 | 11263 | 0.9957 | 1.078 (5583) r 0.9952 | 1.95 [1.87] |

## DP-6 cells (k in {10, 50, 100, 256} x targets 0.9, 0.95, 0.98, 0.99): compact tier at least as fast as the HRNN reference

| k_ref | cells decided | arc at least as fast (best cell) | same [interp] | HRNN does not reach | arc does not reach | min ratio | median ratio | max ratio | information: vs HRNN's fastest over every K incl. plain 500 |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 16 | 16 (100 %) | 16 (100 %) | 0 | 0 | 1.43 | 1.60 | 2.29 | 16 (100 %), median 1.60 |

## DP-3: compact-tier time per k_ref relative to the best k_ref at the cell (k in {10, 50, 100, 256} x targets 0.95, 0.99)

| k_ref | k10 t0.95 | k10 t0.99 | k50 t0.95 | k50 t0.99 | k100 t0.95 | k100 t0.99 | k256 t0.95 | k256 t0.99 | worst |
|---|---|---|---|---|---|---|---|---|---|
| 100 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

## Precision, F1 and per-query quantiles (best k_ref per cell; arc from `_pqc.bin` of the timed run, HRNN from its median pass)

### k = 10

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9263 | 0.9073 | 0.998 | 0.999 | 0.972 | 0.974 | 0.998 | 1.000 | 0.000 | 0.600 | 0.800 | 1.000 | 0.690 | 0.933 | 1.000 | 1.000 | 0.000 | 0.500 | 1.000 | 347/136/128 | 0.088/0.181 | 0.124/0.335 |
| 0.95 | 100 | 0.9547 | 0.9512 | 0.998 | 1.000 | 0.984 | 0.987 | 0.998 | 1.000 | 0.000 | 0.750 | 0.875 | 1.000 | 0.798 | 0.933 | 1.000 | 1.000 | 0.000 | 0.667 | 1.000 | 347/136/275 | 0.111/0.247 | 0.186/0.609 |
| 0.98 | 100 | 0.9865 | 0.9847 | 0.998 | 1.000 | 0.995 | 0.996 | 0.998 | 1.000 | 0.500 | 1.000 | 1.000 | 1.000 | 0.952 | 0.938 | 1.000 | 1.000 | 0.500 | 1.000 | 1.000 | 456/333/431 | 0.200/0.406 | 0.362/0.956 |
| 0.99 | 100 | 0.9924 | 0.9910 | 0.998 | 1.000 | 0.997 | 0.997 | 0.998 | 1.000 | 0.750 | 1.000 | 1.000 | 1.000 | 0.966 | 0.938 | 1.000 | 1.000 | 0.667 | 1.000 | 1.000 | 347/272/912 | 0.241/0.510 | 0.478/1.499 |
| 0.995 | 100 | 1.0000 | 0.9964 | 0.998 | 1.000 | 0.999 | 0.998 | 0.998 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.938 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 556/228/5680 | 1.179/1.993 | 0.697/1.834 |

### k = 50

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9064 | 0.9091 | 0.997 | 0.999 | 0.958 | 0.971 | 0.997 | 1.000 | 0.333 | 0.690 | 0.788 | 0.944 | 0.170 | 0.950 | 0.982 | 1.000 | 0.375 | 0.657 | 0.985 | 347/188/249 | 0.115/0.302 | 0.183/0.535 |
| 0.95 | 100 | 0.9548 | 0.9626 | 0.997 | 0.999 | 0.981 | 0.990 | 0.997 | 0.999 | 0.625 | 0.833 | 0.882 | 0.978 | 0.351 | 0.950 | 0.982 | 1.000 | 0.667 | 0.824 | 0.983 | 456/164/460 | 0.165/0.451 | 0.296/0.970 |
| 0.98 | 100 | 0.9923 | 0.9823 | 0.997 | 0.999 | 0.996 | 0.995 | 0.997 | 0.999 | 0.867 | 0.957 | 0.979 | 1.000 | 0.825 | 0.950 | 0.981 | 1.000 | 0.714 | 0.909 | 0.983 | 456/333/1201 | 0.306/0.758 | 0.485/1.481 |
| 0.99 | 100 | 0.9923 | 0.9906 | 0.997 | 0.999 | 0.996 | 0.997 | 0.997 | 0.999 | 0.867 | 0.957 | 0.979 | 1.000 | 0.825 | 0.950 | 0.981 | 1.000 | 0.846 | 0.944 | 0.981 | 456/333/1201 | 0.306/0.758 | 0.702/1.871 |
| 0.995 | 100 | 0.9978 | 0.9959 | 0.997 | 0.999 | 0.998 | 0.998 | 0.997 | 0.999 | 0.933 | 0.987 | 1.000 | 1.000 | 0.936 | 0.950 | 0.981 | 1.000 | 0.900 | 1.000 | 0.981 | 456/482/1874 | 0.452/1.047 | 1.120/2.764 |

### k = 100

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9061 | 0.9167 | 0.994 | 0.999 | 0.951 | 0.972 | 0.994 | 0.999 | 0.550 | 0.757 | 0.802 | 0.932 | 0.049 | 0.950 | 0.975 | 1.000 | 0.339 | 0.680 | 0.980 | 456/252/284 | 0.149/0.421 | 0.238/0.774 |
| 0.95 | 100 | 0.9574 | 0.9601 | 0.994 | 0.999 | 0.979 | 0.988 | 0.993 | 0.999 | 0.727 | 0.870 | 0.909 | 0.974 | 0.157 | 0.950 | 0.974 | 1.000 | 0.605 | 0.824 | 0.982 | 403/351/599 | 0.206/0.558 | 0.377/1.182 |
| 0.98 | 100 | 0.9902 | 0.9823 | 0.993 | 0.999 | 0.993 | 0.995 | 0.993 | 0.999 | 0.919 | 0.961 | 0.975 | 1.000 | 0.565 | 0.952 | 0.973 | 1.000 | 0.778 | 0.903 | 0.980 | 456/492/1475 | 0.380/1.053 | 0.616/1.799 |
| 0.99 | 100 | 0.9902 | 0.9916 | 0.993 | 0.999 | 0.993 | 0.997 | 0.993 | 0.999 | 0.919 | 0.961 | 0.975 | 1.000 | 0.565 | 0.952 | 0.973 | 1.000 | 0.875 | 0.956 | 0.980 | 456/492/1475 | 0.380/1.053 | 0.915/2.400 |
| 0.995 | 100 | 0.9961 | 0.9951 | 0.993 | 0.999 | 0.995 | 0.998 | 0.993 | 0.999 | 0.955 | 0.980 | 0.988 | 1.000 | 0.744 | 0.952 | 0.973 | 1.000 | 0.895 | 0.973 | 0.980 | 403/719/2194 | 0.531/1.361 | 1.304/2.972 |

### k = 256

| target | k_ref | arc R | HRNN R | arc P | HRNN P | arc F1 | HRNN F1 | arc macro P | HRNN macro P | arc R p1 | R p5 | R p10 | R p50 | R=1 frac | arc P p1 | P p5 | P p50 | HRNN R p1 | HRNN R p5 | HRNN P p1 | arc ndc nav/list/cont | arc ms p50/p99 | HRNN ms p50/p99 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.9 | 100 | 0.9083 | 0.9055 | 0.996 | 0.999 | 0.955 | 0.962 | 0.995 | 0.999 | 0.665 | 0.786 | 0.824 | 0.926 | 0.002 | 0.970 | 0.984 | 0.996 | 0.535 | 0.723 | 0.981 | 556/652/274 | 0.233/0.699 | 0.353/1.009 |
| 0.95 | 100 | 0.9552 | 0.9601 | 0.995 | 0.999 | 0.977 | 0.986 | 0.995 | 0.998 | 0.793 | 0.889 | 0.916 | 0.966 | 0.013 | 0.967 | 0.984 | 0.996 | 0.667 | 0.847 | 0.980 | 403/719/891 | 0.336/0.921 | 0.559/1.684 |
| 0.98 | 100 | 0.9874 | 0.9815 | 0.995 | 0.999 | 0.992 | 0.993 | 0.995 | 0.998 | 0.938 | 0.967 | 0.974 | 0.991 | 0.179 | 0.970 | 0.984 | 0.996 | 0.830 | 0.925 | 0.979 | 403/719/2343 | 0.588/1.650 | 0.898/2.330 |
| 0.99 | 100 | 0.9935 | 0.9904 | 0.995 | 0.999 | 0.995 | 0.996 | 0.995 | 0.998 | 0.961 | 0.980 | 0.985 | 0.995 | 0.307 | 0.969 | 0.984 | 0.996 | 0.870 | 0.959 | 0.980 | 403/719/3483 | 0.795/2.116 | 1.276/3.136 |
| 0.995 | 100 | 0.9952 | 0.9957 | 0.995 | 0.999 | 0.995 | 0.998 | 0.995 | 0.998 | 0.973 | 0.984 | 0.988 | 0.996 | 0.378 | 0.970 | 0.984 | 0.996 | 0.937 | 0.979 | 0.980 | 403/719/4461 | 1.003/2.605 | 2.041/4.295 |

## Counting pass on the tuning half: fewest distance computations of a compact cell reaching the target, per k_ref (P1.3 confirmation of DP-4; simulator values in K_stage0 9b)

| target | k_ref | k8 | k10 | k16 | k32 | k50 | k100 | k150 | k200 | k256 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.95 | 100 | 728 | 766 | 809 | 942 | 1065 | 1334 | 1538 | 1738 | 1969 |
| 0.99 | 100 | 1154 | 1215 | 1288 | 1783 | 1969 | 2416 | 2762 | 3148 | 4606 |

EN-6 (HRNN): rank of the fastest timed cell among the timed cells reaching the target, ordered by the counting-pass ndc (1 = fewest); per (k, target) at the reference K:

| k | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| 10 | 1/51 (K256) | 1/41 (K256) | 1/31 (K256) | 1/17 (K256) | 1/11 (K256) |
| 50 | 1/51 (K256) | 1/41 (K256) | 1/31 (K256) | 1/21 (K256) | 1/10 (K256) |
| 100 | 1/51 (K256) | 1/41 (K256) | 1/31 (K256) | 1/21 (K256) | 5/11 (K256) |
| 256 | 1/38 (K256) | 1/32 (K256) | 1/22 (K256) | 1/19 (K256) | 6/9 (K256) |

## HRNN at every K (served below 500): fastest cell reaching the target, ms (ndc); '-' = not reached or k > K

### k = 10

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.132 (925) | 0.202 (1314) | 0.377 (2301) | 0.512 (2945) | 0.726 (4224) |
| K 10 served | 0.326 (2124) | 0.455 (2872) | - | - | - |

### k = 50

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.195 (1281) | 0.321 (1959) | 0.518 (2945) | 0.731 (4224) | 1.161 (6207) |
| K 10 served | - | - | - | - | - |

### k = 100

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.258 (1554) | 0.404 (2318) | 0.652 (3658) | 0.951 (5186) | 1.340 (7198) |
| K 10 served | - | - | - | - | - |

### k = 256

| index | 0.9 | 0.95 | 0.98 | 0.99 | 0.995 |
|---|---|---|---|---|---|
| K 256 served | 0.375 (2337) | 0.599 (3391) | 0.934 (5186) | 1.328 (7039) | 2.104 (11263) |
| K 10 served | - | - | - | - | - |

## check_timing.py

- PASS T1 inputs: query data/hrnn/t2i_holdout2/query_test.fbin (HRNN ['data/hrnn/t2i_holdout2/query_test.fbin']); truth per k: k=10 total 10423 nq 1000, k=50 total 51346 nq 1000, k=100 total 102256 nq 1
- PASS T2 node: host {'node22'}; scaling_governor ['performance']; boost ['1']; enabled ['[always] madvise never']; defrag ['always defer defer+madvise [madvise] never']; numa_balancing ['1']; load at sta
- PASS T3 placement: node-0 share HRNN min 1.000, arc min 1.000; huge pages HRNN min 0.944, arc min 0.955; arc pinned True; HRNN physcpubind 0 True
- PASS T4 repeat: HRNN pass spread median 0.0098 p95 0.0221 (207 cells); arc round spread median 0.0011 p95 0.0060 (62 cells); round 0 above the best later round: median +0.0015
- PASS T5 warm-up: HRNN first blocks: m values [] (1 = discarded warm-up); arc fastest round histogram {0: 11, 1: 22, 2: 29}
- PASS T6 drift: HRNN sentinel vs first pass [0.0189]; arc last vs first round median -0.0010
- PASS T7 arc determinism: 62 timed cells, 0 with differing results between rounds / counting pass or recall implementations []
- PASS T7 HRNN determinism: recall of 207 timed cells (passes, sentinel) differs between passes or from the counting pass in 0 cells []; counting pass compared in 0 cells, 207 more counted on the other 
- PASS T8 per-ndc: ns per distance computation (incl. search overhead): arc median 176, HRNN median 174, ratio 1.012; microbenchmark lifted/plain hot 1.034 cold 1.100 (lifted 115.5 ns, plain 105.0 ns co
- PASS T9 timer: timer pair 53.4 ns = 0.00067 of the fastest mean query (0.0801 ms)
- PASS T11 node load: quiet check 0.01 busy CPUs after 1 tries; HRNN processes: foreign CPUs median -0.03 max -0.01; arc passes: median 0.00 p95 0.05 max 0.10
- all checks passed (WARN = not decidable or informational)
