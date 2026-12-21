# Arc: reverse k-nearest-neighbour search for every k from one compact index

This repository holds the code, the job scripts, the stored results and the additional results of the paper

> Claudius Zelenka, Daniyal Kazempour, Peer Kröger. Arc: Reverse k-Nearest-Neighbour Search for Every k from One Compact
> Index. Submitted to PVLDB.

It contains our implementation of Arc and the scripts that build and run every baseline of the paper (HRNN, HAMG, HNSW-SFT,
HNSW-RDT, linear scan). It also contains the readout scripts behind every table and figure and the reduced results from
which the tables and figures are produced. `supplement/additional_results.pdf` holds the results that did not fit into the
paper.

## 1. Quick start

Setup on Linux, from the repository root:

```
python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt      # torch: pick the CUDA build
bash rskip/third_party/hrnn/fetch_hrnn.sh
cmake -S rskip/third_party/hrnn -B data/hrnn/build -DCMAKE_BUILD_TYPE=Release && cmake --build data/hrnn/build -j
```

`fetch_hrnn.sh` clones https://github.com/gegeji/hrnn at commit `464f2d3` and applies `rskip/third_party/hrnn/hrnn_arc.patch`
(section 2). The C++ build is needed only to run experiments.

Reproduce one table from the stored results:

```
python rankdomain/tab_memory.py        # reads rankdomain/out/p4_memory.csv, writes rankdomain/paper/tab/memory.tex (additional results, Table 2)
git diff rankdomain/paper/tab/memory.tex
```

An empty diff means that the table equals the one in the additional results. Section 4 lists the script of every table and figure.

## 2. Repository layout

All commands run from the repository root. The scripts refer to each other by path, so the layout must not change.

| path | content |
|---|---|
| `rankdomain/*.py` | the method in Python (code of the k-distance curve, edge lists, export of the index inputs, simulator), data preparation, readouts, table and figure scripts; one line per file in `FILES.md` |
| `rankdomain/same_node_job.sh`, `rankdomain/baselines_job.sh`, `rankdomain/jobs/` | job scripts of the experiments, and the lists of timed configurations (`jobs/n2f/`, `jobs/w18t/`, `jobs/w19/`, ...) |
| `rskip/third_party/hrnn/` | C++: our query, insertion and deletion drivers `src/arc_search.cpp`, `src/arc_insert.cpp` and `src/arc_delete.cpp`, the distance counter `include/ndc.h`, and the patch `hrnn_arc.patch` to the HRNN sources |
| `rskip/experiments/hrnn/` | build script and helpers of the C++ side |
| `rskip/src/rskip/` | data set loaders and the GPU k-NN routine used by the preparation scripts |
| `baseline/`, `obermeier2020/` | MRkNNCoP and the non-linear k-distance models, third-party code under its own licence, used for the comparison of radius models |
| `rankdomain/out/` | reduced results (csv, json, md) of all experiments |
| `rankdomain/paper/tab/`, `rankdomain/paper/fig/` | the tables and figures of the paper as the scripts wrote them |
| `supplement/additional_results.pdf` | additional results: accuracy of the code per k, radius models, memory per point, k = 500, build variance, recall margin, k = 1, 2, 4, finer tuning grids, deletions, MSMARCO per k, time against k |

The patch adds the build targets `arc_search`, `arc_insert` and `arc_delete`, a counting mode and grids of parameters to `hrnn_search`,
huge-page allocation for all indexes and one fix of the SIMD kernel choice that makes HRNN faster on T2I and Msong.
`rskip/third_party/hrnn/VENDORED.txt` describes every change.

Names in the code and their meaning in the paper:

