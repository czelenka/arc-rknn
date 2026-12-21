# Memory re-analysis: arc tiers vs HRNN at K = 50 / 100 / 256 / 500 under three accountings

Methods. No new runs. Arc structure bytes per point = `index_B_pt` minus 4d (HNSW block incl. the 78 B code row, the two lift coordinates and the links) plus the stored lists `pd_B_pt` (`sl_k100` for the compact tier, `sl_k256` for the list tier, none for the graph tier), from `meta` of `results/<job>/out/arc_cpp_*_arc_kref100_dec{,_list,_graph}.json` (jobs s1_sift, s1_gistm, s1_t2i, s1_msmarco, p21_msong, p21_dbpedia, p21_msmarco_list2, p23_sift10m_hm), at K = 500 the k_max 500 code (82 B row) from `results/p25_{sift,msmarco}/out/arc_cpp_*.json` and `results/p4m2_gist/out/arc_cpp_*.json`, else the k_max 256 bytes + 4 (formula). Arc bytes at K = 50 / 100 are those of the k_max 256 index (no smaller arc was built; this favours HRNN). Since 2026-12-12 every arc tier also counts 14 B per point for the stored first seven radii (`rankdomain/lowk.py`; added in `arc_tier`, the timed indexes were built without them). HRNN: (a) full served = 140 + 4K + eK + 8 (e = 4 B per RkNN entry, 8 B when node_bits + rank_bits > 32, `rskip/third_party/hrnn/include/hnswlib/hrnn.h` lines 1875-1880, which applies to SIFT-10M at K = 500 only); where HRNN was timed in serve mode the first two terms are read from `hrnn_time_K<K>.log` (`[compactForServing] elem_size` after compaction minus 4d, plus `kdist_matrix` bytes / n; equal to 140 + 4K on every set to 0.03 B) and the RkNN graph term is the formula (the CSR is loaded from the index file and not logged); 'RSS' = the timed process's last `hrnn_search Rss` minus 4d (includes driver buffers: queries, truth, results). Served K = 500 was timed only in p25_sift, p25_msmarco and p23_sift10m_hm (the s1 jobs timed the plain K = 500 file). (b) Table 5 convention of HRNN's paper = 140 + 4K. (c) total footprint = 4d (float32 base vectors) + structure, for both methods, under (a) and under (b). Plain file = index file size / n minus 4d (`index_bytes.txt`), formula 144 + 12K, information only. Source script `rankdomain/p4_memory.py`, readers imported from `rankdomain/stage1_table.py`.

## HRNN bytes per point beyond the vectors

