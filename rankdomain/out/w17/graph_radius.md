# Radius similarity of graph neighbours (rankdomain/w17_graph_radius.py)

Simulator graphs (M 16, k_ref 256, code c2m48:64:drop), bottom layer. Arms raw = graph over the original points, plain = plain lift,
arc = arc lift; only the arms cached locally. top-10 % / top-1 %: share of the graph neighbours of the points in the top 1 % of the
radius that are themselves in the top 10 % / 1 %. dq: mean difference of the radius quantile along an edge (random pairs: 0.333).

| set | arm | mean degree | nb in top-10 % | nb in top-1 % | dq |
|---|---|---|---|---|---|
| sift | arc | 22.2 | 0.855 | 0.307 | 0.091 |
| gist | arc | 22.1 | 0.992 | 0.580 | 0.033 |
| msmarco_holdout | arc | 19.9 | 0.783 | 0.224 | 0.102 |
| msong_holdout2 | raw | 16.7 | 0.997 | 0.692 | 0.058 |
| msong_holdout2 | plain | 16.7 | 0.997 | 0.693 | 0.058 |
| msong_holdout2 | arc | 20.3 | 0.998 | 0.687 | 0.036 |
| t2i_holdout2 | raw | 20.8 | 0.785 | 0.259 | 0.118 |
| t2i_holdout2 | plain | 21.0 | 0.845 | 0.297 | 0.109 |
| t2i_holdout2 | arc | 21.1 | 0.852 | 0.297 | 0.098 |
| dbpedia_holdout | raw | 22.3 | 0.734 | 0.184 | 0.151 |
| dbpedia_holdout | plain | 22.3 | 0.740 | 0.188 | 0.150 |
| dbpedia_holdout | arc | 23.2 | 0.895 | 0.220 | 0.065 |
