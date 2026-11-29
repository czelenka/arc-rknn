# P4 memory re-analysis (reviewer M1): arc tiers vs HRNN at K = 50 / 100 / 256 / 500 under three accountings

Methods. No new runs. Arc structure bytes per point = `index_B_pt` minus 4d (HNSW block incl. the 78 B code row, the two lift coordinates and the links) plus the stored lists `pd_B_pt` (`sl_k100` for the compact tier, `sl_k256` for the list tier, none for the graph tier), from `meta` of `results/<job>/out/arc_cpp_*_arc_kref100_dec{,_list,_graph}.json` (jobs s1_sift, s1_gistm, s1_t2i, s1_msmarco, p21_msong, p21_dbpedia, p21_msmarco_list2, p23_sift10m_hm), at K = 500 the k_max 500 code (82 B row) from `results/p25_{sift,msmarco}/out/arc_cpp_*.json`, else the k_max 256 bytes + 4 (formula). Arc bytes at K = 50 / 100 are those of the k_max 256 index (no smaller arc was built; this favours HRNN). HRNN: (a) full served = 140 + 4K + eK + 8 (J2_progress DP-5 row, K_stage2 line 43; e = 4 B per RkNN entry, 8 B when node_bits + rank_bits > 32, `rskip/third_party/hrnn/include/hnswlib/hrnn.h` lines 1875-1880, which applies to SIFT-10M at K = 500 only); where HRNN was timed in serve mode the first two terms are read from `hrnn_time_K<K>.log` (`[compactForServing] elem_size` after compaction minus 4d, plus `kdist_matrix` bytes / n; equal to 140 + 4K on every set to 0.03 B) and the RkNN graph term is the formula (the CSR is loaded from the index file and not logged); 'RSS' = the timed process's last `hrnn_search Rss` minus 4d (includes driver buffers: queries, truth, results). Served K = 500 was timed only in p25_sift, p25_msmarco and p23_sift10m_hm (Stage 1 timed the plain K = 500 file). (b) Table 5 convention of HRNN's paper = 140 + 4K (K_stage1 line 11, K_related_thesis line 71). (c) total footprint = 4d (float32 base vectors) + structure, for both methods, under (a) and under (b). Plain file = index file size / n minus 4d (`index_bytes.txt`), formula 144 + 12K, information only. Source script `rankdomain/p4_memory.py`, readers imported from `rankdomain/stage1_table.py`.

## HRNN bytes per point beyond the vectors