| code | paper |
|---|---|
| tier `compact` (W = 64) | Arc-64, the default |
| tier `graph` | Arc-0, no stored edges |
| tier `list` | Arc-512 |
| arm `arc` / `plain` / `raw` | arc graph / graph with the plain lift / graph on the vectors alone |
| code `c2m48` (`:64:drop`, format `P1`) | the 78-byte code for k_max = 256 |
| code `c2m48k500` | the 82-byte code for k_max = 500 |
| `ft`, `--fast_tail 1` | decoding of the tail by table, as timed in the paper |
| `kref`, `KREF` | k_ref of the arc graph (100 in the paper) |
| `pdc<k>_W<W>` | lists of W stored edges per point by power distance at k_pd = k |
| HRNN "served" | HRNN loaded with `--max_k_serve K`, the memory accounting of the paper |
| HRNN reference `fast` | the fastest timed HRNN configuration at any index size K; used in the paper |
| HRNN reference `dp6` | the smallest served K >= 256 that reaches the target, else the plain K = 500 index |
| `s1` | the first batch of same-node jobs (`s1_<set>`, readouts `out/stage1_s1_*.csv`), and the group of the 16 combinations k in {10, 50, 100, 256} inside the jobs `n2f_<set>` (`n2f_<set>@s1`) |
| rows `(A13)`, `(A13x)` in `out/build_cost.*` | the build from HRNN's NN-descent graph on CPU only (`jobs/a13_sift.sh` on SIFT, `jobs/a13_set.sh` on the other sets) |
| "cell" | one configuration at one k and recall target |

Names of cluster nodes are replaced by `node01`, `node02`, ..., job ids by `JOBID`, and paths starting with
`/cluster/arc-rknn` stand for the repository on our cluster.

## 3. Requirements

- Linux, GCC 12, CMake >= 3.14, Boost (program_options), OpenMP, AVX2. The paper's times are single-threaded on a node with
  two AMD EPYC 7313 (32 cores). The jobs use all 32 cores for builds and for counting distance computations on the tuning
  queries, and up to 200 GB of memory (DBpedia).
- Python 3.12 with the packages of `requirements.txt`. The exact k-distance tables, the codes and the edge lists are
  computed on a GPU. `rankdomain/jobs/a13_set.sh` is a CPU-only path from HRNN's NN-descent graph.
- The job scripts read `SLURM_CPUS_PER_TASK` and `SLURM_JOB_ID` if set and write to `$RC_RUN_DIR/out` (default
  `rankdomain/out`). The command `rc run <host> --name <job> --time .. --cpus .. --mem .. --env K=V -- <command>` in the
  headers is our wrapper around `sbatch`. It runs `<command>` from the repository root with the given resources and
  environment and collects `$RC_RUN_DIR` as `results/<job>/`. Any scheduler, or a plain shell on a quiet machine, does the
  same.
- The job scripts compile on the node they run on through `rskip/experiments/hrnn/build_cluster.sh` (binaries are built
  with `-march=native`). On a machine with environment modules it loads those named in `ARC_MODULES` (default
  `gcc cmake boost`); otherwise it takes the tools from `PATH`.

## 4. Reproducing the tables and figures

The last column says what a script needs. "stored": the files of `rankdomain/out/` in this repository suffice. "raw": the
script also reads the per-query records of the jobs in `results/<job>/out/`, or files below `data/`, which are too large
for the repository (section 7). All scripts are in `rankdomain/`, all jobs in `rankdomain/jobs/` unless a path is given.
The launch scripts `d12_launch.sh`, `w18t_launch.sh` and `w19_launch.sh` print their job lines with `print` and submit
them with `submit`.

