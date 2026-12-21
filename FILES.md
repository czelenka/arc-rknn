# Files of rankdomain/

Paths relative to `rankdomain/`.


## Library modules (imported by other scripts; not run directly)

| file | what it is | writes |
|---|---|---|
| `arcdata.py` | loader of base X, queries Q and radius column r_k in HRNN's row order; `arc_extra(r)` = the two extra arc coordinates (angle rule, env `THETA_MAX`, `THETA_C`) | - |
| `codec.py` | the knot codec (torch): `Codec`, `knot_grid`, `m_classes`, `lid_mle`, `rank_inflation`, `recall_precision` | - |
| `codepack.py` | builds `data/cache/code_<ds>.npz` (points c2a..c2m48k500, block rows P1/P2/U, heads, tails), numpy decoder `Code`, `base_table(ds)`; some strings are matched by other scripts and stay byte-stable | `data/cache/code_<ds>.npz` |
| `lowk.py` | the first seven radii r_1 .. r_7 stored outside the code row: seven uint16 per point on the head's lattice (offset below g_8, rounded up, 65535 = radius 0), 14 B per point; `export` (also `arc_export.py --lowk`), `check` on the six 1M sets | `out/lowk/store.{md,csv}`, `<arcin>/lowk_<code>.bin` |
| `bound.py` | Theorem 3' lower bound `lower_bound(mu, kmin, two_sided)` and `h_gamma` | stdout in `__main__` |
| `figstyle.py` | shared matplotlib style, `save(fig, name)` | `paper/fig/<name>.pdf` |
| `readout.py` | readers over raw job outputs `results/<job>_<set>/out` (Pareto, ms at target, memory accounting `acct`, `lid`); imported by `fig_*.py` | `out/ag7_lid.json` (cache) |

## Data preparation and export (run before a job; they write `data/`, not `out/`)

| file | what it is | writes |
|---|---|---|
| `a4_outdoc_prep.py` | MSMARCO analysis: queries from documents outside the base (tune / test halves, truth) | `data/hrnn/msmarco_holdout/*_od*` |
| `split_prep.py` | tune/test query halves, truth in HRNN `rknn_gt` format, K=257 tables, radius columns, kNN caches, pdc lists, checks; subcommands `queries table knncache truth check manifest pdc`; run as `python -I` | `data/hrnn/<set>/*`, `data/cache/rd_<set>_*` |
| `sixth_prep.py` | sixth set DBpedia 1M OpenAI as `dbpedia_holdout`; imports `split_prep` | `data/hrnn/dbpedia_holdout/*`, `data/cache/rd_dbpedia_holdout_*` |
| `big_prep.py` | SIFT-10M prep from BIGANN range reads (`sift10m`, `sift10m_s1m`); patches `codepack.py` source in memory (byte-stable lines) | `data/sift10m/*`, `data/hrnn/<key>/*`, `data/cache/rd_<key>_*` |
| `holdout_cols.py` | K=256 held-out table and radius columns for msong / msmarco / t2i held-out sets | `data/cache/rd_<base>_holdout_cols.npz` |
| `t2i_hrnn_prep.py` | T2I HRNN `.fbin` inputs and `rknn_gt`; the rng(1) draw is still re-derived in `arcdata.py` | `data/hrnn/t2i*/*` |
| `pd_lists.py` | power-distance edge lists (fixed width `pd<k>_P<P>` or CSR `pdc<k>_W<W>`) | `data/cache/rd_<ds>_pd*` |
| `edges_cap.py` | truncates a CSR edge file to the first W entries per row | `data/cache/rd_<ds>_pdc*_W<W>.*` |
| `arc_export.py` | writes the input files of the C++ driver `arc_search` (extra coordinates, columns, decoded code blocks, `meta.json`); called by `same_node_job.sh` | `<outdir>/extra_arc_*.bin`, `col_k*.bin`, `code_*` |
| `a13_nndescent.py` | CPU-only build: code and power-distance edges from the NN-descent lists stored in an HRNN index, CPU only; stages `extract radii code heldout edges sim` | `<out>/a13_<tag>_<stage>.json` |