| set | n | d | K | (a) formula | (a) used (source) | (a) timed RSS - 4d | (b) 140+4K | (b) from log | plain file (formula 144+12K) | RkNN entry B |
|---|---|---|---|---|---|---|---|---|---|---|
| sift | 1,000,000 | 128 | 50 | 548 | 548.0 (log + RkNN formula) | 659 | 340 | 340.0 | 761 (744) | 4 |
| sift | 1,000,000 | 128 | 100 | 948 | 948.0 (log + RkNN formula) | 1,059 | 540 | 540.0 | 1,361 (1344) | 4 |
| sift | 1,000,000 | 128 | 256 | 2,196 | 2,196.0 (log + RkNN formula) | 2,307 | 1164 | 1,164.0 | 3,233 (3216) | 4 |
| sift | 1,000,000 | 128 | 500 | 4,148 | 4,147.9 (log + RkNN formula) | 4,259 | 2140 | 2,139.9 | 6,161 (6144) | 4 |
| gist | 1,000,000 | 960 | 50 | 548 | 548.0 (log + RkNN formula) | 660 | 340 | 340.0 | 761 (744) | 4 |
| gist | 1,000,000 | 960 | 100 | 948 | 948.0 (log + RkNN formula) | 1,060 | 540 | 540.0 | 1,361 (1344) | 4 |
| gist | 1,000,000 | 960 | 256 | 2,196 | 2,196.0 (log + RkNN formula) | 2,308 | 1164 | 1,164.0 | 3,233 (3216) | 4 |
| gist | 1,000,000 | 960 | 500 | 4,148 | 4,148.0 (formula) | - | 2140 | - | 6,161 (6144) | 4 |
| t2i | 998,000 | 200 | 50 | 548 | 548.0 (log + RkNN formula) | 657 | 340 | 340.0 | 761 (744) | 4 |
| t2i | 998,000 | 200 | 100 | 948 | 948.0 (log + RkNN formula) | 1,057 | 540 | 540.0 | 1,361 (1344) | 4 |
| t2i | 998,000 | 200 | 256 | 2,196 | 2,196.0 (log + RkNN formula) | 2,305 | 1164 | 1,164.0 | 3,233 (3216) | 4 |
| t2i | 998,000 | 200 | 500 | 4,148 | 4,148.0 (formula) | - | 2140 | - | 6,160 (6144) | 4 |
| msmarco | 999,000 | 1024 | 50 | 548 | 548.0 (log + RkNN formula) | 658 | 340 | 340.0 | 761 (744) | 4 |
| msmarco | 999,000 | 1024 | 100 | 948 | 948.0 (log + RkNN formula) | 1,058 | 540 | 540.0 | 1,361 (1344) | 4 |
| msmarco | 999,000 | 1024 | 256 | 2,196 | 2,196.0 (log + RkNN formula) | 2,306 | 1164 | 1,164.0 | 3,233 (3216) | 4 |
| msmarco | 999,000 | 1024 | 500 | 4,148 | 4,148.0 (log + RkNN formula) | 4,258 | 2140 | 2,140.0 | 6,160 (6144) | 4 |
| msong | 990,272 | 420 | 50 | 548 | 548.0 (log + RkNN formula) | 658 | 340 | 340.0 | 761 (744) | 4 |
| msong | 990,272 | 420 | 100 | 948 | 948.0 (log + RkNN formula) | 1,058 | 540 | 540.0 | 1,361 (1344) | 4 |
| msong | 990,272 | 420 | 256 | 2,196 | 2,196.0 (log + RkNN formula) | 2,306 | 1164 | 1,164.0 | 3,233 (3216) | 4 |
| msong | 990,272 | 420 | 500 | 4,148 | 4,148.0 (formula) | - | 2140 | - | 6,161 (6144) | 4 |
| dbpedia | 973,000 | 1536 | 50 | 548 | 548.0 (log + RkNN formula) | 663 | 340 | 340.0 | 761 (744) | 4 |
| dbpedia | 973,000 | 1536 | 100 | 948 | 948.0 (log + RkNN formula) | 1,063 | 540 | 540.0 | 1,361 (1344) | 4 |
| dbpedia | 973,000 | 1536 | 256 | 2,196 | 2,196.0 (log + RkNN formula) | 2,311 | 1164 | 1,164.0 | 3,233 (3216) | 4 |
| dbpedia | 973,000 | 1536 | 500 | 4,148 | 4,148.0 (formula) | - | 2140 | - | 6,160 (6144) | 4 |
| sift10m | 10,000,000 | 128 | 50 | 548 | 548.0 (formula) | - | 340 | - | - (744) | 4 |
| sift10m | 10,000,000 | 128 | 100 | 948 | 948.0 (formula) | - | 540 | - | - (1344) | 4 |
| sift10m | 10,000,000 | 128 | 256 | 2,196 | 2,196.0 (log + RkNN formula) | 2,296 | 1164 | 1,164.0 | 3,233 (3216) | 4 |
| sift10m | 10,000,000 | 128 | 500 | 6,148 | 6,148.0 (log + RkNN formula) | 6,248 | 2140 | 2,140.0 | 8,160 (6144) | 8 |

Formula vs measured: the logged served bytes (compacted element + kdist) equal 140 + 4K on every set and K where they exist; the timed RSS minus 4d is 100-115 B/pt above (a) wherever HRNN was timed in serve mode (driver buffers), so RSS confirms (a) and not (b). Plain files are within 17 B/pt of 144 + 12K except SIFT-10M at K = 500, whose file holds 8 B RkNN entries (8,160 B/pt).

## Arc tiers, bytes per point