| set | n | d | K | (a) formula | (a) used (source) | (a) timed RSS - 4d | (b) 140+4K | (b) from log | plain file (formula 144+12K) | RkNN entry B |
|---|---|---|---|---|---|---|---|---|---|---|
| sift | 1,000,000 | 128 | 50 | 548 | 548.0 (log + RkNN formula) | 659 | 340 | 340.0 | 761 (744) | 4 |
| sift | 1,000,000 | 128 | 100 | 948 | 948.0 (log + RkNN formula) | 1,059 | 540 | 540.0 | 1,361 (1344) | 4 |
| sift | 1,000,000 | 128 | 256 | 2,196 | 2,196.0 (log + RkNN formula) | 2,307 | 1164 | 1,164.0 | 3,233 (3216) | 4 |
| sift | 1,000,000 | 128 | 500 | 4,148 | 4,147.9 (measured (served arrays incl. RkNN graph)) | 4,259 | 2140 | 2,140.0 | 6,161 (6144) | 4 |
| gist | 1,000,000 | 960 | 50 | 548 | 548.0 (log + RkNN formula) | 660 | 340 | 340.0 | 761 (744) | 4 |
| gist | 1,000,000 | 960 | 100 | 948 | 948.0 (log + RkNN formula) | 1,060 | 540 | 540.0 | 1,361 (1344) | 4 |
| gist | 1,000,000 | 960 | 256 | 2,196 | 2,196.0 (log + RkNN formula) | 2,308 | 1164 | 1,164.0 | 3,233 (3216) | 4 |
| gist | 1,000,000 | 960 | 500 | 4,148 | 4,148.0 (measured (served arrays incl. RkNN graph)) | 4,260 | 2140 | 2,140.0 | 6,161 (6144) | 4 |
| t2i | 998,000 | 200 | 50 | 548 | 548.0 (log + RkNN formula) | 657 | 340 | 340.0 | 761 (744) | 4 |
| t2i | 998,000 | 200 | 100 | 948 | 948.0 (log + RkNN formula) | 1,057 | 540 | 540.0 | 1,361 (1344) | 4 |
| t2i | 998,000 | 200 | 256 | 2,196 | 2,196.0 (log + RkNN formula) | 2,305 | 1164 | 1,164.0 | 3,233 (3216) | 4 |
| t2i | 998,000 | 200 | 500 | 4,148 | 4,147.5 (measured (served arrays incl. RkNN graph)) | 4,257 | 2140 | 2,140.0 | 6,160 (6144) | 4 |
| msmarco | 999,000 | 1024 | 50 | 548 | 548.0 (log + RkNN formula) | 658 | 340 | 340.0 | 761 (744) | 4 |
| msmarco | 999,000 | 1024 | 100 | 948 | 948.0 (log + RkNN formula) | 1,058 | 540 | 540.0 | 1,361 (1344) | 4 |
| msmarco | 999,000 | 1024 | 256 | 2,196 | 2,196.0 (log + RkNN formula) | 2,306 | 1164 | 1,164.0 | 3,233 (3216) | 4 |
| msmarco | 999,000 | 1024 | 500 | 4,148 | 4,147.9 (measured (served arrays incl. RkNN graph)) | 4,258 | 2140 | 2,140.0 | 6,160 (6144) | 4 |
| msong | 990,272 | 420 | 50 | 548 | 548.0 (log + RkNN formula) | 658 | 340 | 340.0 | 761 (744) | 4 |
| msong | 990,272 | 420 | 100 | 948 | 948.0 (log + RkNN formula) | 1,058 | 540 | 540.0 | 1,361 (1344) | 4 |
| msong | 990,272 | 420 | 256 | 2,196 | 2,196.0 (log + RkNN formula) | 2,306 | 1164 | 1,164.0 | 3,233 (3216) | 4 |
| msong | 990,272 | 420 | 500 | 4,148 | 4,147.9 (measured (served arrays incl. RkNN graph)) | 4,258 | 2140 | 2,140.0 | 6,161 (6144) | 4 |
| dbpedia | 973,000 | 1536 | 50 | 548 | 548.0 (log + RkNN formula) | 663 | 340 | 340.0 | 761 (744) | 4 |
| dbpedia | 973,000 | 1536 | 100 | 948 | 948.0 (log + RkNN formula) | 1,063 | 540 | 540.0 | 1,361 (1344) | 4 |
| dbpedia | 973,000 | 1536 | 256 | 2,196 | 2,196.0 (log + RkNN formula) | 2,311 | 1164 | 1,164.0 | 3,233 (3216) | 4 |
| dbpedia | 973,000 | 1536 | 500 | 4,148 | 4,147.6 (measured (served arrays incl. RkNN graph)) | 4,263 | 2140 | 2,140.0 | 6,160 (6144) | 4 |
| sift10m | 10,000,000 | 128 | 50 | 548 | 548.0 (formula) | - | 340 | - | - (744) | 4 |
| sift10m | 10,000,000 | 128 | 100 | 948 | 948.0 (formula) | - | 540 | - | - (1344) | 4 |
| sift10m | 10,000,000 | 128 | 256 | 2,196 | 2,196.0 (log + RkNN formula) | 2,296 | 1164 | 1,164.0 | 3,233 (3216) | 4 |
| sift10m | 10,000,000 | 128 | 500 | 6,148 | 6,148.0 (log + RkNN formula) | 6,248 | 2140 | 2,140.0 | 8,160 (6144) | 8 |

Formula vs measured: the logged served bytes (compacted element + kdist) equal 140 + 4K on every set and K where they exist; the timed RSS minus 4d is 100-115 B/pt above (a) wherever HRNN was timed in serve mode (driver buffers), so RSS confirms (a) and not (b). Plain files are within 17 B/pt of 144 + 12K except SIFT-10M at K = 500, whose file holds 8 B RkNN entries (8,160 B/pt).

## Arc tiers, bytes per point

