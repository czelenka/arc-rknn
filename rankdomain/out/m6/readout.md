# Arc against HRNN at equal memory and at K = 100 (rankdomain/m6_readout.py)

Ratio = HRNN / Arc, above 1 = Arc ahead. time: fastest timed cell reaching the target on the test half; count: fewest distance computations of a grid cell reaching the target on the tuning half. '-' = no cell of this form reaches the target (count) or none was timed (time; ten cells per index, k and target are timed, chosen by the count over every theta).


## sift (check: all checks passed (WARN = not decidable or informational))

| k | target | Arc ms | Arc count | K32 (404 B): time, count | K50 cut 10 (388 B): time, count | K100 cut 10 (588 B): time, count | K100 cut 50 (748 B): time, count | K100 (948 B): time, count | K256 (2196 B): time, count | fastest HRNN index | theta < k: count lo / hi (K256) | timed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.9 | 0.1357 | 964 | 2.08, 2.64 | -, 4.14 | -, 4.14 | 1.65, 2.22 | 1.65, 2.22 | 1.61, 2.10 | K256 1.61 (K256 ef20 th256 m5) | - | none timed |
| 10 | 0.95 | 0.1951 | 1293 | 2.62, 3.44 | -, 6.95 | -, 6.95 | 1.97, 2.57 | 1.73, 2.33 | 1.71, 2.33 | K256 1.71 (K256 ef50 th100 m20) | - | none timed |
| 10 | 0.98 | 0.2976 | 1907 | 2.42, 3.23 | -, - | -, - | 2.33, 3.01 | 2.05, 2.62 | 1.79, 2.37 | K256 1.79 (K256 ef50 th200 m20) | - | none timed |
| 10 | 0.99 | 0.4306 | 2833 | 2.77, 3.58 | -, - | -, - | 2.25, 2.79 | 1.60, 2.53 | 1.47, 1.87 | K256 1.47 (K256 ef50 th256 m20) | - | none timed |
| 32 | 0.9 | 0.1890 | 1313 | 2.20, 2.82 | -, 6.84 | -, 6.84 | 1.88, 2.53 | 1.51, 1.90 | 1.52, 1.90 | K100 1.51 (K100 ef10 th100 m20) | 1.48 | 1.45 |
| 32 | 0.95 | 0.2784 | 1730 | 2.41, 3.44 | -, - | -, - | 2.49, 3.32 | 1.56, 2.16 | 1.56, 2.16 | K256 1.56 (K256 ef50 th100 m30) | 1.65 | 1.66 |
| 32 | 0.98 | 0.3854 | 2514 | 3.18, 4.13 | -, - | -, - | 2.53, 3.14 | 2.16, 2.85 | 1.65, 2.10 | K256 1.65 (K256 ef50 th256 m20) | 2.16 | 2.19 |
| 32 | 0.99 | 0.5589 | 3603 | 2.99, 3.72 | -, - | -, - | 2.20, 2.74 | 1.91, 2.34 | 1.49, 1.86 | K256 1.49 (K256 ef50 th256 m30) | 2.00 | 2.01 |
| 50 | 0.9 | 0.3042 | 1427 | n/a | -, 6.29 | -, 6.29 | 1.26, 2.33 | 1.11, 2.11 | 1.11, 2.11 | K100 1.11 (K100 ef50 th100 m20) | 1.48 | 1.52 |
| 50 | 0.95 | 0.3377 | 2010 | n/a | -, - | -, - | 2.06, 2.86 | 1.81, 2.48 | 1.59, 2.25 | K256 1.59 (K256 ef50 th200 m20) | 1.36 | 1.36 |
| 50 | 0.98 | 0.4442 | 2864 | n/a | -, - | -, - | 2.35, 2.99 | 2.35, 2.94 | 1.76, 2.21 | K256 1.76 (K256 ef100 th200 m30) | 2.12 | 2.15 |
| 50 | 0.99 | 0.6417 | 4063 | n/a | -, - | -, - | 3.39, 4.11 | 1.90, 2.42 | 1.68, 2.11 | K256 1.68 (K256 ef100 th200 m50) | 2.08 | 2.09 |
| 100 | 0.9 | 0.2989 | 1886 | n/a | n/a | -, - | 1.78, 2.43 | 1.46, 1.98 | 1.37, 1.89 | K256 1.37 (K256 ef50 th256 m10) | 1.28 | 1.30 |
| 100 | 0.95 | 0.4370 | 2691 | n/a | n/a | -, - | 2.22, 2.93 | 1.58, 2.15 | 1.47, 1.97 | K256 1.47 (K256 ef50 th256 m20) | 1.49 | 1.51 |
| 100 | 0.98 | 0.6122 | 3700 | n/a | n/a | -, - | -, 3.72 | 1.75, 2.28 | 1.62, 2.03 | K256 1.62 (K256 ef20 th200 m50) | 1.83 | none timed |
| 100 | 0.99 | 0.8620 | 5058 | n/a | n/a | -, - | -, 3.30 | 1.80, 2.25 | 1.48, 1.97 | K256 1.48 (K256 ef100 th256 m50) | 1.68 | none timed |

