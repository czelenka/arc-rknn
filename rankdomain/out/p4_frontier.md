# P4 memory-latency frontier (reviewer M3): every timed HRNN K against the arc tiers

Methods. No new runs; the readers of `rankdomain/stage1_table.py` (HRNN ms = median over its passes after dropping each pass's warm-up cell; arc ms = mean over queries of the best round, the driver's `ms_mean`; fastest timed cell with macro recall >= target; test half) applied to `results/{s1_sift,s1_gistm,s1_t2i,s1_msmarco,p21_msong,p21_dbpedia,p21_msmarco_list2,p23_sift10m_hm}/out/` (`hrnn_time_K<K>.csv`, `arc_cpp_*_arc_kref100_dec{,_list,_graph}.json`). Arc graph k_ref 100 (DP-3), compact tier W 64 / k_pd 100, list tier k_pd 256 / W 512, graph tier W 0. HRNN K timed: 50 / 100 / 256 served and 500 plain on the six 1M sets (Stage 1 and P2.1 layout); 256 and 500 served on SIFT-10M (highmem re-time, HRNN_SERVE=2). Bytes per point for (iii) from `rankdomain/p4_memory.py`: HRNN accounting (a) full served 140 + 4K + 4K + 8 (548 / 948 / 2,196 / 4,148 at K = 50 / 100 / 256 / 500; for the plain K = 500 file the served value is used, the file itself is 6,161), (iii-b) Table 5 140 + 4K (340 / 540 / 1,164 / 2,140); arc tier bytes at k_max 256. Ratios = HRNN ms / arc ms of the best cells; a cell counts for the arc if the arc reaches the target and the HRNN comparator does not, or the ratio is >= 1 (DP-6 rule); medians over cells where both reach. 'interp' = at equal recall by linear interpolation on the two Pareto fronts (stage1_table.ms_at). MSMARCO appears twice: the Stage-1 job (s1_msmarco, node03, the DP-6/DP-7 reference) and the P2.1 job that re-timed HRNN and both tiers on node01.

## Summary per set and tier (cells won / cells decided, median ratio (min-max))