| set | tier | source json | block - 4d (incl. code row) | lists | first seven radii | structure | total with 4d | timed RSS - 4d after load / at end (information) |
|---|---|---|---|---|---|---|---|---|
| sift | compact | arc_cpp_sift_arc_kref100_dec.json | 234.5 | 215.5 | 14.0 | 464.0 | 976.0 | 766 / 1,031 |
| sift | list | arc_cpp_sift_arc_kref100_dec_list.json | 234.5 | 935.0 | 14.0 | 1,183.5 | 1,695.5 | 766 / 2,007 |
| sift | graph | arc_cpp_sift_arc_kref100_dec_graph.json | 234.5 | 0.0 | 14.0 | 248.5 | 760.5 | 766 / 815 |
| gist | compact | arc_cpp_gist_arc_kref100_dec.json | 234.5 | 153.9 | 14.0 | 402.4 | 4,242.4 | 768 / 941 |
| gist | list | arc_cpp_gist_arc_kref100_dec_list.json | 234.5 | 697.5 | 14.0 | 946.0 | 4,786.0 | 767 / 1,741 |
| gist | graph | arc_cpp_gist_arc_kref100_dec_graph.json | 234.5 | 0.0 | 14.0 | 248.5 | 4,088.5 | 768 / 788 |
| t2i | compact | arc_cpp_t2i_holdout2_arc_kref100_dec.json | 234.5 | 232.6 | 14.0 | 481.2 | 1,281.2 | 764 / 1,012 |
| t2i | list | arc_cpp_t2i_holdout2_arc_kref100_dec_list.json | 234.5 | 997.7 | 14.0 | 1,246.2 | 2,046.2 | 764 / 2,034 |
| t2i | graph | arc_cpp_t2i_holdout2_arc_kref100_dec_graph.json | 234.5 | 0.0 | 14.0 | 248.5 | 1,048.5 | 764 / 780 |
| msmarco | compact | arc_cpp_msmarco_holdout_arc_kref100_dec.json | 234.5 | 231.4 | 14.0 | 479.9 | 4,575.9 | 766 / 1,010 |
| msmarco | list | arc_cpp_msmarco_holdout_arc_kref100_dec_list.json | 234.5 | 979.9 | 14.0 | 1,228.4 | 5,324.4 | 765 / 2,014 |
| msmarco | graph | arc_cpp_msmarco_holdout_arc_kref100_dec_graph.json | 234.5 | 0.0 | 14.0 | 248.5 | 4,344.5 | 766 / 779 |
| msong | compact | arc_cpp_msong_holdout2_arc_kref100_dec.json | 234.5 | 201.3 | 14.0 | 449.8 | 2,129.8 | 765 / 983 |
| msong | list | arc_cpp_msong_holdout2_arc_kref100_dec_list.json | 234.5 | 889.5 | 14.0 | 1,138.1 | 2,818.1 | 765 / 1,928 |
| msong | graph | arc_cpp_msong_holdout2_arc_kref100_dec_graph.json | 234.5 | 0.0 | 14.0 | 248.5 | 1,928.5 | 765 / 781 |
| dbpedia | compact | arc_cpp_dbpedia_holdout_arc_kref100_dec.json | 234.5 | 232.3 | 14.0 | 480.8 | 6,624.8 | 770 / 1,024 |
| dbpedia | list | arc_cpp_dbpedia_holdout_arc_kref100_dec_list.json | 234.5 | 988.3 | 14.0 | 1,236.9 | 7,380.9 | 770 / 2,036 |
| dbpedia | graph | arc_cpp_dbpedia_holdout_arc_kref100_dec_graph.json | 234.5 | 0.0 | 14.0 | 248.5 | 6,392.5 | 770 / 792 |
| sift10m | compact | arc_cpp_sift10m_arc_kref100_dec.json | 234.5 | 222.2 | 14.0 | 470.8 | 982.8 | 755 / 987 |
| sift | compact k_max 500 | arc_cpp_sift_arc_kref100_dec.json (p25) | 238.5 | 215.5 | 14.0 | 468.0 | 980.0 | - |
| gist | compact k_max 500 | arc_cpp_gist_arc_kref100_dec.json (p4m2) | 238.5 | 153.9 | 14.0 | 406.4 | 4,246.4 | - |
| msmarco | compact k_max 500 | arc_cpp_msmarco_holdout_arc_kref100_dec.json (p25) | 238.5 | 231.4 | 14.0 | 483.9 | 4,579.9 | - |
| sift | compact k_max 500 | arc_build_arc_kref100_dec.json (mem500) | 238.5 | 215.5 | 14.0 | 468.0 | 980.0 | - |
| sift | list k_max 500 | arc_build_arc_kref100_dec.json (mem500) | 238.5 | 935.0 | 14.0 | 1,187.5 | 1,699.5 | - |
| sift | graph k_max 500 | arc_build_arc_kref100_dec.json (mem500) | 238.5 | 0.0 | 14.0 | 252.5 | 764.5 | - |
| gist | compact k_max 500 | arc_build_arc_kref100_dec.json (mem500) | 238.5 | 153.9 | 14.0 | 406.4 | 4,246.4 | - |
| gist | list k_max 500 | arc_build_arc_kref100_dec.json (mem500) | 238.5 | 697.5 | 14.0 | 950.0 | 4,790.0 | - |
| gist | graph k_max 500 | arc_build_arc_kref100_dec.json (mem500) | 238.5 | 0.0 | 14.0 | 252.5 | 4,092.5 | - |
| t2i | compact k_max 500 | arc_build_arc_kref100_dec.json (mem500) | 238.5 | 232.6 | 14.0 | 485.2 | 1,285.2 | - |
| t2i | list k_max 500 | arc_build_arc_kref100_dec.json (mem500) | 238.5 | 997.7 | 14.0 | 1,250.2 | 2,050.2 | - |
| t2i | graph k_max 500 | arc_build_arc_kref100_dec.json (mem500) | 238.5 | 0.0 | 14.0 | 252.5 | 1,052.5 | - |
| msmarco | compact k_max 500 | arc_build_arc_kref100_dec.json (mem500) | 238.5 | 231.4 | 14.0 | 483.9 | 4,579.9 | - |
| msmarco | list k_max 500 | arc_build_arc_kref100_dec.json (mem500) | 238.5 | 979.9 | 14.0 | 1,232.4 | 5,328.4 | - |
| msmarco | graph k_max 500 | arc_build_arc_kref100_dec.json (mem500) | 238.5 | 0.0 | 14.0 | 252.5 | 4,348.5 | - |
| msong | compact k_max 500 | arc_build_arc_kref100_dec.json (mem500) | 238.5 | 201.3 | 14.0 | 453.8 | 2,133.8 | - |
| msong | list k_max 500 | arc_build_arc_kref100_dec.json (mem500) | 238.5 | 889.5 | 14.0 | 1,142.1 | 2,822.1 | - |
| msong | graph k_max 500 | arc_build_arc_kref100_dec.json (mem500) | 238.5 | 0.0 | 14.0 | 252.5 | 1,932.5 | - |
| dbpedia | compact k_max 500 | arc_build_arc_kref100_dec.json (mem500) | 238.5 | 232.3 | 14.0 | 484.8 | 6,628.8 | - |
| dbpedia | list k_max 500 | arc_build_arc_kref100_dec.json (mem500) | 238.5 | 988.3 | 14.0 | 1,240.9 | 7,384.9 | - |
| dbpedia | graph k_max 500 | arc_build_arc_kref100_dec.json (mem500) | 238.5 | 0.0 | 14.0 | 252.5 | 6,396.5 | - |