sift, K32 (404 B): reaches the target in 8 of 8 combinations (count); time ratio above 1 in 8 of 8 timed, median 2.52; count ratio median 3.44.

sift, K50 cut 10 (388 B): reaches the target in 4 of 12 combinations (count); time ratio above 1 in 0 of 0 timed; count ratio median 6.57.

sift, K100 cut 10 (588 B): reaches the target in 4 of 16 combinations (count); time ratio above 1 in 0 of 0 timed; count ratio median 6.57.

sift, K100 cut 50 (748 B): reaches the target in 16 of 16 combinations (count); time ratio above 1 in 14 of 14 timed, median 2.21; count ratio median 2.89.

sift, K100 (948 B): reaches the target in 16 of 16 combinations (count); time ratio above 1 in 16 of 16 timed, median 1.74; count ratio median 2.30.

sift, K256 (2196 B): reaches the target in 16 of 16 combinations (count); time ratio above 1 in 16 of 16 timed, median 1.57; count ratio median 2.10.

## gist (check: FAILED: T9 timer)

| k | target | Arc ms | Arc count | K32 (404 B): time, count | K50 cut 10 (388 B): time, count | K100 cut 10 (588 B): time, count | K100 cut 50 (748 B): time, count | K100 (948 B): time, count | K256 (2196 B): time, count | fastest HRNN index | theta < k: count lo / hi (K256) | timed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.9 | 1.2110 | 3835 | 4.46, 4.37 | -, - | -, 7.03 | 6.31, 3.81 | 3.73, 3.35 | 3.28, 3.28 | K256 3.28 (K256 ef50 th256 m10) | - | none timed |
| 10 | 0.95 | 1.6322 | 5101 | 5.57, 5.22 | -, - | -, - | 10.61, 4.85 | 4.03, 4.08 | 3.63, 3.74 | K256 3.63 (K256 ef200 th200 m20) | - | none timed |
| 10 | 0.98 | 2.8881 | 6593 | -, 6.32 | -, - | -, - | 5.99, 8.15 | 4.44, 4.93 | 3.11, 4.14 | K256 3.11 (K256 ef200 th256 m30) | - | none timed |
| 10 | 0.99 | 3.5180 | 8887 | -, - | -, - | -, - | -, 6.05 | 4.52, 5.10 | 3.20, 4.04 | K256 3.20 (K256 ef400 th200 m50) | - | none timed |
| 32 | 0.9 | 1.7446 | 5337 | 4.00, 4.17 | -, - | -, - | 3.77, 3.88 | 3.68, 3.57 | 3.13, 3.22 | K256 3.13 (K256 ef50 th200 m20) | 1.35 | 1.36 |
| 32 | 0.95 | 2.2257 | 6900 | 5.97, 6.04 | -, - | -, - | 4.85, 4.90 | 4.68, 4.71 | 3.45, 3.55 | K256 3.45 (K256 ef200 th200 m30) | 1.64 | 1.70 |
| 32 | 0.98 | 3.4047 | 10591 | -, - | -, - | -, - | 5.09, 5.07 | 4.27, 4.06 | 3.32, 3.39 | K256 3.32 (K256 ef400 th200 m50) | - | none timed |
| 32 | 0.99 | 4.0491 | 12562 | -, - | -, - | -, - | -, - | 4.23, 4.60 | 4.00, 4.00 | K256 4.00 (K256 ef200 th200 m100) | - | none timed |
| 50 | 0.9 | 2.0292 | 6252 | n/a | -, - | -, - | 3.75, 3.54 | 3.24, 3.33 | 2.77, 2.86 | K256 2.77 (K256 ef100 th200 m20) | 1.37 | 1.47 |
| 50 | 0.95 | 2.5611 | 7862 | n/a | -, - | -, - | 4.48, 4.61 | 4.20, 4.13 | 3.39, 3.45 | K256 3.39 (K256 ef100 th256 m30) | 1.48 | 1.57 |
| 50 | 0.98 | 3.8354 | 11751 | n/a | -, - | -, - | -, 4.96 | 4.15, 4.26 | 3.40, 3.51 | K256 3.40 (K256 ef400 th256 m50) | - | none timed |
| 50 | 0.99 | 5.7287 | 13802 | n/a | -, - | -, - | -, - | 4.43, 5.62 | 2.94, 3.81 | K256 2.94 (K256 ef400 th200 m100) | - | none timed |
| 100 | 0.9 | 2.7081 | 5901 | n/a | n/a | -, - | 3.32, 4.69 | 2.82, 4.20 | 2.50, 3.57 | K256 2.50 (K256 ef100 th256 m20) | 1.30 | 1.33 |
| 100 | 0.95 | 4.8438 | 8283 | n/a | n/a | -, - | -, 6.49 | 2.36, 4.37 | 2.22, 3.88 | K256 2.22 (K256 ef200 th200 m50) | 1.66 | none timed |
| 100 | 0.98 | 4.8438 | 14331 | n/a | n/a | -, - | -, - | 3.82, 4.03 | 3.54, 3.67 | K256 3.54 (K256 ef400 th200 m100) | - | none timed |
| 100 | 0.99 | 5.6202 | 16517 | n/a | n/a | -, - | -, - | 4.51, 4.96 | 3.51, 4.35 | K256 3.51 (K256 ef400 th256 m100) | - | none timed |

