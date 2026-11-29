# Table 7 on k_ref 100 graphs (rankdomain/w18_sim_table.py, W-18 items 1, 2, 9)

Readout of the W-18 simulator jobs (rankdomain/jobs/w18_sim.sh; 2026-11-14): Table 7 on graphs with k_ref 100, six sets.

## Top block: search of Arc-64 on the arc graph

| set | variant | k 10, 0.95 | k 10, 0.99 | k 100, 0.95 | k 100, 0.99 | k 256, 0.95 | k 256, 0.99 |
|---|---|---|---|---|---|---|---|
| SIFT | stored edges only | (<= 0.789) |  | (<= 0.604) |  | (<= 0.488) |  |
| SIFT | plain-distance order | 1.53 | 1.50 | 1.65 | 1.72 | 1.61 | 2.03 |
| GIST | stored edges only | (<= 0.442) |  | (<= 0.311) |  | (<= 0.251) |  |
| GIST | plain-distance order | 2.76 | (0.985) | 3.08 | (0.978) | 3.02 | (0.975) |
| MSMARCO | stored edges only | (<= 0.973) |  | (<= 0.823) |  | (<= 0.597) |  |
| MSMARCO | plain-distance order | 0.99 | 0.70 | 1.43 | 1.96 | 1.44 | 1.95 |
| Msong | stored edges only | (<= 0.831) |  | (<= 0.653) |  | (<= 0.522) |  |
| Msong | plain-distance order | 1.18 | 1.82 | 1.23 | 1.59 | 1.73 | 2.26 |
| T2I | stored edges only | (<= 0.906) |  | (<= 0.768) |  | (<= 0.620) |  |
| T2I | plain-distance order | 1.29 | 1.43 | 0.95 | 1.20 | 1.28 | 1.64 |
| DBpedia | stored edges only | (<= 0.864) |  | (<= 0.717) |  | (<= 0.567) |  |
| DBpedia | plain-distance order | 0.98 | 1.64 | 1.01 | 1.49 | 1.00 | 1.49 |

## Lower block, Arc-64 (compact, k_pd 100, W 64): graph without the arc against the arc graph

| set | variant | k 10, 0.95 | k 10, 0.99 | k 100, 0.95 | k 100, 0.99 | k 256, 0.95 | k 256, 0.99 |
|---|---|---|---|---|---|---|---|
| SIFT | raw M 16 | 0.98 | 0.99 | 1.00 | 1.00 | 0.99 | 1.00 |
| SIFT | plain M 16 | 0.99 | 0.99 | 1.00 | 1.00 | 1.00 | 1.00 |
| GIST | raw M 16 | 1.39 | (0.985) | 1.33 | (0.985) | 1.32 | (0.987) |
| GIST | plain M 16 | 1.15 | (0.985) | 1.34 | (0.985) | 1.32 | (0.987) |
| GIST | raw M 20 | 1.21 | 1.24 | 1.39 | (0.987) | 1.22 | (0.988) |
| GIST | raw M 24 | 1.08 | 1.26 | 1.40 | (0.988) | 1.22 | (0.989) |
| GIST | raw M 32 | 1.08 | 1.31 | 1.25 | (0.990) | 1.23 | 1.05 |
| GIST | raw M 48 | 1.10 | 1.27 | 1.26 | (0.989) | 1.24 | (0.990) |
| MSMARCO | raw M 16 | 1.00 | 0.97 | 0.96 | 0.99 | 0.98 | 0.98 |
| MSMARCO | plain M 16 | 1.01 | 0.43 | 0.98 | 0.99 | 0.99 | 0.86 |
| Msong | raw M 16 | 0.99 | 1.37 | 0.96 | 0.96 | 0.96 | 0.97 |
| Msong | plain M 16 | 0.99 | 1.37 | 0.97 | 0.96 | 0.97 | 0.97 |
| Msong | raw M 20 | 1.02 | 1.42 | 1.00 | 1.00 | 0.99 | 1.00 |
| Msong | raw M 24 | 1.05 | 1.03 | 1.01 | 1.01 | 1.01 | 1.01 |
| T2I | raw M 16 | 0.98 | 1.00 | 1.00 | 0.99 | 1.00 | 1.01 |
| T2I | plain M 16 | 1.01 | 1.01 | 1.00 | 1.00 | 1.00 | 1.01 |
| DBpedia | raw M 16 | 0.96 | 0.98 | 0.99 | 0.99 | 1.00 | 0.99 |
| DBpedia | plain M 16 | 0.96 | 0.98 | 0.99 | 0.99 | 1.00 | 0.99 |

## Lower block, Arc-0 (graph tier): graph without the arc against the arc graph

