# Arc: reverse k-nearest-neighbour search for every k from one compact index

Code, job scripts, stored results and additional results of the paper

> Claudius Zelenka, Daniyal Kazempour, Peer Kröger. Arc: Reverse k-Nearest-Neighbour Search for Every k from One Compact
> Index. Submitted to PVLDB.

The repository holds our implementation of Arc, the scripts that build and run every baseline of the paper (HRNN, HAMG,
HNSW-SFT, HNSW-RDT, linear scan), the readout scripts behind every table and figure, and the reduced results from which
the tables and figures are produced. `supplement/additional_results.pdf` holds results that did not fit into the paper.

## 1. Contents

| path | content |
|---|---|
| `rankdomain/*.py` | the method in Python (code of the k-distance curve, edge lists, export of the index inputs, simulator), data preparation, readouts, table and figure scripts; one line per file in `FILES.md` |
| `rankdomain/same_node_job.sh`, `rankdomain/baselines_job.sh`, `rankdomain/jobs/` | job scripts of the experiments, and the lists of timed configurations (`jobs/n2f/`, `jobs/w18t/`, `jobs/w19/`, ...) |
| `rskip/third_party/hrnn/` | C++: our query and insertion drivers `src/arc_search.cpp`, `src/arc_insert.cpp`, the distance counter `include/ndc.h`, and the patch `hrnn_arc.patch` to the HRNN sources (see section 3) |
| `rskip/experiments/hrnn/` | build script and helpers of the C++ side |
| `rskip/src/rskip/` | data set loaders and the GPU k-NN routine used by the preparation scripts |
| `baseline/`, `obermeier2020/` | MRkNNCoP and the non-linear k-distance models, third-party code under its own licence, used for the comparison of radius models |
| `rankdomain/out/` | reduced results (csv, json, md) of all experiments |
| `rankdomain/paper/tab/`, `rankdomain/paper/fig/` | the tables and figures of the paper as the scripts wrote them |
| `supplement/additional_results.pdf` | accuracy of the code per k, radius models with constant memory, k = 500, build variance, recall margin |

The paths are those of our working repository, because the scripts refer to each other by path. All commands run from the
repository root. The stored readouts in `rankdomain/out/` and some printed strings carry labels of our working notes (such as
`DP-6`, `KW:77`, `AG-7`); they are not needed to read the tables. Names of cluster nodes are replaced by `node01`, `node02`, ...
and job ids by `JOBID`.

Names in the code and their names in the paper:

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
| "cell" | one configuration at one k and recall target |

## 2. Requirements

- Linux, GCC 12, CMake >= 3.14, Boost (program_options), OpenMP, AVX2. The paper's times are single-threaded on a node with two
  AMD EPYC 7313 (32 cores); the jobs use all 32 cores for builds and for counting distance computations on the tuning
  queries, and up to 200 GB of memory (DBpedia).
