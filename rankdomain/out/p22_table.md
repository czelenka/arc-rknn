# P2.2 constant-memory baselines against the compact tier (DP-9)

Baselines: first NQ test queries (SIFT 1,000, others 500; HAMG 100), single thread, numactl, same node type (AMD EPYC 7313) as the arc jobs, 30 min search budget per (set, method, k). Recall = the binary's macro recall; precision not measured (the dump patch is not applied). Arc: the DP-6 cell of the compact tier (k_ref 100), mean ms per query on the full test half. ratio = baseline ms / arc ms (> 1: the arc is faster). '-' = the target is not reached within the budget (best recall in brackets).

## sift (sift-128-euclidean)

| method | k | budget | ms @ 0.9 | ms @ 0.95 | ms @ 0.98 | ms @ 0.99 | ratio @ 0.9 | ratio @ 0.95 | ratio @ 0.98 | ratio @ 0.99 | best recall |
|---|---|---|---|---|---|---|---|---|---|---|---|
| sft | 10 | complete 12/12 | 4.980 | 4.980 | 22.290 | 22.290 | 36.8 | 25.3 | 73.3 | 50.5 | 0.9989 |
| sft | 100 | cap_hit 11/12 | 58.161 | 151.505 | 151.505 | 151.505 | 181.1 | 325.4 | 232.0 | 167.8 | 1.0000 |
| rdt | 10 | complete 12/12 | 10.125 | 10.125 | 27.763 | 27.763 | 74.9 | 51.4 | 91.3 | 62.9 | 0.9987 |
| rdt | 100 | cap_hit 11/12 | 91.226 | 208.225 | 208.225 | 208.225 | 284.1 | 447.3 | 318.9 | 230.7 | 1.0000 |
| hamg | 10 | complete 5/5 | 145.650 | 145.650 | 145.650 | 145.650 | 1076.9 | 740.1 | 479.0 | 329.8 | 1.0000 |
| hamg | 100 | cap_hit 4/5 | 4079.010 | 4079.010 | 4079.010 | 4079.010 | 12704.6 | 8762.1 | 6246.1 | 4518.6 | 0.9972 |

Arc ms (compact tier, k_ref 100): k 10 @ 0.9: 0.135; k 10 @ 0.95: 0.197; k 10 @ 0.98: 0.304; k 10 @ 0.99: 0.442; k 100 @ 0.9: 0.321; k 100 @ 0.95: 0.466; k 100 @ 0.98: 0.653; k 100 @ 0.99: 0.903

Memory (structure without vectors): hnsw 148.6 B/pt (build 81.7 s; M=16 efC=400 (SFT and RDT)); hamg 32020.6 B/pt (build 1013.4 s; M=16 M0=8000 C=8000 dm=80 efC=200 avg_degree=48.6 (file is mostly unused capacity))

## gist (gist-960-euclidean)

| method | k | budget | ms @ 0.9 | ms @ 0.95 | ms @ 0.98 | ms @ 0.99 | ratio @ 0.9 | ratio @ 0.95 | ratio @ 0.98 | ratio @ 0.99 | best recall |
|---|---|---|---|---|---|---|---|---|---|---|---|
| sft | 10 | complete 12/12 | - | - | - | - | - | - | - | - | 0.6785 |
| sft | 100 | cap_hit 10/12 | - | - | - | - | - | - | - | - | 0.5558 |
| rdt | 10 | complete 12/12 | - | - | - | - | - | - | - | - | 0.6779 |
| rdt | 100 | cap_hit 10/12 | - | - | - | - | - | - | - | - | 0.5557 |

Arc ms (compact tier, k_ref 100): k 10 @ 0.9: 1.176; k 10 @ 0.95: 1.585; k 10 @ 0.98: 2.833; k 10 @ 0.99: 3.453; k 100 @ 0.9: 2.747; k 100 @ 0.95: 4.795; k 100 @ 0.98: 4.795; k 100 @ 0.99: 5.876

Memory (structure without vectors): hnsw 148.6 B/pt (build 473.3 s; M=16 efC=400 (SFT and RDT))

## t2i (t2i_holdout2)

| method | k | budget | ms @ 0.9 | ms @ 0.95 | ms @ 0.98 | ms @ 0.99 | ratio @ 0.9 | ratio @ 0.95 | ratio @ 0.98 | ratio @ 0.99 | best recall |
|---|---|---|---|---|---|---|---|---|---|---|---|
| sft | 10 | complete 12/12 | 4.086 | 6.338 | 6.338 | 39.748 | 54.1 | 60.6 | 38.7 | 184.5 | 0.9979 |
| sft | 100 | cap_hit 10/12 | 51.856 | 104.412 | 355.406 | 355.406 | 308.9 | 351.7 | 885.6 | 637.7 | 0.9940 |
| rdt | 10 | complete 12/12 | 8.058 | 12.186 | 12.186 | 36.410 | 106.6 | 116.6 | 74.5 | 169.0 | 0.9975 |
| rdt | 100 | cap_hit 11/12 | 60.948 | 135.548 | 330.186 | 330.186 | 363.1 | 456.6 | 822.7 | 592.4 | 0.9999 |

Arc ms (compact tier, k_ref 100): k 10 @ 0.9: 0.076; k 10 @ 0.95: 0.105; k 10 @ 0.98: 0.164; k 10 @ 0.99: 0.215; k 100 @ 0.9: 0.168; k 100 @ 0.95: 0.297; k 100 @ 0.98: 0.401; k 100 @ 0.99: 0.557

