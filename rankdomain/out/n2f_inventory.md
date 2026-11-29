# N2 fast-tail inventory

Source `rankdomain/jobs/n2f_inventory.py`. Timed = in an n2c2_* job (arc cell in the ft json; HRNN cell in hrnn_time_K<K>.csv of the same job). arc_cfg / dp6_cfg / fast_cfg from `out/n2_kprofile.csv` (dp6 = HRNN DP-6 reference cell, fast = HRNN's fastest cell at any K); SIFT-10M from `out/stage2_p23_sift10m_hm.csv` (hrnn_cfg = DP-6 cell; the fastest-K cell config is not stored there, only its ms).

## Job record counts

| job | ft cells | nq | ft pq records (cells x nq) | code cells | code pq records | HRNN cells per K (distinct timed / cells.csv rows) |
|---|---|---|---|---|---|---|
| n2c2_sift | 68 | 5000 | 340000 = 68 x 5000 | 68 | 340000 | K100: 2; K256: 10; K500: 4 |
| n2c2_t2i | 62 | 1000 | 62000 = 62 x 1000 | 62 | 62000 | K50: 1; K100: 1; K256: 9; K500: 5 |
| n2c2_msmarco | 65 | 500 | 32500 = 65 x 500 | 65 | 32500 | K256: 2; K500: 14 |
| n2c2_sift500 | 14 | 5000 | 70000 = 14 x 5000 | 14 | 70000 | K500: 4 |

## Coverage per set and k

| set | k | targets | arc ft | arc code | HRNN fast timed | HRNN DP-6 timed | fast = DP-6 cell | job |
|---|---|---|---|---|---|---|---|---|
| sift | 10 | 4 | 4/4 | 4/4 | 4/4 | 3/4 | 3/4 | n2c2_sift |
| sift | 50 | 4 | 4/4 | 4/4 | 4/4 | 1/4 | 1/4 | n2c2_sift |
| sift | 100 | 4 | 4/4 | 4/4 | 4/4 | 3/4 | 3/4 | n2c2_sift |
| sift | 256 | 4 | 4/4 | 4/4 | 4/4 | 3/4 | 3/4 | n2c2_sift |
| gist | 10 | 4 | 0/4 | 0/4 | 0/4 | 0/4 | 2/4 | - |
| gist | 50 | 4 | 0/4 | 0/4 | 0/4 | 0/4 | 1/4 | - |
| gist | 100 | 4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | - |
| gist | 256 | 4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | - |
| t2i | 10 | 4 | 4/4 | 4/4 | 4/4 | 2/4 | 2/4 | n2c2_t2i |
| t2i | 50 | 4 | 4/4 | 4/4 | 4/4 | 3/4 | 3/4 | n2c2_t2i |
| t2i | 100 | 4 | 4/4 | 4/4 | 4/4 | 2/4 | 2/4 | n2c2_t2i |
| t2i | 256 | 4 | 4/4 | 4/4 | 4/4 | 2/4 | 2/4 | n2c2_t2i |
| msmarco | 10 | 4 | 4/4 | 4/4 | 4/4 | 1/4 | 1/4 | n2c2_msmarco |
| msmarco | 50 | 4 | 4/4 | 4/4 | 4/4 | 1/4 | 1/4 | n2c2_msmarco |
| msmarco | 100 | 4 | 4/4 | 4/4 | 4/4 | 0/4 | 0/4 | n2c2_msmarco |
| msmarco | 256 | 4 | 4/4 | 4/4 | 4/4 | 0/4 | 0/4 | n2c2_msmarco |
| msong | 10 | 4 | 0/4 | 0/4 | 0/4 | 0/4 | 1/4 | - |
| msong | 50 | 4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | - |
| msong | 100 | 4 | 0/4 | 0/4 | 0/4 | 0/4 | 1/4 | - |
| msong | 256 | 4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | - |
| dbpedia | 10 | 4 | 0/4 | 0/4 | 0/4 | 0/4 | 1/4 | - |
| dbpedia | 50 | 4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | - |
| dbpedia | 100 | 4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | - |
| dbpedia | 256 | 4 | 0/4 | 0/4 | 0/4 | 0/4 | 0/4 | - |
| sift | 500 | 4 | 4/4 | 4/4 | 4/4 | 4/4 | 4/4 | n2c2_sift500 |
| msmarco | 500 | 4 | 0/4 | 0/4 | 0/4 | 0/4 | 4/4 | - |
| gist | 500 | 4 | 0/4 | 0/4 | 0/4 | 0/4 | 4/4 | - |
| sift10m | 10 | 2 | 0/2 | 0/2 | 0/2 | 0/2 | -/2 | - |
| sift10m | 100 | 2 | 0/2 | 0/2 | 0/2 | 0/2 | -/2 | - |
| sift10m | 256 | 2 | 0/2 | 0/2 | 0/2 | 0/2 | -/2 | - |

## Gap cells (arc ft missing, or an HRNN cell missing)

### sift: 6 cells

| k | target | missing | arc_cfg | dp6_cfg | fast_cfg |
|---|---|---|---|---|---|
| 10 | 0.95 | hrnn_dp6 | sl_k100_e12_l5_o64p16kk:pl g64 | K256 ef50 th100 m20 | K100 ef50 th100 m20 |
| 50 | 0.9 | hrnn_dp6 | sl_k100_e8_l5_o64p16D:pl g64 | K256 ef50 th100 m20 | K100 ef50 th100 m20 |
| 50 | 0.98 | hrnn_dp6 | sl_k100_e8_l5_o64p32D:pl g64 | K256 ef100 th200 m30 | K500 ef50 th300 m20 |
| 50 | 0.99 | hrnn_dp6 | sl_k100_e24_l5_o64p64D:pl g64 | K256 ef100 th200 m50 | K500 ef100 th300 m30 |
| 100 | 0.98 | hrnn_dp6 | sl_k100_e12_l5_o64p32D:pl g64 | K256 ef50 th200 m50 | K500 ef50 th300 m30 |
| 256 | 0.98 | hrnn_dp6 | sl_k100_e24_l5_o64p32kk:pl g64 | K256 ef200 th256 m50 | K500 ef20 th300 m50 |

### gist: 20 cells

| k | target | missing | arc_cfg | dp6_cfg | fast_cfg |
|---|---|---|---|---|---|
| 10 | 0.9 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e8_l3_o64p64D:pl g64 | K256 ef50 th256 m10 | K500 ef50 th500 m5 |
| 10 | 0.95 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e8_l5_o64p96D:pl g64 | K256 ef200 th200 m20 | K256 ef200 th200 m20 |
| 10 | 0.98 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e16_l3_o64p192kk:pl g64 | K256 ef200 th256 m30 | K500 ef200 th256 m30 |
| 10 | 0.99 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e12_l3_o64p256kk:pl g64 | K256 ef400 th200 m50 | K256 ef400 th200 m50 |
| 50 | 0.9 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e8_l5_o64p64D:pl g64 | K256 ef100 th200 m20 | K500 ef100 th200 m20 |
| 50 | 0.95 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e8_l5_o64p96D:pl g64 | K256 ef100 th256 m30 | K256 ef100 th256 m30 |
| 50 | 0.98 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e8_l5_o64p192D:pl g64 | K256 ef400 th256 m50 | K500 ef400 th256 m50 |
| 50 | 0.99 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e8_l5_o64p384D:pl g64 | K256 ef400 th200 m100 | K500 ef400 th200 m100 |
| 100 | 0.9 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e16_l5_o64p64D:pl g64 | K256 ef100 th256 m20 | K500 ef100 th500 m10 |
| 100 | 0.95 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e8_l5_o64p192D:pl g64 | K256 ef200 th200 m50 | K500 ef200 th300 m30 |
| 100 | 0.98 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e8_l5_o64p192D:pl g64 | K256 ef400 th200 m100 | K500 ef200 th500 m30 |
| 100 | 0.99 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e12_l5_o64p256kk:pl g64 | K256 ef400 th256 m100 | K500 ef200 th500 m50 |
| 256 | 0.9 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e8_l5_o64p32kk:pl g64 | K256 ef100 th256 m30 | K500 ef100 th256 m30 |
| 256 | 0.95 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e8_l5_o64p64kk:pl g64 | K256 ef400 th256 m50 | K500 ef400 th256 m50 |
| 256 | 0.98 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e8_l5_o64p192kk:pl g64 | K256 ef10 th256 m150 | K500 ef200 th500 m50 |
| 256 | 0.99 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e16_l5_o64p384D:pl g64 | K256 ef400 th256 m200 | K500 ef200 th500 m100 |
| 500 | 0.9 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e8_l3_o64p32kk:pl g64 | K500 ef50 th500 m20 | K500 ef50 th500 m20 |
| 500 | 0.95 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e8_l5_o64p64kk:pl g64 | K500 ef400 th500 m30 | K500 ef400 th500 m30 |
| 500 | 0.98 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e8_l5_o64p192D:pl g64 | K500 ef50 th500 m100 | K500 ef50 th500 m100 |
| 500 | 0.99 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e12_l2_o64p384D:pl g64 | K500 ef20 th500 m150 | K500 ef20 th500 m150 |

### t2i: 7 cells

| k | target | missing | arc_cfg | dp6_cfg | fast_cfg |
|---|---|---|---|---|---|
| 10 | 0.98 | hrnn_dp6 | sl_k100_e16_l3_o64p16kk:pl g64 | K256 ef50 th100 m30 | K50 ef20 th50 m50 |
| 10 | 0.99 | hrnn_dp6 | sl_k100_e8_l5_o64p32D:pl g64 | K256 ef10 th200 m30 | K500 ef10 th100 m50 |
| 50 | 0.95 | hrnn_dp6 | sl_k100_e16_l5_o64p16D:pl g64 | K256 ef20 th256 m10 | K100 ef50 th100 m20 |
| 100 | 0.9 | hrnn_dp6 | sl_k100_e24_l2_o64p4D:pl g64 | K256 ef10 th200 m10 | K500 ef20 th300 m5 |
| 100 | 0.99 | hrnn_dp6 | sl_k100_e16_l5_o64p64D:pl g64 | K256 ef100 th256 m50 | K500 ef100 th500 m20 |
| 256 | 0.9 | hrnn_dp6 | sl_k100_e24_l5_o64p8kk:pl g64 | K256 ef50 th256 m10 | K500 ef20 th500 m5 |
| 256 | 0.95 | hrnn_dp6 | sl_k100_e24_l5_o64p16kk:pl g64 | K256 ef20 th256 m30 | K500 ef50 th500 m10 |

### msmarco: 18 cells

| k | target | missing | arc_cfg | dp6_cfg | fast_cfg |
|---|---|---|---|---|---|
| 10 | 0.95 | hrnn_dp6 | sl_k100_e8_l2:pl g64 | K256 ef10 th20 m5 | K500 ef10 th20 m3 |
| 10 | 0.98 | hrnn_dp6 | sl_k100_e8_l2_o64p4D:pl g64 | K256 ef10 th100 m3 | K500 ef10 th50 m3 |
| 10 | 0.99 | hrnn_dp6 | sl_k100_e12_l5_o64p32kk:pl g64 | K256 ef20 th50 m10 | K500 ef20 th50 m5 |
| 50 | 0.95 | hrnn_dp6 | sl_k100_e12_l2_o64p8D:pl g64 | K256 ef10 th200 m3 | K500 ef10 th100 m5 |
| 50 | 0.98 | hrnn_dp6 | sl_k100_e16_l5_o64p32D:pl g64 | K256 ef20 th256 m3 | K500 ef10 th300 m3 |
| 50 | 0.99 | hrnn_dp6 | sl_k100_e16_l5_o64p32D:pl g64 | K256 ef50 th200 m10 | K500 ef20 th500 m3 |
| 100 | 0.9 | hrnn_dp6 | sl_k100_e12_l5_o64p8D:pl g64 | K256 ef10 th200 m3 | K500 ef10 th200 m3 |
| 100 | 0.95 | hrnn_dp6 | sl_k100_e24_l5_o64p16D:pl g64 | K256 ef20 th256 m3 | K500 ef10 th256 m3 |
| 100 | 0.98 | hrnn_dp6 | sl_k100_e24_l5_o64p32D:pl g64 | K256 ef50 th200 m20 | K500 ef20 th500 m3 |
| 100 | 0.99 | hrnn_dp6 | sl_k100_e16_l5_o64p64D:pl g64 | K256 ef20 th256 m30 | K500 ef20 th500 m10 |
| 256 | 0.9 | hrnn_dp6 | sl_k100_e24_l5_o64p16kk:pl g64 | K256 ef20 th256 m10 | K500 ef10 th500 m3 |
| 256 | 0.95 | hrnn_dp6 | sl_k100_e8_l2_o64p32kk:pl g64 | K256 ef10 th256 m30 | K500 ef20 th500 m5 |
| 256 | 0.98 | hrnn_dp6 | sl_k100_e8_l2_o64p64kk:pl g64 | K256 ef10 th256 m100 | K500 ef50 th500 m20 |
| 256 | 0.99 | hrnn_dp6 | sl_k100_e8_l2_o64p128kk:pl g64 | K256 ef20 th256 m150 | K500 ef10 th500 m50 |
| 500 | 0.9 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e12_l5_o64p16kk:pl g64 | K500 ef10 th500 m10 | K500 ef10 th500 m10 |
| 500 | 0.95 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e16_l5_o64p32kk:pl g64 | K500 ef50 th500 m20 | K500 ef50 th500 m20 |
| 500 | 0.98 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e24_l2_o64p96kk:pl g64 | K500 ef10 th500 m100 | K500 ef10 th500 m100 |
| 500 | 0.99 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e24_l5_o64p256kk:pl g64 | K500 ef50 th500 m150 | K500 ef50 th500 m150 |

### msong: 16 cells

| k | target | missing | arc_cfg | dp6_cfg | fast_cfg |
|---|---|---|---|---|---|
| 10 | 0.9 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e8_l5_o64p4kk:pl g64 | K256 ef20 th50 m10 | K256 ef20 th50 m10 |
| 10 | 0.95 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e8_l3_o64p16D:pl g64 | K256 ef20 th100 m10 | K500 ef20 th100 m10 |
| 10 | 0.98 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e8_l5_o64p32D:pl g64 | K256 ef20 th200 m10 | K500 ef20 th200 m10 |
| 10 | 0.99 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e8_l2_o64p32kk:pl g64 | K256 ef50 th256 m10 | K500 ef20 th500 m5 |
| 50 | 0.9 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e8_l5_o64p8D:pl g64 | K256 ef20 th100 m10 | K500 ef20 th100 m10 |
| 50 | 0.95 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e8_l5_o64p16D:pl g64 | K256 ef20 th200 m10 | K500 ef50 th300 m5 |
| 50 | 0.98 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e8_l5_o64p32D:pl g64 | K256 ef50 th200 m20 | K500 ef50 th300 m10 |
| 50 | 0.99 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e8_l5_o64p64D:pl g64 | K256 ef50 th256 m20 | K500 ef50 th256 m20 |
| 100 | 0.9 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e8_l5_o64p8D:pl g64 | K256 ef20 th256 m5 | K500 ef20 th256 m5 |
| 100 | 0.95 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e8_l5_o64p16D:pl g64 | K256 ef20 th256 m10 | K500 ef20 th256 m10 |
| 100 | 0.98 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e8_l5_o64p32D:pl g64 | K256 ef100 th200 m20 | K256 ef100 th200 m20 |
| 100 | 0.99 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e16_l5_o64p64D:pl g64 | K256 ef50 th256 m30 | K500 ef100 th300 m20 |
| 256 | 0.9 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e8_l5_o64p8kk:pl g64 | K256 ef20 th256 m10 | K500 ef20 th256 m10 |
| 256 | 0.95 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e8_l5_o64p16D:pl g64 | K256 ef20 th256 m20 | K500 ef10 th256 m20 |
| 256 | 0.98 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e8_l5_o64p32D:pl g64 | K256 ef100 th256 m30 | K500 ef100 th256 m30 |
| 256 | 0.99 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e8_l5_o64p64D:pl g64 | K256 ef100 th256 m50 | K500 ef100 th500 m20 |

### dbpedia: 16 cells

| k | target | missing | arc_cfg | dp6_cfg | fast_cfg |
|---|---|---|---|---|---|
| 10 | 0.9 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e24_l3_o64p8D:pl g64 | K256 ef20 th256 m5 | K100 ef20 th100 m10 |
| 10 | 0.95 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e16_l5_o64p32D:pl g64 | K256 ef100 th100 m20 | K500 ef50 th256 m10 |
| 10 | 0.98 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e24_l5_o64p64D:pl g64 | K256 ef200 th100 m100 | K500 ef100 th300 m30 |
| 10 | 0.99 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e24_l5_o64p192D:pl g64 | K256 ef200 th200 m50 | K256 ef200 th200 m50 |
| 50 | 0.9 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e16_l5_o64p16D:pl g64 | K256 ef20 th200 m10 | K500 ef20 th200 m10 |
| 50 | 0.95 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e24_l5_o64p32D:pl g64 | K256 ef50 th256 m20 | K500 ef50 th200 m20 |
| 50 | 0.98 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e24_l5_o64p64D:pl g64 | K256 ef200 th100 m100 | K500 ef100 th500 m20 |
| 50 | 0.99 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e24_l5_o64p128D:pl g64 | K256 ef400 th200 m100 | K500 ef400 th500 m30 |
| 100 | 0.9 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e24_l5_o64p16D:pl g64 | K256 ef20 th100 m30 | K500 ef20 th100 m30 |
| 100 | 0.95 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e24_l5_o64p32D:pl g64 | K256 ef100 th100 m50 | K500 ef50 th200 m30 |
| 100 | 0.98 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e24_l5_o64p64D:pl g64 | K256 ef200 th256 m50 | K500 ef100 th300 m50 |
| 100 | 0.99 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e24_l3_o64p128D:pl g64 | K256 ef200 th256 m150 | K500 ef200 th500 m50 |
| 256 | 0.9 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e24_l5_o64p16kk:pl g64 | K256 ef50 th256 m20 | K500 ef20 th300 m20 |
| 256 | 0.95 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e24_l2_o64p32kk:pl g64 | K256 ef100 th256 m50 | K500 ef50 th500 m20 |
| 256 | 0.98 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e8_l3_o64p64kk:pl g64 | K256 ef200 th256 m100 | K500 ef100 th500 m50 |
| 256 | 0.99 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e8_l3_o64p192kk:pl g64 | K256 ef400 th256 m200 | K500 ef200 th500 m100 |

### sift10m: 6 cells

| k | target | missing | arc_cfg | dp6_cfg | fast_cfg |
|---|---|---|---|---|---|
| 10 | 0.95 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e8_l5_o64p32D:pl g64 | K256 ef100 th100 m30 | (not listed; bestK ms 0.54272916 at K500) |
| 10 | 0.99 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e24_l5_o64p96D:pl g64 | K256 ef200 th256 m30 | (not listed; bestK ms 1.2693302 at K500) |
| 100 | 0.95 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e24_l5_o64p32D:pl g64 | K256 ef100 th256 m30 | (not listed; bestK ms 1.1350182 at K500) |
| 100 | 0.99 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e24_l5_o64p96D:pl g64 | K256 ef10 th256 m100 | (not listed; bestK ms 2.6422919 at K500) |
| 256 | 0.95 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e24_l5_o64p32D:pl g64 | K256 ef100 th256 m50 | (not listed; bestK ms 1.5961894 at K256) |
| 256 | 0.99 | arc_ft,hrnn_fast,hrnn_dp6 | sl_k100_e24_l5_o64p96D:pl g64 | K256 ef200 th256 m150 | (not listed; bestK ms 3.6844578 at K256) |

## Untimed HRNN cells to time, per set and index K (distinct (k, cell); sift10m lists only the DP-6 cells, its fastest-K cells are not stored)

- sift: K256: 6 cells; total 6
- gist: K256: 16 cells; K500: 17 cells; total 33
- t2i: K256: 7 cells; total 7
- msmarco: K256: 14 cells; K500: 4 cells; total 18
- msong: K256: 16 cells; K500: 14 cells; total 30
- dbpedia: K100: 1 cells; K256: 16 cells; K500: 14 cells; total 31
- sift10m: K256: 6 cells; total 6