## Method checks and simulator

| file | what it is | writes |
|---|---|---|
| `code_heldout.py` | the code alone, no search: held-out recall/precision of the code arms at nine k; has `--table`; its out-path literal is matched by other scripts (byte-stable) | `out/code_heldout_<ds>[_k48\ |
| `radius_models.py` | every constant-memory radius model on held-out recall/precision at k in {10,50,100,256}; `--merge` | `out/radius_models*.json` |
| `sim_graph.py` | simulator part 1: hnswlib graph on given build coordinates (arms `raw plain arc`), parsed links | `data/cache/sim_<ds>_<arm>_kref*_M*.npz` |
| `sim_search.py` | simulator part 2: arc_search policies in numba, ndc per phase; `--dp` readout, `--accept`, `--distcheck` | `<out>/topo_*.json`, `<out>/dp0.json`, `out/sim_<ds>_mix2.json` |
| `check_timing.py` | comparability checks T1-T11 of one job's timings (arc vs HRNN), exit 1 on FAIL; called at the end of `same_node_job.sh` | `check.txt` in the job dir |
| `lift_same_node.py` | Python same-node runner; the timed runs use `rskip/third_party/hrnn/src/arc_search.cpp` and `same_node_job.sh` | `$RC_RUN_DIR/out/lift_same_node_<ds>.json` |
| `ins_proto.py` | inserts, phase 1: `prep`/`build` the 90 % split (`uni`, `clu`) and its code, `run` update arms (lazy, oracle, buffer, Viterbi) on exact merged tables; env `INS_LOW` (`keep`, `store` with `INS_LOWT`, `INS_LOWS`), `INS_DS` (`sift`, `t2i`) | `data/cache/ins/<ds>_*_<split>.*`, `out/ins/p1_<tag>.json` |
| `ins_e2e.py` | inserts, phase 2: end-to-end batches (self-query, buffers, lists, graph) against a rebuild on the simulator grid | `out/ins/p2_<split>_<mode>.json` |
| `ins_export.py` | inserts, C++ side: `export` inputs of `rskip/third_party/hrnn/src/arc_insert.cpp` (and `order.bin` for `hrnn_dynamic_test --order`), `eval` its dumped states on the simulator grid | `data/cache/ins/cpp_[t2i_]<split>/`, `out/ins/p3_<split>_<state>.json` |
| `ins_readout.py` | insertion runs: insert time against HRNN's dynamic insert, query time after the inserts against the rebuild, gates | `results/ins_<set>/out/readout.md` |

## Job drivers

| file | what it is | writes |
|---|---|---|
| `same_node_job.sh` | same-node driver: HRNN builds, counting, selection of the cells with the fewest distance computations per k and recall target on the tuning queries, arc export and build, quiet-node gate, timed rounds, sentinel, `check_timing.py`; options in the header | `results/<job>/out/*` |
| `sim_job.sh` | simulator driver: per arm `sim_graph.py`, then `sim_search.py` tiers, then `--dp`; resumable per unit | `$SIM_OUT`, else `$RC_RUN_DIR/out`, else `out/` |
| `baselines_job.sh` | constant-memory baselines HNSW-SFT, HNSW-RDT, HAMG at k 10/100 with a 30-minute budget per cell | `results/p22_<set>/out/*` |
| `jobs/stage1_template.sh` | prints the upload and `rc run` launch lines of a first-batch (`s1_`) job | stdout |
| `jobs/select_cells.py` | HRNN cell selection (fewest distance computations per k and recall target on the tuning queries) from an `hrnn_search --count` csv; called by `same_node_job.sh` and `jobs/p010_hrnn_k256.sh` | `hrnn_cells_K<K>.txt` |
| `jobs/p010_hrnn_k256.sh` | HRNN K = 256 build and counting at k = 256 on SIFT | `out/p010/*` |
| `jobs/p05_radius_models.sh` | `radius_models.py` per set, then `--merge` | `out/radius_models*.json` |
| `jobs/sim_gpuhost.sh` | simulator runs on a GPU host (a subset first, then full arms) | `out/dp0/*` |
| `jobs/p09_smoke.sh` | smoke run: `same_node_job.sh` on the 200-query SIFT dir, then a one-thread byte comparison | job dir |
| `jobs/p09_smoke_prep.py` | writes `data/hrnn/sift-128-euclidean-smoke/`; also read by `jobs/p33_throughput.sh` with `SMOKE=1` | `data/hrnn/*-smoke/*` |
| `jobs/a14pk_local.sh` | ablation of the queue (pop) key through `sim_job.sh` on three sets | `out/a14pk/*` |
| `jobs/p22_template.sh` | launch lines for `baselines_job.sh` with per-set time and memory | stdout |
| `jobs/p22_subset.py` | first N queries of a query `.fbin` and the matching `rknn_gt` slice | job dir |
| `jobs/p22_cell.py` | parses one baseline search log into a row of `<method>_<ds>.csv` | job dir |
| `jobs/p23_sift10m.sh` | SIFT-10M: `ship`, `launch`, `run` (rebuild `base.fbin`, md5 check, `same_node_job.sh` with `ARCIN_FROM`) | `results/p23_sift10m*/out/*` |
| `jobs/p25_prep.py` | K = 512 exact tables and k = 500 truth for sift, msmarco, gist, with bitwise check against the k = 256 files | `data/cache/rd_<key>_knn512.npy` |
| `jobs/p25_heldout.py` | held-out check of the k_max 500 code by importing `code_heldout.py` with `KTAB=512` | `out/code_heldout_<ds>_k500.json` |
| `jobs/p25_k500.sh` | `ship` and `launch` lines for the k = 500 jobs (p25_*, p4m2_*) | stdout |
| `jobs/p27_variance.sh` | build-to-build variance: `same_node_job.sh` three times (SEED 1/2/3) | `results/p27_<set>/out/s<seed>` |
| `jobs/p33_throughput.sh` | multi-thread throughput: cells from `p33_table.py cells`, HRNN served K 256 vs arc compact tier, T in {1,8,16,32} | `results/p33_<set>/out/*` |
| `jobs/r2_cells.py` | writes `jobs/r2/<set>/` cell lists from `results/<job>/out`; `compare <new> <old>` gives anchor time ratios | `jobs/r2/<set>/*.txt` |
| `jobs/a13_sift.sh` | CPU-only compact tier from HRNN's NN-descent graph on SIFT (stages via `a13_nndescent.py`); sed-patches `codepack.py` (byte-stable line) | `results/a13_sift/out/*` |
| `jobs/a13_set.sh` | CPU-only build on further sets: `ship`, `launch`, `run <set>` for gist, t2i, msmarco, msong, dbpedia plus HRNN K 256/500 builds | `results/a13_<set>/out/*` |
| `jobs/n2c_cells.py` | cell lists of the decode cost-ratio jobs (first-batch timed compact cells of one job) | `jobs/n2c/*` |
| `jobs/n2c_decode.sh` | decode cost ratio: compact tier with the original and the table tail decode, HRNN in the same job (n2c2_*) | `results/n2c2_<set>/out/*` |
| `jobs/n2f_inventory.py` | inventory of table-decode timings per (set, k, target) before the re-time | stdout |
| `jobs/n2f_decode.sh` | table-decode re-time: one process per (method, cell), groups s1 / k500 / k65 (n2f_*) | `results/n2f_<set>/out/<group>/*` |
| `jobs/ins_prep.sh` | inserts, step 1 on a GPU node: splits, codes and `arc_insert` inputs of one set | `data/cache/ins/` |
| `jobs/ins_cluster.sh` | inserts, step 2 on one timing node: `arc_insert` and HRNN's dynamic insert on one thread, query cells of the post-insert indexes and the rebuild | `results/ins_<set>/out/*` |
| `jobs/n2f_cells.py` | cell lists, per-cell merge and k = 65 readout of the n2f jobs | job dir |
| `jobs/bf_job.sh` | brute-force RkNN baseline: linear scan with stored exact k-distances, six 1M sets on one node, single thread | `results/bf_scan/out/bf_scan.csv` |
| `jobs/bf_prep.py` | float32 columns r_k^2 (rounded up) of the exact k-distance table for `jobs/bf_scan.cpp` | job scratch |
| `jobs/bf_scan.cpp` | the scan (C++, compiled on the node by `jobs/bf_job.sh`; not a script, listed because it sits in `jobs/`) | appends to `bf_scan.csv` |
| `jobs/d12_launch.sh` | launch lines of the re-time with the table decode (lgf_*, p33f_*, p27f_*, a4odf_msmarco) with the original jobs' settings | stdout |
| `jobs/d12_smoke.sh` | smoke of the ARC_FT and LOCAL_CACHE options of `same_node_job.sh` and `jobs/p33_throughput.sh` on the SIFT smoke dir | `results/d12_smoke/out/*` |
| `jobs/m2a_lowk.sh` | search at k = 1, 2, 4 (k = 8 as anchor): `same_node_job.sh` in the settings of the s1 jobs with `ARC_FILTERS=col` (exact radii, blocks with the code rows), HRNN at K 10 / 100 / 256 with theta from 1 (m2a_*) | `results/m2a_<set>/out/*` |
| `jobs/m2b_lowk.sh` | Arc at k = 1, 2, 4 with the stored first radii (`LOWK=1`: `arc_export.py --lowk`, `arc_search --lowk`; code filter, table decode) against HRNN at K 10 / 50 / 100 / 256 / 500 with theta from 1, k = 8 and 10 as anchors, five Arc cells per k and target, patience 24 and 48 added (m2b_*) | `results/m2b_<set>/out/*` |
| `jobs/m1_upstream.sh` | HRNN's published code (upstream 7145a98 with our patches, overlay `rskip/third_party/hrnn_upstream/`) against the vendored code: both built on the node, every HRNN cell of `jobs/n2f/<set>/s1` timed with both in turn, two repetitions (m1_*) | `results/m1_<set>/out/*` |
| `jobs/m1c_cause.sh` | cause of the slower queries of HRNN's published code: `m1_upstream.sh` with four builds (a vendored, b upstream, c and d upstream without its deleted-flag tests, patched by `jobs/m1c_patch.py`) on every third cell of `jobs/n2f/<set>/s1` (m1c_*) | `results/m1c_<set>/out/*` |
| `jobs/m6_eqmem.sh` | HRNN at Arc's memory (K = 32; K = 50 and 100 with theta up to a cut) and at its published default K = 100, against Arc at k = 10, 32, 50, 100: `same_node_job.sh` in the settings of the s1 jobs with `HRNN_THETA_MIN=10` (theta below k counted) (m6_*) | `results/m6_<set>/out/*` |
| `jobs/a12f_theta.sh` | HRNN with thresholds theta just below k on a finer grid (0.6 to 0.9 of k), K = 256 and 500, k = 100, 256 (500 on sift, msmarco); HRNN only (a12f_*); the first check ran `same_node_job.sh` directly with env variables (a12_*) | `results/a12f_<set>/out/*` |
| `jobs/gc_grid.sh` | source jobs of the re-time with both tuning grids refined (HRNN theta in steps of about 1.2 and from k / 2 on, m in steps of at most 1.5, K = 50 / 100 / 256 / 500 on every set; Arc with five cells per target and a finer patience grid), `same_node_job.sh` in the settings of the s1 jobs (gc_*) | `results/gc_<set>/out/*` |
| `jobs/mem500_prep.py` | K = 512 exact tables of t2i, msong, dbpedia (math and block sizes of their K = 257 tables, bitwise check of columns 1..257), key hashes of `code_<key>.npz` around the `c2m48k500` pack, decode check of the packed rows | `data/cache/rd_<key>_knn512.npy` |
| `jobs/mem500.sh` | memory at k_max = K = 500 measured, one 1M set per job, no timing: build-only `arc_search` with the code `c2m48k500` (index bytes), sizes of the list files and of the stored first radii, HRNN's K = 500 index loaded with `--max_k_serve 500` (`[mem]` line of `hrnn_search`: level-0 array, k-distance matrix, RkNN graph; RSS); also prints the `ship` and `launch` lines (mem500_*) | `results/mem500_<set>/out/*`, read by `p4_memory.py` |

## Readouts and tables (read `results/` and `out/`, write `out/`)

| file | what it is | writes |
|---|---|---|
| `stage1_table.py` | core reader of one `same_node_job.sh` output dir: builds, memory, speed per k/target/k_ref vs HRNN, precision, cell selection, `--tier compact\ | list\ |
| `p22_table.py` | baselines HNSW-SFT, HNSW-RDT, HAMG vs the compact tier | `out/p22_table.*` |
| `p27_table.py` | build-to-build variance, `sift` or `gist` | `out/p27_<set>.md` |
| `p33_table.py` | multi-thread throughput readout; mode `cells` writes the cell lists on the node | `out/p33_throughput*.{md,csv}` |
| `p4_memory.py` | arc tier bytes vs HRNN at K 50-500 under three conventions; also a module | `out/p4_memory.*` |
| `p4_frontier.py` | memory-latency frontier against HRNN's fastest K | `out/p4_frontier.*` |
| `p4_bootstrap.py` | paired bootstrap over test queries per cell | `out/p4_bootstrap.*` |
| `p4_code_arms.py` | served code vs one-sided tail and uint16 head; subcommands `encode heldout table` | `out/p4_code_arms.*`, `data/cache/p4arm_<set>.npz` |
| `n2_kprofile.py` | speed ratio HRNN/arc against k with bootstrap intervals; the figure also draws the `--fast_tail` re-time (`out/n2c_table.csv`) and MSMARCO with out-of-document queries (`out/a4od_table.csv`); `--fig` redraws from the csv | `out/n2_kprofile.*`, `paper/fig/n2_ratio_k.pdf` |
| `use_counts.py` | reverse-neighbour counts of the test queries at k in {10,50,100,256} | `out/use_counts_<set>.json`, `out/use_counts.md` |
| `build_cost.py` | build-cost table from existing logs, no compute; reads logs under `out/build_cost_src/`; line 8 holds an absolute path | `out/build_cost.*` |
| `a4_concentration.py` | MSMARCO mechanism: where the members of RkNN_k(q) sit relative to the query's nearest base point | `out/a4_concentration.*` |
| `a4_siblings.py` | MSMARCO causal check: the concentration statistics with the sibling segments removed | `out/a4_siblings.*` |
| `a4_table.py` | MSMARCO readout: per-phase work of both methods at the fastest MSMARCO cells | `out/a4_table.*` |
| `a4od_code.py` | MSMARCO: the code alone on the out-of-document MSMARCO queries | `out/a4od_code_arms.*` |
| `f1_cells.py` | macro recall, precision and F1 of a timed cell from its per-query records; imported by `n2_kprofile.py` | - |
| `n2f_table.py` | per-job readout of the n2f re-time: anchors, ft = code, ns per evaluation, ratios | `out/n2f_tab/<job>.*`, `out/n2f_table.*` |
| `n2f_bootstrap.py` | paired-bootstrap intervals of the n2f cells against both HRNN references | `out/n2f_bootstrap.*`, `out/n2f_boot/*` |
| `n2f_summary.py` | consolidated speed summary; Table 5 of the paper and Table 2 of the supplement | `out/n2f_summary.*`, `paper/tab/{speed,k500}.tex` |
| `tab_memory.py` | paper table: structure bytes per point and total footprint | `paper/tab/memory.tex` |
| `w19_onecfg.py` | readout: one ARC configuration per recall target for all tuned k, distance computations against tuning per k (Section 5.4) | `out/w19/onecfg.*` |
| `jobs/w19_cells.py` | cell lists of the timed run with one ARC configuration per recall target: per tuned k and target the one-configuration cell, ARC's per-k cell and HRNN's fastest cell, for `jobs/n2f_decode.sh` | `jobs/w19/o_<set>/` |
| `jobs/w19_launch.sh` | launch lines of the jobs `w19o_<set>` (print / submit) | cluster jobs |
| `w19_timed.py` | readout of the jobs `w19o_<set>`: ARC with one configuration per recall target against ARC tuned per k and HRNN's fastest index, time, recall on the test queries, fixed-cell bootstrap intervals; `--job set=job --name out` reads a rerun | `out/w19/onecfg_timed*.*` |
| `tab_msmarco.py` | paper table: MSMARCO mechanism and speed | `paper/tab/msmarco.tex` |
| `tab_build.py` | build cost table; not included in the paper (ranges in Section 5.8) | `paper/tab/build.tex` |
| `tab_throughput.py` | multi-thread throughput table; not included in the paper (range in Section 5.8) | `paper/tab/throughput.tex` |
| `tab_appendix.py` | supplement Tables 1 and 3, and two tables not in the paper (constant-memory baselines, decode cost) | `paper/tab/a*.tex` |
| `tab_supp_lowk.py` | table of the additional results: Arc with the stored first radii against HRNN's fastest index at k = 1, 2, 4, per set, both recall conventions, precision range (from `out/m2b/cells.csv`) | `paper/tab/supp_lowk.tex` |
| `tab_supp_grids.py` | table of the additional results: the comparison with both tuning grids refined against the paper's grids, per set (from `out/gc/cells.csv`) | `paper/tab/supp_grids.tex` |
| `tab_supp_del.py` | table of the additional results: deletions on SIFT, Arc and HRNN's batch, queries against a rebuild (parses `out/del/cluster_sift_lowk.md`) | `paper/tab/supp_del.tex` |
| `overall_table.py` | overall comparison of all methods (time and bytes per point, k 10 / 100, recall 0.95 / 0.99); paper Table 3 and the data of Figure 1 | `out/overall.csv`, `paper/tab/overall.tex` |
| `lowk_steps.py` | increments of ln r_k on the head's lattice for k = 1 .. 16 per set, next to the model 200 / k: share above one byte, median, entropy; whether seven uint16 hold r_1 .. r_7 (local, CPU) | `out/lowk/steps.{md,csv}` |
| `m2a_readout.py` | readout of the six jobs `m2a_<set>` (k = 1, 2, 4 with exact radii, k = 8 as anchor): targets reached, time against HRNN's fastest index over K 10 / 100 / 256, distance computations over the whole grid, recall in our and in HRNN's convention, anchor against k = 10 of `out/n2_kprofile_ft.csv` | `out/m2a/readout.md`, `out/m2a/cells.csv` |
| `m2b_readout.py` | readout of the jobs `m2b_<set>` (Arc with the stored first radii at k = 1, 2, 4; anchors k = 8, 10; HRNN at K 10 / 50 / 100 / 256 / 500): as `m2a_readout.py`, plus precision and the anchor against k = 10 of the paper's cells | `out/m2b/readout.md`, `out/m2b/cells.csv` |
| `gc_readout.py` | readout of the jobs `gc_<set>` (both tuning grids refined): ratio per k and target against the paper's cells (`out/n2_kprofile_ft.csv`), time factors of both methods, HRNN's count on the finer against the paper's grid, grid values of the fastest cells | `out/gc/readout.md`, `out/gc/cells.csv` |
| `a13_iters.py` | build from NN-descent lists with 20 iterations (jobs `a13_<set>_it20`) against 10 (`a13_<set>`), GIST and DBpedia: stage times, list recall, held-out precision and recall, edge recall, simulator counts | `out/a13_iters.md` |
| `m1_readout.py` | readout of the jobs `m1_<set>`: time ratio upstream / vendored HRNN per cell, spread between the two repetitions, answers identical or not | stdout (`results/m1_<set>/out/readout.md`) |
| `m1c_readout.py` | readout of the jobs `m1c_<set>`: time of the builds b, c, d against a per cell, extra time per scanned reverse-list entry | stdout (`results/m1c_<set>/out/readout.md`) |
| `a12_theta.py` | readout of the jobs `a12_<set>` (HRNN with theta from 10 at every k): fewest distance computations and fastest timed cell with theta >= k against theta < k, HRNN's fastest index over K with and without the cells below k | `out/a12_theta.md` |
| `m6_readout.py` | readout of the jobs `m6_<set>`: Arc against HRNN at K = 32, 50 and 100 with cut lists (forms at Arc's memory and of HRNN's Exp-5), K = 100 and 256, time and distance computations per k and target; theta below k | `out/m6/readout.md`, `out/m6/cells.csv` |
| `out/build_cost_src/gaps/msmarco_knncache.py` | local re-run of the untimed GPU-path stage "MSMARCO kNN cache" | logs under `out/build_cost_src/gaps/` |
| `out/build_cost_src/gaps/sift_table_K256.py` | local re-run of the SIFT K = 256 table stage | logs under `out/build_cost_src/gaps/` |

## Figures

| file | what it is | writes |
|---|---|---|
| `fig_bytes_kmax.py` | paper figure: structure bytes per point against k_max | `paper/fig/bytes_kmax.pdf` |
| `fig_code_k.py` | supplement Figure 1: held-out precision / recall of the code against k | `paper/fig/code_precision_k.pdf` |
| `fig_tiers.py` | paper figure: absolute ms against k of ARC-0 / ARC / ARC-512 and HRNN K = 256 at recall 0.95 / 0.99, table-decode tier jobs lgf_<set> (`out/stage2_lgf_*`); prints the win counts over 16 combinations | `paper/fig/tiers.pdf` |
| `fig_overall.py` | paper Figure 1 (teaser, SIFT) and the all-set version: query time against bytes per point for every method | `paper/fig/overall_{sift,all}.pdf` |
| `fig_toy.py` | paper Figure 2: toy example (k = 2) of RkNN as balls containing q, and the lift seen from q; prints the data of Examples 1 and 2 | `paper/fig/toy.pdf` |
| `fig_kcurve.py` | paper Figure 4: k-distance curve of one SIFT point with its decoded code and knots; relative decode error, point and 5-95 % band over 20,000 points (`data/cache/rd_sift_knn512.npy`, `code_sift.npz`) | `paper/fig/kcurve.pdf` |
| `fig_arc_hrnn.py` | paper Figures 5 and 6: ARC against HRNN in absolute ms, time against recall at k 10 / 100 / 256 (every timed configuration, Pareto fronts; n2f s1 jobs) and time against k at recall 0.95 / 0.99 (`out/n2f_bootstrap.csv`) | `paper/fig/tradeoff.pdf`, `paper/fig/vsk.pdf` |
| `tab_datasets.py` | paper Table 2: n, d, test queries, median LID class per set | `paper/tab/datasets.tex` |
| `a7_margin.py` | supplement Table 4: recall margin, cells whose 95 % recall interval (n2f_bootstrap resamples) reaches below the target, ARC and HRNN fast, n2f s1 jobs | `out/a7_margin.{csv,md}`, `paper/tab/a7_margin.tex` |

## Further scripts (described in their header)

- `a4_table_ft.py`
- `a4od_table.py`
- `del_export.py`
- `del_proto.py`
- `del_readout.py`
- `jobs/del_cluster.sh`
- `jobs/del_prep.sh`
- `jobs/lgfp_cells.py`
- `jobs/m1c_patch.py`
- `jobs/n2fp_cells.py`
- `jobs/nd_timed.sh`
- `jobs/w18_mech.sh`
- `jobs/w18_sim.sh`
- `jobs/w18t_cells.py`
- `jobs/w18t_launch.sh`
- `n2c_codeabl.py`
- `n2c_table.py`
- `nd_timed_readout.py`
- `tab5_stat.py`
- `w16_job.sh`
- `w16_lift_table.py`
- `w16_lowk.py`
- `w16_queue.sh`
- `w16_run.sh`
- `w16_truth.py`
- `w16_untuned.py`
- `w17_graph_radius.py`
- `w18_mechanism.py`
- `w18_sim_table.py`
- `w18t_table.py`