- Python 3.12 with the packages of `requirements.txt`. The exact k-distance tables, the codes and the edge lists are computed
  on a GPU (`rankdomain/jobs/a13_set.sh` is a CPU-only path from HRNN's NN-descent graph).
- The job scripts read `SLURM_CPUS_PER_TASK` and `SLURM_JOB_ID` if set and write to `$RC_RUN_DIR/out` (default
  `rankdomain/out`). `rc run <host> --name <job> --time .. --cpus .. --mem .. --env K=V -- <command>` in the headers is our
  wrapper around `sbatch`: it runs `<command>` from the repository root with the given resources and environment and
  collects `$RC_RUN_DIR` as `results/<job>/`. Any scheduler, or a plain shell on a quiet machine, does the same.
  Paths starting with `/cluster/arc-rknn` stand for the repository on our cluster.

## 3. Setup

```
python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt      # torch: pick the CUDA build
bash rskip/third_party/hrnn/fetch_hrnn.sh
cmake -S rskip/third_party/hrnn -B data/hrnn/build -DCMAKE_BUILD_TYPE=Release && cmake --build data/hrnn/build -j
```

`fetch_hrnn.sh` clones https://github.com/gegeji/hrnn at commit `464f2d3` (2026-06-12), which contains HRNN, the C++
versions of HAMG, HNSW-SFT and HNSW-RDT and a copy of hnswlib, and applies `hrnn_arc.patch`. The HRNN repository has no
licence file, so we do not redistribute its sources. The patch adds the build targets `arc_search` and `arc_insert`, a
counting mode and grids of parameters to `hrnn_search`, huge-page allocation for all indexes and one fix of the SIMD kernel
choice that makes HRNN faster on T2I and Msong; `rskip/third_party/hrnn/VENDORED.txt` describes every change.

The job scripts compile on the node they run on through `rskip/experiments/hrnn/build_cluster.sh` (binaries are built with
`-march=native`). On a machine with environment modules it loads those named in `ARC_MODULES` (default `gcc cmake boost`);
otherwise it takes the tools from `PATH`.

## 4. Data sets

All files go below `data/` (not part of the repository). The preparation scripts write HRNN's input format to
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

The loaders are in `rskip/src/rskip/data.py`; the exact location of each source file is given there. The held-out queries
are drawn with fixed seeds, so the splits are reproduced exactly. `split_prep.py check` verifies the written files.

## 5. Pipeline for one data set

```
python -I rankdomain/split_prep.py queries|table|knncache|truth|check <set>     # queries, exact k-distance table, answers
python rankdomain/codepack.py <key> c2m48 --pack                                # code -> data/cache/code_<key>.npz
python rankdomain/code_heldout.py <key> --name=c2m48                            # precision / recall of the code alone
python rankdomain/pd_lists.py <key> 100 c512                                    # stored edges by power distance
python rankdomain/edges_cap.py data/cache/rd_<key>_pdc100_W512 64               # first 64 per point (Arc-64)
bash rankdomain/same_node_job.sh <key>                                          # HRNN and Arc on one node
python rankdomain/stage1_table.py --job <job>                                   # readout of results/<job>/out
```

`same_node_job.sh` builds HRNN at the given K and the arc graph (`arc_export.py` writes the inputs of `arc_search`), counts
the distance computations of every configuration of both methods on the tuning queries, selects per k and recall target the
configurations with the fewest, waits for a quiet node and times them single-threaded on the test queries;
`check_timing.py` then checks that both methods ran under the same conditions. Its header lists every setting. The defaults of
some settings are older than the paper; the settings of each run of the paper are in the launch
scripts named below and in `rankdomain/jobs/<group>/<set>/*.env`. `rankdomain/sim_job.sh` runs the same query in a Python
simulator (`sim_graph.py`, `sim_search.py`) that counts distance computations without timing; the ablations use it.

## 6. Tables and figures of the paper

"stored" in the last column: the script runs on the files of `rankdomain/out/` in this repository. "raw": it also reads the
per-query records of the jobs in `results/<job>/out/`, or files below `data/`, which are too large for the repository
(section 7).

| item | jobs | readout | table / figure script | input |
|---|---|---|---|---|
| Fig. 1, Table 3 (all methods) | `jobs/n2f_decode.sh` (Arc, HRNN), `baselines_job.sh` (HAMG, HNSW-SFT, HNSW-RDT), `jobs/bf_job.sh` (linear scan) | `overall_table.py` -> `out/overall.csv` | `overall_table.py`, `fig_overall.py` | table: raw; figure: stored |
| Fig. 2 (example) | - | - | `fig_toy.py` | none |
| Fig. 3 (k-distance curve and code) | - | - | `fig_kcurve.py` | raw (`data/cache`) |
| Table 2 (data sets) | - | - | `tab_datasets.py` | raw (`data/cache`) |
| Table 4, Fig. 4 (memory) | `same_node_job.sh` (index sizes) | `p4_memory.py` -> `out/p4_memory.csv` | `tab_memory.py`, `fig_bytes_kmax.py` | stored |
| Table 5, Fig. 6 (speed-up against HRNN) | `jobs/n2f_decode.sh` with the configurations in `jobs/n2f/<set>/`, GIST also `jobs/n2fp/` | `n2f_table.py`, `n2f_bootstrap.py` -> `out/n2f_bootstrap.csv` | `n2f_summary.py`, `fig_arc_hrnn.py` | stored (Fig. 5: raw) |
| Fig. 5 (time against recall) | as Table 5 | - | `fig_arc_hrnn.py` | raw |
| Table 6 (MSMARCO) | `same_node_job.sh` with `QSUF=_od` after `a4_outdoc_prep.py` | `a4_concentration.py`, `a4_siblings.py`, `a4_table_ft.py`, `a4od_table.py` -> `out/a4*` | `tab_msmarco.py` | stored |
| Section 5.4, one configuration per recall target; untuned k | `jobs/w19_launch.sh`; `jobs/w18t_launch.sh u` | `w19_onecfg.py`, `w19_timed.py`, `w18t_table.py` -> `out/w19/`, `out/w18t/` | - | stored outputs |
| Section 5.6 (precision) | - | `p4_code_arms.py`, `code_heldout.py` -> `out/p4_code_arms.csv`, `out/code_heldout_*` | - | stored outputs |
| Table 7 (ablation) | `jobs/w18_sim.sh`, `w16_job.sh` (simulator), `jobs/w18t_launch.sh pk`/`m` (timed) | `w18_sim_table.py`, `w16_lift_table.py`, `w18_mechanism.py`, `w18t_table.py` -> `out/w18/`, `out/w16/`, `out/dp0/`, `out/w18t/` | values entered by hand in `paper/tab/ablation.tex` | stored outputs |
| Fig. 7 (tiers) | `same_node_job.sh` with `TIER=compact,list,graph` (`jobs/d12_launch.sh`), GIST also `jobs/lgfp/` | `stage1_table.py --tier` -> `out/stage2_lgf*` | `fig_tiers.py` | stored |
| Section 5.8, throughput | `jobs/p33_throughput.sh` | `p33_table.py` -> `out/p33f_throughput.csv` | `tab_throughput.py` | stored |
| Section 5.8, build cost | `jobs/a13_sift.sh`, `jobs/a13_set.sh` and the build logs of the jobs above | `build_cost.py` -> `out/build_cost.csv` | `tab_build.py` | stored |
| Section 5.8, insertions | `jobs/ins_prep.sh`, `jobs/ins_cluster.sh` (`arc_insert`, HRNN's `hrnn_dynamic_test`) | `ins_readout.py`, `out/ins/` | - | stored outputs |
| Supplement, code per k | - | `p4_code_arms.py` | `fig_code_k.py` | stored |
| Supplement, radius models | `jobs/p05_radius_models.sh` | `radius_models.py` -> `out/radius_models_*.json` | `tab_appendix.py` | stored |
| Supplement, k = 500 | `jobs/p25_k500.sh`, `jobs/n2f_decode.sh` group `k500` | `n2f_bootstrap.py` | `n2f_summary.py` | stored |
| Supplement, build variance | `jobs/p27_variance.sh` | - | `tab_appendix.py` | raw |
| Supplement, recall margin | as Table 5 | `a7_margin.py` -> `out/a7_margin.csv` | `a7_margin.py` | raw |

To reproduce a table from the stored results, for example:

```
python rankdomain/tab_memory.py        # writes rankdomain/paper/tab/memory.tex
python rankdomain/n2f_summary.py       # writes rankdomain/paper/tab/speed.tex, k500.tex and rankdomain/out/n2f_summary.*
python rankdomain/fig_overall.py       # writes rankdomain/paper/fig/overall_sift.pdf, overall_all.pdf
```

`git diff` then shows whether the output differs from the files of the paper.

## 7. Stored results and what is missing

`rankdomain/out/` holds the reduced results: per job the readout of `stage1_table.py` (`stage1_*`, `stage2_*`: time, recall,
precision, distance computations and memory per k, target and tier), the bootstrap tables (`n2f_bootstrap.csv`,
`p4_bootstrap.csv`), memory (`p4_memory.csv`), the simulator outputs (`dp0/`, `w16/`, `w18/`, `a14pk/`) and the outputs named
in section 6. Some files belong to runs that preceded the final ones (first timing of the code without the table decode:
`stage1_s1_*`, `p4_*`, `n2_kprofile.*`); the paper uses the runs listed in section 6.

Not included are the raw outputs of the jobs (per-query records, logs, per-configuration csv files; `results/`) and
everything below `data/` (data sets, exact k-distance tables, codes, edge lists, indexes). They follow from the scripts.

## 8. Licences

Our code is under the MIT licence (`LICENSE`). `baseline/` (MRkNNCoP, M. Berrendorf) and `obermeier2020/` (S. Obermeier,
M. Berrendorf, P. Kröger) are under the MIT licence of their authors. The sources fetched by `fetch_hrnn.sh` belong to the
authors of HRNN; their `include/hnswlib/` derives from hnswlib (Apache-2.0).
