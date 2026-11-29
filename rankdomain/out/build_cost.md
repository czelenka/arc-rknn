# Build cost (J2 P2.6)

Readout of existing logs by `rankdomain/build_cost.py` (no compute). Wall seconds per stage. Cluster stages ran on one node of 32 CPUs (AMD EPYC 7313), multi-threaded and unpinned, and are untimed in the protocol's sense (one run each). Local stages ran on the workstation (RTX 4090 GPU, Ryzen 7 5800X CPU), several of them while other agents shared the GPU. GPU and CPU numbers come from different hardware and are not comparable one to one. 'derived' = difference of two logged stamps. Stages the original logs left untimed (SIFT K = 256 table, MSMARCO kNN id cache and W 128 lists, the W 64 cuts) were re-run alone on the workstation on 2026-10-12 with outputs byte-equal to the shipped caches (`rankdomain/out/build_cost_src/gaps/`).

## Summary per set (shipped compact tier: c2m48 code, 78 B row; edges k_pd 100, W 64; arc graph k_ref 100)

| set | table | kNN id cache | code (encode + pack) | edges (W 128 lists + W 64 cut) | arc graph | arc total (GPU path) | not logged | HRNN K=256 | HRNN K=500 | total / HRNN 256 | total / HRNN 500 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| sift | 374 | 59 | 364 | 99 | 48 | 944 | - | 139* | 190* | 6.81 | 4.97 |
| gist | 3034 | 116 | 373 | 111 | 230 | 3864 | - | 623 | 703* | 6.21 | 5.5 |
| t2i | 524 | in table | 234 | 98 | 51 | 907 | - | 144 | 200 | 6.28 | 4.53 |
| msmarco | 1787 | 87 | 1514 | 38 | 140 | 3566 | - | 513 | 619* | 6.96 | 5.76 |
| msong | 906 | in table | 255 | 52 | 77 | 1289 | - | 212 | 280 | 6.09 | 4.6 |
| dbpedia | 2693 | in table | 292 | 92 | 234 | 3310 | - | 591 | 693 | 5.6 | 4.78 |

(*) HRNN time from another job on the same node type (no build in the protocol job, which loaded a prebuilt index): SIFT K=256 = job a13_sift (driver flags, 32 threads; job p010 measured 175.5 s), MSMARCO K=500 = job same_node_msmarco_holdout_c2m (node37). GIST K=500 and SIFT K=500: job a13_gist / a13_sift_hrnn (A13x) when fetched, else no build time anywhere.

CPU-only path (A13, SIFT, cluster node17): HRNN build K=256 + extract + code + edges + arc graph = 1004 s (the HRNN K=256 build alone 139 s), against HRNN K=256 139 s on the same node (ratio 7.2). Quality (review/K_stage2.md, A13): held-out recall 0.9997 / 0.9982 / 0.9972 vs 0.9998 / 0.9982 / 0.9967 (exact), precision 0.9970 / 0.9933 / 0.9942 vs 0.9971 / 0.9937 / 0.9952 at k = 10 / 100 / 256; edges entry recall 0.9993, precision 0.9995 against the exact lists; simulator distance computations NN-descent / exact 0.952-1.003.

- sift: with the K=512 table instead: 1156 s (that table is a K=512 rebuild, a superset of the K=256 table, so an upper bound).

## CPU-only path on one node (A13x)

Jobs `a13_<set>` (`rankdomain/jobs/a13_set.sh`): HRNN's NN-descent kNN graph (hrnn_build K_knng 256, driver flags) -> extract -> code (codepack CLI on the CPU: c2m48, P1, K_H 64, knot drop) -> edges (pd_lists.py, k_pd 100, W 64) -> arc graph (simulator build, k_ref 100, M 16, efC 200), and HRNN's own builds at K = 256 and 500, all in one job on one cluster node (32 CPUs, AMD EPYC 7313), no GPU, untimed in the protocol's sense (one run each). The first arc stage is the K = 256 build itself, so the arc total contains HRNN's K = 256 build. SIFT: arc stages from A13 (job a13_sift), HRNN K = 256 / 500 from job a13_sift_hrnn (another node of the same type; its K = 256 time shows the node-to-node spread). total / HRNN 256 divides by the arc job's own K = 256 build (same node); total / HRNN 500 by the K = 500 column. Wall seconds; '-' = job not fetched yet.