| set | tier | source json | block - 4d (incl. code row) | lists | structure | total with 4d | timed RSS - 4d after load / at end (information) |
|---|---|---|---|---|---|---|---|
| sift | compact | arc_cpp_sift_arc_kref100_dec.json | 234.5 | 215.5 | 450.0 | 962.0 | 766 / 1,031 |
| sift | list | arc_cpp_sift_arc_kref100_dec_list.json | 234.5 | 935.0 | 1,169.5 | 1,681.5 | 766 / 2,007 |
| sift | graph | arc_cpp_sift_arc_kref100_dec_graph.json | 234.5 | 0.0 | 234.5 | 746.5 | 766 / 815 |
| gist | compact | arc_cpp_gist_arc_kref100_dec.json | 234.5 | 153.9 | 388.4 | 4,228.4 | 768 / 941 |
| gist | list | arc_cpp_gist_arc_kref100_dec_list.json | 234.5 | 697.5 | 932.0 | 4,772.0 | 767 / 1,741 |
| gist | graph | arc_cpp_gist_arc_kref100_dec_graph.json | 234.5 | 0.0 | 234.5 | 4,074.5 | 768 / 788 |
| t2i | compact | arc_cpp_t2i_holdout2_arc_kref100_dec.json | 234.5 | 232.6 | 467.2 | 1,267.2 | 764 / 1,012 |
| t2i | list | arc_cpp_t2i_holdout2_arc_kref100_dec_list.json | 234.5 | 997.7 | 1,232.2 | 2,032.2 | 764 / 2,034 |
| t2i | graph | arc_cpp_t2i_holdout2_arc_kref100_dec_graph.json | 234.5 | 0.0 | 234.5 | 1,034.5 | 764 / 780 |
| msmarco | compact | arc_cpp_msmarco_holdout_arc_kref100_dec.json | 234.5 | 231.4 | 465.9 | 4,561.9 | 766 / 1,010 |
| msmarco | list | arc_cpp_msmarco_holdout_arc_kref100_dec_list.json | 234.5 | 979.9 | 1,214.4 | 5,310.4 | 765 / 2,014 |
| msmarco | graph | arc_cpp_msmarco_holdout_arc_kref100_dec_graph.json | 234.5 | 0.0 | 234.5 | 4,330.5 | 766 / 779 |
| msong | compact | arc_cpp_msong_holdout2_arc_kref100_dec.json | 234.5 | 201.3 | 435.8 | 2,115.8 | 765 / 983 |
| msong | list | arc_cpp_msong_holdout2_arc_kref100_dec_list.json | 234.5 | 889.5 | 1,124.1 | 2,804.1 | 765 / 1,928 |
| msong | graph | arc_cpp_msong_holdout2_arc_kref100_dec_graph.json | 234.5 | 0.0 | 234.5 | 1,914.5 | 765 / 781 |
| dbpedia | compact | arc_cpp_dbpedia_holdout_arc_kref100_dec.json | 234.5 | 232.3 | 466.8 | 6,610.8 | 770 / 1,024 |
| dbpedia | list | arc_cpp_dbpedia_holdout_arc_kref100_dec_list.json | 234.5 | 988.3 | 1,222.9 | 7,366.9 | 770 / 2,036 |
| dbpedia | graph | arc_cpp_dbpedia_holdout_arc_kref100_dec_graph.json | 234.5 | 0.0 | 234.5 | 6,378.5 | 770 / 792 |
| sift10m | compact | arc_cpp_sift10m_arc_kref100_dec.json | 234.5 | 222.2 | 456.8 | 968.8 | 755 / 987 |
| sift | compact k_max 500 | arc_cpp_sift_arc_kref100_dec.json (p25) | 238.5 | 215.5 | 454.0 | 966.0 | - |
| msmarco | compact k_max 500 | arc_cpp_msmarco_holdout_arc_kref100_dec.json (p25) | 238.5 | 231.4 | 469.9 | 4,565.9 | - |

The arc's RSS is not a structure measure: after the graph load it exceeds the index file by about 530 B/pt on every 1M set, independent of d (driver-side data next to the index, not decomposed here); it is listed so that nobody mistakes the arc's process size for its structure bytes.

## Ratio arc / HRNN, (a) full served