gist, K32 (404 B): reaches the target in 5 of 8 combinations (count); time ratio above 1 in 4 of 4 timed, median 5.01; count ratio median 5.22.

gist, K50 cut 10 (388 B): reaches the target in 0 of 12 combinations (count); time ratio above 1 in 0 of 0 timed.

gist, K100 cut 10 (588 B): reaches the target in 1 of 16 combinations (count); time ratio above 1 in 0 of 0 timed; count ratio median 7.03.

gist, K100 cut 50 (748 B): reaches the target in 12 of 16 combinations (count); time ratio above 1 in 9 of 9 timed, median 4.85; count ratio median 4.88.

gist, K100 (948 B): reaches the target in 16 of 16 combinations (count); time ratio above 1 in 16 of 16 timed, median 4.17; count ratio median 4.23.

gist, K256 (2196 B): reaches the target in 16 of 16 combinations (count); time ratio above 1 in 16 of 16 timed, median 3.30; count ratio median 3.62.

## msmarco (check: FAILED: T6 drift)

| k | target | Arc ms | Arc count | K32 (404 B): time, count | K50 cut 10 (388 B): time, count | K100 cut 10 (588 B): time, count | K100 cut 50 (748 B): time, count | K100 (948 B): time, count | K256 (2196 B): time, count | fastest HRNN index | theta < k: count lo / hi (K256) | timed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.9 | 0.1021 | 378 | 0.93, 1.02 | 0.92, 1.04 | 0.94, 1.04 | 0.94, 1.04 | 0.94, 1.04 | 0.91, 1.03 | K256 0.91 (K256 ef10 th10 m5) | - | none timed |
| 10 | 0.95 | 0.1021 | 378 | 0.99, 1.07 | -, 1.58 | -, 1.58 | 1.01, 1.12 | 1.01, 1.12 | 0.98, 1.09 | K256 0.98 (K256 ef10 th20 m5) | - | none timed |
| 10 | 0.98 | 0.1123 | 464 | 1.47, 1.37 | -, 2.31 | -, 2.31 | 1.70, 1.55 | 1.64, 1.52 | 1.45, 1.36 | K256 1.45 (K256 ef20 th30 m10) | - | none timed |
| 10 | 0.99 | 0.3402 | 1105 | 0.93, 0.90 | -, 1.82 | -, 1.82 | 0.81, 0.91 | 0.81, 0.91 | 0.55, 0.81 | K256 0.55 (K256 ef20 th50 m10) | - | none timed |
| 32 | 0.9 | 0.1011 | 378 | 1.24, 1.29 | -, 5.33 | -, 5.34 | 1.15, 1.22 | 1.15, 1.22 | 1.13, 1.21 | K256 1.13 (K256 ef10 th50 m3) | 1.39 | 1.10 |
| 32 | 0.95 | 0.1189 | 463 | 1.72, 2.16 | -, 6.10 | -, 6.10 | 1.61, 1.56 | 1.23, 1.34 | 1.21, 1.34 | K256 1.21 (K256 ef10 th100 m3) | 1.62 | 1.38 |
| 32 | 0.98 | 0.2170 | 724 | 3.42, 3.67 | -, 8.94 | -, 8.94 | 1.92, 2.09 | 1.69, 1.86 | 1.10, 1.23 | K256 1.10 (K256 ef20 th200 m3) | 2.98 | 3.10 |
| 32 | 0.99 | 0.3503 | 1152 | 3.91, 4.14 | -, - | -, - | 2.69, 2.85 | 1.35, 1.46 | 1.07, 1.24 | K256 1.07 (K256 ef20 th200 m10) | 2.63 | 3.65 |
| 50 | 0.9 | 0.1213 | 433 | n/a | -, 6.52 | -, 6.52 | 1.58, 1.66 | 1.20, 1.29 | 1.19, 1.28 | K256 1.19 (K256 ef10 th100 m3) | 1.81 | 1.89 |
| 50 | 0.95 | 0.1797 | 599 | n/a | -, 10.81 | -, 10.81 | 1.38, 2.04 | 1.14, 1.53 | 1.13, 1.25 | K256 1.13 (K256 ef10 th200 m3) | 2.94 | 2.97 |
| 50 | 0.98 | 0.4346 | 1379 | n/a | -, - | -, - | 2.17, 2.38 | 1.09, 1.22 | 0.63, 0.84 | K256 0.63 (K256 ef20 th256 m3) | 3.84 | 5.02 |
| 50 | 0.99 | 0.4346 | 1433 | n/a | -, - | -, - | 3.08, 3.21 | 1.77, 1.83 | 1.12, 1.35 | K256 1.12 (K256 ef50 th200 m10) | 4.41 | 5.39 |
| 100 | 0.9 | 0.2605 | 833 | n/a | n/a | -, 7.78 | 2.01, 2.22 | 0.99, 1.10 | 0.79, 0.90 | K256 0.79 (K256 ef10 th200 m3) | 2.47 | 2.55 |
| 100 | 0.95 | 0.4207 | 1389 | n/a | n/a | -, - | 2.24, 2.36 | 1.20, 1.24 | 0.65, 0.83 | K256 0.65 (K256 ef20 th256 m3) | 2.83 | 3.43 |
| 100 | 0.98 | 0.6515 | 2102 | n/a | n/a | -, - | -, 4.93 | 2.12, 2.20 | 1.06, 1.07 | K256 1.06 (K256 ef50 th200 m20) | 4.61 | none timed |
| 100 | 0.99 | 0.9788 | 3117 | n/a | n/a | -, - | -, - | 1.98, 2.05 | 0.99, 1.00 | K256 0.99 (K256 ef20 th256 m30) | - | none timed |

