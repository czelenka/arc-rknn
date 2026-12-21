# End-to-end cost of the k-distance code: the same configurations with the code and with exact radii

Source `rankdomain/n2c_codeabl.py`, results of the jobs n2c2_<set> (2026-10-18). Compact tier (k_ref 100, W 64), the cells of
Stage 1 timed in both arms in one job. code = 78 B code (82 B at k_max 500); exact = the exact r_k column in its place.
Medians over the cells timed in both arms; recall and precision are macro averages on the test half. The time of the exact
arm is that of a lookup in a separate array, not of an index that stores 1,024 B of floats per point.

| set | k | cells | recall code | recall exact | difference (median, max) | highest recall code | highest recall exact | precision code | precision exact | distance computations code / exact | time code / exact |
|---|---|---|---|---|---|---|---|---|---|---|---|
| SIFT | 10 | 17 | 0.9807 | 0.9807 | 0.0003, 0.0003 | 0.9997 | 1.0000 | 0.9975 | 0.9999 | 1.001 | 0.95 |
| SIFT | 50 | 17 | 0.9810 | 0.9810 | -0.0000, 0.0000 | 0.9999 | 1.0000 | 0.9973 | 1.0000 | 1.001 | 0.88 |
| SIFT | 100 | 17 | 0.9802 | 0.9820 | 0.0017, 0.0018 | 0.9981 | 0.9999 | 0.9935 | 0.9999 | 1.002 | 1.19 |
| SIFT | 256 | 17 | 0.9805 | 0.9838 | 0.0032, 0.0033 | 0.9966 | 0.9998 | 0.9952 | 1.0000 | 1.000 | 1.19 |
| T2I | 10 | 17 | 0.9826 | 0.9826 | 0.0000, 0.0001 | 1.0000 | 1.0000 | 0.9984 | 1.0000 | 1.000 | 0.89 |
| T2I | 50 | 14 | 0.9823 | 0.9822 | 0.0000, 0.0000 | 0.9999 | 0.9999 | 0.9973 | 1.0000 | 1.000 | 0.87 |
| T2I | 100 | 14 | 0.9814 | 0.9831 | 0.0017, 0.0018 | 0.9982 | 0.9999 | 0.9931 | 1.0000 | 1.001 | 0.90 |
| T2I | 256 | 17 | 0.9858 | 0.9898 | 0.0032, 0.0042 | 0.9966 | 0.9998 | 0.9947 | 1.0000 | 1.001 | 1.14 |
| MSMARCO | 10 | 14 | 0.9835 | 0.9885 | 0.0051, 0.0052 | 0.9949 | 1.0000 | 0.9984 | 1.0000 | 1.000 | 0.98 |
| MSMARCO | 50 | 20 | 0.9753 | 0.9753 | 0.0000, 0.0001 | 1.0000 | 1.0000 | 0.9972 | 0.9998 | 1.000 | 0.97 |
| MSMARCO | 100 | 17 | 0.9859 | 0.9874 | 0.0018, 0.0024 | 0.9978 | 0.9998 | 0.9936 | 1.0000 | 1.001 | 0.98 |
| MSMARCO | 256 | 14 | 0.9815 | 0.9845 | 0.0030, 0.0032 | 0.9958 | 0.9990 | 0.9944 | 1.0000 | 1.002 | 1.10 |
| SIFT, k_max 500 | 500 | 14 | 0.9716 | 0.9744 | 0.0029, 0.0030 | 0.9967 | 0.9997 | 0.9962 | 1.0000 | 1.001 | 1.22 |

## Fewest distance computations that reach a recall target, code / exact

Per arm the configuration with the fewest distance computations among those that reach the target (macro recall, test half);
ratio code / exact of these counts. 14 to 20 configurations per set and k, so a ratio away from 1 is one step of this grid:
the configuration that reaches the target with exact radii misses it with the code.

| set | k | 0.9 | 0.95 | 0.98 | 0.99 |
|---|---|---|---|---|---|
| SIFT | 10 | 1.000 (964 / 964) | 1.000 (1292 / 1291) | 1.001 (1913 / 1912) | 1.001 (2858 / 2856) |
| SIFT | 50 | 1.002 (1472 / 1469) | 1.001 (2042 / 2040) | 1.001 (2905 / 2903) | 1.001 (4108 / 4105) |
| SIFT | 100 | 1.002 (1908 / 1905) | 1.002 (2714 / 2708) | 1.002 (3723 / 3716) | 1.003 (5123 / 5109) |
| SIFT | 256 | 0.999 (3002 / 3005) | 1.002 (4174 / 4164) | 1.000 (5537 / 5536) | 1.000 (7211 / 7214) |
| T2I | 10 | 1.000 (535 / 535) | 1.000 (703 / 703) | 1.000 (979 / 979) | 1.000 (1347 / 1347) |
| T2I | 50 | 0.560 (746 / 1332) | 1.000 (1332 / 1332) | 1.001 (1839 / 1837) | 1.002 (1858 / 1855) |
| T2I | 100 | 1.002 (1000 / 998) | 1.002 (1715 / 1713) | 1.001 (2307 / 2304) | 1.368 (3177 / 2321) |
| T2I | 256 | 1.007 (1961 / 1948) | 0.998 (2608 / 2614) | 1.002 (3429 / 3423) | 1.308 (4485 / 3428) |
| MSMARCO | 10 | 1.000 (377 / 377) | 1.000 (377 / 377) | 1.000 (406 / 406) | 2.196 (1090 / 496) |
| MSMARCO | 50 | 1.000 (434 / 434) | 1.000 (609 / 609) | 1.003 (1397 / 1393) | 1.003 (1397 / 1393) |
| MSMARCO | 100 | 1.000 (862 / 861) | 1.006 (1352 / 1345) | 1.008 (2057 / 2040) | 1.004 (3068 / 3057) |
| MSMARCO | 256 | 1.008 (2561 / 2540) | 1.448 (3701 / 2556) | 0.997 (5206 / 5223) | 1.393 (7273 / 5223) |
| SIFT, k_max 500 | 500 | 1.000 (4270 / 4271) | 1.000 (5803 / 5804) | 1.001 (7544 / 7536) | 1.002 (9610 / 9593) |

52 combinations: within 1 % of 1 in 46, above 1.01 in 5 (largest 2.20), below 0.99 in 1 (smallest 0.56).