The arc's RSS is not a structure measure: after the graph load it exceeds the index file by about 530 B/pt on every 1M set, independent of d (driver-side data next to the index, not decomposed here); it is listed so that nobody mistakes the arc's process size for its structure bytes.

## k_max = K = 500 measured without timing (jobs mem500_<set>, `rankdomain/jobs/mem500.sh`)

Arc: the k_max 500 index (code c2m48k500, 82 B row) built or loaded by a build-only run of `arc_search`; block = size of the saved index / n minus 4d, lists = size of the list files (.i32 + .off) / n (`list_bytes.txt`; the number `arc_search` reports as `pd_B_pt`), plus the first seven radii (size of the file `lowk_c2m48k500.bin` / n that `arc_search --lowk` loads; 14 B added here where the job had no such file). Rows 'k_max 500 ... (mem500)' in the table above. HRNN: `hrnn_search --max_k_serve 500` on the K = 500 index; the line `[mem]` of its log gives the bytes of the level-0 array after compaction, of the k-distance matrix and of the RkNN graph CSR (entries and offsets), so (a) holds no formula term on these sets (`hrnn_a_source` = 'measured (served arrays incl. RkNN graph)'). The links of HRNN's upper levels are printed too and are not counted in (a) (the arc's file size counts its own). RSS = resident memory after loading and compaction minus 4d (information).

| set | arc tiers measured | HRNN level 0 + k-distances - 4d | RkNN graph CSR | (a) measured | (a) formula | upper-level links (not in (a)) | RSS - 4d | file - 4d |
|---|---|---|---|---|---|---|---|---|
| sift | compact, list, graph | 2,140.00 | 2,007.94 | 4,147.94 | 4,148 | 4.57 | 4,259 | 6,161 |
| gist | compact, list, graph | 2,140.00 | 2,007.99 | 4,147.99 | 4,148 | 4.57 | 4,260 | 6,161 |
| t2i | compact, list, graph | 2,140.00 | 2,007.49 | 4,147.49 | 4,148 | 4.56 | 4,257 | 6,160 |
| msmarco | compact, list, graph | 2,140.00 | 2,007.91 | 4,147.91 | 4,148 | 4.56 | 4,258 | 6,160 |
| msong | compact, list, graph | 2,140.00 | 2,007.95 | 4,147.95 | 4,148 | 4.57 | 4,258 | 6,161 |
| dbpedia | compact, list, graph | 2,140.00 | 2,007.63 | 4,147.63 | 4,148 | 4.57 | 4,263 | 6,160 |

## Ratio arc / HRNN, (a) full served

| set | tier | K = 50 | K = 100 | K = 256 | K = 500 |
|---|---|---|---|---|---|
| sift | compact | 0.847 | 0.489 | 0.211 | 0.113 |
| sift | list | 2.160 | 1.248 | 0.539 | 0.286 |
| sift | graph | 0.454 | 0.262 | 0.113 | 0.061 |
| gist | compact | 0.734 | 0.424 | 0.183 | 0.098 |
| gist | list | 1.726 | 0.998 | 0.431 | 0.229 |
| gist | graph | 0.454 | 0.262 | 0.113 | 0.061 |
| t2i | compact | 0.878 | 0.508 | 0.219 | 0.117 |
| t2i | list | 2.274 | 1.315 | 0.568 | 0.301 |
| t2i | graph | 0.453 | 0.262 | 0.113 | 0.061 |
| msmarco | compact | 0.876 | 0.506 | 0.219 | 0.117 |
| msmarco | list | 2.242 | 1.296 | 0.559 | 0.297 |
| msmarco | graph | 0.454 | 0.262 | 0.113 | 0.061 |
| msong | compact | 0.821 | 0.474 | 0.205 | 0.109 |
| msong | list | 2.077 | 1.200 | 0.518 | 0.275 |
| msong | graph | 0.453 | 0.262 | 0.113 | 0.061 |
| dbpedia | compact | 0.877 | 0.507 | 0.219 | 0.117 |
| dbpedia | list | 2.257 | 1.305 | 0.563 | 0.299 |
| dbpedia | graph | 0.453 | 0.262 | 0.113 | 0.061 |
| sift10m | compact | 0.859 | 0.497 | 0.214 | 0.077 |