| item | jobs | readout | table / figure script | input |
|---|---|---|---|---|
| Table 1 (methods) | - | - | written by hand | - |
| Fig. 1, Table 3 (all methods, Section 6.2) | `n2f_decode.sh` (Arc, HRNN), `rankdomain/baselines_job.sh` (HAMG, HNSW-SFT, HNSW-RDT), `bf_job.sh` (linear scan) | `overall_table.py` -> `out/overall.csv` | `overall_table.py`, `fig_overall.py` | table: raw; figure: stored |
| Fig. 2 (example) | - | - | `fig_toy.py` | none |
| Fig. 3 (k-distance curve and code, Section 4.1) | - | - | `fig_kcurve.py` | raw (`data/cache`) |
| Table 2 (data sets) | - | - | `tab_datasets.py` | raw (`data/cache`) |
| Fig. 4 (memory, Section 6.3); additional results, Table 2 | `rankdomain/same_node_job.sh` (index sizes), `mem500.sh` (k_max = K = 500) | `p4_memory.py` -> `out/p4_memory.csv` | `fig_bytes_kmax.py`, `tab_memory.py` | stored |
| Table 4 (speed-up against HRNN, Section 6.4) | `n2f_decode.sh` with the configurations in `jobs/n2f/<set>/`, GIST also `jobs/n2fp/`; columns k = 1, 2, 4: `m2b_lowk.sh` | `n2f_table.py`, `n2f_bootstrap.py` -> `out/n2f_bootstrap.csv`; `m2b_readout.py` -> `out/m2b/cells.csv` | `n2f_summary.py` | stored |
| Fig. 5 (time against recall); additional results, Fig. 2 (time against k) | as Table 4 | - | `fig_arc_hrnn.py` | raw |
| Section 6.1, HRNN's current commit against the commit of the paper | `m1_upstream.sh`, `m1c_cause.sh` | `m1_readout.py`, `m1c_readout.py` | - | raw; needs the upstream overlay (below) |
| Section 6.4, one configuration per recall target; k not tuned | `w19_launch.sh`; `w18t_launch.sh` group `u` | `w19_onecfg.py`, `w19_timed.py`, `w18t_table.py` -> `out/w19/`, `out/w18t/` | - | stored outputs |
| Section 6.4, equal memory | `m6_eqmem.sh` | `m6_readout.py` -> `out/m6/` | - | stored outputs |
| Section 6.4, k = 1, 2, 4; additional results, Table 6 | `m2b_lowk.sh` (with the stored first radii, `lowk.py`); `m2a_lowk.sh` (with exact radii) | `m2b_readout.py` -> `out/m2b/`, `m2a_readout.py` -> `out/m2a/` | `tab_supp_lowk.py` | stored |
| Section 6.4, finer tuning grids; additional results, Table 7 | `gc_grid.sh`; thresholds just below k: `a12f_theta.sh` | `gc_readout.py` -> `out/gc/` | `tab_supp_grids.py` | stored |
| Section 6.5 (MSMARCO); additional results, Table 9 | `rankdomain/same_node_job.sh` with `QSUF=_od` after `a4_outdoc_prep.py` | `a4_concentration.py`, `a4_siblings.py`, `a4_table_ft.py`, `a4od_table.py` -> `out/a4*` | `tab_msmarco.py` | stored |
| Section 6.6 (precision) | - | `p4_code_arms.py`, `code_heldout.py` -> `out/p4_code_arms.csv`, `out/code_heldout_*` | - | stored outputs |
| Table 5 (ablation, Section 6.7) | `w18_sim.sh`, `rankdomain/w16_job.sh` (simulator), `w18t_launch.sh` groups `pk` and `m` (timed) | `w18_sim_table.py`, `w16_lift_table.py`, `w18_mechanism.py`, `w18t_table.py` -> `out/w18/`, `out/w16/`, `out/dp0/`, `out/w18t/` | written by hand from the readouts | stored outputs |
| Fig. 6 (tiers, Section 6.7) | `rankdomain/same_node_job.sh` with `TIER=compact,list,graph` (`d12_launch.sh`), GIST also `jobs/lgfp/` | `stage1_table.py --tier` -> `out/stage2_lgf*` | `fig_tiers.py` | stored |
| Section 6.8, throughput | `p33_throughput.sh` | `p33_table.py` -> `out/p33f_throughput.csv` | `tab_throughput.py` (table not in the paper) | stored |
| Section 6.8, insertions | `ins_prep.sh`, `ins_cluster.sh` (`arc_insert`, HRNN's `hrnn_dynamic_test`) | `ins_readout.py` -> `results/ins_<set>/out/readout.md` | - | raw |
| Section 6.8, deletions; additional results, Table 8 | `del_prep.sh`, `del_cluster.sh` (`arc_delete`; HRNN's batch deletion needs the upstream overlay, below) | `del_readout.py` -> `out/del/cluster_sift_lowk.md` | `tab_supp_del.py` | stored |
| Section 6.8, build | `a13_sift.sh`, `a13_set.sh` and the build logs of the jobs above; query times with the approximate graph as input: `nd_timed.sh` | `build_cost.py` -> `out/build_cost.csv`, `nd_timed_readout.py` -> `out/nd_timed/` | `tab_build.py` (table not in the paper) | stored |
| Additional results, Fig. 1 (code per k) | - | `p4_code_arms.py` | `fig_code_k.py` | stored |
| Additional results, Table 1 (radius models) | `p05_radius_models.sh` | `radius_models.py` -> `out/radius_models_*.json` | `tab_appendix.py` | raw (the script starts with the build variance) |
| Additional results, Table 3 (k = 500) | `p25_k500.sh`, `n2f_decode.sh` group `k500` | `n2f_bootstrap.py` | `n2f_summary.py` | stored |
| Additional results, Table 4 (build variance) | `p27_variance.sh` (launch lines in `d12_launch.sh`) | - | `tab_appendix.py` | raw |
| Additional results, Table 5 (recall margin) | as Table 4 of the paper | `a7_margin.py` -> `out/a7_margin.csv` | `a7_margin.py` | raw |

Timing rule. Every timed configuration of Arc and of HRNN is run three times, and the readouts take the fastest of the
three for both methods. With `HRNN_STAT=median` in the environment, the readouts take the median of HRNN's three passes
instead, which was the rule of an earlier state of the paper.

Upstream overlay. `m1_upstream.sh`, `m1c_cause.sh` and the HRNN part of `del_cluster.sh` build HRNN's current commit
`7145a98` together with the changes of our patch, from a source tree that holds upstream code and is therefore not part of
this repository (`rskip/third_party/hrnn/VENDORED.txt`, item 7). Their results are stored in `rankdomain/out/`. Everything
else builds from `fetch_hrnn.sh` at commit `464f2d3`.

Some scripts also write files that the paper does not use: `tab_appendix.py` writes `a3_baselines.tex` (radius models
with constant memory) and `a6_decode.tex` (decode cost), `tab_build.py` writes `build.tex`, `tab_throughput.py` writes
`throughput.tex`, `fig_overall.py` writes `overall_all.pdf` and `n2_kprofile.py` writes `n2_ratio_k.pdf`.

To check the scripts marked "stored", for example:

```
python rankdomain/n2f_summary.py       # writes rankdomain/paper/tab/speed.tex, k500.tex and rankdomain/out/n2f_summary.*
python rankdomain/fig_overall.py       # writes rankdomain/paper/fig/overall_sift.pdf, overall_all.pdf
git diff --stat
```

The tex and csv files must be unchanged. A PDF file stores its creation date, so it always shows as changed; compare it
by its text (`pdftotext`) or by eye.

## 5. Running an experiment for one data set

```
python -I rankdomain/split_prep.py queries|table|knncache|truth|check <set>     # queries, exact k-distance table, answers
python rankdomain/codepack.py <key> c2m48 --pack                                # code -> data/cache/code_<key>.npz
python rankdomain/code_heldout.py <key> --name=c2m48                            # precision / recall of the code alone
python rankdomain/pd_lists.py <key> 100 c512                                    # stored edges by power distance
python rankdomain/edges_cap.py data/cache/rd_<key>_pdc100_W512 64               # first 64 per point (Arc-64)
bash rankdomain/same_node_job.sh <key>                                          # HRNN and Arc on one node
python rankdomain/stage1_table.py --job <job>                                   # readout of results/<job>/out
```

`same_node_job.sh` builds HRNN at the given K and the arc graph (`arc_export.py` writes the inputs of `arc_search`). It
counts the distance computations of every configuration of both methods on the tuning queries and selects per k and recall
target the configurations with the fewest. It then waits for a quiet node and times them single-threaded on the test
queries, and `check_timing.py` checks that both methods ran under the same conditions. Its header lists every setting. The
defaults of some settings differ from the paper. The settings of each run of the paper are in the launch scripts of
section 4 and in `rankdomain/jobs/<group>/<set>/*.env`.

`rankdomain/sim_job.sh` runs the same query in a Python simulator (`sim_graph.py`, `sim_search.py`) that counts distance
computations without timing. The ablations use it.

## 6. Data sets

All files go below `data/`, which is not part of the repository. The preparation scripts write HRNN's input format to
`data/hrnn/<key>/` (base vectors, tuning and test queries, exact answers per k) and tables to `data/cache/`.

| set | key | source file | preparation |
|---|---|---|---|
| SIFT | `sift-128-euclidean` (`sift`) | `data/modern/sift-128-euclidean.hdf5` (ann-benchmarks) | `split_prep.py` |
| GIST | `gist-960-euclidean` (`gist`) | `data/modern/gist-960-euclidean.hdf5` (ann-benchmarks); tuning queries from `data/gist_learn/gist/gist_learn.fvecs` (TEXMEX `gist.tar.gz`) | `split_prep.py` |
| T2I | `t2i_holdout2` | `data/t2i/base.1M.fbin` (Yandex Text-to-Image, big-ann-benchmarks), normalised | `split_prep.py` |
| Msong | `msong_holdout2` | `data/msong/millionSong.hdf5` (nns_benchmark) | `split_prep.py` |
| MSMARCO | `msmarco_holdout` | `data/msmarco/msmarco_v2.1_doc_segmented_00.npy` (MS MARCO v2.1 segmented documents, Cohere embed-english-v3), first 10^6 rows | `split_prep.py`; queries from documents outside the data: `a4_outdoc_prep.py` |
| DBpedia | `dbpedia_holdout` | `dbpedia_openai_1M.tgz`, downloaded by the script | `sixth_prep.py` |
| SIFT-10M | `sift10m` | first 10^7 rows of BIGANN `base.1B.u8bin`, read by HTTP range requests | `big_prep.py` |

The loaders are in `rskip/src/rskip/data.py`, which gives the exact location of each source file. The held-out queries are
drawn with fixed seeds, so the splits are reproduced exactly. `split_prep.py check` verifies the written files.

## 7. Stored results

`rankdomain/out/` holds the reduced results. These are, per job, the readout of `stage1_table.py` (`stage1_*`, `stage2_*`:
time, recall, precision, distance computations and memory per k, target and tier), the bootstrap tables
(`n2f_bootstrap.csv`, `p4_bootstrap.csv`), memory (`p4_memory.csv`), the simulator outputs (`dp0/`, `w16/`, `w18/`,
`a14pk/`), the outputs of the Python prototypes of the insertions and deletions (`ins/`, `del/`) and the outputs named in
section 4. Some files
belong to runs that preceded the final ones, such as the first timing of the code without the table decode
(`stage1_s1_*.csv`, `p4_*`, `n2_kprofile.*`). The paper uses the runs listed in section 4.

Not included are the raw outputs of the jobs (per-query records, logs, per-configuration csv files; `results/`) and
everything below `data/` (data sets, exact k-distance tables, codes, edge lists, indexes). They follow from the scripts.

## 8. Licences

Our code is under the MIT licence (`LICENSE`). `baseline/` (MRkNNCoP, M. Berrendorf) and `obermeier2020/` (S. Obermeier,
M. Berrendorf, P. Kröger) are under the MIT licence of their authors. The HRNN repository has no licence file, so we do not
redistribute its sources. The sources fetched by `fetch_hrnn.sh` belong to the authors of HRNN, and their
`include/hnswlib/` derives from hnswlib (Apache-2.0). The HRNN repository also contains the C++ versions of HAMG, HNSW-SFT
and HNSW-RDT.