| set | tier | K = 50 | K = 100 | K = 256 | K = 500 |
|---|---|---|---|---|---|
| sift | compact | 0.821 | 0.475 | 0.205 | 0.109 |
| sift | list | 2.134 | 1.234 | 0.533 | 0.283 |
| sift | graph | 0.428 | 0.247 | 0.107 | 0.058 |
| gist | compact | 0.709 | 0.410 | 0.177 | 0.095 |
| gist | list | 1.701 | 0.983 | 0.424 | 0.226 |
| gist | graph | 0.428 | 0.247 | 0.107 | 0.058 |
| t2i | compact | 0.852 | 0.493 | 0.213 | 0.114 |
| t2i | list | 2.248 | 1.300 | 0.561 | 0.298 |
| t2i | graph | 0.428 | 0.247 | 0.107 | 0.058 |
| msmarco | compact | 0.850 | 0.491 | 0.212 | 0.113 |
| msmarco | list | 2.216 | 1.281 | 0.553 | 0.294 |
| msmarco | graph | 0.428 | 0.247 | 0.107 | 0.058 |
| msong | compact | 0.795 | 0.460 | 0.198 | 0.106 |
| msong | list | 2.051 | 1.186 | 0.512 | 0.272 |
| msong | graph | 0.428 | 0.247 | 0.107 | 0.058 |
| dbpedia | compact | 0.852 | 0.492 | 0.213 | 0.114 |
| dbpedia | list | 2.231 | 1.290 | 0.557 | 0.296 |
| dbpedia | graph | 0.428 | 0.247 | 0.107 | 0.058 |
| sift10m | compact | 0.833 | 0.482 | 0.208 | 0.075 |

## Ratio arc / HRNN, (b) Table 5 convention

| set | tier | K = 50 | K = 100 | K = 256 | K = 500 |
|---|---|---|---|---|---|
| sift | compact | 1.324 | 0.833 | 0.387 | 0.212 |
| sift | list | 3.440 | 2.166 | 1.005 | 0.548 |
| sift | graph | 0.690 | 0.434 | 0.201 | 0.111 |
| gist | compact | 1.142 | 0.719 | 0.334 | 0.183 |
| gist | list | 2.741 | 1.726 | 0.801 | 0.437 |
| gist | graph | 0.690 | 0.434 | 0.201 | 0.111 |
| t2i | compact | 1.374 | 0.865 | 0.401 | 0.220 |
| t2i | list | 3.624 | 2.282 | 1.059 | 0.578 |
| t2i | graph | 0.690 | 0.434 | 0.201 | 0.111 |
| msmarco | compact | 1.370 | 0.863 | 0.400 | 0.220 |
| msmarco | list | 3.572 | 2.249 | 1.043 | 0.569 |
| msmarco | graph | 0.690 | 0.434 | 0.201 | 0.111 |
| msong | compact | 1.282 | 0.807 | 0.374 | 0.206 |
| msong | list | 3.306 | 2.082 | 0.966 | 0.527 |
| msong | graph | 0.690 | 0.434 | 0.201 | 0.111 |
| dbpedia | compact | 1.373 | 0.864 | 0.401 | 0.220 |
| dbpedia | list | 3.597 | 2.265 | 1.051 | 0.573 |
| dbpedia | graph | 0.690 | 0.434 | 0.201 | 0.111 |
| sift10m | compact | 1.343 | 0.846 | 0.392 | 0.215 |

## Ratio arc / HRNN, (c) total footprint incl. vectors, HRNN under (a)

