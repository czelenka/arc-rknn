# NN-descent with 20 iterations against 10 (CPU path of the build, GIST and DBpedia)

Written by `rankdomain/a13_iters.py` from `results/a13_<set>/out` (10 iterations) and `results/a13_<set>_it20/out` (20). One run each, wall seconds on one 32-core node.

## gist

| iterations | node | HRNN K = 256 build | extract | code | edges | arc graph | CPU path total | total / HRNN build |
|---|---|---|---|---|---|---|---|---|
| 10 | node10 | 613 | 165 | 1026 | 49 | 222 | 2075 | 3.38 |
| 20 | node11 | 632 | 175 | 1035 | 49 | 225 | 2116 | 3.35 |

| iterations | k | list recall | radii exact (share) | precision nd | precision ex | recall nd | recall ex | fp per query nd | fp per query ex |
|---|---|---|---|---|---|---|---|---|---|
| 10 | 10 | 0.9927 | 0.9401 | 0.9909 | 0.9970 | 0.9998 | 0.9998 | 0.09 | 0.03 |
| 10 | 100 | 0.9810 | 0.5373 | 0.9736 | 0.9935 | 0.9990 | 0.9981 | 2.70 | 0.65 |
| 10 | 256 | 0.9682 | 0.2663 | 0.9621 | 0.9954 | 0.9989 | 0.9966 | 10.13 | 1.20 |
| 20 | 10 | 0.9926 | 0.9400 | 0.9890 | 0.9970 | 0.9998 | 0.9998 | 0.11 | 0.03 |
| 20 | 100 | 0.9811 | 0.5360 | 0.9735 | 0.9935 | 0.9989 | 0.9981 | 2.71 | 0.65 |
| 20 | 256 | 0.9682 | 0.2651 | 0.9623 | 0.9954 | 0.9988 | 0.9966 | 10.08 | 1.20 |

| iterations | edge recall | edge precision | edge bytes per point | simulator distance computations nd / ex | targets reached by ex only |
|---|---|---|---|---|---|
| 10 | 0.9644 | 0.9789 | 151.7 | 0.852 to 1.028 (12 cells) | none |
| 20 | 0.9644 | 0.9789 | 151.7 | 0.849 to 1.059 (12 cells) | none |

## dbpedia

| iterations | node | HRNN K = 256 build | extract | code | edges | arc graph | CPU path total | total / HRNN build |
|---|---|---|---|---|---|---|---|---|
| 10 | node45 | 601 | 229 | 958 | 52 | 247 | 2088 | 3.47 |
| 20 | node34 | 592 | 213 | 959 | 46 | 238 | 2048 | 3.46 |

| iterations | k | list recall | radii exact (share) | precision nd | precision ex | recall nd | recall ex | fp per query nd | fp per query ex |
|---|---|---|---|---|---|---|---|---|---|
| 10 | 10 | 0.9985 | 0.9862 | 0.9960 | 0.9975 | 0.9997 | 0.9997 | 0.04 | 0.02 |
| 10 | 100 | 0.9974 | 0.8178 | 0.9908 | 0.9932 | 0.9987 | 0.9984 | 0.93 | 0.68 |
| 10 | 256 | 0.9941 | 0.4624 | 0.9898 | 0.9951 | 0.9979 | 0.9967 | 2.63 | 1.25 |
| 20 | 10 | 0.9984 | 0.9860 | 0.9964 | 0.9975 | 0.9997 | 0.9997 | 0.04 | 0.02 |
| 20 | 100 | 0.9974 | 0.8165 | 0.9911 | 0.9932 | 0.9986 | 0.9984 | 0.90 | 0.68 |
| 20 | 256 | 0.9941 | 0.4610 | 0.9898 | 0.9951 | 0.9980 | 0.9967 | 2.63 | 1.25 |

| iterations | edge recall | edge precision | edge bytes per point | simulator distance computations nd / ex | targets reached by ex only |
|---|---|---|---|---|---|
| 10 | 0.9957 | 0.9966 | 232.1 | 0.721 to 1.320 (12 cells) | none |
| 20 | 0.9957 | 0.9966 | 232.1 | 0.827 to 1.026 (12 cells) | none |