| set | variant | k 10, 0.95 | k 10, 0.99 | k 100, 0.95 | k 100, 0.99 | k 256, 0.95 | k 256, 0.99 |
|---|---|---|---|---|---|---|---|
| SIFT | raw M 16 | 1.07 | 1.21 | 1.02 | 1.17 | 1.33 | 1.15 |
| SIFT | plain M 16 | 1.08 | 1.16 | 0.99 | 1.16 | 1.33 | 1.14 |
| GIST | raw M 16 | (0.912) | - | (0.890) | - | (0.899) | - |
| GIST | plain M 16 | (0.918) | - | (0.894) | - | (0.904) | - |
| GIST | raw M 20 | (0.944) | - | (0.924) | - | (0.932) | - |
| GIST | raw M 24 | 3.60 | - | (0.933) | - | (0.938) | - |
| GIST | raw M 32 | 2.20 | - | (0.940) | - | (0.946) | - |
| GIST | raw M 48 | 2.33 | - | (0.946) | - | (0.949) | - |
| MSMARCO | raw M 16 | 0.96 | (0.989) | 1.03 | 1.49 | 0.97 | 1.03 |
| MSMARCO | plain M 16 | 0.98 | (0.990) | 1.03 | 1.12 | 0.97 | 1.16 |
| Msong | raw M 16 | 1.19 | 1.78 | 1.26 | 1.83 | 1.32 | 1.72 |
| Msong | plain M 16 | 1.46 | 1.78 | 1.26 | 1.83 | 1.33 | 1.72 |
| Msong | raw M 20 | 1.12 | 1.21 | 1.25 | 1.49 | 1.05 | 1.24 |
| Msong | raw M 24 | 1.18 | 1.27 | 1.30 | 1.37 | 1.08 | 1.28 |
| T2I | raw M 16 | 1.08 | 1.23 | 1.00 | 1.21 | 1.00 | 1.20 |
| T2I | plain M 16 | 1.10 | 1.14 | 1.00 | 1.01 | 1.00 | 1.05 |
| DBpedia | raw M 16 | 0.79 | 0.96 | 0.96 | 0.95 | 0.96 | 1.18 |
| DBpedia | plain M 16 | 0.79 | 0.96 | 0.96 | 0.94 | 0.97 | 1.18 |

## Bottom-layer degree and highest recall at k = 100 (graph tier / compact tier)

| set | graph | degree | max recall Arc-0 | max recall Arc-64 |
|---|---|---|---|---|
| SIFT | arc M 16 | n/a | 0.9981 | 0.9981 |
| SIFT | raw M 16 | 21.2 | 0.9979 | 0.998 |
| SIFT | plain M 16 | 21.5 | 0.998 | 0.998 |
| GIST | arc M 16 | 22.0 | 0.9813 | 0.9958 |
| GIST | raw M 16 | 12.6 | 0.8904 | 0.9849 |
| GIST | plain M 16 | 12.7 | 0.8943 | 0.9854 |
| GIST | raw M 20 | 17.1 | 0.9241 | 0.9867 |
| GIST | raw M 24 | 18.5 | 0.933 | 0.9878 |
| GIST | raw M 32 | 20.5 | 0.9399 | 0.9899 |
| GIST | raw M 48 | 22.4 | 0.946 | 0.9886 |
| MSMARCO | arc M 16 | 19.9 | 0.9951 | 0.9956 |
| MSMARCO | raw M 16 | n/a | 0.9947 | 0.9972 |
| MSMARCO | plain M 16 | 19.4 | 0.995 | 0.9974 |
| Msong | arc M 16 | 20.3 | 0.996 | 0.9983 |
| Msong | raw M 16 | 16.7 | 0.9937 | 0.9982 |
| Msong | plain M 16 | 16.7 | 0.9937 | 0.9982 |
| Msong | raw M 20 | 20.4 | 0.9946 | 0.9982 |
| Msong | raw M 24 | 22.1 | 0.995 | 0.9982 |
| T2I | arc M 16 | 21.1 | 0.9982 | 0.9982 |
| T2I | raw M 16 | 20.8 | 0.9979 | 0.9981 |
| T2I | plain M 16 | 21.0 | 0.9981 | 0.9982 |
| DBpedia | arc M 16 | 23.1 | 0.9963 | 0.9964 |
| DBpedia | raw M 16 | 22.3 | 0.996 | 0.9962 |
| DBpedia | plain M 16 | 22.3 | 0.9964 | 0.9962 |

## Absolute counts of the default (Arc-64 on the arc graph)

| set | variant | k 10, 0.95 | k 10, 0.99 | k 100, 0.95 | k 100, 0.99 | k 256, 0.95 | k 256, 0.99 |
|---|---|---|---|---|---|---|---|
| SIFT | Arc-64 | 1,323 | 2,836 | 2,676 | 5,055 | 4,117 | 7,132 |
| GIST | Arc-64 | 5,077 | 10,606 | 8,197 | 16,439 | 11,830 | 25,970 |
| MSMARCO | Arc-64 | 392 | 2,349 | 1,421 | 3,114 | 3,845 | 7,542 |
| Msong | Arc-64 | 1,021 | 1,547 | 1,975 | 3,565 | 2,911 | 4,862 |
| T2I | Arc-64 | 700 | 1,356 | 1,691 | 3,175 | 2,581 | 4,436 |
| DBpedia | Arc-64 | 1,651 | 5,971 | 3,379 | 7,240 | 5,478 | 12,969 |