| set | tier | K = 50 | K = 100 | K = 256 | K = 500 |
|---|---|---|---|---|---|
| sift | compact | 0.908 | 0.659 | 0.355 | 0.207 |
| sift | list | 1.586 | 1.152 | 0.621 | 0.362 |
| sift | graph | 0.704 | 0.511 | 0.276 | 0.161 |
| gist | compact | 0.964 | 0.883 | 0.701 | 0.530 |
| gist | list | 1.088 | 0.997 | 0.791 | 0.598 |
| gist | graph | 0.929 | 0.851 | 0.675 | 0.511 |
| t2i | compact | 0.940 | 0.725 | 0.423 | 0.257 |
| t2i | list | 1.508 | 1.163 | 0.678 | 0.412 |
| t2i | graph | 0.767 | 0.592 | 0.345 | 0.210 |
| msmarco | compact | 0.982 | 0.904 | 0.725 | 0.554 |
| msmarco | list | 1.144 | 1.053 | 0.844 | 0.645 |
| msmarco | graph | 0.933 | 0.859 | 0.688 | 0.526 |
| msong | compact | 0.950 | 0.805 | 0.546 | 0.364 |
| msong | list | 1.259 | 1.067 | 0.723 | 0.482 |
| msong | graph | 0.859 | 0.728 | 0.494 | 0.329 |
| dbpedia | compact | 0.988 | 0.932 | 0.793 | 0.643 |
| dbpedia | list | 1.101 | 1.039 | 0.883 | 0.716 |
| dbpedia | graph | 0.953 | 0.899 | 0.765 | 0.620 |
| sift10m | compact | 0.914 | 0.664 | 0.358 | 0.146 |

## Ratio arc / HRNN, (c) total footprint incl. vectors, HRNN under (b)

| set | tier | K = 50 | K = 100 | K = 256 | K = 500 |
|---|---|---|---|---|---|
| sift | compact | 1.129 | 0.914 | 0.574 | 0.364 |
| sift | list | 1.974 | 1.598 | 1.003 | 0.636 |
| sift | graph | 0.876 | 0.710 | 0.445 | 0.283 |
| gist | compact | 1.012 | 0.965 | 0.845 | 0.708 |
| gist | list | 1.142 | 1.089 | 0.954 | 0.799 |
| gist | graph | 0.975 | 0.930 | 0.814 | 0.682 |
| t2i | compact | 1.112 | 0.946 | 0.645 | 0.432 |
| t2i | list | 1.783 | 1.517 | 1.035 | 0.693 |
| t2i | graph | 0.907 | 0.772 | 0.527 | 0.353 |
| msmarco | compact | 1.028 | 0.984 | 0.867 | 0.732 |
| msmarco | list | 1.197 | 1.145 | 1.010 | 0.852 |
| msmarco | graph | 0.976 | 0.934 | 0.823 | 0.695 |
| msong | compact | 1.047 | 0.953 | 0.744 | 0.555 |
| msong | list | 1.388 | 1.263 | 0.986 | 0.735 |
| msong | graph | 0.948 | 0.862 | 0.673 | 0.502 |
| dbpedia | compact | 1.020 | 0.989 | 0.905 | 0.799 |
| dbpedia | list | 1.136 | 1.102 | 1.008 | 0.890 |
| dbpedia | graph | 0.984 | 0.954 | 0.873 | 0.770 |
| sift10m | compact | 1.137 | 0.921 | 0.578 | 0.367 |

## Ratio arc / HRNN timed RSS - 4d (served runs only; information, HRNN RSS includes driver buffers)