| set | kNN graph (HRNN K=256 build) | extract | code (encode + pack) | edges | arc graph | arc total (CPU) | HRNN K=256 | HRNN K=500 | total / HRNN 256 | total / HRNN 500 | nodes (arc / HRNN) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| sift | 139 | 46 | 715 (466 + 169) | 56 | 48 | 1004 | 143 | 190 | 7.24 | 5.29 | node17 / node42 |
| gist | 613 | 165 | 1026 (513 + 435) | 49 | 222 | 2075 | 613 | 703 | 3.38 | 2.95 | node10 / node10 |
| t2i | 147 | 96 | 745 (556 + 116) | 64 | 68 | 1120 | 147 | 206 | 7.61 | 5.44 | ? / ? |
| msmarco | 526 | 154 | 9126 (601 + 8430) | 59 | 108 | 9974 | 526 | 614 | 18.95 | 16.25 | node39 / node39 |
| msong | 217 | 113 | 694 (514 + 102) | 60 | 87 | 1171 | 217 | 285 | 5.40 | 4.12 | node40 / node40 |
| dbpedia | 601 | 229 | 958 (560 + 324) | 52 | 247 | 2088 | 601 | 700 | 3.47 | 2.98 | node41 / node41 |

Peak RSS of HRNN's builds (GiB, K = 256 / 500): sift 5.62 / 8.85; gist 11.74 / 15.02; t2i 6.11 / 9.36; msmarco 12.24 / 15.50; msong 7.78 / 10.95; dbpedia 15.59 / 18.83.

