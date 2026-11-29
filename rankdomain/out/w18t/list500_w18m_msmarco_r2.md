# Arc-512 (list tier) against HRNN K = 500 on MSMARCO, one job (w18m_msmarco_r2, W-18 item 6)

Source `rankdomain/w18t_table.py list500 w18m_msmarco_r2`; Arc list tier (k_pd 256, up to 512 entries, continuation 64 from the --pd list), arc_search fast_tail 1; HRNN K timed [10, 50, 100, 256, 500] (served below 500, plain K = 500 file). Arc: fastest timed list cell reaching the target; K500: fastest timed K = 500 cell; ref: DP-6 (smallest served K >= 256 reaching the target, the matched index of the paper); fast: fastest over every timed K. Ratios HRNN ms / Arc ms.

| k | target | Arc cell | Arc ms | Arc recall | K500 cell | K500 ms | ratio K500 | ref cell | ratio ref | fast cell | ratio fast |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.9 | sl_k256_e8_l2:pl g128 | 0.121 | 0.9714 | K500 ef10 th10 m5 | 0.097 | 0.80 | K256 ef10 th10 m5 | 0.79 | K256 ef10 th10 m5 | 0.79 |
| 10 | 0.95 | sl_k256_e8_l2:pl g128 | 0.121 | 0.9714 | K500 ef10 th20 m3 | 0.100 | 0.82 | K256 ef10 th20 m5 | 0.85 | K500 ef10 th20 m3 | 0.82 |
| 10 | 0.98 | sl_k256_e8_l2_c64p4D:pl g128 | 0.133 | 0.9882 | K500 ef10 th50 m3 | 0.118 | 0.89 | K256 ef10 th100 m3 | 1.10 | K500 ef10 th50 m3 | 0.89 |
| 10 | 0.99 | sl_k256_e8_l5_c64p16D:pl g256 | 0.255 | 0.9920 | K500 ef20 th50 m5 | 0.166 | 0.65 | K256 ef20 th50 m10 | 0.75 | K500 ef20 th50 m5 | 0.65 |
| 50 | 0.9 | sl_k256_e8_l2:pl g128 | 0.122 | 0.9273 | K500 ef10 th100 m3 | 0.147 | 1.21 | K256 ef10 th100 m3 | 1.20 | K256 ef10 th100 m3 | 1.20 |
| 50 | 0.95 | sl_k256_e8_l2_c64p4D:pl g128 | 0.140 | 0.9543 | K500 ef10 th100 m5 | 0.168 | 1.20 | K256 ef10 th200 m3 | 1.46 | K500 ef10 th100 m5 | 1.20 |
| 50 | 0.98 | sl_k256_e8_l2_c64p4D:pl g512 | 0.186 | 0.9841 | K500 ef10 th300 m3 | 0.264 | 1.42 | K256 ef20 th256 m3 | 1.48 | K500 ef10 th300 m3 | 1.42 |
| 50 | 0.99 | sl_k256_e8_l2_c64p16D:pl g512 | 0.258 | 0.9920 | K500 ef20 th500 m3 | 0.414 | 1.61 | K256 ef50 th200 m10 | 1.90 | K500 ef20 th500 m3 | 1.61 |
| 100 | 0.9 | sl_k256_e8_l2:pl g256 | 0.150 | 0.9142 | K500 ef10 th200 m3 | 0.207 | 1.38 | K256 ef10 th200 m3 | 1.38 | K500 ef10 th200 m3 | 1.38 |
| 100 | 0.95 | sl_k256_e8_l2_c64p4D:pl g512 | 0.189 | 0.9538 | K500 ef10 th256 m3 | 0.239 | 1.27 | K256 ef20 th256 m3 | 1.48 | K500 ef10 th256 m3 | 1.27 |
| 100 | 0.98 | sl_k256_e12_l5_c64p16D:pl g512 | 0.331 | 0.9827 | K500 ef20 th500 m3 | 0.415 | 1.25 | K256 ef50 th200 m20 | 2.09 | K500 ef20 th500 m3 | 1.25 |
| 100 | 0.99 | sl_k256_e16_l5_c64p64D:pl g512 | 0.778 | 0.9956 | K500 ef20 th500 m10 | 0.727 | 0.93 | K256 ef20 th256 m30 | 1.25 | K500 ef20 th500 m10 | 0.93 |
| 256 | 0.9 | sl_k256_e16_l5_c64p8D:pl g512 | 0.359 | 0.9132 | K500 ef10 th500 m3 | 0.381 | 1.06 | K256 ef20 th256 m10 | 1.25 | K500 ef10 th500 m3 | 1.06 |
| 256 | 0.95 | sl_k256_e16_l5_c64p16D:pl g512 | 0.598 | 0.9529 | K500 ef20 th500 m5 | 0.514 | 0.86 | K256 ef10 th256 m30 | 1.61 | K500 ef20 th500 m5 | 0.86 |
| 256 | 0.98 | sl_k256_e16_l5_c64p64kk:pl g512 | 1.522 | 0.9893 | K500 ef50 th500 m20 | 1.269 | 0.83 | K256 ef10 th256 m100 | 1.67 | K500 ef50 th500 m20 | 0.83 |
| 256 | 0.99 | sl_k256_e12_l5_c64p96kk:pl g512 | 1.908 | 0.9920 | K500 ef50 th500 m50 | 2.374 | 1.24 | K256 ef20 th256 m150 | 1.83 | K500 ef50 th500 m50 | 1.24 |

Arc-512 against K500: 9 of 16 faster, median 1.13; against the matched index (ref): 13 of 16 faster, median 1.42; against the fastest index: 9 of 16 faster, median 1.13. Host: node36.