| set | tier | K | arc | HRNN RSS - 4d | ratio |
|---|---|---|---|---|---|
| sift | compact | 50 | 450.0 | 659 | 0.683 |
| sift | compact | 100 | 450.0 | 1,059 | 0.425 |
| sift | compact | 256 | 450.0 | 2,307 | 0.195 |
| sift | compact | 500 | 454.0 | 4,259 | 0.107 |
| sift | list | 50 | 1,169.5 | 659 | 1.775 |
| sift | list | 100 | 1,169.5 | 1,059 | 1.104 |
| sift | list | 256 | 1,169.5 | 2,307 | 0.507 |
| sift | list | 500 | 1,173.5 | 4,259 | 0.276 |
| sift | graph | 50 | 234.5 | 659 | 0.356 |
| sift | graph | 100 | 234.5 | 1,059 | 0.221 |
| sift | graph | 256 | 234.5 | 2,307 | 0.102 |
| sift | graph | 500 | 238.5 | 4,259 | 0.056 |
| gist | compact | 50 | 388.4 | 660 | 0.588 |
| gist | compact | 100 | 388.4 | 1,060 | 0.366 |
| gist | compact | 256 | 388.4 | 2,308 | 0.168 |
| gist | list | 50 | 932.0 | 660 | 1.412 |
| gist | list | 100 | 932.0 | 1,060 | 0.879 |
| gist | list | 256 | 932.0 | 2,308 | 0.404 |
| gist | graph | 50 | 234.5 | 660 | 0.355 |
| gist | graph | 100 | 234.5 | 1,060 | 0.221 |
| gist | graph | 256 | 234.5 | 2,308 | 0.102 |
| t2i | compact | 50 | 467.2 | 657 | 0.711 |
| t2i | compact | 100 | 467.2 | 1,057 | 0.442 |
| t2i | compact | 256 | 467.2 | 2,305 | 0.203 |
| t2i | list | 50 | 1,232.2 | 657 | 1.875 |
| t2i | list | 100 | 1,232.2 | 1,057 | 1.166 |
| t2i | list | 256 | 1,232.2 | 2,305 | 0.535 |
| t2i | graph | 50 | 234.5 | 657 | 0.357 |
| t2i | graph | 100 | 234.5 | 1,057 | 0.222 |
| t2i | graph | 256 | 234.5 | 2,305 | 0.102 |
| msmarco | compact | 50 | 465.9 | 658 | 0.708 |
| msmarco | compact | 100 | 465.9 | 1,058 | 0.440 |
| msmarco | compact | 256 | 465.9 | 2,306 | 0.202 |
| msmarco | compact | 500 | 469.9 | 4,258 | 0.110 |
| msmarco | list | 50 | 1,214.4 | 658 | 1.844 |
| msmarco | list | 100 | 1,214.4 | 1,058 | 1.147 |
| msmarco | list | 256 | 1,214.4 | 2,306 | 0.527 |
| msmarco | list | 500 | 1,218.4 | 4,258 | 0.286 |
| msmarco | graph | 50 | 234.5 | 658 | 0.356 |
| msmarco | graph | 100 | 234.5 | 1,058 | 0.222 |
| msmarco | graph | 256 | 234.5 | 2,306 | 0.102 |
| msmarco | graph | 500 | 238.5 | 4,258 | 0.056 |
| msong | compact | 50 | 435.8 | 658 | 0.662 |
| msong | compact | 100 | 435.8 | 1,058 | 0.412 |
| msong | compact | 256 | 435.8 | 2,306 | 0.189 |
| msong | list | 50 | 1,124.1 | 658 | 1.708 |
| msong | list | 100 | 1,124.1 | 1,058 | 1.062 |
| msong | list | 256 | 1,124.1 | 2,306 | 0.487 |
| msong | graph | 50 | 234.5 | 658 | 0.356 |
| msong | graph | 100 | 234.5 | 1,058 | 0.222 |
| msong | graph | 256 | 234.5 | 2,306 | 0.102 |
| dbpedia | compact | 50 | 466.8 | 663 | 0.704 |
| dbpedia | compact | 100 | 466.8 | 1,063 | 0.439 |
| dbpedia | compact | 256 | 466.8 | 2,311 | 0.202 |
| dbpedia | list | 50 | 1,222.9 | 663 | 1.845 |
| dbpedia | list | 100 | 1,222.9 | 1,063 | 1.150 |
| dbpedia | list | 256 | 1,222.9 | 2,311 | 0.529 |
| dbpedia | graph | 50 | 234.5 | 663 | 0.354 |
| dbpedia | graph | 100 | 234.5 | 1,063 | 0.221 |
| dbpedia | graph | 256 | 234.5 | 2,311 | 0.101 |
| sift10m | compact | 256 | 456.8 | 2,296 | 0.199 |
| sift10m | compact | 500 | 460.8 | 6,248 | 0.074 |

## Headline

- Compact tier / HRNN at K = 256, six 1M sets: (a) 0.177-0.213, (b) 0.334-0.401, (c) total under (a) 0.355-0.793, under (b) 0.574-0.905; SIFT-10M (a) 0.208, (b) 0.392, (c) 0.358 / 0.578.
- At K = 500: (a) 0.095-0.114, (b) 0.183-0.220, (c) 0.207-0.643 / 0.364-0.799; SIFT-10M (a) 0.075 (8 B RkNN entries), (b) 0.215.
- DP-5 row check (K_stage2 line 43, compact / (140 + 8K + 8) at K = 256: T2I 0.213, MSMARCO 0.212, SIFT 0.205, GIST 0.177, Msong 0.198, DBpedia 0.213): sift 0.205, gist 0.177, t2i 0.213, msmarco 0.212, msong 0.198, dbpedia 0.213.

