# Order of the continuation, timed: power distance (D / kk) against plain distance (pl) (W-18 item 7)

Source `rankdomain/w18t_table.py popkey`; jobs `w18pk_<set>` (n2f_decode.sh count group, cells rankdomain/jobs/w18t/pk_<set>): Stage-1 grid (W 64, k_pd 100, E 8-24, L 2-5, patience 0-384) counted on the tuning half with the continuation in D, kk and pl order, SELECT 3 per family and target, the selection timed on the test half (ft). Power arm: families `sl pl` (no continuation) and `sl pl +o`; plain arm: `sl pl` and `sl pl +opl`. Timed: the fastest timed cell of the arm reaching the target on the test half; count: the lowest ndc of the arm reaching the target on the tuning half (every counted cell, the quantity of Table 7). Ratios plain / power.

## sift (node35)

| k | target | power: cell | ms | ndc | recall | plain: cell | ms | ndc | recall | ms plain / power | ndc plain / power | count (tuning): power ndc | plain ndc | ratio |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.95 | sl_k100_e12_l5_o64p16kk:pl g64 | 0.231 | 1292 | 0.9513 | sl_k100_e24_l5_o64p32pl:pl g64 | 0.348 | 2034 | 0.9625 | 1.51 | 1.57 | 1293 | 2029 | 1.57 |
| 10 | 0.99 | sl_k100_e8_l3_o64p64D:pl g64 | 0.443 | 2871 | 0.9926 | sl_k100_e24_l5_o64p96pl:pl g64 | 0.766 | 4281 | 0.9923 | 1.73 | 1.49 | 2833 | 4258 | 1.50 |
| 100 | 0.95 | sl_k100_e8_l5_o64p16kk:pl g64 | 0.509 | 2715 | 0.9545 | sl_k100_e24_l5_o64p32pl:pl g64 | 0.852 | 4435 | 0.9637 | 1.67 | 1.63 | 2691 | 4404 | 1.64 |
| 100 | 0.99 | sl_k100_e24_l5_o64p64D:pl g64 | 0.971 | 5124 | 0.9927 | sl_k100_e24_l5_o64p128pl:pl g64 | 1.654 | 8746 | 0.9913 | 1.70 | 1.71 | 5058 | 8711 | 1.72 |
| 256 | 0.95 | sl_k100_e12_l5_o64p16kk:pl g64 | 0.798 | 4175 | 0.9593 | sl_k100_e24_l2_o64p32pl:pl g64 | 1.375 | 6667 | 0.9619 | 1.72 | 1.60 | 4115 | 6631 | 1.61 |
| 256 | 0.99 | sl_k100_e16_l5_o64p64kk:pl g64 | 1.388 | 7219 | 0.9905 | sl_k100_e24_l3_o64p192pl:pl g64 | 2.885 | 14488 | 0.9917 | 2.08 | 2.01 | 7141 | 14476 | 2.03 |

## gist (gpu012)

| k | target | power: cell | ms | ndc | recall | plain: cell | ms | ndc | recall | ms plain / power | ndc plain / power | count (tuning): power ndc | plain ndc | ratio |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.95 | sl_k100_e12_l5_o64p96D:pl g64 | 1.774 | 5435 | 0.9567 | sl_k100_e8_l2_o64p192pl:pl g64 | 4.466 | 14334 | 0.9574 | 2.52 | 2.64 | 5101 | 14037 | 2.75 |
| 10 | 0.99 | sl_k100_e16_l5_o64p384kk:pl g64 | 4.872 | 14607 | 0.9970 | not reached (max timed recall 0.9783) | - | - | - | - | - | 8887 | not reached (max 0.9846) | - |
| 100 | 0.95 | sl_k100_e12_l5_o64p256kk:pl g64 | 5.691 | 17172 | 0.9901 | sl_k100_e8_l5_o64p192pl:pl g64 | 8.554 | 26703 | 0.9591 | 1.50 | 1.56 | 8283 | 25497 | 3.08 |
| 100 | 0.99 | sl_k100_e12_l5_o64p256kk:pl g64 | 5.691 | 17172 | 0.9901 | not reached (max timed recall 0.9823) | - | - | - | - | - | 16517 | not reached (max 0.9774) | - |
| 256 | 0.95 | sl_k100_e8_l3_o64p64kk:pl g64 | 4.156 | 12437 | 0.9517 | sl_k100_e8_l2_o64p192pl:pl g64 | 12.401 | 37918 | 0.9582 | 2.98 | 3.05 | 11809 | 35994 | 3.05 |
| 256 | 0.99 | sl_k100_e16_l5_o64p384kk:pl g64 | 8.948 | 27007 | 0.9935 | not reached (max timed recall 0.9759) | - | - | - | - | - | 25800 | not reached (max 0.9743) | - |