## Ratio arc / HRNN, (b) Table 5 convention

| set | tier | K = 50 | K = 100 | K = 256 | K = 500 |
|---|---|---|---|---|---|
| sift | compact | 1.365 | 0.859 | 0.399 | 0.219 |
| sift | list | 3.481 | 2.192 | 1.017 | 0.555 |
| sift | graph | 0.731 | 0.460 | 0.214 | 0.118 |
| gist | compact | 1.184 | 0.745 | 0.346 | 0.190 |
| gist | list | 2.782 | 1.752 | 0.813 | 0.444 |
| gist | graph | 0.731 | 0.460 | 0.214 | 0.118 |
| t2i | compact | 1.415 | 0.891 | 0.413 | 0.227 |
| t2i | list | 3.665 | 2.308 | 1.071 | 0.584 |
| t2i | graph | 0.731 | 0.460 | 0.214 | 0.118 |
| msmarco | compact | 1.411 | 0.889 | 0.412 | 0.226 |
| msmarco | list | 3.613 | 2.275 | 1.055 | 0.576 |
| msmarco | graph | 0.731 | 0.460 | 0.214 | 0.118 |
| msong | compact | 1.323 | 0.833 | 0.386 | 0.212 |
| msong | list | 3.347 | 2.108 | 0.978 | 0.534 |
| msong | graph | 0.731 | 0.460 | 0.214 | 0.118 |
| dbpedia | compact | 1.414 | 0.890 | 0.413 | 0.227 |
| dbpedia | list | 3.638 | 2.290 | 1.063 | 0.580 |
| dbpedia | graph | 0.731 | 0.460 | 0.214 | 0.118 |
| sift10m | compact | 1.385 | 0.872 | 0.404 | 0.222 |

## Ratio arc / HRNN, (c) total footprint incl. vectors, HRNN under (a)

| set | tier | K = 50 | K = 100 | K = 256 | K = 500 |
|---|---|---|---|---|---|
| sift | compact | 0.921 | 0.669 | 0.360 | 0.210 |
| sift | list | 1.600 | 1.161 | 0.626 | 0.365 |
| sift | graph | 0.717 | 0.521 | 0.281 | 0.164 |
| gist | compact | 0.967 | 0.886 | 0.703 | 0.532 |
| gist | list | 1.091 | 1.000 | 0.793 | 0.600 |
| gist | graph | 0.932 | 0.854 | 0.677 | 0.512 |
| t2i | compact | 0.950 | 0.733 | 0.428 | 0.260 |
| t2i | list | 1.518 | 1.171 | 0.683 | 0.414 |
| t2i | graph | 0.778 | 0.600 | 0.350 | 0.213 |
| msmarco | compact | 0.985 | 0.907 | 0.727 | 0.556 |
| msmarco | list | 1.147 | 1.056 | 0.846 | 0.646 |
| msmarco | graph | 0.936 | 0.861 | 0.690 | 0.527 |
| msong | compact | 0.956 | 0.810 | 0.549 | 0.366 |
| msong | list | 1.265 | 1.072 | 0.727 | 0.484 |
| msong | graph | 0.866 | 0.734 | 0.498 | 0.332 |
| dbpedia | compact | 0.990 | 0.934 | 0.794 | 0.644 |
| dbpedia | list | 1.103 | 1.041 | 0.885 | 0.718 |
| dbpedia | graph | 0.955 | 0.901 | 0.766 | 0.622 |
| sift10m | compact | 0.927 | 0.673 | 0.363 | 0.148 |

## Ratio arc / HRNN, (c) total footprint incl. vectors, HRNN under (b)

| set | tier | K = 50 | K = 100 | K = 256 | K = 500 |
|---|---|---|---|---|---|
| sift | compact | 1.146 | 0.928 | 0.582 | 0.370 |
| sift | list | 1.990 | 1.612 | 1.012 | 0.641 |
| sift | graph | 0.893 | 0.723 | 0.454 | 0.288 |
| gist | compact | 1.015 | 0.969 | 0.848 | 0.710 |
| gist | list | 1.145 | 1.093 | 0.956 | 0.801 |
| gist | graph | 0.978 | 0.933 | 0.817 | 0.684 |
| t2i | compact | 1.124 | 0.956 | 0.652 | 0.437 |
| t2i | list | 1.795 | 1.527 | 1.042 | 0.697 |
| t2i | graph | 0.920 | 0.782 | 0.534 | 0.358 |
| msmarco | compact | 1.032 | 0.987 | 0.870 | 0.734 |
| msmarco | list | 1.200 | 1.148 | 1.012 | 0.854 |
| msmarco | graph | 0.979 | 0.937 | 0.826 | 0.697 |
| msong | compact | 1.054 | 0.959 | 0.749 | 0.559 |
| msong | list | 1.395 | 1.269 | 0.991 | 0.739 |
| msong | graph | 0.955 | 0.869 | 0.678 | 0.506 |
| dbpedia | compact | 1.022 | 0.991 | 0.907 | 0.800 |
| dbpedia | list | 1.138 | 1.104 | 1.010 | 0.891 |
| dbpedia | graph | 0.986 | 0.956 | 0.875 | 0.772 |
| sift10m | compact | 1.153 | 0.934 | 0.586 | 0.372 |