## W-4 (AG-W4, reviewer N1): arc at k_max = K, bytes per point beyond the vectors

Rows with `arc_source` = `format-derived (k_max = K index)` (K = 10, 50, 100): the arc index built for k_max = K, derived from the row format, not built or measured. Graph and lists as in the k_max 256 index; only the code row changes: k_max <= 64 = format 1 + class 1 + int16 offset 2 + (k_max - 8) head increments (6 B at k_max 10, 46 B at 50; the offset is taken relative to an absolute base, which a tail-less row has to carry: if it needs an int32 base, +2 B); k_max = 100: head 58 B as now plus a tail of the stored knots 62, 67, 72, 78, 85, 92 and the end knot 100 (7 knots: int32 + 6 uint8 = 10 B; taking instead the first grid knot >= 100, 101, gives the same count), row 70 B (78 B at k_max 256, 82 B at 500, both measured). arc(k_max) = arc(256) - 78 + row. HRNN columns: K = 10 from the k = 10 jobs of Stage 2 (`hrnn_time_K10.log`, served), K = 50 / 100 as in the base rows. The K = 50 / 100 rows above (measured) are the k_max 256 index served at that k; the rows below are the smaller index.

| set | tier | K | arc code row B | arc B/pt | HRNN (a) | HRNN (b) | ratio (a) | ratio (b) |
|---|---|---|---|---|---|---|---|---|
| sift | compact | 10 | 6 | 378.03 | 227.9 | 180 | 1.658 | 2.100 |
| sift | compact | 50 | 46 | 418.03 | 548.0 | 340 | 0.763 | 1.230 |
| sift | compact | 100 | 70 | 442.03 | 948.0 | 540 | 0.466 | 0.819 |
| sift | list | 10 | 6 | 1,097.47 | 227.9 | 180 | 4.814 | 6.097 |
| sift | list | 50 | 46 | 1,137.47 | 548.0 | 340 | 2.076 | 3.345 |
| sift | list | 100 | 70 | 1,161.47 | 948.0 | 540 | 1.225 | 2.151 |
| sift | graph | 10 | 6 | 162.52 | 227.9 | 180 | 0.713 | 0.903 |
| sift | graph | 50 | 46 | 202.52 | 548.0 | 340 | 0.370 | 0.596 |
| sift | graph | 100 | 70 | 226.52 | 948.0 | 540 | 0.239 | 0.419 |
| gist | compact | 10 | 6 | 316.42 | 227.9 | 180 | 1.388 | 1.758 |
| gist | compact | 50 | 46 | 356.42 | 548.0 | 340 | 0.650 | 1.048 |
| gist | compact | 100 | 70 | 380.42 | 948.0 | 540 | 0.401 | 0.704 |
| gist | list | 10 | 6 | 859.99 | 227.9 | 180 | 3.773 | 4.778 |
| gist | list | 50 | 46 | 899.99 | 548.0 | 340 | 1.642 | 2.647 |
| gist | list | 100 | 70 | 923.99 | 948.0 | 540 | 0.975 | 1.711 |
| gist | graph | 10 | 6 | 162.52 | 227.9 | 180 | 0.713 | 0.903 |
| gist | graph | 50 | 46 | 202.52 | 548.0 | 340 | 0.370 | 0.596 |
| gist | graph | 100 | 70 | 226.52 | 948.0 | 540 | 0.239 | 0.419 |
| t2i | compact | 10 | 6 | 395.16 | 228.0 | 180 | 1.733 | 2.195 |
| t2i | compact | 50 | 46 | 435.16 | 548.0 | 340 | 0.794 | 1.280 |
| t2i | compact | 100 | 70 | 459.16 | 948.0 | 540 | 0.484 | 0.850 |
| t2i | list | 10 | 6 | 1,160.23 | 228.0 | 180 | 5.088 | 6.446 |
| t2i | list | 50 | 46 | 1,200.23 | 548.0 | 340 | 2.190 | 3.530 |
| t2i | list | 100 | 70 | 1,224.23 | 948.0 | 540 | 1.291 | 2.267 |
| t2i | graph | 10 | 6 | 162.52 | 228.0 | 180 | 0.713 | 0.903 |
| t2i | graph | 50 | 46 | 202.52 | 548.0 | 340 | 0.370 | 0.596 |
| t2i | graph | 100 | 70 | 226.52 | 948.0 | 540 | 0.239 | 0.419 |
| msmarco | compact | 10 | 6 | 393.87 | 228.0 | 180 | 1.728 | 2.188 |
| msmarco | compact | 50 | 46 | 433.87 | 548.0 | 340 | 0.792 | 1.276 |
| msmarco | compact | 100 | 70 | 457.87 | 948.0 | 540 | 0.483 | 0.848 |
| msmarco | list | 10 | 6 | 1,142.37 | 228.0 | 180 | 5.011 | 6.347 |
| msmarco | list | 50 | 46 | 1,182.37 | 548.0 | 340 | 2.158 | 3.478 |
| msmarco | list | 100 | 70 | 1,206.37 | 948.0 | 540 | 1.273 | 2.234 |
| msmarco | graph | 10 | 6 | 162.52 | 228.0 | 180 | 0.713 | 0.903 |
| msmarco | graph | 50 | 46 | 202.52 | 548.0 | 340 | 0.370 | 0.596 |
| msmarco | graph | 100 | 70 | 226.52 | 948.0 | 540 | 0.239 | 0.419 |
| msong | compact | 10 | 6 | 363.81 | 228.0 | 180 | 1.595 | 2.021 |
| msong | compact | 50 | 46 | 403.81 | 548.0 | 340 | 0.737 | 1.188 |
| msong | compact | 100 | 70 | 427.81 | 948.0 | 540 | 0.451 | 0.792 |
| msong | list | 10 | 6 | 1,052.06 | 228.0 | 180 | 4.614 | 5.845 |
| msong | list | 50 | 46 | 1,092.06 | 548.0 | 340 | 1.993 | 3.212 |
| msong | list | 100 | 70 | 1,116.06 | 948.0 | 540 | 1.177 | 2.067 |
| msong | graph | 10 | 6 | 162.52 | 228.0 | 180 | 0.713 | 0.903 |
| msong | graph | 50 | 46 | 202.52 | 548.0 | 340 | 0.370 | 0.596 |
| msong | graph | 100 | 70 | 226.52 | 948.0 | 540 | 0.239 | 0.419 |
| dbpedia | compact | 10 | 6 | 394.80 | 228.0 | 180 | 1.732 | 2.193 |
| dbpedia | compact | 50 | 46 | 434.80 | 548.0 | 340 | 0.793 | 1.279 |
| dbpedia | compact | 100 | 70 | 458.80 | 948.0 | 540 | 0.484 | 0.850 |
| dbpedia | list | 10 | 6 | 1,150.86 | 228.0 | 180 | 5.048 | 6.394 |
| dbpedia | list | 50 | 46 | 1,190.86 | 548.0 | 340 | 2.173 | 3.503 |
| dbpedia | list | 100 | 70 | 1,214.86 | 948.0 | 540 | 1.281 | 2.250 |
| dbpedia | graph | 10 | 6 | 162.52 | 228.0 | 180 | 0.713 | 0.903 |
| dbpedia | graph | 50 | 46 | 202.52 | 548.0 | 340 | 0.370 | 0.596 |
| dbpedia | graph | 100 | 70 | 226.52 | 948.0 | 540 | 0.239 | 0.419 |
| sift10m | compact | 10 | 6 | 384.75 | 228.0 | 180 | 1.688 | 2.138 |
| sift10m | compact | 50 | 46 | 424.75 | 548.0 | 340 | 0.775 | 1.249 |
| sift10m | compact | 100 | 70 | 448.75 | 948.0 | 540 | 0.473 | 0.831 |