| set | tier | arc B/pt | cells | (i) vs DP-6 ref | (ii) vs fastest HRNN K | (iii) vs fastest HRNN K with (a) bytes <= arc | (iii-b) same under Table 5 bytes | (i) interp |
|---|---|---|---|---|---|---|---|---|
| sift | compact | 450.0 | 16 | 14/16, median 1.44 (0.93-1.78) | 14/16, median 1.44 (0.93-1.78) | none (no timed HRNN K at or below the tier's bytes) | 16/16 (9 not reached by HRNN), median 2.09 (1.25-2.33) [K 50] | 14/16, median 1.45 |
| gist | compact | 388.4 | 16 | 16/16, median 3.16 (2.20-3.66) | 16/16, median 2.96 (2.02-3.66) | none (no timed HRNN K at or below the tier's bytes) | 16/16 (12 not reached by HRNN), median 4.78 (3.88-5.56) [K 50] | 16/16, median 3.38 |
| t2i | compact | 467.2 | 16 | 15/16, median 1.59 (0.88-2.37) | 15/16, median 1.58 (0.85-2.31) | none (no timed HRNN K at or below the tier's bytes) | 16/16 (8 not reached by HRNN), median 2.19 (1.60-3.05) [K 50] | 15/16, median 1.66 |
| msmarco | compact | 465.9 | 16 | 8/16, median 0.99 (0.48-1.34) | 2/16, median 0.75 (0.38-1.18) | none (no timed HRNN K at or below the tier's bytes) | 14/16 (8 not reached by HRNN), median 1.63 (0.81-3.06) [K 50] | 6/16, median 0.96 |
| msong | compact | 435.8 | 16 | 16/16, median 1.88 (1.31-2.38) | 16/16, median 1.83 (1.29-2.26) | none (no timed HRNN K at or below the tier's bytes) | 16/16 (8 not reached by HRNN), median 2.41 (1.94-3.81) [K 50] | 16/16, median 2.02 |
| msong | list | 1124.1 | 16 | 16/16, median 2.03 (1.71-2.61) | 16/16, median 2.00 (1.64-2.26) | 16/16 (4 not reached by HRNN), median 2.32 (1.75-3.27) [K 50, 100] | 16/16 (4 not reached by HRNN), median 2.32 (1.75-3.27) [K 50, 100] | 16/16, median 2.10 |
| msong | graph | 234.5 | 16 | 12/16, median 1.16 (0.96-1.35) | 11/16, median 1.10 (0.94-1.29) | none (no timed HRNN K at or below the tier's bytes) | none (no timed HRNN K at or below the tier's bytes) | 13/16, median 1.20 |
| dbpedia | compact | 466.8 | 16 | 15/16, median 1.56 (0.93-2.91) | 15/16, median 1.37 (0.92-2.36) | none (no timed HRNN K at or below the tier's bytes) | 16/16 (10 not reached by HRNN), median 1.82 (1.48-2.99) [K 50] | 16/16, median 1.67 |
| dbpedia | list | 1222.9 | 16 | 13/16, median 1.66 (0.88-3.22) | 13/16, median 1.55 (0.73-2.61) | 15/16 (5 not reached by HRNN), median 1.87 (0.87-3.69) [K 50, 100] | 13/16, median 1.65 (0.87-3.21) [K 50, 100, 256] | 16/16, median 1.86 |
| dbpedia | graph | 234.5 | 16 | 8/16, median 1.09 (0.88-1.33) | 4/16, median 0.98 (0.76-1.21) | none (no timed HRNN K at or below the tier's bytes) | none (no timed HRNN K at or below the tier's bytes) | 10/16, median 1.12 |
| msmarco (p21 node) | compact | 465.9 | 16 | 8/16, median 1.00 (0.48-1.34) | 2/16, median 0.76 (0.38-1.21) | none (no timed HRNN K at or below the tier's bytes) | 14/16 (8 not reached by HRNN), median 1.67 (0.82-3.10) [K 50] | 7/16, median 0.96 |
| msmarco (p21 node) | list | 1214.4 | 16 | 13/16, median 1.40 (0.75-2.08) | 9/16, median 1.09 (0.66-1.61) | 14/16 (4 not reached by HRNN), median 1.60 (0.78-4.16) [K 50, 100] | 13/16, median 1.40 (0.75-2.08) [K 50, 100, 256] | 13/16, median 1.36 |
| sift10m | compact | 456.8 | 6 | 6/6, median 1.47 (1.02-1.64) | 6/6, median 1.40 (1.02-1.64) | none (no timed HRNN K at or below the tier's bytes) | none (no timed HRNN K at or below the tier's bytes) | 6/6, median 1.48 |

Check against K_stage1 / K_stage2 DP-6 counts under (i) (SIFT 14/16, GIST 16/16, T2I 15/16, Msong 16/16, DBpedia 15/16, MSMARCO median 0.99): sift 14/16, median 1.44 (0.93-1.78); gist 16/16, median 3.16 (2.20-3.66); t2i 15/16, median 1.59 (0.88-2.37); msong 16/16, median 1.88 (1.31-2.38); dbpedia 15/16, median 1.56 (0.93-2.91); msmarco 8/16, median 0.99 (0.48-1.34).

Reading of (iii): under (a) the smallest HRNN index (K = 50, 548 B/pt) is larger than every compact tier (388-467 B/pt) and every graph tier (234.5 B/pt), so for these tiers no HRNN configuration with at most the arc's bytes exists ('none'). The list tiers (1,124-1,223 B/pt) are compared with HRNN K <= 100 (948 B/pt). A cell with k > K, or one where the eligible HRNN indexes miss the target, counts for the arc as 'not reached by HRNN' (the count in brackets); at that byte budget HRNN cannot answer the cell at all. Under Table 5 bytes (iii-b) the compact tier is compared with HRNN K = 50 (340 B/pt), which answers k <= 50 only, so half of the 16 cells are decided by k > K; the list tiers with K <= 100 on Msong (1,124 < 1,164) and K <= 256 on MSMARCO and DBpedia (1,214 / 1,223 >= 1,164). On SIFT-10M only K = 256 and 500 were timed, so (iii-b) has no timed comparator.

## Per set: HRNN ms at every timed K, the arc tiers, and the four ratios

### sift (job s1_sift; HRNN K timed: 50 served, 100 served, 256 served, 500 plain; arc tiers compact 450.0 B/pt)

| k | target | HRNN K50 ms | HRNN K100 ms | HRNN K256 ms | HRNN K500 ms | fastest K | DP-6 ref K | compact ms | compact (i) | compact (ii) | compact (iii) [K] | compact (iii-b) [K] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.9 | 0.226 | 0.223 | 0.221 | 0.229 | 256s | 256 | 0.135 | 1.64 | 1.64 | none | 1.67 [50] |
| 10 | 0.95 | 0.389 | 0.337 | 0.339 | 0.350 | 100s | 256 | 0.197 | 1.72 | 1.71 | none | 1.98 [50] |
| 10 | 0.98 | 0.701 | 0.610 | 0.541 | 0.556 | 256s | 256 | 0.304 | 1.78 | 1.78 | none | 2.30 [50] |
| 10 | 0.99 | 0.986 | 0.695 | 0.643 | 0.661 | 256s | 256 | 0.442 | 1.46 | 1.46 | none | 2.23 [50] |
| 50 | 0.9 | 0.390 | 0.335 | 0.341 | 0.354 | 100s | 256 | 0.311 | 1.10 | 1.08 | none | 1.25 [50] |
| 50 | 0.95 | 0.701 | 0.608 | 0.543 | 0.566 | 256s | 256 | 0.336 | 1.62 | 1.62 | none | 2.09 [50] |
| 50 | 0.98 | 1.058 | 1.049 | 0.793 | 0.754 | 500p | 256 | 0.455 | 1.74 | 1.66 | none | 2.33 [50] |
| 50 | 0.99 | - | 1.220 | 1.093 | 1.076 | 500p | 256 | 0.656 | 1.67 | 1.64 | none | - [] |
| 100 | 0.9 | - | 0.435 | 0.415 | 0.426 | 256s | 256 | 0.321 | 1.29 | 1.29 | none | - [] |
| 100 | 0.95 | - | 0.691 | 0.653 | 0.680 | 256s | 256 | 0.466 | 1.40 | 1.40 | none | - [] |
| 100 | 0.98 | - | 1.066 | 1.010 | 0.995 | 500p | 256 | 0.653 | 1.55 | 1.52 | none | - [] |
| 100 | 0.99 | - | 1.553 | 1.294 | 1.349 | 256s | 256 | 0.903 | 1.43 | 1.43 | none | - [] |
| 256 | 0.9 | - | - | 0.587 | 0.614 | 256s | 256 | 0.628 | 0.93 | 0.93 | none | - [] |
| 256 | 0.95 | - | - | 0.845 | 0.888 | 256s | 256 | 0.881 | 0.96 | 0.96 | none | - [] |
| 256 | 0.98 | - | - | 1.436 | 1.388 | 500p | 256 | 1.137 | 1.26 | 1.22 | none | - [] |
| 256 | 0.99 | - | - | 1.977 | 1.982 | 256s | 256 | 1.504 | 1.31 | 1.31 | none | - [] |

### gist (job s1_gistm; HRNN K timed: 50 served, 100 served, 256 served, 500 plain; arc tiers compact 388.4 B/pt)

| k | target | HRNN K50 ms | HRNN K100 ms | HRNN K256 ms | HRNN K500 ms | fastest K | DP-6 ref K | compact ms | compact (i) | compact (ii) | compact (iii) [K] | compact (iii-b) [K] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.9 | 5.180 | 4.439 | 3.893 | 3.728 | 500p | 256 | 1.176 | 3.31 | 3.17 | none | 4.41 [50] |
| 10 | 0.95 | 8.810 | 6.473 | 5.807 | 6.190 | 256s | 256 | 1.585 | 3.66 | 3.66 | none | 5.56 [50] |
| 10 | 0.98 | - | 12.603 | 8.813 | 8.745 | 500p | 256 | 2.833 | 3.11 | 3.09 | none | - [] |
| 10 | 0.99 | - | 15.641 | 11.050 | 11.156 | 256s | 256 | 3.453 | 3.20 | 3.20 | none | - [] |
| 50 | 0.9 | 7.621 | 6.474 | 5.508 | 5.469 | 500p | 256 | 1.963 | 2.81 | 2.79 | none | 3.88 [50] |
| 50 | 0.95 | 12.784 | 10.577 | 8.516 | 8.731 | 256s | 256 | 2.482 | 3.43 | 3.43 | none | 5.15 [50] |
| 50 | 0.98 | - | 15.645 | 12.809 | 12.696 | 500p | 256 | 3.720 | 3.44 | 3.41 | none | - [] |
| 50 | 0.99 | - | - | 16.540 | 16.368 | 500p | 256 | 5.560 | 2.97 | 2.94 | none | - [] |
| 100 | 0.9 | - | 7.518 | 6.643 | 6.340 | 500p | 256 | 2.747 | 2.42 | 2.31 | none | - [] |
| 100 | 0.95 | - | 11.270 | 10.561 | 9.676 | 500p | 256 | 4.795 | 2.20 | 2.02 | none | - [] |
| 100 | 0.98 | - | 18.244 | 16.862 | 13.368 | 500p | 256 | 4.795 | 3.52 | 2.79 | none | - [] |
| 100 | 0.99 | - | - | 19.405 | 18.033 | 500p | 256 | 5.876 | 3.30 | 3.07 | none | - [] |
| 256 | 0.9 | - | - | 8.538 | 8.383 | 500p | 256 | 2.972 | 2.87 | 2.82 | none | - [] |
| 256 | 0.95 | - | - | 12.800 | 12.642 | 500p | 256 | 4.246 | 3.01 | 2.98 | none | - [] |
| 256 | 0.98 | - | - | 22.969 | 17.953 | 500p | 256 | 7.001 | 3.28 | 2.56 | none | - [] |
| 256 | 0.99 | - | - | 27.758 | 26.561 | 500p | 256 | 9.123 | 3.04 | 2.91 | none | - [] |

### t2i (job s1_t2i; HRNN K timed: 50 served, 100 served, 256 served, 500 plain; arc tiers compact 467.2 B/pt)

| k | target | HRNN K50 ms | HRNN K100 ms | HRNN K256 ms | HRNN K500 ms | fastest K | DP-6 ref K | compact ms | compact (i) | compact (ii) | compact (iii) [K] | compact (iii-b) [K] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.9 | 0.140 | 0.139 | 0.132 | 0.135 | 256s | 256 | 0.076 | 1.74 | 1.74 | none | 1.85 [50] |
| 10 | 0.95 | 0.236 | 0.239 | 0.201 | 0.225 | 256s | 256 | 0.105 | 1.92 | 1.92 | none | 2.26 [50] |
| 10 | 0.98 | 0.347 | 0.382 | 0.382 | 0.378 | 50s | 256 | 0.164 | 2.33 | 2.12 | none | 2.12 [50] |
| 10 | 0.99 | 0.658 | 0.717 | 0.511 | 0.498 | 500p | 256 | 0.215 | 2.37 | 2.31 | none | 3.05 [50] |
| 50 | 0.9 | 0.239 | 0.232 | 0.192 | 0.197 | 256s | 256 | 0.125 | 1.53 | 1.53 | none | 1.91 [50] |
| 50 | 0.95 | 0.348 | 0.315 | 0.318 | 0.319 | 100s | 256 | 0.218 | 1.46 | 1.45 | none | 1.60 [50] |
| 50 | 0.98 | 0.726 | 0.719 | 0.511 | 0.528 | 256s | 256 | 0.307 | 1.66 | 1.66 | none | 2.36 [50] |
| 50 | 0.99 | 0.989 | 0.963 | 0.721 | 0.726 | 256s | 256 | 0.339 | 2.13 | 2.13 | none | 2.92 [50] |
| 100 | 0.9 | - | 0.259 | 0.260 | 0.256 | 500p | 256 | 0.168 | 1.55 | 1.52 | none | - [] |
| 100 | 0.95 | - | 0.459 | 0.403 | 0.410 | 256s | 256 | 0.297 | 1.36 | 1.36 | none | - [] |
| 100 | 0.98 | - | 0.806 | 0.656 | 0.667 | 256s | 256 | 0.401 | 1.64 | 1.64 | none | - [] |
| 100 | 0.99 | - | 1.163 | 0.954 | 0.910 | 500p | 256 | 0.557 | 1.71 | 1.63 | none | - [] |
| 256 | 0.9 | - | - | 0.376 | 0.363 | 500p | 256 | 0.427 | 0.88 | 0.85 | none | - [] |
| 256 | 0.95 | - | - | 0.605 | 0.581 | 500p | 256 | 0.577 | 1.05 | 1.01 | none | - [] |
| 256 | 0.98 | - | - | 0.936 | 0.960 | 256s | 256 | 0.767 | 1.22 | 1.22 | none | - [] |
| 256 | 0.99 | - | - | 1.332 | 1.378 | 256s | 256 | 1.021 | 1.31 | 1.31 | none | - [] |

### msmarco (job s1_msmarco; HRNN K timed: 50 served, 100 served, 256 served, 500 plain; arc tiers compact 465.9 B/pt)

| k | target | HRNN K50 ms | HRNN K100 ms | HRNN K256 ms | HRNN K500 ms | fastest K | DP-6 ref K | compact ms | compact (i) | compact (ii) | compact (iii) [K] | compact (iii-b) [K] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.9 | 0.094 | 0.095 | 0.094 | 0.096 | 256s | 256 | 0.099 | 0.94 | 0.94 | none | 0.95 [50] |
| 10 | 0.95 | 0.101 | 0.102 | 0.101 | 0.098 | 500p | 256 | 0.099 | 1.01 | 0.99 | none | 1.02 [50] |
| 10 | 0.98 | 0.190 | 0.184 | 0.143 | 0.115 | 500p | 256 | 0.112 | 1.27 | 1.03 | none | 1.69 [50] |
| 10 | 0.99 | 0.280 | 0.274 | 0.189 | 0.166 | 500p | 256 | 0.345 | 0.55 | 0.48 | none | 0.81 [50] |
| 50 | 0.9 | 0.191 | 0.146 | 0.144 | 0.145 | 256s | 256 | 0.122 | 1.18 | 1.18 | none | 1.57 [50] |
| 50 | 0.95 | 0.341 | 0.206 | 0.204 | 0.167 | 500p | 256 | 0.181 | 1.12 | 0.92 | none | 1.88 [50] |
| 50 | 0.98 | 0.943 | 0.473 | 0.274 | 0.263 | 500p | 256 | 0.439 | 0.62 | 0.60 | none | 2.15 [50] |
| 50 | 0.99 | 1.343 | 0.771 | 0.488 | 0.413 | 500p | 256 | 0.439 | 1.11 | 0.94 | none | 3.06 [50] |
| 100 | 0.9 | - | 0.256 | 0.205 | 0.205 | 500p | 256 | 0.267 | 0.77 | 0.77 | none | - [] |
| 100 | 0.95 | - | 0.505 | 0.276 | 0.239 | 500p | 256 | 0.430 | 0.64 | 0.56 | none | - [] |
| 100 | 0.98 | - | 1.388 | 0.689 | 0.414 | 500p | 256 | 0.660 | 1.04 | 0.63 | none | - [] |
| 100 | 0.99 | - | 1.952 | 0.964 | 0.728 | 500p | 256 | 0.986 | 0.98 | 0.74 | none | - [] |
| 256 | 0.9 | - | - | 0.445 | 0.381 | 500p | 256 | 0.922 | 0.48 | 0.41 | none | - [] |
| 256 | 0.95 | - | - | 0.957 | 0.514 | 500p | 256 | 1.336 | 0.72 | 0.38 | none | - [] |
| 256 | 0.98 | - | - | 2.525 | 1.274 | 500p | 256 | 1.889 | 1.34 | 0.67 | none | - [] |
| 256 | 0.99 | - | - | 3.472 | 2.382 | 500p | 256 | 2.655 | 1.31 | 0.90 | none | - [] |

### msong (job p21_msong; HRNN K timed: 50 served, 100 served, 256 served, 500 plain; arc tiers compact 435.8 B/pt, list 1124.1 B/pt, graph 234.5 B/pt)

| k | target | HRNN K50 ms | HRNN K100 ms | HRNN K256 ms | HRNN K500 ms | fastest K | DP-6 ref K | compact ms | compact (i) | compact (ii) | compact (iii) [K] | compact (iii-b) [K] | list ms | list (i) | list (ii) | list (iii) [K] | list (iii-b) [K] | graph ms | graph (i) | graph (ii) | graph (iii) [K] | graph (iii-b) [K] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.9 | 0.261 | 0.244 | 0.238 | 0.241 | 256s | 256 | 0.130 | 1.84 | 1.84 | none | 2.02 [50] | 0.140 | 1.71 | 1.71 | 1.75 [100] | 1.75 [100] | 0.187 | 1.27 | 1.27 | none | none |
| 10 | 0.95 | 0.430 | 0.369 | 0.367 | 0.360 | 500p | 256 | 0.202 | 1.82 | 1.78 | none | 2.13 [50] | 0.184 | 2.00 | 1.96 | 2.01 [100] | 2.01 [100] | 0.286 | 1.29 | 1.26 | none | none |
| 10 | 0.98 | 0.727 | 0.645 | 0.594 | 0.582 | 500p | 256 | 0.295 | 2.02 | 1.97 | none | 2.47 [50] | 0.274 | 2.17 | 2.12 | 2.35 [100] | 2.35 [100] | 0.452 | 1.32 | 1.29 | none | none |
| 10 | 0.99 | 1.240 | 0.926 | 0.773 | 0.735 | 500p | 256 | 0.325 | 2.38 | 2.26 | none | 3.81 [50] | 0.353 | 2.19 | 2.08 | 2.62 [100] | 2.62 [100] | 0.731 | 1.06 | 1.01 | none | none |
| 50 | 0.9 | 0.432 | 0.370 | 0.371 | 0.362 | 500p | 256 | 0.223 | 1.67 | 1.63 | none | 1.94 [50] | 0.196 | 1.89 | 1.85 | 1.89 [100] | 1.89 [100] | 0.308 | 1.20 | 1.17 | none | none |
| 50 | 0.95 | 0.727 | 0.646 | 0.602 | 0.568 | 500p | 256 | 0.310 | 1.94 | 1.83 | none | 2.34 [50] | 0.282 | 2.14 | 2.02 | 2.29 [100] | 2.29 [100] | 0.445 | 1.35 | 1.28 | none | none |
| 50 | 0.98 | 1.242 | 1.130 | 1.017 | 0.855 | 500p | 256 | 0.435 | 2.34 | 1.97 | none | 2.85 [50] | 0.391 | 2.61 | 2.19 | 2.89 [100] | 2.89 [100] | 0.823 | 1.24 | 1.04 | none | none |
| 50 | 0.99 | 1.700 | 1.798 | 1.203 | 1.172 | 500p | 256 | 0.617 | 1.95 | 1.90 | none | 2.75 [50] | 0.519 | 2.32 | 2.26 | 3.27 [50] | 3.27 [50] | 1.253 | 0.96 | 0.94 | none | none |
| 100 | 0.9 | - | 0.577 | 0.469 | 0.450 | 500p | 256 | 0.305 | 1.54 | 1.48 | none | - [] | 0.247 | 1.90 | 1.82 | 2.34 [100] | 2.34 [100] | 0.418 | 1.12 | 1.08 | none | none |
| 100 | 0.95 | - | 0.781 | 0.729 | 0.700 | 500p | 256 | 0.419 | 1.74 | 1.67 | none | - [] | 0.343 | 2.12 | 2.04 | 2.27 [100] | 2.27 [100] | 0.588 | 1.24 | 1.19 | none | none |
| 100 | 0.98 | - | 1.439 | 1.135 | 1.147 | 256s | 256 | 0.558 | 2.03 | 2.03 | none | - [] | 0.561 | 2.02 | 2.02 | 2.56 [100] | 2.56 [100] | 1.031 | 1.10 | 1.10 | none | none |
| 100 | 0.99 | - | 1.872 | 1.560 | 1.421 | 500p | 256 | 0.762 | 2.05 | 1.86 | none | - [] | 0.813 | 1.92 | 1.75 | 2.30 [100] | 2.30 [100] | not reached | - | - | none | none |
| 256 | 0.9 | - | - | 0.715 | 0.700 | 500p | 256 | 0.544 | 1.31 | 1.29 | none | - [] | 0.402 | 1.78 | 1.74 | - [] | - [] | 0.714 | 1.00 | 0.98 | none | none |
| 256 | 0.95 | - | - | 1.117 | 1.093 | 500p | 256 | 0.681 | 1.64 | 1.60 | none | - [] | 0.550 | 2.03 | 1.99 | - [] | - [] | 0.993 | 1.12 | 1.10 | none | none |
| 256 | 0.98 | - | - | 1.637 | 1.615 | 500p | 256 | 0.887 | 1.84 | 1.82 | none | - [] | 0.744 | 2.20 | 2.17 | - [] | - [] | 1.695 | 0.97 | 0.95 | none | none |
| 256 | 0.99 | - | - | 2.200 | 1.972 | 500p | 256 | 1.148 | 1.92 | 1.72 | none | - [] | 1.203 | 1.83 | 1.64 | - [] | - [] | not reached | - | - | none | none |

### dbpedia (job p21_dbpedia; HRNN K timed: 50 served, 100 served, 256 served, 500 plain; arc tiers compact 466.8 B/pt, list 1222.9 B/pt, graph 234.5 B/pt)

| k | target | HRNN K50 ms | HRNN K100 ms | HRNN K256 ms | HRNN K500 ms | fastest K | DP-6 ref K | compact ms | compact (i) | compact (ii) | compact (iii) [K] | compact (iii-b) [K] | list ms | list (i) | list (ii) | list (iii) [K] | list (iii-b) [K] | graph ms | graph (i) | graph (ii) | graph (iii) [K] | graph (iii-b) [K] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.9 | 0.599 | 0.481 | 0.588 | 0.490 | 100s | 256 | 0.324 | 1.81 | 1.48 | none | 1.85 [50] | 0.404 | 1.46 | 1.19 | 1.19 [100] | 1.19 [100] | 0.629 | 0.94 | 0.76 | none | none |
| 10 | 0.95 | 1.095 | 1.046 | 1.104 | 1.010 | 500p | 256 | 0.610 | 1.81 | 1.66 | none | 1.80 [50] | 0.869 | 1.27 | 1.16 | 1.20 [100] | 1.20 [100] | 0.833 | 1.33 | 1.21 | none | none |
| 10 | 0.98 | 2.953 | 2.868 | 2.876 | 2.333 | 500p | 256 | 0.987 | 2.91 | 2.36 | none | 2.99 [50] | 0.894 | 3.22 | 2.61 | 3.21 [100] | 3.21 [100] | 2.355 | 1.22 | 0.99 | none | none |
| 10 | 0.99 | - | 5.949 | 2.915 | 4.156 | 256s | 256 | 2.256 | 1.29 | 1.29 | none | - [] | 1.611 | 1.81 | 1.81 | 3.69 [100] | 1.81 [256] | not reached | - | - | none | none |
| 50 | 0.9 | 0.935 | 0.856 | 0.739 | 0.728 | 500p | 256 | 0.632 | 1.17 | 1.15 | none | 1.48 [50] | 0.662 | 1.12 | 1.10 | 1.29 [100] | 1.12 [256] | 0.666 | 1.11 | 1.09 | none | none |
| 50 | 0.95 | 1.631 | 1.388 | 1.490 | 1.259 | 500p | 256 | 0.935 | 1.59 | 1.35 | none | 1.74 [50] | 0.667 | 2.23 | 1.89 | 2.08 [100] | 2.08 [100] | 1.293 | 1.15 | 0.97 | none | none |
| 50 | 0.98 | 3.759 | 2.869 | 2.879 | 2.579 | 500p | 256 | 1.427 | 2.02 | 1.81 | none | 2.63 [50] | 1.483 | 1.94 | 1.74 | 1.93 [100] | 1.93 [100] | 2.419 | 1.19 | 1.07 | none | none |
| 50 | 0.99 | - | 5.019 | 5.042 | 4.568 | 500p | 256 | 2.188 | 2.30 | 2.09 | none | - [] | 1.895 | 2.66 | 2.41 | 2.65 [100] | 2.65 [100] | not reached | - | - | none | none |
| 100 | 0.9 | - | 0.942 | 0.954 | 0.934 | 500p | 256 | 0.894 | 1.07 | 1.04 | none | - [] | 0.616 | 1.55 | 1.52 | 1.53 [100] | 1.53 [100] | 0.940 | 1.01 | 0.99 | none | none |
| 100 | 0.95 | - | 1.649 | 1.667 | 1.587 | 500p | 256 | 1.288 | 1.29 | 1.23 | none | - [] | 1.891 | 0.88 | 0.84 | 0.87 [100] | 0.87 [100] | 1.744 | 0.96 | 0.91 | none | none |
| 100 | 0.98 | - | 3.530 | 3.349 | 3.130 | 500p | 256 | 1.864 | 1.80 | 1.68 | none | - [] | 1.891 | 1.77 | 1.65 | 1.87 [100] | 1.77 [256] | 3.105 | 1.08 | 1.01 | none | none |
| 100 | 0.99 | - | - | 6.127 | 4.897 | 500p | 256 | 2.732 | 2.24 | 1.79 | none | - [] | 2.380 | 2.57 | 2.06 | - [] | 2.57 [256] | not reached | - | - | none | none |
| 256 | 0.9 | - | - | 1.494 | 1.473 | 500p | 256 | 1.601 | 0.93 | 0.92 | none | - [] | 1.566 | 0.95 | 0.94 | - [] | 0.95 [256] | 1.697 | 0.88 | 0.87 | none | none |
| 256 | 0.95 | - | - | 2.858 | 2.322 | 500p | 256 | 2.267 | 1.26 | 1.02 | none | - [] | 3.168 | 0.90 | 0.73 | - [] | 0.90 [256] | 2.440 | 1.17 | 0.95 | none | none |
| 256 | 0.98 | - | - | 4.813 | 4.397 | 500p | 256 | 3.158 | 1.52 | 1.39 | none | - [] | 3.168 | 1.52 | 1.39 | - [] | 1.52 [256] | 5.103 | 0.94 | 0.86 | none | none |
| 256 | 0.99 | - | - | 8.132 | 7.248 | 500p | 256 | 5.408 | 1.50 | 1.34 | none | - [] | 4.566 | 1.78 | 1.59 | - [] | 1.78 [256] | not reached | - | - | none | none |

### msmarco (p21 node) (job p21_msmarco_list2; HRNN K timed: 50 served, 100 served, 256 served, 500 plain; arc tiers compact 465.9 B/pt, list 1214.4 B/pt)

| k | target | HRNN K50 ms | HRNN K100 ms | HRNN K256 ms | HRNN K500 ms | fastest K | DP-6 ref K | compact ms | compact (i) | compact (ii) | compact (iii) [K] | compact (iii-b) [K] | list ms | list (i) | list (ii) | list (iii) [K] | list (iii-b) [K] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.9 | 0.093 | 0.094 | 0.092 | 0.094 | 256s | 256 | 0.098 | 0.94 | 0.94 | none | 0.95 [50] | 0.119 | 0.77 | 0.77 | 0.78 [50] | 0.77 [256] |
| 10 | 0.95 | 0.101 | 0.102 | 0.099 | 0.096 | 500p | 256 | 0.098 | 1.01 | 0.98 | none | 1.02 [50] | 0.119 | 0.84 | 0.81 | 0.85 [50] | 0.84 [256] |
| 10 | 0.98 | 0.188 | 0.182 | 0.141 | 0.114 | 500p | 256 | 0.109 | 1.30 | 1.05 | none | 1.73 [50] | 0.129 | 1.10 | 0.88 | 1.42 [100] | 1.10 [256] |
| 10 | 0.99 | 0.277 | 0.271 | 0.187 | 0.163 | 500p | 256 | 0.335 | 0.56 | 0.49 | none | 0.82 [50] | 0.248 | 0.75 | 0.66 | 1.09 [100] | 0.75 [256] |
| 50 | 0.9 | 0.190 | 0.145 | 0.143 | 0.145 | 256s | 256 | 0.118 | 1.21 | 1.21 | none | 1.60 [50] | 0.118 | 1.21 | 1.21 | 1.23 [100] | 1.21 [256] |
| 50 | 0.95 | 0.338 | 0.204 | 0.202 | 0.165 | 500p | 256 | 0.175 | 1.15 | 0.94 | none | 1.93 [50] | 0.136 | 1.49 | 1.21 | 1.50 [100] | 1.49 [256] |
| 50 | 0.98 | 0.930 | 0.468 | 0.271 | 0.260 | 500p | 256 | 0.427 | 0.64 | 0.61 | none | 2.18 [50] | 0.181 | 1.50 | 1.44 | 2.58 [100] | 1.50 [256] |
| 50 | 0.99 | 1.322 | 0.761 | 0.482 | 0.407 | 500p | 256 | 0.427 | 1.13 | 0.95 | none | 3.10 [50] | 0.253 | 1.91 | 1.61 | 3.02 [100] | 1.91 [256] |
| 100 | 0.9 | - | 0.255 | 0.203 | 0.203 | 500p | 256 | 0.263 | 0.77 | 0.77 | none | - [] | 0.150 | 1.36 | 1.36 | 1.70 [100] | 1.36 [256] |
| 100 | 0.95 | - | 0.499 | 0.274 | 0.236 | 500p | 256 | 0.423 | 0.65 | 0.56 | none | - [] | 0.189 | 1.45 | 1.25 | 2.64 [100] | 1.45 [256] |
| 100 | 0.98 | - | 1.369 | 0.683 | 0.409 | 500p | 256 | 0.650 | 1.05 | 0.63 | none | - [] | 0.329 | 2.08 | 1.24 | 4.16 [100] | 2.08 [256] |
| 100 | 0.99 | - | 1.923 | 0.957 | 0.719 | 500p | 256 | 0.973 | 0.98 | 0.74 | none | - [] | 0.776 | 1.23 | 0.93 | 2.48 [100] | 1.23 [256] |
| 256 | 0.9 | - | - | 0.440 | 0.376 | 500p | 256 | 0.910 | 0.48 | 0.41 | none | - [] | 0.366 | 1.20 | 1.03 | - [] | 1.20 [256] |
| 256 | 0.95 | - | - | 0.946 | 0.508 | 500p | 256 | 1.320 | 0.72 | 0.38 | none | - [] | 0.607 | 1.56 | 0.84 | - [] | 1.56 [256] |
| 256 | 0.98 | - | - | 2.495 | 1.254 | 500p | 256 | 1.867 | 1.34 | 0.67 | none | - [] | 1.630 | 1.53 | 0.77 | - [] | 1.53 [256] |
| 256 | 0.99 | - | - | 3.432 | 2.342 | 500p | 256 | 2.624 | 1.31 | 0.89 | none | - [] | 2.042 | 1.68 | 1.15 | - [] | 1.68 [256] |

### sift10m (job p23_sift10m_hm; HRNN K timed: 256 served, 500 served; arc tiers compact 456.8 B/pt)

| k | target | HRNN K256 ms | HRNN K500 ms | fastest K | DP-6 ref K | compact ms | compact (i) | compact (ii) | compact (iii) [K] | compact (iii-b) [K] |
|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.95 | 0.609 | 0.543 | 500s | 256 | 0.401 | 1.52 | 1.35 | none | none |
| 10 | 0.99 | 1.285 | 1.269 | 500s | 256 | 0.860 | 1.49 | 1.48 | none | none |
| 100 | 0.95 | 1.142 | 1.135 | 500s | 256 | 0.932 | 1.23 | 1.22 | none | none |
| 100 | 0.99 | 2.649 | 2.642 | 500s | 256 | 1.613 | 1.64 | 1.64 | none | none |
| 256 | 0.95 | 1.596 | 1.617 | 256s | 256 | 1.560 | 1.02 | 1.02 | none | none |
| 256 | 0.99 | 3.684 | 3.733 | 256s | 256 | 2.540 | 1.45 | 1.45 | none | none |
