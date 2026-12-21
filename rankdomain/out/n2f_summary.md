# n2f summary (rankdomain/n2f_summary.py; table decode, compact tier, same-job ratios HRNN ms / arc ms)

Sources: sift/s1: n2f_sift@s1, sift/k500: n2c2_sift500, gist/s1: n2f_gist@s1, gist/k500: n2f_gist@k500, t2i/s1: n2f_t2i@s1, msong/s1: n2f_msong@s1, dbpedia/s1: n2f_dbpedia@s1, msmarco/s1: n2f_msmarco@s1, msmarco/k500: n2f_msmarco@k500, sift10m/s1: n2f_sift10m@s1. Missing: none.

| set | group | reference | cells | at least as fast | median | min | above / below / straddles | source-job median |
|---|---|---|---|---|---|---|---|---|
| sift | s1 | fast | 16 | 16 | 1.40 | 1.08 | 15 / 0 / 1 | 1.44 |
| sift | s1 | dp6 | 16 | 16 | 1.41 | 1.08 | 15 / 0 / 1 | 1.44 |
| sift | k500 | fast | 4 | 4 | 1.39 | 1.13 | 4 / 0 / 0 | 1.16 |
| sift | k500 | dp6 | 3 | 3 | 1.43 | 1.13 | 3 / 0 / 0 | 1.19 |
| gist | s1 | fast | 16 | 16 | 3.01 | 2.36 | 16 / 0 / 0 | 2.95 |
| gist | s1 | dp6 | 16 | 16 | 3.15 | 2.44 | 16 / 0 / 0 | 3.15 |
| gist | k500 | fast | 4 | 4 | 2.80 | 2.58 | 4 / 0 / 0 | 2.75 |
| gist | k500 | dp6 | 4 | 4 | 2.80 | 2.58 | 4 / 0 / 0 | 2.75 |
| t2i | s1 | fast | 16 | 15 | 1.43 | 0.93 | 14 / 1 / 1 | 1.58 |
| t2i | s1 | dp6 | 16 | 15 | 1.44 | 0.95 | 14 / 0 / 2 | 1.58 |
| msong | s1 | fast | 16 | 16 | 1.73 | 1.42 | 16 / 0 / 0 | 1.83 |
| msong | s1 | dp6 | 16 | 16 | 1.81 | 1.44 | 16 / 0 / 0 | 1.88 |
| dbpedia | s1 | fast | 16 | 15 | 1.36 | 0.96 | 13 / 1 / 2 | 1.37 |
| dbpedia | s1 | dp6 | 16 | 15 | 1.56 | 0.98 | 13 / 0 / 3 | 1.56 |
| msmarco | s1 | fast | 16 | 2 | 0.75 | 0.41 | 1 / 8 / 7 | 0.75 |
| msmarco | s1 | dp6 | 16 | 8 | 0.99 | 0.52 | 3 / 3 / 10 | 0.99 |
| msmarco | k500 | fast | 4 | 2 | 0.85 | 0.51 | 2 / 2 / 0 | 0.80 |
| msmarco | k500 | dp6 | 4 | 2 | 0.85 | 0.51 | 2 / 2 / 0 | 0.80 |
| sift10m | s1 | fast | 6 | 6 | 1.38 | 1.01 | 5 / 0 / 1 | nan |
| sift10m | s1 | dp6 | 6 | 6 | 1.44 | 1.01 | 5 / 0 / 1 | 1.47 |

## Cells just below 1 (point ratio in [1 / 1.13, 1) = [0.885, 1))

- t2i k 256 / 0.9 fast: 0.933 [0.914-0.954] (n2f_t2i@s1)
- t2i k 256 / 0.9 dp6: 0.950 [0.933-1.149] (n2f_t2i@s1)
- dbpedia k 256 / 0.9 fast: 0.960 [0.937-0.985] (n2f_dbpedia@s1)
- dbpedia k 256 / 0.9 dp6: 0.975 [0.951-1.000] (n2f_dbpedia@s1)
- msmarco k 10 / 0.9 fast: 0.942 [0.921-0.965] (n2f_msmarco@s1)
- msmarco k 10 / 0.95 fast: 0.980 [0.952-1.027] (n2f_msmarco@s1)
- msmarco k 50 / 0.95 fast: 0.907 [0.857-1.120] (n2f_msmarco@s1)
- msmarco k 50 / 0.99 fast: 0.916 [0.747-1.209] (n2f_msmarco@s1)
- msmarco k 256 / 0.99 fast: 0.958 [0.926-1.400] (n2f_msmarco@s1)
- msmarco k 10 / 0.9 dp6: 0.942 [0.921-0.965] (n2f_msmarco@s1)
- msmarco k 100 / 0.99 dp6: 0.962 [0.721-1.063] (n2f_msmarco@s1)