## Ratio arc / HRNN timed RSS - 4d (served runs only; information, HRNN RSS includes driver buffers)

| set | tier | K | arc | HRNN RSS - 4d | ratio |
|---|---|---|---|---|---|
| sift | compact | 50 | 464.0 | 659 | 0.704 |
| sift | compact | 100 | 464.0 | 1,059 | 0.438 |
| sift | compact | 256 | 464.0 | 2,307 | 0.201 |
| sift | compact | 500 | 468.0 | 4,259 | 0.110 |
| sift | list | 50 | 1,183.5 | 659 | 1.796 |
| sift | list | 100 | 1,183.5 | 1,059 | 1.118 |
| sift | list | 256 | 1,183.5 | 2,307 | 0.513 |
| sift | list | 500 | 1,187.5 | 4,259 | 0.279 |
| sift | graph | 50 | 248.5 | 659 | 0.377 |
| sift | graph | 100 | 248.5 | 1,059 | 0.235 |
| sift | graph | 256 | 248.5 | 2,307 | 0.108 |
| sift | graph | 500 | 252.5 | 4,259 | 0.059 |
| gist | compact | 50 | 402.4 | 660 | 0.610 |
| gist | compact | 100 | 402.4 | 1,060 | 0.380 |
| gist | compact | 256 | 402.4 | 2,308 | 0.174 |
| gist | compact | 500 | 406.4 | 4,260 | 0.095 |
| gist | list | 50 | 946.0 | 660 | 1.433 |
| gist | list | 100 | 946.0 | 1,060 | 0.892 |
| gist | list | 256 | 946.0 | 2,308 | 0.410 |
| gist | list | 500 | 950.0 | 4,260 | 0.223 |
| gist | graph | 50 | 248.5 | 660 | 0.376 |
| gist | graph | 100 | 248.5 | 1,060 | 0.234 |
| gist | graph | 256 | 248.5 | 2,308 | 0.108 |
| gist | graph | 500 | 252.5 | 4,260 | 0.059 |
| t2i | compact | 50 | 481.2 | 657 | 0.732 |
| t2i | compact | 100 | 481.2 | 1,057 | 0.455 |
| t2i | compact | 256 | 481.2 | 2,305 | 0.209 |
| t2i | compact | 500 | 485.1 | 4,257 | 0.114 |
| t2i | list | 50 | 1,246.2 | 657 | 1.896 |
| t2i | list | 100 | 1,246.2 | 1,057 | 1.179 |
| t2i | list | 256 | 1,246.2 | 2,305 | 0.541 |
| t2i | list | 500 | 1,250.2 | 4,257 | 0.294 |
| t2i | graph | 50 | 248.5 | 657 | 0.378 |
| t2i | graph | 100 | 248.5 | 1,057 | 0.235 |
| t2i | graph | 256 | 248.5 | 2,305 | 0.108 |
| t2i | graph | 500 | 252.5 | 4,257 | 0.059 |
| msmarco | compact | 50 | 479.9 | 658 | 0.729 |
| msmarco | compact | 100 | 479.9 | 1,058 | 0.453 |
| msmarco | compact | 256 | 479.9 | 2,306 | 0.208 |
| msmarco | compact | 500 | 483.9 | 4,258 | 0.114 |
| msmarco | list | 50 | 1,228.4 | 658 | 1.866 |
| msmarco | list | 100 | 1,228.4 | 1,058 | 1.161 |
| msmarco | list | 256 | 1,228.4 | 2,306 | 0.533 |
| msmarco | list | 500 | 1,232.4 | 4,258 | 0.289 |
| msmarco | graph | 50 | 248.5 | 658 | 0.377 |
| msmarco | graph | 100 | 248.5 | 1,058 | 0.235 |
| msmarco | graph | 256 | 248.5 | 2,306 | 0.108 |
| msmarco | graph | 500 | 252.5 | 4,258 | 0.059 |
| msong | compact | 50 | 449.8 | 658 | 0.684 |
| msong | compact | 100 | 449.8 | 1,058 | 0.425 |
| msong | compact | 256 | 449.8 | 2,306 | 0.195 |
| msong | compact | 500 | 453.8 | 4,258 | 0.107 |
| msong | list | 50 | 1,138.1 | 658 | 1.730 |
| msong | list | 100 | 1,138.1 | 1,058 | 1.076 |
| msong | list | 256 | 1,138.1 | 2,306 | 0.494 |
| msong | list | 500 | 1,142.1 | 4,258 | 0.268 |
| msong | graph | 50 | 248.5 | 658 | 0.378 |
| msong | graph | 100 | 248.5 | 1,058 | 0.235 |
| msong | graph | 256 | 248.5 | 2,306 | 0.108 |
| msong | graph | 500 | 252.5 | 4,258 | 0.059 |
| dbpedia | compact | 50 | 480.8 | 663 | 0.725 |
| dbpedia | compact | 100 | 480.8 | 1,063 | 0.452 |
| dbpedia | compact | 256 | 480.8 | 2,311 | 0.208 |
| dbpedia | compact | 500 | 484.8 | 4,263 | 0.114 |
| dbpedia | list | 50 | 1,236.9 | 663 | 1.866 |
| dbpedia | list | 100 | 1,236.9 | 1,063 | 1.163 |
| dbpedia | list | 256 | 1,236.9 | 2,311 | 0.535 |
| dbpedia | list | 500 | 1,240.9 | 4,263 | 0.291 |
| dbpedia | graph | 50 | 248.5 | 663 | 0.375 |
| dbpedia | graph | 100 | 248.5 | 1,063 | 0.234 |
| dbpedia | graph | 256 | 248.5 | 2,311 | 0.108 |
| dbpedia | graph | 500 | 252.5 | 4,263 | 0.059 |
| sift10m | compact | 256 | 470.8 | 2,296 | 0.205 |
| sift10m | compact | 500 | 474.8 | 6,248 | 0.076 |