Memory (structure without vectors): hnsw 148.6 B/pt (build 91.6 s; M=16 efC=400 (SFT and RDT))

## msmarco (msmarco_holdout)

| method | k | budget | ms @ 0.9 | ms @ 0.95 | ms @ 0.98 | ms @ 0.99 | ratio @ 0.9 | ratio @ 0.95 | ratio @ 0.98 | ratio @ 0.99 | best recall |
|---|---|---|---|---|---|---|---|---|---|---|---|
| sft | 10 | complete 12/12 | 6.012 | 7.302 | 10.130 | 10.130 | 60.5 | 73.4 | 90.5 | 29.3 | 1.0000 |
| sft | 100 | cap_hit 9/12 | 164.606 | 404.384 | 404.384 | 1819.140 | 616.9 | 940.9 | 613.0 | 1844.3 | 0.9988 |
| rdt | 10 | complete 12/12 | 6.618 | 10.130 | 22.022 | 22.022 | 66.6 | 101.9 | 196.7 | 63.7 | 1.0000 |
| rdt | 100 | cap_hit 9/12 | 186.456 | 445.472 | 445.472 | 1180.670 | 698.8 | 1036.5 | 675.3 | 1197.0 | 0.9988 |

Arc ms (compact tier, k_ref 100): k 10 @ 0.9: 0.099; k 10 @ 0.95: 0.099; k 10 @ 0.98: 0.112; k 10 @ 0.99: 0.345; k 100 @ 0.9: 0.267; k 100 @ 0.95: 0.430; k 100 @ 0.98: 0.660; k 100 @ 0.99: 0.986

Memory (structure without vectors): hnsw 148.6 B/pt (build 362.2 s; M=16 efC=400 (SFT and RDT))

## msong (msong_holdout2)

| method | k | budget | ms @ 0.9 | ms @ 0.95 | ms @ 0.98 | ms @ 0.99 | ratio @ 0.9 | ratio @ 0.95 | ratio @ 0.98 | ratio @ 0.99 | best recall |
|---|---|---|---|---|---|---|---|---|---|---|---|
| sft | 10 | complete 12/12 | 37.304 | 37.304 | - | - | 287.8 | 184.5 | - | - | 0.9504 |
| sft | 100 | cap_hit 11/12 | 2598.654 | 2598.654 | - | - | 8528.5 | 6209.1 | - | - | 0.9588 |
| rdt | 10 | complete 12/12 | 42.838 | - | - | - | 330.5 | - | - | - | 0.9475 |
| rdt | 100 | cap_hit 11/12 | 1992.286 | 1992.286 | - | - | 6538.5 | 4760.3 | - | - | 0.9541 |
| hamg | 10 | complete 5/5 | 101.930 | - | - | - | 786.4 | - | - | - | 0.9456 |
| hamg | 100 | complete 5/5 | - | - | - | - | - | - | - | - | 0.7974 |

Arc ms (compact tier, k_ref 100): k 10 @ 0.9: 0.130; k 10 @ 0.95: 0.202; k 10 @ 0.98: 0.295; k 10 @ 0.99: 0.325; k 100 @ 0.9: 0.305; k 100 @ 0.95: 0.419; k 100 @ 0.98: 0.558; k 100 @ 0.99: 0.762

Memory (structure without vectors): hnsw 148.6 B/pt (build 134.5 s; M=16 efC=400 (SFT and RDT)); hamg 32020.6 B/pt (build 1791.6 s; M=16 M0=8000 C=8000 dm=80 efC=200 avg_degree=38.3 (file is mostly unused capacity))

## dbpedia (dbpedia_holdout)

| method | k | budget | ms @ 0.9 | ms @ 0.95 | ms @ 0.98 | ms @ 0.99 | ratio @ 0.9 | ratio @ 0.95 | ratio @ 0.98 | ratio @ 0.99 | best recall |
|---|---|---|---|---|---|---|---|---|---|---|---|
| sft | 10 | complete 12/12 | 20.254 | 26.032 | 40.628 | 40.628 | 62.4 | 42.7 | 41.1 | 18.0 | 0.9993 |
| sft | 100 | cap_hit 8/12 | 195.640 | 302.888 | 764.298 | 764.298 | 218.8 | 235.1 | 410.1 | 279.8 | 0.9954 |
| rdt | 10 | complete 12/12 | 23.980 | 44.960 | 69.848 | 69.848 | 73.9 | 73.7 | 70.7 | 31.0 | 0.9993 |
| rdt | 100 | cap_hit 8/12 | 195.502 | 319.256 | 722.682 | 722.682 | 218.6 | 247.8 | 387.8 | 264.5 | 0.9954 |

Arc ms (compact tier, k_ref 100): k 10 @ 0.9: 0.324; k 10 @ 0.95: 0.610; k 10 @ 0.98: 0.987; k 10 @ 0.99: 2.256; k 100 @ 0.9: 0.894; k 100 @ 0.95: 1.288; k 100 @ 0.98: 1.864; k 100 @ 0.99: 2.732

Memory (structure without vectors): hnsw 148.6 B/pt (build 438.4 s; M=16 efC=400 (SFT and RDT))

## DP-9

Smallest ratio at k = 10 over all sets, methods and targets: 18.0 (dbpedia, sft, target 0.99)
Cells within 3x at k = 10: none
