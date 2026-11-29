One ARC configuration per recall target for all tuned k: distance computations relative to tuning per k (tuning queries, compact tier; rankdomain/w19_onecfg.py)

| set | target | configs reaching all k | configuration | k = 10 | k = 50 | k = 100 | k = 256 |
|---|---|---|---|---|---|---|---|
| SIFT | 0.9 | 198 of 252 | sl_k100_e16_l5_o64p8kk | 1.01 | 1.00 | 1.02 | 1.01 |
| SIFT | 0.95 | 175 of 252 | sl_k100_e12_l5_o64p16kk | 1.00 | 1.01 | 1.00 | 1.00 |
| SIFT | 0.98 | 157 of 252 | sl_k100_e8_l5_o64p32kk | 1.00 | 1.01 | 1.00 | 1.00 |
| SIFT | 0.99 | 144 of 252 | sl_k100_e16_l5_o64p64D | 1.00 | 1.00 | 1.00 | 1.00 |
| GIST | 0.9 | 144 of 252 | sl_k100_e8_l5_o64p64D | 1.00 | 1.00 | 1.38 | 1.43 |
| GIST | 0.95 | 119 of 252 | sl_k100_e8_l5_o64p96D | 1.00 | 1.00 | 1.21 | 1.21 |
| GIST | 0.98 | 72 of 252 | sl_k100_e8_l5_o64p192D | 1.26 | 1.00 | 1.00 | 1.00 |
| GIST | 0.99 | 24 of 252 | sl_k100_e8_l5_o64p384D | 1.50 | 1.25 | 1.21 | 1.00 |
| T2I | 0.9 | 216 of 252 | sl_k100_e8_l5_o64p8D | 1.29 | 1.29 | 1.29 | 1.03 |
| T2I | 0.95 | 192 of 252 | sl_k100_e8_l5_o64p16D | 1.32 | 1.01 | 1.01 | 1.03 |
| T2I | 0.98 | 168 of 252 | sl_k100_e16_l5_o64p32D | 1.38 | 1.00 | 1.00 | 1.02 |
| T2I | 0.99 | 144 of 252 | sl_k100_e24_l5_o64p64D | 1.52 | 1.41 | 1.00 | 1.02 |
| Msong | 0.9 | 216 of 252 | sl_k100_e8_l3_o64p8kk | 1.19 | 1.09 | 1.01 | 1.01 |
| Msong | 0.95 | 192 of 252 | sl_k100_e8_l5_o64p16D | 1.04 | 1.00 | 1.00 | 1.00 |
| Msong | 0.98 | 168 of 252 | sl_k100_e8_l5_o64p32D | 1.00 | 1.00 | 1.00 | 1.00 |
| Msong | 0.99 | 144 of 252 | sl_k100_e8_l5_o64p64D | 1.44 | 1.36 | 1.00 | 1.00 |
| DBpedia | 0.9 | 192 of 252 | sl_k100_e12_l5_o64p16D | 1.27 | 1.38 | 1.01 | 1.03 |
| DBpedia | 0.95 | 168 of 252 | sl_k100_e24_l5_o64p32D | 1.00 | 1.00 | 1.00 | 1.02 |
| DBpedia | 0.98 | 144 of 252 | sl_k100_e24_l5_o64p64D | 1.00 | 1.00 | 1.00 | 1.01 |
| DBpedia | 0.99 | 72 of 252 | sl_k100_e24_l5_o64p192D | 1.00 | 1.29 | 1.25 | 1.01 |
| MSMARCO | 0.9 | 192 of 252 | sl_k100_e12_l5_o64p16D | 1.67 | 2.01 | 1.71 | 1.07 |
| MSMARCO | 0.95 | 168 of 252 | sl_k100_e16_l5_o64p32D | 2.58 | 2.31 | 1.51 | 1.04 |
| MSMARCO | 0.98 | 144 of 252 | sl_k100_e16_l5_o64p64D | 3.57 | 1.64 | 1.48 | 1.02 |
| MSMARCO | 0.99 | 84 of 252 | sl_k100_e12_l5_o64p128kk | 3.17 | 2.62 | 1.49 | 1.00 |

Median ratio over the 96 cells: 1.012; cells at most 1.05: 60.
Largest ratio per set: SIFT 1.02, GIST 1.50, T2I 1.52, Msong 1.44, DBpedia 1.38, MSMARCO 3.57.