msmarco, K32 (404 B): reaches the target in 8 of 8 combinations (count); time ratio above 1 in 5 of 8 timed, median 1.35; count ratio median 1.33.

msmarco, K50 cut 10 (388 B): reaches the target in 9 of 12 combinations (count); time ratio above 1 in 0 of 1 timed, median 0.92; count ratio median 5.33.

msmarco, K100 cut 10 (588 B): reaches the target in 10 of 16 combinations (count); time ratio above 1 in 0 of 1 timed, median 0.94; count ratio median 5.72.

msmarco, K100 cut 50 (748 B): reaches the target in 15 of 16 combinations (count); time ratio above 1 in 12 of 14 timed, median 1.66; count ratio median 2.04.

msmarco, K100 (948 B): reaches the target in 16 of 16 combinations (count); time ratio above 1 in 13 of 16 timed, median 1.20; count ratio median 1.32.

msmarco, K256 (2196 B): reaches the target in 16 of 16 combinations (count); time ratio above 1 in 9 of 16 timed, median 1.06; count ratio median 1.15.

## msong (check: all checks passed (WARN = not decidable or informational))

| k | target | Arc ms | Arc count | K32 (404 B): time, count | K50 cut 10 (388 B): time, count | K100 cut 10 (588 B): time, count | K100 cut 50 (748 B): time, count | K100 (948 B): time, count | K256 (2196 B): time, count | fastest HRNN index | theta < k: count lo / hi (K256) | timed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.9 | 0.1296 | 679 | 2.05, 2.02 | -, 4.21 | -, 4.22 | 2.02, 2.02 | 1.89, 1.93 | 1.84, 1.87 | K256 1.84 (K256 ef20 th50 m10) | - | none timed |
| 10 | 0.95 | 0.2049 | 1029 | 2.59, 2.11 | -, 3.81 | -, 3.82 | 2.10, 2.11 | 1.80, 1.80 | 1.80, 1.79 | K256 1.80 (K256 ef20 th100 m10) | - | none timed |
| 10 | 0.98 | 0.2987 | 1523 | 3.16, 2.93 | -, 5.55 | -, 5.55 | 2.45, 2.27 | 2.17, 1.78 | 2.00, 1.77 | K256 2.00 (K256 ef20 th200 m10) | - | none timed |
| 10 | 0.99 | 0.3241 | 1557 | 3.01, 3.87 | -, - | -, - | 3.84, 3.64 | 2.87, 2.48 | 2.40, 2.14 | K256 2.40 (K256 ef50 th256 m10) | - | none timed |
| 32 | 0.9 | 0.2025 | 856 | 2.11, 2.21 | -, 4.59 | -, 4.60 | 1.79, 2.10 | 1.71, 1.99 | 1.65, 1.97 | K256 1.65 (K256 ef20 th256 m3) | 1.25 | 1.23 |
| 32 | 0.95 | 0.2721 | 1375 | 3.47, 3.24 | -, 6.15 | -, 6.15 | 2.37, 1.95 | 2.12, 1.95 | 1.92, 1.94 | K256 1.92 (K256 ef50 th256 m5) | 1.67 | 1.79 |
| 32 | 0.98 | 0.3847 | 1914 | 3.37, 3.15 | -, - | -, - | 3.24, 2.97 | 2.15, 2.02 | 2.03, 1.97 | K256 2.03 (K256 ef50 th256 m10) | 1.60 | 1.65 |
| 32 | 0.99 | 0.5591 | 1916 | 3.64, 4.97 | -, - | -, - | 3.04, 3.96 | 2.22, 2.64 | 1.82, 2.64 | K256 1.82 (K256 ef50 th200 m20) | 2.45 | 2.74 |
| 50 | 0.9 | 0.2269 | 1089 | n/a | -, 4.52 | -, 4.52 | 1.90, 2.03 | 1.64, 1.70 | 1.65, 1.69 | K100 1.64 (K100 ef20 th100 m10) | 1.45 | 1.46 |
| 50 | 0.95 | 0.3137 | 1575 | n/a | -, 7.35 | -, 7.35 | 2.33, 2.19 | 2.07, 1.72 | 1.93, 1.72 | K256 1.93 (K256 ef20 th200 m10) | 1.65 | 1.55 |
| 50 | 0.98 | 0.4384 | 2131 | n/a | -, - | -, - | 2.84, 2.66 | 2.59, 2.37 | 2.33, 1.97 | K256 2.33 (K256 ef50 th200 m20) | 1.78 | 1.59 |
| 50 | 0.99 | 0.6197 | 2192 | n/a | -, - | -, - | 2.91, 3.70 | 2.91, 3.69 | 1.95, 2.45 | K256 1.95 (K256 ef50 th256 m20) | 2.30 | 2.32 |
| 100 | 0.9 | 0.3005 | 1486 | n/a | n/a | -, 5.69 | 2.15, 2.22 | 1.92, 1.83 | 1.57, 1.53 | K256 1.57 (K256 ef20 th256 m5) | 1.45 | 1.37 |
| 100 | 0.95 | 0.4146 | 2016 | n/a | n/a | -, - | 3.01, 2.81 | 1.89, 1.77 | 1.77, 1.65 | K256 1.77 (K256 ef20 th256 m10) | 1.70 | 1.70 |
| 100 | 0.98 | 0.5530 | 2700 | n/a | n/a | -, - | 3.26, 3.01 | 2.60, 2.51 | 2.06, 1.95 | K256 2.06 (K256 ef100 th200 m20) | 1.54 | 1.58 |
| 100 | 0.99 | 0.7552 | 3608 | n/a | n/a | -, - | -, 4.21 | 2.49, 2.24 | 2.07, 1.86 | K256 2.07 (K256 ef50 th256 m30) | 2.26 | none timed |

msong, K32 (404 B): reaches the target in 8 of 8 combinations (count); time ratio above 1 in 8 of 8 timed, median 3.08; count ratio median 3.04.

msong, K50 cut 10 (388 B): reaches the target in 7 of 12 combinations (count); time ratio above 1 in 0 of 0 timed; count ratio median 4.59.

msong, K100 cut 10 (588 B): reaches the target in 8 of 16 combinations (count); time ratio above 1 in 0 of 0 timed; count ratio median 5.08.

msong, K100 cut 50 (748 B): reaches the target in 16 of 16 combinations (count); time ratio above 1 in 15 of 15 timed, median 2.45; count ratio median 2.47.

msong, K100 (948 B): reaches the target in 16 of 16 combinations (count); time ratio above 1 in 16 of 16 timed, median 2.14; count ratio median 1.97.

msong, K256 (2196 B): reaches the target in 16 of 16 combinations (count); time ratio above 1 in 16 of 16 timed, median 1.92; count ratio median 1.91.