Quality of the CPU path (held-out test half, arc_search's membership test, micro averages; code from NN-descent (nd) vs code from the exact table (ex); edges entry recall / precision against the exact lists; simulator distance computations nd / ex over k in {10, 100, 256} x targets):

| set | queries | recall nd / ex k=10 | k=100 | k=256 | precision nd / ex k=10 | k=100 | k=256 | edges recall / precision | ndc nd / ex |
|---|---|---|---|---|---|---|---|---|---|
| sift | 5000 | 0.9997 / 0.9998 | 0.9982 / 0.9982 | 0.9972 / 0.9967 | 0.9970 / 0.9971 | 0.9933 / 0.9937 | 0.9942 / 0.9952 | 0.9993 / 0.9995 | 0.95-1.00 (12 cells) |
| gist | 1000 | 0.9998 / 0.9998 | 0.9990 / 0.9981 | 0.9989 / 0.9966 | 0.9909 / 0.9970 | 0.9736 / 0.9935 | 0.9621 / 0.9954 | 0.9644 / 0.9789 | 0.85-1.03 (12 cells) |
| t2i | 1000 | 1.0000 / 1.0000 | 0.9982 / 0.9983 | 0.9972 / 0.9968 | 0.9968 / 0.9981 | 0.9926 / 0.9934 | 0.9942 / 0.9951 | 0.9989 / 0.9992 | 0.77-1.01 (12 cells) |
| msmarco | 500 | 0.9953 / 0.9953 | 0.9982 / 0.9980 | 0.9977 / 0.9970 | 0.9984 / 0.9986 | 0.9930 / 0.9934 | 0.9912 / 0.9943 | 0.9988 / 0.9991 | 0.97-1.02 (12 cells) |
| msong | 1000 | 1.0000 / 1.0000 | 0.9983 / 0.9984 | 0.9970 / 0.9969 | 0.9960 / 0.9960 | 0.9932 / 0.9935 | 0.9947 / 0.9957 | 0.9991 / 0.9994 | 0.90-1.01 (12 cells) |
| dbpedia | 1000 | 0.9997 / 0.9997 | 0.9987 / 0.9984 | 0.9979 / 0.9967 | 0.9960 / 0.9975 | 0.9908 / 0.9932 | 0.9898 / 0.9951 | 0.9957 / 0.9966 | 0.72-1.32 (12 cells) |

## All stages

| set | stage | wall s | device | source | note |
|---|---|---|---|---|---|
| sift | HRNN build K=50 | not logged | cluster node, 32 CPUs (AMD EPYC 7313) | `results/s1_sift/out/exit_codes.txt` | not built in this job (prebuilt index loaded): not logged |
| sift | HRNN build K=100 | not logged | cluster node, 32 CPUs (AMD EPYC 7313) | `results/s1_sift/out/exit_codes.txt` | not built in this job (prebuilt index loaded): not logged |
| sift | HRNN build K=256 | not logged | cluster node, 32 CPUs (AMD EPYC 7313) | `results/s1_sift/out/exit_codes.txt` | not built in this job (prebuilt index loaded): not logged |
| sift | HRNN build K=500 | not logged | cluster node, 32 CPUs (AMD EPYC 7313) | `results/s1_sift/out/exit_codes.txt` | not built in this job (prebuilt index loaded): not logged |
| gist | HRNN build K=50 | 511 | cluster node, 32 CPUs (AMD EPYC 7313), node24 | `results/s1_gist/out/build_K50.time` | peak RSS 9.0 GiB |
| gist | HRNN build K=100 | 540 | cluster node, 32 CPUs (AMD EPYC 7313), node24 | `results/s1_gist/out/build_K100.time` | peak RSS 9.7 GiB |
| gist | HRNN build K=256 | 623 | cluster node, 32 CPUs (AMD EPYC 7313), node24 | `results/s1_gist/out/build_K256.time` | peak RSS 11.7 GiB |
| gist | HRNN build K=500 | not logged | cluster node, 32 CPUs (AMD EPYC 7313) | `results/s1_gist/out/exit_codes.txt` | not built in this job (prebuilt index loaded): not logged |
| t2i | HRNN build K=50 | 107 | cluster node, 32 CPUs (AMD EPYC 7313), node07 | `results/s1_t2i/out/build_K50.time` | peak RSS 3.4 GiB |
| t2i | HRNN build K=100 | 118 | cluster node, 32 CPUs (AMD EPYC 7313), node07 | `results/s1_t2i/out/build_K100.time` | peak RSS 4.1 GiB |
| t2i | HRNN build K=256 | 144 | cluster node, 32 CPUs (AMD EPYC 7313), node07 | `results/s1_t2i/out/build_K256.time` | peak RSS 6.1 GiB |
| t2i | HRNN build K=500 | 200 | cluster node, 32 CPUs (AMD EPYC 7313), node07 | `results/s1_t2i/out/build_K500.time` | peak RSS 9.4 GiB |
| msmarco | HRNN build K=50 | 396 | cluster node, 32 CPUs (AMD EPYC 7313), node03 | `results/s1_msmarco/out/build_K50.time` | peak RSS 9.4 GiB |
| msmarco | HRNN build K=100 | 430 | cluster node, 32 CPUs (AMD EPYC 7313), node03 | `results/s1_msmarco/out/build_K100.time` | peak RSS 10.2 GiB |
| msmarco | HRNN build K=256 | 513 | cluster node, 32 CPUs (AMD EPYC 7313), node03 | `results/s1_msmarco/out/build_K256.time` | peak RSS 12.2 GiB |
| msmarco | HRNN build K=500 | not logged | cluster node, 32 CPUs (AMD EPYC 7313) | `results/s1_msmarco/out/exit_codes.txt` | not built in this job (prebuilt index loaded): not logged |
| msong | HRNN build K=50 | 158 | cluster node, 32 CPUs (AMD EPYC 7313), node02 | `results/p21_msong/out/build_K50.time` | peak RSS 5.1 GiB |
| msong | HRNN build K=100 | 176 | cluster node, 32 CPUs (AMD EPYC 7313), node02 | `results/p21_msong/out/build_K100.time` | peak RSS 5.8 GiB |
| msong | HRNN build K=256 | 212 | cluster node, 32 CPUs (AMD EPYC 7313), node02 | `results/p21_msong/out/build_K256.time` | peak RSS 7.8 GiB |
| msong | HRNN build K=500 | 280 | cluster node, 32 CPUs (AMD EPYC 7313), node02 | `results/p21_msong/out/build_K500.time` | peak RSS 11.0 GiB |
| dbpedia | HRNN build K=50 | 481 | cluster node, 32 CPUs (AMD EPYC 7313), node43 | `results/p21_dbpedia/out/build_K50.time` | peak RSS 12.9 GiB |
| dbpedia | HRNN build K=100 | 516 | cluster node, 32 CPUs (AMD EPYC 7313), node43 | `results/p21_dbpedia/out/build_K100.time` | peak RSS 13.6 GiB |
| dbpedia | HRNN build K=256 | 591 | cluster node, 32 CPUs (AMD EPYC 7313), node43 | `results/p21_dbpedia/out/build_K256.time` | peak RSS 15.6 GiB |
| dbpedia | HRNN build K=500 | 693 | cluster node, 32 CPUs (AMD EPYC 7313), node43 | `results/p21_dbpedia/out/build_K500.time` | peak RSS 18.8 GiB |
| sift | HRNN build K=50 (other job) | 103 | cluster node, 32 CPUs (AMD EPYC 7313) | `results/hrnn_kcurve_50/out/build_K50.time` | job hrnn_kcurve_50 (C2 record); build flags not in out/ |
| sift | HRNN build K=100 (other job) | 114 | cluster node, 32 CPUs (AMD EPYC 7313) | `results/hrnn_kcurve_100/out/build_K100.time` | job hrnn_kcurve_100 (C2 record); build flags not in out/ |
| sift | HRNN build K=256 (other job) | 139 | cluster node, 32 CPUs (AMD EPYC 7313) | `results/a13_sift/out/build_K256.time` | job a13_sift (node17), driver flags, 32 threads |
| sift | HRNN build K=256 (other job) | 176 | cluster node, 32 CPUs (AMD EPYC 7313) | `results/p010_hrnn_k256/out/build_K256.time` | job p010 (node04); p010.env THREADS=16 |
| msmarco | HRNN build K=500 (other job) | 619 | cluster node, 32 CPUs (AMD EPYC 7313) | `results/same_node_msmarco_holdout_c2m/out/build_K500.time` | older same-node job (node37), same msmarco_holdout base |
| sift | arc graph (k_ref 100, M 16, efC 200) | 48 | cluster node, 32 CPUs (AMD EPYC 7313), node13 | `results/s1_sift/out/arc_build_arc_kref100_dec.json` |  |
| sift | arc_export (node) | 19 | cluster node, 32 CPUs (AMD EPYC 7313), node13 | `results/s1_sift/out/exit_codes.txt` | derived: arc_export.log has no time; end stamp minus previous step's end stamp |
| gist | arc graph (k_ref 100, M 16, efC 200) | 230 | cluster node, 32 CPUs (AMD EPYC 7313), node24 | `results/s1_gist/out/arc_build_arc_kref100_dec.json` |  |
| gist | arc_export (node) | 44 | cluster node, 32 CPUs (AMD EPYC 7313), node24 | `results/s1_gist/out/exit_codes.txt` | derived: arc_export.log has no time; end stamp minus previous step's end stamp |
| t2i | arc graph (k_ref 100, M 16, efC 200) | 51 | cluster node, 32 CPUs (AMD EPYC 7313), node07 | `results/s1_t2i/out/arc_build_arc_kref100_dec.json` |  |
| t2i | arc_export (node) | 33 | cluster node, 32 CPUs (AMD EPYC 7313), node07 | `results/s1_t2i/out/exit_codes.txt` | derived: arc_export.log has no time; end stamp minus previous step's end stamp |
| msmarco | arc graph (k_ref 100, M 16, efC 200) | 140 | cluster node, 32 CPUs (AMD EPYC 7313), node03 | `results/s1_msmarco/out/arc_build_arc_kref100_dec.json` |  |
| msmarco | arc_export (node) | 32 | cluster node, 32 CPUs (AMD EPYC 7313), node03 | `results/s1_msmarco/out/exit_codes.txt` | derived: arc_export.log has no time; end stamp minus previous step's end stamp |
| msong | arc graph (k_ref 100, M 16, efC 200) | 77 | cluster node, 32 CPUs (AMD EPYC 7313), node02 | `results/p21_msong/out/arc_build_arc_kref100_dec.json` |  |
| msong | arc_export (node) | 18 | cluster node, 32 CPUs (AMD EPYC 7313), node02 | `results/p21_msong/out/exit_codes.txt` | derived: arc_export.log has no time; end stamp minus previous step's end stamp |
| dbpedia | arc graph (k_ref 100, M 16, efC 200) | 234 | cluster node, 32 CPUs (AMD EPYC 7313), node43 | `results/p21_dbpedia/out/arc_build_arc_kref100_dec.json` |  |
| dbpedia | arc_export (node) | 20 | cluster node, 32 CPUs (AMD EPYC 7313), node43 | `results/p21_dbpedia/out/exit_codes.txt` | derived: arc_export.log has no time; end stamp minus previous step's end stamp |
| sift | exact kNN table | 374 | local RTX 4090 GPU | `rankdomain/out/build_cost_src/gaps/sift_table_K256.log` | K = 256 table (knn_graph_gpu, float64): re-run 2026-10-12 (AG-P26g), GPU alone, output byte-equal to sift_knn256_f64.npy (2026-09-08 build untimed) |
| gist | exact kNN table | 3034 | local RTX 4090 GPU | `rankdomain/out/pre_j2/tables_gist1m.log` | K = 400 table rd_gist_knn400.npy (codepack reads it), 2026-09-18 |
| t2i | exact kNN table | 524 | local RTX 4090 GPU | `data/hrnn/split_prep_table_t2i.log` | K = 257 + kNN id cache; restart after a killed first run (data/hrnn/split_prep_table.log, 1353 s lost at row 896064) |
| msmarco | exact kNN table | 1787 | local RTX 4090 GPU | `rankdomain/out/pre_j2/holdout_cols_msmarco.log` | K = 256 (knn_graph_gpu via codepack.base_table), 2026-09-23 |
| msong | exact kNN table | 906 | local RTX 4090 GPU | `data/hrnn/split_prep_table.log` | K = 257 + kNN id cache |
| dbpedia | exact kNN table | 2693 | local RTX 4090 GPU | `data/hrnn/dbpedia_holdout/table.log` | K = 257 float64 streamed + kNN id cache |
| sift | exact kNN table K=512 (P2.5 rebuild) | 587 | local RTX 4090 GPU | `rankdomain/jobs/p25_prep.log` | columns 1..256 bitwise equal to sift_knn256_f64.npy; GPU shared |
| msmarco | exact kNN table K=512 (P2.5 rebuild) | 8726 | local RTX 4090 GPU | `rankdomain/jobs/p25_prep.log` | columns 1..256 bitwise equal; GPU shared (AG-15 budget incident) |
| sift | kNN id cache (edges input) | 59 | local RTX 4090 GPU | `data/hrnn/split_prep_truth_b.log` | split_prep.py knncache |
| gist | kNN id cache (edges input) | 116 | local RTX 4090 GPU | `data/hrnn/split_prep_truth_b.log` | derived: cumulative counter minus the sift stamp |
| msmarco | kNN id cache (edges input) | 87 | local RTX 4090 GPU | `rankdomain/out/build_cost_src/gaps/msmarco_knncache.log` | policy_probe.py kNN block re-run 2026-10-12 (AG-P26g), GPU alone, load + GPU pass + writes; byte-equal to the shipped cache (2026-10-06 build untimed) |
| sift | code encode (c2m48) | 72 | local RTX 4090 GPU | `<AG-1 scratchpad>/ag1/pack48_sift.log` |  |
| sift | code pack (head, P1 constraint, rows) | 292 | local CPU (Ryzen 7 5800X) | `<AG-1 scratchpad>/ag1/pack48_sift.log` |  |
| gist | code encode (c2m48) | 115 | local RTX 4090 GPU | `<AG-1 scratchpad>/ag1/pack48_gist.log` |  |
| gist | code pack (head, P1 constraint, rows) | 258 | local CPU (Ryzen 7 5800X) | `<AG-1 scratchpad>/ag1/pack48_gist.log` |  |
| t2i | code encode (c2m48) | 71 | local RTX 4090 GPU | `<AG-1 scratchpad>/ag1/pack48_t2i_holdout2.log` |  |
| t2i | code pack (head, P1 constraint, rows) | 163 | local CPU (Ryzen 7 5800X) | `<AG-1 scratchpad>/ag1/pack48_t2i_holdout2.log` |  |
| msmarco | code encode (c2m48) | 67 | local RTX 4090 GPU | `<AG-1 scratchpad>/ag1/pack48_msmarco_holdout.log` |  |
| msmarco | code pack (head, P1 constraint, rows) | 1447 | local CPU (Ryzen 7 5800X) | `<AG-1 scratchpad>/ag1/pack48_msmarco_holdout.log` | P1 all-knot constraint 1263 s of it |
| msong | code encode (c2m48) | 67 | local RTX 4090 GPU | `<AG-1 scratchpad>/ag1/pack48_msong_holdout2.log` |  |
| msong | code pack (head, P1 constraint, rows) | 188 | local CPU (Ryzen 7 5800X) | `<AG-1 scratchpad>/ag1/pack48_msong_holdout2.log` |  |
| dbpedia | code encode (c2m48) | 96 | local RTX 4090 GPU | `<AG-1 scratchpad>/ag1/pack48_dbpedia_holdout.log` |  |
| dbpedia | code pack (head, P1 constraint, rows) | 196 | local CPU (Ryzen 7 5800X) | `<AG-1 scratchpad>/ag1/pack48_dbpedia_holdout.log` |  |
| sift | edges (k_pd 100, W 128 lists) | 97 | local CPU (Ryzen 7 5800X) | `data/hrnn/edges_cap_b.log` | pd_lists.py from rd_sift_knnI256 (process counter) |
| sift | edges cut to W 64 (edges_cap.py) | 1.6 | local CPU (Ryzen 7 5800X) | `rankdomain/out/build_cost_src/gaps/edges_cap_W64_sift.log` | re-run 2026-10-12 (AG-P26g), process wall, md5-equal to the shipped W 64 files (original lines carry no stamp) |
| gist | edges (k_pd 100, W 128 lists) | 110 | local CPU (Ryzen 7 5800X) | `data/hrnn/edges_cap_b.log` | pd_lists.py from rd_gist_knnI256 (process counter) |
| gist | edges cut to W 64 (edges_cap.py) | 1.3 | local CPU (Ryzen 7 5800X) | `rankdomain/out/build_cost_src/gaps/edges_cap_W64_gist.log` | re-run 2026-10-12 (AG-P26g), process wall, md5-equal to the shipped W 64 files (original lines carry no stamp) |
| t2i | edges (k_pd 100, W 128 lists) | 96 | local CPU (Ryzen 7 5800X) | `data/hrnn/split_prep_pdc_t2i.log` | derived: pdc100 stamp minus the pdc256 stamp of the same process |
| t2i | edges cut to W 64 (edges_cap.py) | 1.7 | local CPU (Ryzen 7 5800X) | `rankdomain/out/build_cost_src/gaps/edges_cap_W64_t2i_holdout2.log` | re-run 2026-10-12 (AG-P26g), process wall, md5-equal to the shipped W 64 files (original lines carry no stamp) |
| msmarco | edges (k_pd 100, W 128 lists) | 36 | local CPU (Ryzen 7 5800X) | `rankdomain/out/build_cost_src/gaps/msmarco_edges_W128.log` | pd_lists.py from rd_msmarco_holdout_knnI256 (process counter), re-run 2026-10-12 (AG-P26g), md5-equal to the shipped lists |
| msmarco | edges cut to W 64 (edges_cap.py) | 1.7 | local CPU (Ryzen 7 5800X) | `rankdomain/out/build_cost_src/gaps/edges_cap_W64_msmarco_holdout.log` | re-run 2026-10-12 (AG-P26g), process wall, md5-equal to the shipped W 64 files (original lines carry no stamp) |
| msong | edges (k_pd 100, W 128 lists) | 50 | local CPU (Ryzen 7 5800X) | `data/hrnn/split_prep_pdc_msong.log` | derived: pdc100 stamp minus the pdc256 stamp of the same process |
| msong | edges cut to W 64 (edges_cap.py) | 1.6 | local CPU (Ryzen 7 5800X) | `rankdomain/out/build_cost_src/gaps/edges_cap_W64_msong_holdout2.log` | re-run 2026-10-12 (AG-P26g), process wall, md5-equal to the shipped W 64 files (original lines carry no stamp) |
| dbpedia | edges (k_pd 100, W 128 lists) | 90 | local CPU (Ryzen 7 5800X) | `data/hrnn/dbpedia_holdout/pdc_cap.log` | derived: pdc100 stamp minus the pdc256 stamp of the same process |
| dbpedia | edges cut to W 64 (edges_cap.py) | 1.7 | local CPU (Ryzen 7 5800X) | `rankdomain/out/build_cost_src/gaps/edges_cap_W64_dbpedia_holdout.log` | re-run 2026-10-12 (AG-P26g), process wall, md5-equal to the shipped W 64 files (original lines carry no stamp) |
| sift10m | exact kNN table K=257 + kNN ids | 11162 | local RTX 4090 GPU | `data/sift10m/table_10m.log` | GPU shared with other agents for the first part (AG-9 20:30) |
| sift10m | table check (1,000 rows brute force) | 5.0 | local RTX 4090 GPU | `data/sift10m/checktable_10m.log` | check, not a build stage |
| sift10m | code (c2m48 encode + pack) | 2242 | local RTX 4090 GPU + local CPU (Ryzen 7 5800X) | `data/sift10m/code_10m.log` | encode 584 s (AG-9.md), pack phase 1037 s (log), rest load / check |
| sift10m | edges (k_pd 100, W 64) | 304 | local CPU (Ryzen 7 5800X) | `data/sift10m/edges_10m.log` | big_prep.py edges, bucketed sort |
| sift10m | arc_export (local) | 61 | local RTX 4090 GPU | `data/sift10m/export_10m.log` |  |
| sift10m | truth k 10/100/256 (both halves) | 34 | local RTX 4090 GPU | `data/sift10m/truth_10m.log` | evaluation input, not a build stage |
| sift10m | arc graph / HRNN build (cluster) | not logged | cluster node, 32 CPUs (AMD EPYC 7313) | `review/J2_progress.md (SIFT-10M submitted)` | not returned yet |
| sift (A13) | HRNN build K=256 (NN-descent graph) | 139 | cluster node, 32 CPUs (AMD EPYC 7313), node17 | `results/a13_sift/out/stage_build.time` | hrnn_build, driver flags |
| sift (A13) | extract kNN lists from hrnn index | 46 | cluster node, 32 CPUs (AMD EPYC 7313), node17 | `results/a13_sift/out/stage_extract.time` |  |
| sift (A13) | code from NN-descent lists (CPU) | 715 | cluster node, 32 CPUs (AMD EPYC 7313), node17 | `results/a13_sift/out/stage_code.time` | encode 466 s + pack 169 s (codepack_sift_nd.log) |
| sift (A13) | edges from NN-descent lists (CPU) | 56 | cluster node, 32 CPUs (AMD EPYC 7313), node17 | `results/a13_sift/out/stage_edges.time` | pd_lists wall 51.5 s inside (a13_sift_nd_edges.json) |
| sift (A13) | code from the exact table (CPU, comparison) | 788 | cluster node, 32 CPUs (AMD EPYC 7313), node17 | `results/a13_sift/out/stage_code_exact.time` | reproduces the shipped 78 B rows and integer arrays byte for byte; the float64 class centres differ (K_stage2 A13) |
| sift (A13) | arc graph (simulator build, k_ref 100, M 16) | 48 | cluster node, 32 CPUs (AMD EPYC 7313), node17 | `results/a13_sift/out/a13_sift_nd_sim.json` | units.sift_nd.graph_wall_s; sim_graph.py, 32 threads, 'built in 41s' in a13_sim_graph_sift_nd.log |
| sift (A13x) | HRNN build K=256 (same-node pair) | 143 | cluster node, 32 CPUs (AMD EPYC 7313), node42 | `results/a13_sift_hrnn/out/build_K256.time` |  |
| sift (A13x) | HRNN build K=500 (same-node pair) | 190 | cluster node, 32 CPUs (AMD EPYC 7313), node42 | `results/a13_sift_hrnn/out/build_K500.time` |  |
| gist (A13x) | HRNN build K=256 (NN-descent graph, arc path stage 1) | 613 | cluster node, 32 CPUs (AMD EPYC 7313), node10 | `results/a13_gist/out/build_K256.time` |  |
| gist (A13x) | extract kNN lists from hrnn index | 165 | cluster node, 32 CPUs (AMD EPYC 7313), node10 | `results/a13_gist/out/stage_extract.time` |  |
| gist (A13x) | code from NN-descent lists (CPU) | 1026 | cluster node, 32 CPUs (AMD EPYC 7313), node10 | `results/a13_gist/out/stage_code.time` |  |
| gist (A13x) | edges from NN-descent lists (CPU, k_pd 100, W 64) | 49 | cluster node, 32 CPUs (AMD EPYC 7313), node10 | `results/a13_gist/out/stage_edges.time` |  |
| gist (A13x) | arc graph (simulator build, k_ref 100, M 16, efC 200) | 222 | cluster node, 32 CPUs (AMD EPYC 7313), node10 | `results/a13_gist/out/a13_gist_nd_sim.json` |  |
| gist (A13x) | HRNN build K=500 (same-node pair) | 703 | cluster node, 32 CPUs (AMD EPYC 7313), node10 | `results/a13_gist/out/build_K500.time` |  |
| t2i (A13x) | HRNN build K=256 (NN-descent graph, arc path stage 1) | 147 | cluster node, 32 CPUs (AMD EPYC 7313), ? | `results/a13_t2i/out/build_K256.time` |  |
| t2i (A13x) | extract kNN lists from hrnn index | 96 | cluster node, 32 CPUs (AMD EPYC 7313), ? | `results/a13_t2i/out/stage_extract.time` |  |
| t2i (A13x) | code from NN-descent lists (CPU) | 745 | cluster node, 32 CPUs (AMD EPYC 7313), ? | `results/a13_t2i/out/stage_code.time` |  |
| t2i (A13x) | edges from NN-descent lists (CPU, k_pd 100, W 64) | 64 | cluster node, 32 CPUs (AMD EPYC 7313), ? | `results/a13_t2i/out/stage_edges.time` |  |
| t2i (A13x) | arc graph (simulator build, k_ref 100, M 16, efC 200) | 68 | cluster node, 32 CPUs (AMD EPYC 7313), ? | `results/a13_t2i/out/a13_t2i_holdout2_nd_sim.json` |  |
| t2i (A13x) | HRNN build K=500 (same-node pair) | 206 | cluster node, 32 CPUs (AMD EPYC 7313), ? | `results/a13_t2i/out/build_K500.time` |  |
| msmarco (A13x) | HRNN build K=256 (NN-descent graph, arc path stage 1) | 526 | cluster node, 32 CPUs (AMD EPYC 7313), node39 | `results/a13_msmarco/out/build_K256.time` |  |
| msmarco (A13x) | extract kNN lists from hrnn index | 154 | cluster node, 32 CPUs (AMD EPYC 7313), node39 | `results/a13_msmarco/out/stage_extract.time` |  |
| msmarco (A13x) | code from NN-descent lists (CPU) | 9126 | cluster node, 32 CPUs (AMD EPYC 7313), node39 | `results/a13_msmarco/out/stage_code.time` |  |
| msmarco (A13x) | edges from NN-descent lists (CPU, k_pd 100, W 64) | 60 | cluster node, 32 CPUs (AMD EPYC 7313), node39 | `results/a13_msmarco/out/stage_edges.time` |  |
| msmarco (A13x) | arc graph (simulator build, k_ref 100, M 16, efC 200) | 108 | cluster node, 32 CPUs (AMD EPYC 7313), node39 | `results/a13_msmarco/out/a13_msmarco_holdout_nd_sim.json` |  |
| msmarco (A13x) | HRNN build K=500 (same-node pair) | 614 | cluster node, 32 CPUs (AMD EPYC 7313), node39 | `results/a13_msmarco/out/build_K500.time` |  |
| msong (A13x) | HRNN build K=256 (NN-descent graph, arc path stage 1) | 217 | cluster node, 32 CPUs (AMD EPYC 7313), node40 | `results/a13_msong/out/build_K256.time` |  |
| msong (A13x) | extract kNN lists from hrnn index | 114 | cluster node, 32 CPUs (AMD EPYC 7313), node40 | `results/a13_msong/out/stage_extract.time` |  |
| msong (A13x) | code from NN-descent lists (CPU) | 694 | cluster node, 32 CPUs (AMD EPYC 7313), node40 | `results/a13_msong/out/stage_code.time` |  |
| msong (A13x) | edges from NN-descent lists (CPU, k_pd 100, W 64) | 60 | cluster node, 32 CPUs (AMD EPYC 7313), node40 | `results/a13_msong/out/stage_edges.time` |  |
| msong (A13x) | arc graph (simulator build, k_ref 100, M 16, efC 200) | 87 | cluster node, 32 CPUs (AMD EPYC 7313), node40 | `results/a13_msong/out/a13_msong_holdout2_nd_sim.json` |  |
| msong (A13x) | HRNN build K=500 (same-node pair) | 285 | cluster node, 32 CPUs (AMD EPYC 7313), node40 | `results/a13_msong/out/build_K500.time` |  |
| dbpedia (A13x) | HRNN build K=256 (NN-descent graph, arc path stage 1) | 601 | cluster node, 32 CPUs (AMD EPYC 7313), node41 | `results/a13_dbpedia/out/build_K256.time` |  |
| dbpedia (A13x) | extract kNN lists from hrnn index | 229 | cluster node, 32 CPUs (AMD EPYC 7313), node41 | `results/a13_dbpedia/out/stage_extract.time` |  |
| dbpedia (A13x) | code from NN-descent lists (CPU) | 958 | cluster node, 32 CPUs (AMD EPYC 7313), node41 | `results/a13_dbpedia/out/stage_code.time` |  |
| dbpedia (A13x) | edges from NN-descent lists (CPU, k_pd 100, W 64) | 52 | cluster node, 32 CPUs (AMD EPYC 7313), node41 | `results/a13_dbpedia/out/stage_edges.time` |  |
| dbpedia (A13x) | arc graph (simulator build, k_ref 100, M 16, efC 200) | 247 | cluster node, 32 CPUs (AMD EPYC 7313), node41 | `results/a13_dbpedia/out/a13_dbpedia_holdout_nd_sim.json` |  |
| dbpedia (A13x) | HRNN build K=500 (same-node pair) | 700 | cluster node, 32 CPUs (AMD EPYC 7313), node41 | `results/a13_dbpedia/out/build_K500.time` |  |

`<AG-1 scratchpad>` = rankdomain/out/build_cost_src/ag1 (session scratchpad, not in the repository).