## Headline

- Compact tier / HRNN at K = 256, six 1M sets: (a) 0.183-0.219, (b) 0.346-0.413, (c) total under (a) 0.360-0.794, under (b) 0.582-0.907; SIFT-10M (a) 0.214, (b) 0.404, (c) 0.363 / 0.586.
- At K = 500: (a) 0.098-0.117, (b) 0.190-0.227, (c) 0.210-0.644 / 0.370-0.800; SIFT-10M (a) 0.077 (8 B RkNN entries), (b) 0.222.
- Row check (compact / (140 + 8K + 8) at K = 256: T2I 0.213, MSMARCO 0.212, SIFT 0.205, GIST 0.177, Msong 0.198, DBpedia 0.213): sift 0.211, gist 0.183, t2i 0.219, msmarco 0.219, msong 0.205, dbpedia 0.219.

## Arc at k_max = K, bytes per point beyond the vectors

Rows with `arc_source` = `format-derived (k_max = K index)` (K = 10, 50, 100): the arc index built for k_max = K, derived from the row format, not built or measured. Graph and lists as in the k_max 256 index; only the code row changes: k_max <= 64 = format 1 + class 1 + int16 offset 2 + (k_max - 8) head increments (6 B at k_max 10, 46 B at 50; the offset is taken relative to an absolute base, which a tail-less row has to carry: if it needs an int32 base, +2 B); k_max = 100: head 58 B as now plus a tail of the stored knots 62, 67, 72, 78, 85, 92 and the end knot 100 (7 knots: int32 + 6 uint8 = 10 B; taking instead the first grid knot >= 100, 101, gives the same count), row 70 B (78 B at k_max 256, 82 B at 500, both measured). arc(k_max) = arc(256) - 78 + row. HRNN columns: K = 10 from the k = 10 jobs (`hrnn_time_K10.log`, served), K = 50 / 100 as in the base rows. The K = 50 / 100 rows above (measured) are the k_max 256 index served at that k; the rows below are the smaller index.

| set | tier | K | arc code row B | arc B/pt | HRNN (a) | HRNN (b) | ratio (a) | ratio (b) |
|---|---|---|---|---|---|---|---|---|
| sift | compact | 10 | 6 | 392.03 | 227.9 | 180 | 1.720 | 2.178 |
| sift | compact | 50 | 46 | 432.03 | 548.0 | 340 | 0.788 | 1.271 |
| sift | compact | 100 | 70 | 456.03 | 948.0 | 540 | 0.481 | 0.845 |
| sift | list | 10 | 6 | 1,111.47 | 227.9 | 180 | 4.876 | 6.175 |
| sift | list | 50 | 46 | 1,151.47 | 548.0 | 340 | 2.101 | 3.387 |
| sift | list | 100 | 70 | 1,175.47 | 948.0 | 540 | 1.240 | 2.177 |
| sift | graph | 10 | 6 | 176.52 | 227.9 | 180 | 0.774 | 0.981 |
| sift | graph | 50 | 46 | 216.52 | 548.0 | 340 | 0.395 | 0.637 |
| sift | graph | 100 | 70 | 240.52 | 948.0 | 540 | 0.254 | 0.445 |
| gist | compact | 10 | 6 | 330.42 | 227.9 | 180 | 1.450 | 1.836 |
| gist | compact | 50 | 46 | 370.42 | 548.0 | 340 | 0.676 | 1.089 |
| gist | compact | 100 | 70 | 394.42 | 948.0 | 540 | 0.416 | 0.730 |
| gist | list | 10 | 6 | 873.99 | 227.9 | 180 | 3.834 | 4.855 |
| gist | list | 50 | 46 | 913.99 | 548.0 | 340 | 1.668 | 2.688 |
| gist | list | 100 | 70 | 937.99 | 948.0 | 540 | 0.989 | 1.737 |
| gist | graph | 10 | 6 | 176.52 | 227.9 | 180 | 0.774 | 0.981 |
| gist | graph | 50 | 46 | 216.52 | 548.0 | 340 | 0.395 | 0.637 |
| gist | graph | 100 | 70 | 240.52 | 948.0 | 540 | 0.254 | 0.445 |
| t2i | compact | 10 | 6 | 409.16 | 228.0 | 180 | 1.794 | 2.273 |
| t2i | compact | 50 | 46 | 449.16 | 548.0 | 340 | 0.820 | 1.321 |
| t2i | compact | 100 | 70 | 473.16 | 948.0 | 540 | 0.499 | 0.876 |
| t2i | list | 10 | 6 | 1,174.23 | 228.0 | 180 | 5.149 | 6.523 |
| t2i | list | 50 | 46 | 1,214.23 | 548.0 | 340 | 2.216 | 3.571 |
| t2i | list | 100 | 70 | 1,238.23 | 948.0 | 540 | 1.306 | 2.293 |
| t2i | graph | 10 | 6 | 176.52 | 228.0 | 180 | 0.774 | 0.981 |
| t2i | graph | 50 | 46 | 216.52 | 548.0 | 340 | 0.395 | 0.637 |
| t2i | graph | 100 | 70 | 240.52 | 948.0 | 540 | 0.254 | 0.445 |
| msmarco | compact | 10 | 6 | 407.87 | 228.0 | 180 | 1.789 | 2.266 |
| msmarco | compact | 50 | 46 | 447.87 | 548.0 | 340 | 0.817 | 1.317 |
| msmarco | compact | 100 | 70 | 471.87 | 948.0 | 540 | 0.498 | 0.874 |
| msmarco | list | 10 | 6 | 1,156.37 | 228.0 | 180 | 5.072 | 6.424 |
| msmarco | list | 50 | 46 | 1,196.37 | 548.0 | 340 | 2.183 | 3.519 |
| msmarco | list | 100 | 70 | 1,220.37 | 948.0 | 540 | 1.287 | 2.260 |
| msmarco | graph | 10 | 6 | 176.52 | 228.0 | 180 | 0.774 | 0.981 |
| msmarco | graph | 50 | 46 | 216.52 | 548.0 | 340 | 0.395 | 0.637 |
| msmarco | graph | 100 | 70 | 240.52 | 948.0 | 540 | 0.254 | 0.445 |
| msong | compact | 10 | 6 | 377.81 | 228.0 | 180 | 1.657 | 2.099 |
| msong | compact | 50 | 46 | 417.81 | 548.0 | 340 | 0.762 | 1.229 |
| msong | compact | 100 | 70 | 441.81 | 948.0 | 540 | 0.466 | 0.818 |
| msong | list | 10 | 6 | 1,066.06 | 228.0 | 180 | 4.675 | 5.923 |
| msong | list | 50 | 46 | 1,106.06 | 548.0 | 340 | 2.018 | 3.253 |
| msong | list | 100 | 70 | 1,130.06 | 948.0 | 540 | 1.192 | 2.093 |
| msong | graph | 10 | 6 | 176.52 | 228.0 | 180 | 0.774 | 0.981 |
| msong | graph | 50 | 46 | 216.52 | 548.0 | 340 | 0.395 | 0.637 |
| msong | graph | 100 | 70 | 240.52 | 948.0 | 540 | 0.254 | 0.445 |
| dbpedia | compact | 10 | 6 | 408.80 | 228.0 | 180 | 1.793 | 2.271 |
| dbpedia | compact | 50 | 46 | 448.80 | 548.0 | 340 | 0.819 | 1.320 |
| dbpedia | compact | 100 | 70 | 472.80 | 948.0 | 540 | 0.499 | 0.876 |
| dbpedia | list | 10 | 6 | 1,164.86 | 228.0 | 180 | 5.109 | 6.471 |
| dbpedia | list | 50 | 46 | 1,204.86 | 548.0 | 340 | 2.199 | 3.544 |
| dbpedia | list | 100 | 70 | 1,228.86 | 948.0 | 540 | 1.296 | 2.276 |
| dbpedia | graph | 10 | 6 | 176.52 | 228.0 | 180 | 0.774 | 0.981 |
| dbpedia | graph | 50 | 46 | 216.52 | 548.0 | 340 | 0.395 | 0.637 |
| dbpedia | graph | 100 | 70 | 240.52 | 948.0 | 540 | 0.254 | 0.445 |
| sift10m | compact | 10 | 6 | 398.75 | 228.0 | 180 | 1.749 | 2.215 |
| sift10m | compact | 50 | 46 | 438.75 | 548.0 | 340 | 0.801 | 1.290 |
| sift10m | compact | 100 | 70 | 462.75 | 948.0 | 540 | 0.488 | 0.857 |
