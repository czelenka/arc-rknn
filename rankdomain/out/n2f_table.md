# Fast-tail-decode re-time: per-job readout (n2f_*)

Source `rankdomain/n2f_table.py`, jobs `rankdomain/jobs/n2f_decode.sh`, partials `rankdomain/out/n2f_tab/<job>.{csv,md}`. code = original decode, ft = `arc_search --fast_tail 1` (same per-query results, only ms differs). Anchors: (a) code against the source job's ms of the same cells (accept: median within 5 %), (b) ft against the ft arm of the n2c2 job, (c) HRNN cells against the same cells in the source job and in n2c2. Ratios: HRNN ms / arc ms of the fastest arc cell reaching the target (macro recall, test half), split into count ratio x cost ratio; references: fast = HRNN's fastest timed cell at any K, dp6 = smallest served K >= 256 reaching the target (else plain K = 500).

# n2f_gist

## n2f_gist / s1 (1,000,000 x 960, 1000 test queries; variants ft; node23, AMD EPYC 7313 16-Core Processor)

- check_timing: FAILED: T4 repeat
- merge: hosts {'node23': 175}
- ft / source job s1_gistm (original decode) ms over 63 common cells: median 1.022, range 0.934-1.207.
- Anchor (c): HRNN cells / src job ms over 86 common cells: median 1.005, range 0.996-1.022; per K 256: 1.006 (1.003-1.012), 500: 1.003 (0.996-1.022).
- ft records vs original-decode records of the source job s1_gistm (every field but ms, 63 cells x 1000 queries; 26 cells not comparable): 0 differing records.
- dist_ns of the job (lifted d+2 hot / cold): 95.0 / 252.6.

### ns per distance computation (median over the timed cells)

| k | continuation order | cells | ft ns/ndc | code(src) ns/ndc | ft / code(src, other node) | col / code |
|---|---|---|---|---|---|---|
| 10 | none | 1 | 274.8 | 257.8 | 1.066 | - |
| 10 | D | 6 | 303.8 | 296.3 | 1.025 | - |
| 10 | kk | 10 | 320.7 | 312.9 | 1.025 | - |
| 50 | none | 1 | 276.5 | 258.1 | 1.071 | - |
| 50 | D | 16 | 316.0 | 306.7 | 1.030 | - |
| 50 | kk | 4 | 328.6 | 319.6 | 1.028 | - |
| 100 | none | 1 | 287.6 | 269.0 | 1.069 | - |
| 100 | D | 12 | 328.5 | 322.7 | 1.018 | - |
| 100 | kk | 14 | 326.0 | 338.3 | 0.964 | - |
| 256 | none | 1 | 304.5 | 294.0 | 1.036 | - |
| 256 | D | 1 | 334.7 | 336.9 | 0.993 | - |
| 256 | kk | 22 | 329.0 | 345.5 | 0.952 | - |

### Per-query split of the time (ns per distance computation by phase, ns per pop)

| variant | k | order | cells | beam | lists | continuation | pop | R2 |
|---|---|---|---|---|---|---|---|---|
| ft | 10 | D | 6 | 300.1 | 264.6 | 294.2 | 787 | 0.999 |
| ft | 10 | kk | 10 | 349.8 | 3.8 | 312.7 | 611 | 0.993 |
| ft | 50 | D | 16 | 316.2 | 131.8 | 309.1 | 559 | 0.999 |
| ft | 50 | kk | 4 | 77.8 | 620.0 | 330.7 | -15 | 0.995 |
| ft | 100 | D | 12 | 304.7 | 272.5 | 326.3 | 368 | 0.997 |
| ft | 100 | kk | 14 | 373.0 | -70.4 | 319.1 | 411 | 0.999 |
| ft | 256 | kk | 22 | 279.6 | 14.5 | 318.2 | 407 | 0.999 |

### Speed ratio HRNN ms / arc ms, reference fast (fastest timed HRNN cell at any K), count ratio, cost ratio (fastest cell of each side reaching the target)

| k | target | HRNN cell | HRNN ms | HRNN ns/ndc | ft arc ms | ft ratio | ft count | ft cost |
|---|---|---|---|---|---|---|---|---|
| 10 | 0.9 | K500 ef50 th500 m5 | 3.783 | 306.0 | 1.200 | 3.15 | 3.10 | 1.02 |
| 10 | 0.95 | K256 ef200 th200 m20 | 5.851 | 306.9 | 1.624 | 3.60 | 3.57 | 1.01 |
| 10 | 0.98 | K500 ef200 th256 m30 | 8.777 | 310.6 | 2.907 | 3.02 | 3.12 | 0.97 |
| 10 | 0.99 | K256 ef400 th200 m50 | 11.106 | 309.4 | 3.523 | 3.15 | 3.27 | 0.96 |
| 50 | 0.9 | K500 ef100 th200 m20 | 5.492 | 310.2 | 2.037 | 2.70 | 2.71 | 0.99 |
| 50 | 0.95 | K256 ef100 th256 m30 | 8.568 | 313.9 | 2.569 | 3.34 | 3.33 | 1.00 |
| 50 | 0.98 | K500 ef400 th256 m50 | 12.725 | 310.6 | 3.832 | 3.32 | 3.38 | 0.98 |
| 50 | 0.99 | K500 ef400 th200 m100 | 16.309 | 311.9 | 5.685 | 2.87 | 2.92 | 0.98 |
| 100 | 0.9 | K500 ef100 th500 m10 | 6.478 | 316.3 | 2.735 | 2.37 | 2.43 | 0.98 |
| 100 | 0.95 | K500 ef200 th300 m30 | 9.659 | 309.9 | 3.403 | 2.84 | 2.96 | 0.96 |
| 100 | 0.98 | K500 ef200 th500 m30 | 13.402 | 313.8 | 4.885 | 2.74 | 2.87 | 0.95 |
| 100 | 0.99 | K500 ef200 th500 m50 | 18.260 | 318.1 | 5.590 | 3.27 | 3.34 | 0.98 |
| 256 | 0.9 | K500 ef100 th256 m30 | 8.437 | 312.9 | 2.850 | 2.96 | 3.08 | 0.96 |
| 256 | 0.95 | K500 ef400 th256 m50 | 12.766 | 311.6 | 4.083 | 3.13 | 3.31 | 0.95 |
| 256 | 0.98 | K500 ef200 th500 m50 | 18.109 | 315.5 | 6.589 | 2.75 | 2.85 | 0.96 |
| 256 | 0.99 | K500 ef200 th500 m100 | 26.682 | 320.1 | 8.864 | 3.01 | 3.09 | 0.98 |

### Speed ratio HRNN ms / arc ms, reference dp6 (smallest served K >= 256 reaching the target, else plain K = 500), count ratio, cost ratio (fastest cell of each side reaching the target)

| k | target | HRNN cell | HRNN ms | HRNN ns/ndc | ft arc ms | ft ratio | ft count | ft cost |
|---|---|---|---|---|---|---|---|---|
| 10 | 0.9 | K256 ef50 th256 m10 | 3.925 | 312.2 | 1.200 | 3.27 | 3.16 | 1.04 |
| 10 | 0.95 | K256 ef200 th200 m20 | 5.851 | 306.9 | 1.624 | 3.60 | 3.57 | 1.01 |
| 10 | 0.98 | K256 ef200 th256 m30 | 8.875 | 311.3 | 2.907 | 3.05 | 3.15 | 0.97 |
| 10 | 0.99 | K256 ef400 th200 m50 | 11.106 | 309.4 | 3.523 | 3.15 | 3.27 | 0.96 |
| 50 | 0.9 | K256 ef100 th200 m20 | 5.549 | 310.8 | 2.037 | 2.72 | 2.73 | 1.00 |
| 50 | 0.95 | K256 ef100 th256 m30 | 8.568 | 313.9 | 2.569 | 3.34 | 3.33 | 1.00 |
| 50 | 0.98 | K256 ef400 th256 m50 | 12.866 | 311.9 | 3.832 | 3.36 | 3.40 | 0.99 |
| 50 | 0.99 | K256 ef400 th200 m100 | 16.614 | 315.9 | 5.685 | 2.92 | 2.94 | 1.00 |
| 100 | 0.9 | K256 ef100 th256 m20 | 6.701 | 318.2 | 2.735 | 2.45 | 2.49 | 0.98 |
| 100 | 0.95 | K256 ef200 th200 m50 | 10.608 | 318.1 | 3.403 | 3.12 | 3.17 | 0.98 |
| 100 | 0.98 | K256 ef400 th200 m100 | 16.912 | 321.6 | 4.885 | 3.46 | 3.54 | 0.98 |
| 100 | 0.99 | K256 ef400 th256 m100 | 19.563 | 324.8 | 5.590 | 3.50 | 3.51 | 1.00 |
| 256 | 0.9 | K256 ef100 th256 m30 | 8.588 | 314.6 | 2.850 | 3.01 | 3.12 | 0.97 |
| 256 | 0.95 | K256 ef400 th256 m50 | 12.856 | 311.6 | 4.083 | 3.15 | 3.33 | 0.95 |
| 256 | 0.98 | K256 ef20 th256 m150 | 23.068 | 321.3 | 6.589 | 3.50 | 3.57 | 0.98 |
| 256 | 0.99 | K256 ef400 th256 m200 | 27.946 | 323.8 | 8.864 | 3.15 | 3.20 | 0.99 |

## n2f_gist / k500 (1,000,000 x 960, 1000 test queries; variants code, ft; node10, AMD EPYC 7313 16-Core Processor)

- check_timing: FAILED: T4 repeat
- merge: hosts {'node10': 40}
- Anchor (a): code / source job p4m2_gist ms over 14 common cells: median 1.032, range 1.020-1.064 (within 5 %).
- ft / source job p4m2_gist (original decode) ms over 14 common cells: median 1.006, range 0.952-1.027.
- Anchor (c): HRNN cells / src job ms over 12 common cells: median 1.002, range 0.999-1.007; per K 500: 1.002 (0.999-1.007).
- ft vs code per-query records (every field but ms, within the job, 14 cells x 1000 queries): 0 differing records.
- ft records vs original-decode records of the source job p4m2_gist (every field but ms, 14 cells x 1000 queries; 0 cells not comparable): 0 differing records.
- dist_ns of the job (lifted d+2 hot / cold): 97.6 / 490.6.

### ns per distance computation (median over the timed cells)

| k | continuation order | cells | code ns/ndc | ft ns/ndc | ft / code | col / code |
|---|---|---|---|---|---|---|
| 500 | none | 1 | 301.7 | 298.7 | 0.990 | - |
| 500 | D | 7 | 342.6 | 336.7 | 0.983 | - |
| 500 | kk | 6 | 356.4 | 329.5 | 0.924 | - |

### Per-query split of the time (ns per distance computation by phase, ns per pop)

| variant | k | order | cells | beam | lists | continuation | pop | R2 |
|---|---|---|---|---|---|---|---|---|
| code | 500 | D | 7 | 243.3 | -263.7 | 322.3 | 699 | 1.000 |
| code | 500 | kk | 6 | 241.2 | -272.2 | 339.3 | 643 | 1.000 |
| ft | 500 | D | 7 | 92.5 | 164.8 | 324.6 | 443 | 1.000 |
| ft | 500 | kk | 6 | 324.9 | -437.9 | 317.0 | 556 | 1.000 |

### Speed ratio HRNN ms / arc ms, reference fast (fastest timed HRNN cell at any K), count ratio, cost ratio (fastest cell of each side reaching the target)

| k | target | HRNN cell | HRNN ms | HRNN ns/ndc | code arc ms | code ratio | code count | code cost | ft arc ms | ft ratio | ft count | ft cost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 500 | 0.9 | K500 ef50 th500 m20 | 10.111 | 314.4 | 4.255 | 2.38 | 2.67 | 0.89 | 3.924 | 2.58 | 2.67 | 0.96 |
| 500 | 0.95 | K500 ef400 th500 m30 | 14.122 | 312.2 | 5.902 | 2.39 | 2.73 | 0.88 | 5.436 | 2.60 | 2.73 | 0.95 |
| 500 | 0.98 | K500 ef10 th500 m100 | 26.458 | 322.8 | 8.635 | 3.06 | 3.25 | 0.94 | 8.507 | 3.11 | 3.25 | 0.96 |
| 500 | 0.99 | K500 ef20 th500 m150 | 33.043 | 325.7 | 11.405 | 2.90 | 3.09 | 0.94 | 10.996 | 3.00 | 3.09 | 0.97 |

### Speed ratio HRNN ms / arc ms, reference dp6 (smallest served K >= 256 reaching the target, else plain K = 500), count ratio, cost ratio (fastest cell of each side reaching the target)

| k | target | HRNN cell | HRNN ms | HRNN ns/ndc | code arc ms | code ratio | code count | code cost | ft arc ms | ft ratio | ft count | ft cost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 500 | 0.9 | K500 ef50 th500 m20 | 10.111 | 314.4 | 4.255 | 2.38 | 2.67 | 0.89 | 3.924 | 2.58 | 2.67 | 0.96 |
| 500 | 0.95 | K500 ef400 th500 m30 | 14.122 | 312.2 | 5.902 | 2.39 | 2.73 | 0.88 | 5.436 | 2.60 | 2.73 | 0.95 |
| 500 | 0.98 | K500 ef10 th500 m100 | 26.458 | 322.8 | 8.635 | 3.06 | 3.25 | 0.94 | 8.507 | 3.11 | 3.25 | 0.96 |
| 500 | 0.99 | K500 ef20 th500 m150 | 33.043 | 325.7 | 11.405 | 2.90 | 3.09 | 0.94 | 10.996 | 3.00 | 3.09 | 0.97 |


# n2f_msong

## n2f_msong / s1 (990,272 x 420, 1000 test queries; variants code, ft; node19, AMD EPYC 7313 16-Core Processor)

- check_timing: all checks passed (WARN = not decidable or informational)
- merge: hosts {'node19': 226}
- Anchor (a): code / source job p21_msong ms over 68 common cells: median 1.069, range 1.038-1.131 (OUTSIDE 5 %).
- ft / source job p21_msong (original decode) ms over 68 common cells: median 1.049, range 0.897-1.148.
- Anchor (c): HRNN cells / src job ms over 90 common cells: median 1.002, range 0.991-1.009; per K 256: 0.999 (0.991-1.009), 500: 1.004 (0.999-1.008).
- ft vs code per-query records (every field but ms, within the job, 68 cells x 1000 queries): 0 differing records.
- ft records vs original-decode records of the source job p21_msong (every field but ms, 68 cells x 1000 queries; 0 cells not comparable): 0 differing records.
- dist_ns of the job (lifted d+2 hot / cold): 42.5 / 178.4.

### ns per distance computation (median over the timed cells)

| k | continuation order | cells | code ns/ndc | ft ns/ndc | ft / code | col / code |
|---|---|---|---|---|---|---|
| 10 | none | 1 | 194.6 | 193.9 | 0.996 | - |
| 10 | D | 8 | 212.2 | 209.9 | 0.989 | - |
| 10 | kk | 8 | 216.1 | 213.4 | 0.988 | - |
| 50 | none | 1 | 192.6 | 199.3 | 1.034 | - |
| 50 | D | 6 | 211.7 | 212.9 | 1.006 | - |
| 50 | kk | 10 | 229.4 | 227.6 | 0.993 | - |
| 100 | none | 1 | 202.9 | 190.9 | 0.941 | - |
| 100 | D | 9 | 222.9 | 214.3 | 0.962 | - |
| 100 | kk | 7 | 264.8 | 226.4 | 0.855 | - |
| 256 | none | 1 | 217.3 | 205.8 | 0.947 | - |
| 256 | D | 11 | 241.7 | 237.2 | 0.981 | - |
| 256 | kk | 5 | 258.7 | 224.0 | 0.866 | - |

### Per-query split of the time (ns per distance computation by phase, ns per pop)

| variant | k | order | cells | beam | lists | continuation | pop | R2 |
|---|---|---|---|---|---|---|---|---|
| code | 10 | D | 8 | 179.7 | 197.5 | 204.9 | 448 | 0.998 |
| code | 10 | kk | 8 | 226.0 | 201.5 | 213.4 | 497 | 0.998 |
| code | 50 | D | 6 | 167.6 | 218.2 | 204.7 | 433 | 0.997 |
| code | 50 | kk | 10 | 231.1 | 167.3 | 220.2 | 468 | 0.999 |
| code | 100 | D | 9 | 153.4 | 197.9 | 209.8 | 513 | 0.998 |
| code | 100 | kk | 7 | 229.1 | 164.8 | 254.1 | 440 | 0.999 |
| code | 256 | D | 11 | 239.6 | 135.8 | 224.6 | 469 | 0.998 |
| code | 256 | kk | 5 | 210.0 | 254.4 | 249.2 | 518 | 0.998 |
| ft | 10 | D | 8 | 173.5 | 138.9 | 206.8 | 476 | 0.997 |
| ft | 10 | kk | 8 | 224.8 | 205.5 | 210.5 | 522 | 0.999 |
| ft | 50 | D | 6 | 181.4 | 201.4 | 204.9 | 469 | 0.998 |
| ft | 50 | kk | 10 | 240.2 | 148.2 | 219.0 | 544 | 0.999 |
| ft | 100 | D | 9 | 149.0 | 203.1 | 204.3 | 408 | 0.998 |
| ft | 100 | kk | 7 | 196.7 | 120.7 | 215.5 | 430 | 0.998 |
| ft | 256 | D | 11 | 254.8 | -18.8 | 221.7 | 479 | 0.999 |
| ft | 256 | kk | 5 | 228.3 | 79.9 | 214.0 | 420 | 0.998 |

### Speed ratio HRNN ms / arc ms, reference fast (fastest timed HRNN cell at any K), count ratio, cost ratio (fastest cell of each side reaching the target)

| k | target | HRNN cell | HRNN ms | HRNN ns/ndc | code arc ms | code ratio | code count | code cost | ft arc ms | ft ratio | ft count | ft cost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.9 | K256 ef20 th50 m10 | 0.238 | 187.6 | 0.136 | 1.75 | 1.87 | 0.94 | 0.135 | 1.76 | 1.87 | 0.94 |
| 10 | 0.95 | K500 ef20 th100 m10 | 0.363 | 196.8 | 0.216 | 1.68 | 1.72 | 0.97 | 0.216 | 1.68 | 1.72 | 0.98 |
| 10 | 0.98 | K500 ef20 th200 m10 | 0.585 | 206.8 | 0.321 | 1.82 | 1.86 | 0.98 | 0.318 | 1.84 | 1.86 | 0.99 |
| 10 | 0.99 | K500 ef20 th500 m5 | 0.739 | 207.2 | 0.347 | 2.13 | 2.24 | 0.95 | 0.342 | 2.16 | 2.24 | 0.96 |
| 50 | 0.9 | K500 ef20 th100 m10 | 0.364 | 197.4 | 0.238 | 1.53 | 1.58 | 0.97 | 0.244 | 1.49 | 1.58 | 0.94 |
| 50 | 0.95 | K500 ef50 th300 m5 | 0.572 | 196.2 | 0.335 | 1.71 | 1.82 | 0.94 | 0.336 | 1.70 | 1.84 | 0.93 |
| 50 | 0.98 | K500 ef50 th300 m10 | 0.859 | 207.6 | 0.465 | 1.85 | 1.88 | 0.98 | 0.471 | 1.82 | 1.88 | 0.97 |
| 50 | 0.99 | K500 ef50 th256 m20 | 1.179 | 219.5 | 0.655 | 1.80 | 1.77 | 1.02 | 0.665 | 1.77 | 1.77 | 1.00 |
| 100 | 0.9 | K500 ef20 th256 m5 | 0.451 | 199.8 | 0.332 | 1.36 | 1.49 | 0.91 | 0.315 | 1.43 | 1.49 | 0.96 |
| 100 | 0.95 | K500 ef20 th256 m10 | 0.703 | 211.2 | 0.456 | 1.54 | 1.60 | 0.97 | 0.432 | 1.63 | 1.62 | 1.01 |
| 100 | 0.98 | K256 ef100 th200 m20 | 1.134 | 215.7 | 0.591 | 1.92 | 1.93 | 1.00 | 0.592 | 1.91 | 1.93 | 0.99 |
| 100 | 0.99 | K500 ef100 th300 m20 | 1.419 | 216.5 | 0.846 | 1.68 | 1.79 | 0.94 | 0.783 | 1.81 | 1.79 | 1.01 |
| 256 | 0.9 | K500 ef20 th256 m10 | 0.702 | 210.8 | 0.577 | 1.22 | 1.49 | 0.82 | 0.496 | 1.42 | 1.49 | 0.95 |
| 256 | 0.95 | K500 ef20 th256 m20 | 1.094 | 221.5 | 0.714 | 1.53 | 1.63 | 0.94 | 0.666 | 1.64 | 1.63 | 1.01 |
| 256 | 0.98 | K500 ef100 th256 m30 | 1.618 | 220.3 | 0.934 | 1.73 | 1.88 | 0.92 | 0.904 | 1.79 | 1.88 | 0.95 |
| 256 | 0.99 | K500 ef100 th500 m20 | 1.973 | 223.3 | 1.194 | 1.65 | 1.77 | 0.93 | 1.170 | 1.69 | 1.77 | 0.95 |

### Speed ratio HRNN ms / arc ms, reference dp6 (smallest served K >= 256 reaching the target, else plain K = 500), count ratio, cost ratio (fastest cell of each side reaching the target)

| k | target | HRNN cell | HRNN ms | HRNN ns/ndc | code arc ms | code ratio | code count | code cost | ft arc ms | ft ratio | ft count | ft cost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.9 | K256 ef20 th50 m10 | 0.238 | 187.6 | 0.136 | 1.75 | 1.87 | 0.94 | 0.135 | 1.76 | 1.87 | 0.94 |
| 10 | 0.95 | K256 ef20 th100 m10 | 0.367 | 198.6 | 0.216 | 1.69 | 1.72 | 0.98 | 0.216 | 1.70 | 1.72 | 0.99 |
| 10 | 0.98 | K256 ef20 th200 m10 | 0.597 | 210.9 | 0.321 | 1.86 | 1.86 | 1.00 | 0.318 | 1.88 | 1.86 | 1.01 |
| 10 | 0.99 | K256 ef50 th256 m10 | 0.780 | 207.2 | 0.347 | 2.25 | 2.36 | 0.95 | 0.342 | 2.28 | 2.36 | 0.96 |
| 50 | 0.9 | K256 ef20 th100 m10 | 0.373 | 202.3 | 0.238 | 1.57 | 1.58 | 0.99 | 0.244 | 1.53 | 1.58 | 0.97 |
| 50 | 0.95 | K256 ef20 th200 m10 | 0.607 | 214.3 | 0.335 | 1.81 | 1.76 | 1.03 | 0.336 | 1.81 | 1.78 | 1.01 |
| 50 | 0.98 | K256 ef50 th200 m20 | 1.020 | 220.2 | 0.465 | 2.19 | 2.11 | 1.04 | 0.471 | 2.17 | 2.11 | 1.03 |
| 50 | 0.99 | K256 ef50 th256 m20 | 1.205 | 224.0 | 0.655 | 1.84 | 1.77 | 1.04 | 0.665 | 1.81 | 1.77 | 1.02 |
| 100 | 0.9 | K256 ef20 th256 m5 | 0.467 | 205.9 | 0.332 | 1.40 | 1.49 | 0.94 | 0.315 | 1.48 | 1.49 | 0.99 |
| 100 | 0.95 | K256 ef20 th256 m10 | 0.730 | 219.2 | 0.456 | 1.60 | 1.60 | 1.00 | 0.432 | 1.69 | 1.62 | 1.04 |
| 100 | 0.98 | K256 ef100 th200 m20 | 1.134 | 215.7 | 0.591 | 1.92 | 1.93 | 1.00 | 0.592 | 1.91 | 1.93 | 0.99 |
| 100 | 0.99 | K256 ef50 th256 m30 | 1.554 | 231.5 | 0.846 | 1.84 | 1.83 | 1.00 | 0.783 | 1.98 | 1.83 | 1.08 |
| 256 | 0.9 | K256 ef20 th256 m10 | 0.715 | 214.8 | 0.577 | 1.24 | 1.49 | 0.83 | 0.496 | 1.44 | 1.49 | 0.97 |
| 256 | 0.95 | K256 ef10 th256 m20 | 1.118 | 226.5 | 0.714 | 1.57 | 1.63 | 0.96 | 0.666 | 1.68 | 1.63 | 1.03 |
| 256 | 0.98 | K256 ef100 th256 m30 | 1.635 | 222.4 | 0.934 | 1.75 | 1.88 | 0.93 | 0.904 | 1.81 | 1.88 | 0.96 |
| 256 | 0.99 | K256 ef100 th256 m50 | 2.193 | 232.2 | 1.194 | 1.84 | 1.89 | 0.97 | 1.170 | 1.87 | 1.89 | 0.99 |

## n2f_msong / k65 (990,272 x 420, 1000 test queries; variants code, ft; node19, AMD EPYC 7313 16-Core Processor)

- check_timing: all checks passed (WARN = not decidable or informational)
- merge: hosts {'node19': 34}
- ft vs code per-query records (every field but ms, within the job, 17 cells x 1000 queries): 0 differing records.
- dist_ns of the job (lifted d+2 hot / cold): 42.1 / 167.6.

### ns per distance computation (median over the timed cells)

| k | continuation order | cells | code ns/ndc | ft ns/ndc | ft / code | col / code |
|---|---|---|---|---|---|---|
| 65 | none | 1 | 199.0 | 192.6 | 0.968 | - |
| 65 | D | 6 | 215.2 | 211.6 | 0.984 | - |
| 65 | kk | 10 | 261.3 | 221.0 | 0.846 | - |

### Per-query split of the time (ns per distance computation by phase, ns per pop)

| variant | k | order | cells | beam | lists | continuation | pop | R2 |
|---|---|---|---|---|---|---|---|---|
| code | 65 | D | 6 | 168.8 | 243.4 | 203.2 | 425 | 0.998 |
| code | 65 | kk | 10 | 257.2 | 45.8 | 255.7 | 522 | 0.999 |
| ft | 65 | D | 6 | 173.0 | 177.3 | 204.4 | 450 | 0.998 |
| ft | 65 | kk | 10 | 151.4 | 285.6 | 210.3 | 457 | 0.999 |

### k = 65 end to end (fastest cell reaching each target; code-only reference: p4_code_arms.csv set msong_holdout2, arm base)

| variant | target | cell | ms | macro recall | micro recall | macro precision | micro precision | precision diff to code-only (macro / micro) | flag > 0.002 |
|---|---|---|---|---|---|---|---|---|---|
| code-only | - | - | - | 0.9976 | 0.9975 | 0.9901 | 0.9900 | - | - |
| code | 0.9 | sl_k100_e8_l5_o64p8D g64 | 0.2812 | 0.9286 | 0.9385 | 0.9904 | 0.9905 | +0.0003 / +0.0005 | ok |
| code | 0.95 | sl_k100_e8_l5_o64p16D g64 | 0.3690 | 0.9648 | 0.9689 | 0.9902 | 0.9902 | +0.0001 / +0.0003 | ok |
| code | 0.98 | sl_k100_e8_l5_o64p32D g64 | 0.5203 | 0.9861 | 0.9866 | 0.9902 | 0.9901 | +0.0000 / +0.0001 | ok |
| code | 0.99 | sl_k100_e8_l5_o64p64D g64 | 0.6973 | 0.9937 | 0.9936 | 0.9901 | 0.9900 | -0.0000 / +0.0000 | ok |
| code | 0.995 | sl_k100_e8_l5_o64p96kk g64 | 1.0377 | 0.9960 | 0.9957 | 0.9901 | 0.9900 | -0.0000 / -0.0000 | ok |
| ft | 0.9 | sl_k100_e8_l5_o64p8D g64 | 0.2676 | 0.9286 | 0.9385 | 0.9904 | 0.9905 | +0.0003 / +0.0005 | ok |
| ft | 0.95 | sl_k100_e8_l5_o64p16D g64 | 0.3682 | 0.9648 | 0.9689 | 0.9902 | 0.9902 | +0.0001 / +0.0003 | ok |
| ft | 0.98 | sl_k100_e8_l5_o64p32D g64 | 0.5044 | 0.9861 | 0.9866 | 0.9902 | 0.9901 | +0.0000 / +0.0001 | ok |
| ft | 0.99 | sl_k100_e12_l5_o64p64D g64 | 0.6991 | 0.9938 | 0.9936 | 0.9901 | 0.9900 | +0.0000 / +0.0000 | ok |
| ft | 0.995 | sl_k100_e16_l5_o64p96kk g64 | 0.8899 | 0.9962 | 0.9958 | 0.9901 | 0.9900 | -0.0000 / -0.0000 | ok |


# n2f_dbpedia

## n2f_dbpedia / s1 (973,000 x 1536, 1000 test queries; variants code, ft; node18, AMD EPYC 7313 16-Core Processor)

- check_timing: all checks passed (WARN = not decidable or informational)
- merge: hosts {'node18': 220}
- Anchor (a): code / source job p21_dbpedia ms over 64 common cells: median 1.030, range 1.008-1.064 (within 5 %).
- ft / source job p21_dbpedia (original decode) ms over 64 common cells: median 1.025, range 0.952-1.191.
- Anchor (c): HRNN cells / src job ms over 92 common cells: median 1.008, range 1.005-1.018; per K 100: 1.011 (1.011-1.012), 256: 1.009 (1.005-1.018), 500: 1.008 (1.005-1.011).
- ft vs code per-query records (every field but ms, within the job, 64 cells x 1000 queries): 0 differing records.
- ft records vs original-decode records of the source job p21_dbpedia (every field but ms, 64 cells x 1000 queries; 0 cells not comparable): 0 differing records.
- dist_ns of the job (lifted d+2 hot / cold): 166.1 / 333.2.

### ns per distance computation (median over the timed cells)

| k | continuation order | cells | code ns/ndc | ft ns/ndc | ft / code | col / code |
|---|---|---|---|---|---|---|
| 10 | none | 1 | 359.7 | 361.8 | 1.006 | - |
| 10 | D | 13 | 386.7 | 388.4 | 1.004 | - |
| 10 | kk | 2 | 379.4 | 380.4 | 1.003 | - |
| 50 | none | 1 | 362.0 | 361.0 | 0.997 | - |
| 50 | D | 13 | 388.5 | 392.4 | 1.010 | - |
| 50 | kk | 3 | 395.9 | 394.8 | 0.997 | - |
| 100 | none | 1 | 371.6 | 363.6 | 0.978 | - |
| 100 | D | 10 | 392.1 | 391.2 | 0.998 | - |
| 100 | kk | 6 | 420.3 | 397.7 | 0.946 | - |
| 256 | none | 1 | 395.1 | 379.5 | 0.960 | - |
| 256 | kk | 13 | 425.4 | 404.6 | 0.951 | - |

### Per-query split of the time (ns per distance computation by phase, ns per pop)

| variant | k | order | cells | beam | lists | continuation | pop | R2 |
|---|---|---|---|---|---|---|---|---|
| code | 10 | D | 13 | 372.8 | 501.5 | 374.9 | 543 | 0.999 |
| code | 10 | kk | 2 | 378.9 | 328.6 | 383.9 | 292 | 0.992 |
| code | 50 | D | 13 | 402.8 | 334.3 | 373.9 | 369 | 0.998 |
| code | 50 | kk | 3 | 383.3 | 580.4 | 378.9 | 654 | 0.999 |
| code | 100 | D | 10 | 350.7 | 571.1 | 376.9 | 448 | 0.998 |
| code | 100 | kk | 6 | 407.0 | 575.3 | 398.4 | 657 | 1.000 |
| code | 256 | kk | 13 | 381.3 | 347.9 | 403.9 | 574 | 1.000 |
| ft | 10 | D | 13 | 414.3 | 345.1 | 377.0 | 386 | 0.998 |
| ft | 10 | kk | 2 | 375.9 | 433.4 | 359.1 | 1172 | 0.995 |
| ft | 50 | D | 13 | 350.3 | 518.1 | 383.7 | 296 | 0.996 |
| ft | 50 | kk | 3 | 401.0 | 106.5 | 385.0 | 568 | 0.999 |
| ft | 100 | D | 10 | 392.4 | 508.8 | 379.6 | 379 | 0.999 |
| ft | 100 | kk | 6 | 391.7 | 324.4 | 388.0 | 427 | 0.997 |
| ft | 256 | kk | 13 | 353.7 | 884.3 | 384.6 | 516 | 0.998 |

### Speed ratio HRNN ms / arc ms, reference fast (fastest timed HRNN cell at any K), count ratio, cost ratio (fastest cell of each side reaching the target)

| k | target | HRNN cell | HRNN ms | HRNN ns/ndc | code arc ms | code ratio | code count | code cost | ft arc ms | ft ratio | ft count | ft cost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.9 | K100 ef20 th100 m10 | 0.486 | 339.7 | 0.337 | 1.44 | 1.58 | 0.91 | 0.386 | 1.26 | 1.58 | 0.80 |
| 10 | 0.95 | K500 ef50 th256 m10 | 1.019 | 345.3 | 0.622 | 1.64 | 1.78 | 0.92 | 0.624 | 1.63 | 1.78 | 0.92 |
| 10 | 0.98 | K500 ef100 th300 m30 | 2.355 | 363.8 | 1.020 | 2.31 | 2.45 | 0.94 | 1.025 | 2.30 | 2.44 | 0.94 |
| 10 | 0.99 | K256 ef200 th200 m50 | 2.941 | 366.1 | 2.297 | 1.28 | 1.35 | 0.95 | 2.310 | 1.27 | 1.35 | 0.94 |
| 50 | 0.9 | K500 ef20 th200 m10 | 0.735 | 350.3 | 0.655 | 1.12 | 1.23 | 0.91 | 0.652 | 1.13 | 1.23 | 0.92 |
| 50 | 0.95 | K500 ef50 th200 m20 | 1.267 | 354.4 | 0.969 | 1.31 | 1.43 | 0.92 | 0.966 | 1.31 | 1.43 | 0.92 |
| 50 | 0.98 | K500 ef100 th500 m20 | 2.597 | 364.4 | 1.498 | 1.73 | 1.88 | 0.92 | 1.489 | 1.74 | 1.89 | 0.92 |
| 50 | 0.99 | K500 ef400 th500 m30 | 4.604 | 365.1 | 2.246 | 2.05 | 2.19 | 0.94 | 2.263 | 2.03 | 2.19 | 0.93 |
| 100 | 0.9 | K500 ef10 th100 m30 | 0.940 | 354.2 | 0.914 | 1.03 | 1.13 | 0.91 | 0.906 | 1.04 | 1.12 | 0.92 |
| 100 | 0.95 | K500 ef50 th200 m30 | 1.597 | 362.1 | 1.326 | 1.20 | 1.30 | 0.93 | 1.318 | 1.21 | 1.30 | 0.93 |
| 100 | 0.98 | K500 ef100 th300 m50 | 3.155 | 374.0 | 1.921 | 1.64 | 1.73 | 0.95 | 1.916 | 1.65 | 1.73 | 0.95 |
| 100 | 0.99 | K500 ef200 th500 m50 | 4.929 | 377.7 | 2.766 | 1.78 | 1.83 | 0.98 | 2.797 | 1.76 | 1.83 | 0.97 |
| 256 | 0.9 | K500 ef10 th300 m20 | 1.482 | 369.2 | 1.632 | 0.91 | 1.03 | 0.88 | 1.543 | 0.96 | 1.03 | 0.94 |
| 256 | 0.95 | K500 ef50 th500 m20 | 2.336 | 369.1 | 2.324 | 1.00 | 1.15 | 0.87 | 2.158 | 1.08 | 1.15 | 0.94 |
| 256 | 0.98 | K500 ef100 th500 m50 | 4.428 | 381.3 | 3.216 | 1.38 | 1.52 | 0.91 | 3.045 | 1.45 | 1.52 | 0.96 |
| 256 | 0.99 | K500 ef200 th500 m100 | 7.298 | 386.6 | 5.536 | 1.32 | 1.45 | 0.91 | 5.198 | 1.40 | 1.45 | 0.97 |

### Speed ratio HRNN ms / arc ms, reference dp6 (smallest served K >= 256 reaching the target, else plain K = 500), count ratio, cost ratio (fastest cell of each side reaching the target)

| k | target | HRNN cell | HRNN ms | HRNN ns/ndc | code arc ms | code ratio | code count | code cost | ft arc ms | ft ratio | ft count | ft cost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.9 | K256 ef20 th256 m5 | 0.593 | 342.3 | 0.337 | 1.76 | 1.91 | 0.92 | 0.386 | 1.53 | 1.91 | 0.80 |
| 10 | 0.95 | K256 ef100 th100 m20 | 1.116 | 344.2 | 0.622 | 1.79 | 1.96 | 0.92 | 0.624 | 1.79 | 1.96 | 0.91 |
| 10 | 0.98 | K256 ef200 th100 m100 | 2.895 | 363.9 | 1.020 | 2.84 | 3.01 | 0.94 | 1.025 | 2.82 | 3.00 | 0.94 |
| 10 | 0.99 | K256 ef200 th200 m50 | 2.941 | 366.1 | 2.297 | 1.28 | 1.35 | 0.95 | 2.310 | 1.27 | 1.35 | 0.94 |
| 50 | 0.9 | K256 ef20 th200 m10 | 0.746 | 357.4 | 0.655 | 1.14 | 1.22 | 0.93 | 0.652 | 1.14 | 1.22 | 0.94 |
| 50 | 0.95 | K256 ef50 th256 m20 | 1.502 | 365.1 | 0.969 | 1.55 | 1.64 | 0.95 | 0.966 | 1.56 | 1.64 | 0.95 |
| 50 | 0.98 | K256 ef200 th100 m100 | 2.900 | 364.6 | 1.498 | 1.94 | 2.10 | 0.92 | 1.489 | 1.95 | 2.11 | 0.92 |
| 50 | 0.99 | K256 ef400 th200 m100 | 5.079 | 372.0 | 2.246 | 2.26 | 2.37 | 0.95 | 2.263 | 2.24 | 2.37 | 0.95 |
| 100 | 0.9 | K256 ef20 th100 m30 | 0.963 | 363.6 | 0.914 | 1.05 | 1.12 | 0.94 | 0.906 | 1.06 | 1.12 | 0.95 |
| 100 | 0.95 | K256 ef100 th100 m50 | 1.684 | 363.0 | 1.326 | 1.27 | 1.37 | 0.93 | 1.318 | 1.28 | 1.37 | 0.93 |
| 100 | 0.98 | K256 ef200 th256 m50 | 3.384 | 373.8 | 1.921 | 1.76 | 1.85 | 0.95 | 1.916 | 1.77 | 1.85 | 0.95 |
| 100 | 0.99 | K256 ef200 th256 m150 | 6.176 | 390.9 | 2.766 | 2.23 | 2.21 | 1.01 | 2.797 | 2.21 | 2.21 | 1.00 |
| 256 | 0.9 | K256 ef50 th256 m20 | 1.506 | 366.2 | 1.632 | 0.92 | 1.05 | 0.88 | 1.543 | 0.98 | 1.05 | 0.93 |
| 256 | 0.95 | K256 ef100 th256 m50 | 2.887 | 377.5 | 2.324 | 1.24 | 1.39 | 0.89 | 2.158 | 1.34 | 1.39 | 0.96 |
| 256 | 0.98 | K256 ef200 th256 m100 | 4.863 | 381.2 | 3.216 | 1.51 | 1.67 | 0.91 | 3.045 | 1.60 | 1.67 | 0.96 |
| 256 | 0.99 | K256 ef400 th256 m200 | 8.172 | 385.6 | 5.536 | 1.48 | 1.63 | 0.91 | 5.198 | 1.57 | 1.63 | 0.97 |


# n2f_msmarco

## n2f_msmarco / s1 (999,000 x 1024, 500 test queries; variants ft; node29, AMD EPYC 7313 16-Core Processor)

- check_timing: all checks passed (WARN = not decidable or informational)
- merge: hosts {'node29': 154}
- ft / source job s1_msmarco (original decode) ms over 65 common cells: median 0.995, range 0.924-1.035.
- Anchor (b): ft / n2c2 job ft ms over 65 common cells: median 1.019, range 0.971-1.100.
- Anchor (c): HRNN cells / src job ms over 89 common cells: median 0.992, range 0.979-1.007; per K 256: 0.994 (0.989-1.007), 500: 0.989 (0.979-0.997).
- Anchor (c): HRNN cells / n2c2 job ms over 16 common cells: median 0.999, range 0.986-1.008; per K 256: 0.995 (0.994-0.996), 500: 1.000 (0.986-1.008).
- ft records vs original-decode records of the source job s1_msmarco (every field but ms, 65 cells x 500 queries; 0 cells not comparable): 0 differing records.
- ft records vs original-decode records of the n2c2 job (every field but ms, 65 cells x 500 queries; 0 cells not comparable): 0 differing records.
- dist_ns of the job (lifted d+2 hot / cold): 105.6 / 265.9.

### ns per distance computation (median over the timed cells)

| k | continuation order | cells | ft ns/ndc | code(src) ns/ndc | ft / code(src, other node) | col / code |
|---|---|---|---|---|---|---|
| 10 | none | 4 | 269.3 | 264.5 | 1.018 | - |
| 10 | D | 4 | 284.0 | 278.4 | 1.020 | - |
| 10 | kk | 6 | 314.0 | 317.7 | 0.988 | - |
| 50 | none | 4 | 280.8 | 276.5 | 1.016 | - |
| 50 | D | 10 | 319.9 | 315.4 | 1.014 | - |
| 50 | kk | 6 | 317.3 | 320.1 | 0.991 | - |
| 100 | none | 1 | 284.0 | 287.4 | 0.988 | - |
| 100 | D | 10 | 321.9 | 320.3 | 1.005 | - |
| 100 | kk | 6 | 331.7 | 353.7 | 0.938 | - |
| 256 | none | 1 | 303.9 | 311.3 | 0.976 | - |
| 256 | kk | 13 | 337.7 | 362.8 | 0.931 | - |

### Per-query split of the time (ns per distance computation by phase, ns per pop)

| variant | k | order | cells | beam | lists | continuation | pop | R2 |
|---|---|---|---|---|---|---|---|---|
| ft | 10 | D | 4 | 295.9 | 327.7 | 270.2 | 1889 | 0.979 |
| ft | 10 | kk | 6 | 314.8 | 310.1 | 308.8 | 633 | 1.000 |
| ft | 50 | D | 10 | 318.8 | 261.8 | 304.0 | 489 | 1.000 |
| ft | 50 | kk | 6 | 324.6 | 302.2 | 309.6 | 621 | 0.998 |
| ft | 100 | D | 10 | 329.8 | 254.1 | 303.0 | 531 | 0.998 |
| ft | 100 | kk | 6 | 433.2 | 164.2 | 330.2 | 716 | 0.992 |
| ft | 256 | kk | 13 | 365.1 | 356.4 | 314.6 | 516 | 0.999 |

### Speed ratio HRNN ms / arc ms, reference fast (fastest timed HRNN cell at any K), count ratio, cost ratio (fastest cell of each side reaching the target)

| k | target | HRNN cell | HRNN ms | HRNN ns/ndc | ft arc ms | ft ratio | ft count | ft cost |
|---|---|---|---|---|---|---|---|---|
| 10 | 0.9 | K256 ef10 th10 m5 | 0.093 | 241.2 | 0.099 | 0.95 | 1.03 | 0.92 |
| 10 | 0.95 | K500 ef10 th20 m3 | 0.097 | 241.9 | 0.099 | 0.98 | 1.06 | 0.93 |
| 10 | 0.98 | K500 ef10 th50 m3 | 0.114 | 249.0 | 0.113 | 1.01 | 1.13 | 0.90 |
| 10 | 0.99 | K500 ef20 th50 m5 | 0.164 | 257.8 | 0.341 | 0.48 | 0.58 | 0.82 |
| 50 | 0.9 | K256 ef10 th100 m3 | 0.144 | 259.5 | 0.122 | 1.17 | 1.28 | 0.92 |
| 50 | 0.95 | K500 ef10 th100 m5 | 0.166 | 269.6 | 0.183 | 0.91 | 1.01 | 0.90 |
| 50 | 0.98 | K500 ef10 th300 m3 | 0.260 | 278.3 | 0.445 | 0.58 | 0.67 | 0.87 |
| 50 | 0.99 | K500 ef20 th500 m3 | 0.407 | 280.9 | 0.445 | 0.92 | 1.04 | 0.88 |
| 100 | 0.9 | K500 ef10 th200 m3 | 0.204 | 274.4 | 0.263 | 0.78 | 0.86 | 0.90 |
| 100 | 0.95 | K500 ef10 th256 m3 | 0.237 | 278.1 | 0.432 | 0.55 | 0.62 | 0.88 |
| 100 | 0.98 | K500 ef20 th500 m3 | 0.411 | 283.8 | 0.663 | 0.62 | 0.70 | 0.88 |
| 100 | 0.99 | K500 ef20 th500 m10 | 0.725 | 304.2 | 1.000 | 0.73 | 0.78 | 0.93 |
| 256 | 0.9 | K500 ef10 th500 m3 | 0.377 | 287.5 | 0.855 | 0.44 | 0.51 | 0.86 |
| 256 | 0.95 | K500 ef20 th500 m5 | 0.513 | 294.7 | 1.235 | 0.41 | 0.47 | 0.88 |
| 256 | 0.98 | K500 ef50 th500 m20 | 1.262 | 305.9 | 1.755 | 0.72 | 0.79 | 0.91 |
| 256 | 0.99 | K500 ef10 th500 m50 | 2.354 | 312.7 | 2.456 | 0.96 | 1.04 | 0.93 |

### Speed ratio HRNN ms / arc ms, reference dp6 (smallest served K >= 256 reaching the target, else plain K = 500), count ratio, cost ratio (fastest cell of each side reaching the target)

| k | target | HRNN cell | HRNN ms | HRNN ns/ndc | ft arc ms | ft ratio | ft count | ft cost |
|---|---|---|---|---|---|---|---|---|
| 10 | 0.9 | K256 ef10 th10 m5 | 0.093 | 241.2 | 0.099 | 0.95 | 1.03 | 0.92 |
| 10 | 0.95 | K256 ef10 th20 m5 | 0.100 | 242.8 | 0.099 | 1.01 | 1.09 | 0.93 |
| 10 | 0.98 | K256 ef10 th100 m3 | 0.142 | 256.4 | 0.113 | 1.26 | 1.36 | 0.93 |
| 10 | 0.99 | K256 ef20 th50 m10 | 0.188 | 263.0 | 0.341 | 0.55 | 0.66 | 0.84 |
| 50 | 0.9 | K256 ef10 th100 m3 | 0.144 | 259.5 | 0.122 | 1.17 | 1.28 | 0.92 |
| 50 | 0.95 | K256 ef10 th200 m3 | 0.202 | 270.1 | 0.183 | 1.10 | 1.23 | 0.90 |
| 50 | 0.98 | K256 ef20 th256 m3 | 0.273 | 273.3 | 0.445 | 0.61 | 0.71 | 0.86 |
| 50 | 0.99 | K256 ef50 th200 m10 | 0.486 | 280.5 | 0.445 | 1.09 | 1.24 | 0.88 |
| 100 | 0.9 | K256 ef10 th200 m3 | 0.205 | 274.0 | 0.263 | 0.78 | 0.87 | 0.90 |
| 100 | 0.95 | K256 ef20 th256 m3 | 0.275 | 275.4 | 0.432 | 0.64 | 0.73 | 0.87 |
| 100 | 0.98 | K256 ef50 th200 m20 | 0.686 | 293.2 | 0.663 | 1.04 | 1.14 | 0.91 |
| 100 | 0.99 | K256 ef20 th256 m30 | 0.962 | 309.7 | 1.000 | 0.96 | 1.01 | 0.95 |
| 256 | 0.9 | K256 ef20 th256 m10 | 0.443 | 292.7 | 0.855 | 0.52 | 0.59 | 0.88 |
| 256 | 0.95 | K256 ef20 th256 m30 | 0.951 | 306.3 | 1.235 | 0.77 | 0.84 | 0.92 |
| 256 | 0.98 | K256 ef100 th256 m100 | 2.505 | 311.6 | 1.755 | 1.43 | 1.54 | 0.92 |
| 256 | 0.99 | K256 ef50 th256 m150 | 3.448 | 314.9 | 2.456 | 1.40 | 1.51 | 0.93 |

## n2f_msmarco / k500 (999,000 x 1024, 500 test queries; variants code, ft; node29, AMD EPYC 7313 16-Core Processor)

- check_timing: all checks passed (WARN = not decidable or informational)
- merge: hosts {'node29': 40}
- Anchor (a): code / source job p4m2_msmarco ms over 14 common cells: median 1.006, range 1.000-1.016 (within 5 %).
- ft / source job p4m2_msmarco (original decode) ms over 14 common cells: median 0.920, range 0.913-0.928.
- Anchor (c): HRNN cells / src job ms over 12 common cells: median 0.970, range 0.967-0.975; per K 500: 0.970 (0.967-0.975).
- ft vs code per-query records (every field but ms, within the job, 14 cells x 500 queries): 0 differing records.
- ft records vs original-decode records of the source job p4m2_msmarco (every field but ms, 14 cells x 500 queries; 0 cells not comparable): 0 differing records.
- dist_ns of the job (lifted d+2 hot / cold): 105.5 / 300.6.

### ns per distance computation (median over the timed cells)

| k | continuation order | cells | code ns/ndc | ft ns/ndc | ft / code | col / code |
|---|---|---|---|---|---|---|
| 500 | none | 1 | 323.0 | 298.8 | 0.925 | - |
| 500 | kk | 13 | 374.3 | 340.7 | 0.910 | - |

### Per-query split of the time (ns per distance computation by phase, ns per pop)

| variant | k | order | cells | beam | lists | continuation | pop | R2 |
|---|---|---|---|---|---|---|---|---|
| code | 500 | kk | 13 | 392.7 | 405.2 | 344.4 | 551 | 0.999 |
| ft | 500 | kk | 13 | 362.3 | 293.7 | 316.6 | 470 | 0.999 |

### Speed ratio HRNN ms / arc ms, reference fast (fastest timed HRNN cell at any K), count ratio, cost ratio (fastest cell of each side reaching the target)

| k | target | HRNN cell | HRNN ms | HRNN ns/ndc | code arc ms | code ratio | code count | code cost | ft arc ms | ft ratio | ft count | ft cost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 500 | 0.9 | K500 ef10 th500 m10 | 0.688 | 306.6 | 1.467 | 0.47 | 0.56 | 0.83 | 1.347 | 0.51 | 0.56 | 0.91 |
| 500 | 0.95 | K500 ef50 th500 m20 | 1.248 | 302.6 | 2.146 | 0.58 | 0.71 | 0.82 | 1.948 | 0.64 | 0.71 | 0.90 |
| 500 | 0.98 | K500 ef10 th500 m100 | 3.987 | 318.5 | 3.569 | 1.12 | 1.31 | 0.85 | 3.245 | 1.23 | 1.31 | 0.94 |
| 500 | 0.99 | K500 ef50 th500 m150 | 5.418 | 323.7 | 5.574 | 0.97 | 1.13 | 0.86 | 5.106 | 1.06 | 1.13 | 0.94 |

### Speed ratio HRNN ms / arc ms, reference dp6 (smallest served K >= 256 reaching the target, else plain K = 500), count ratio, cost ratio (fastest cell of each side reaching the target)

| k | target | HRNN cell | HRNN ms | HRNN ns/ndc | code arc ms | code ratio | code count | code cost | ft arc ms | ft ratio | ft count | ft cost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 500 | 0.9 | K500 ef10 th500 m10 | 0.688 | 306.6 | 1.467 | 0.47 | 0.56 | 0.83 | 1.347 | 0.51 | 0.56 | 0.91 |
| 500 | 0.95 | K500 ef50 th500 m20 | 1.248 | 302.6 | 2.146 | 0.58 | 0.71 | 0.82 | 1.948 | 0.64 | 0.71 | 0.90 |
| 500 | 0.98 | K500 ef10 th500 m100 | 3.987 | 318.5 | 3.569 | 1.12 | 1.31 | 0.85 | 3.245 | 1.23 | 1.31 | 0.94 |
| 500 | 0.99 | K500 ef50 th500 m150 | 5.418 | 323.7 | 5.574 | 0.97 | 1.13 | 0.86 | 5.106 | 1.06 | 1.13 | 0.94 |

## n2f_msmarco / k65 (999,000 x 1024, 500 test queries; variants code, ft; node29, AMD EPYC 7313 16-Core Processor)

- check_timing: all checks passed (WARN = not decidable or informational)
- merge: hosts {'node29': 34}
- ft vs code per-query records (every field but ms, within the job, 17 cells x 500 queries): 0 differing records.
- dist_ns of the job (lifted d+2 hot / cold): 108.0 / 301.1.

### ns per distance computation (median over the timed cells)

| k | continuation order | cells | code ns/ndc | ft ns/ndc | ft / code | col / code |
|---|---|---|---|---|---|---|
| 65 | none | 1 | 290.5 | 284.0 | 0.978 | - |
| 65 | D | 12 | 322.7 | 317.9 | 0.985 | - |
| 65 | kk | 4 | 367.2 | 330.2 | 0.899 | - |

### Per-query split of the time (ns per distance computation by phase, ns per pop)

| variant | k | order | cells | beam | lists | continuation | pop | R2 |
|---|---|---|---|---|---|---|---|---|
| code | 65 | D | 12 | 314.0 | 267.6 | 301.7 | 512 | 0.999 |
| code | 65 | kk | 4 | 356.6 | 391.9 | 342.0 | 644 | 0.999 |
| ft | 65 | D | 12 | 304.9 | 279.4 | 306.7 | 478 | 1.000 |
| ft | 65 | kk | 4 | 325.3 | 341.3 | 306.9 | 578 | 0.999 |

### k = 65 end to end (fastest cell reaching each target; code-only reference: p4_code_arms.csv set msmarco_holdout, arm base)

| variant | target | cell | ms | macro recall | micro recall | macro precision | micro precision | precision diff to code-only (macro / micro) | flag > 0.002 |
|---|---|---|---|---|---|---|---|---|---|
| code-only | - | - | - | 0.9980 | 0.9980 | 0.9876 | 0.9866 | - | - |
| code | 0.9 | sl_k100_e8_l2_o64p4D g64 | 0.1525 | 0.9133 | 0.9001 | 0.9892 | 0.9884 | +0.0016 / +0.0018 | ok |
| code | 0.95 | sl_k100_e16_l5_o64p16D g64 | 0.3245 | 0.9722 | 0.9709 | 0.9880 | 0.9874 | +0.0004 / +0.0008 | ok |
| code | 0.98 | sl_k100_e24_l5_o64p32D g64 | 0.5113 | 0.9888 | 0.9890 | 0.9878 | 0.9871 | +0.0002 / +0.0005 | ok |
| code | 0.99 | sl_k100_e24_l5_o64p64D g64 | 0.8004 | 0.9949 | 0.9950 | 0.9876 | 0.9866 | -0.0000 / +0.0000 | ok |
| code | 0.995 | sl_k100_e24_l3_o64p128kk g64 | 1.4476 | 0.9975 | 0.9973 | 0.9876 | 0.9866 | +0.0000 / +0.0000 | ok |
| ft | 0.9 | sl_k100_e8_l2_o64p4D g64 | 0.1491 | 0.9133 | 0.9001 | 0.9892 | 0.9884 | +0.0016 / +0.0018 | ok |
| ft | 0.95 | sl_k100_e16_l5_o64p16D g64 | 0.3160 | 0.9722 | 0.9709 | 0.9880 | 0.9874 | +0.0004 / +0.0008 | ok |
| ft | 0.98 | sl_k100_e24_l3_o64p32D g64 | 0.5080 | 0.9890 | 0.9892 | 0.9878 | 0.9871 | +0.0002 / +0.0005 | ok |
| ft | 0.99 | sl_k100_e24_l3_o64p64D g64 | 0.7895 | 0.9949 | 0.9950 | 0.9876 | 0.9866 | -0.0000 / +0.0000 | ok |
| ft | 0.995 | sl_k100_e24_l3_o64p128kk g64 | 1.3003 | 0.9975 | 0.9973 | 0.9876 | 0.9866 | +0.0000 / +0.0000 | ok |


# n2f_sift10m

## n2f_sift10m / s1 (10,000,000 x 128, 5000 test queries; variants code, ft; node42, AMD EPYC 7313 16-Core Processor)

- check_timing: all checks passed (WARN = not decidable or informational)
- merge: hosts {'node42': 78}
- Anchor (a): code / source job p23_sift10m_hm ms over 24 common cells: median 1.028, range 1.005-1.118 (within 5 %).
- ft / source job p23_sift10m_hm (original decode) ms over 24 common cells: median 1.008, range 0.865-1.120.
- Anchor (c): HRNN cells / src job ms over 30 common cells: median 0.986, range 0.982-0.995; per K 256: 0.985 (0.982-0.995), 500: 0.987 (0.982-0.992).
- ft vs code per-query records (every field but ms, within the job, 24 cells x 5000 queries): 0 differing records.
- ft records vs original-decode records of the source job p23_sift10m_hm (every field but ms, 24 cells x 5000 queries; 0 cells not comparable): 0 differing records.
- dist_ns of the job (lifted d+2 hot / cold): 17.1 / 82.1.

### ns per distance computation (median over the timed cells)

| k | continuation order | cells | code ns/ndc | ft ns/ndc | ft / code | col / code |
|---|---|---|---|---|---|---|
| 10 | none | 1 | 147.1 | 147.3 | 1.002 | - |
| 10 | D | 6 | 172.2 | 172.6 | 1.002 | - |
| 10 | kk | 1 | 189.1 | 187.9 | 0.993 | - |
| 100 | none | 1 | 154.5 | 152.5 | 0.988 | - |
| 100 | D | 3 | 182.7 | 182.1 | 0.997 | - |
| 100 | kk | 4 | 226.2 | 186.4 | 0.824 | - |
| 256 | none | 1 | 166.5 | 164.1 | 0.985 | - |
| 256 | D | 7 | 201.7 | 199.8 | 0.990 | - |

### Per-query split of the time (ns per distance computation by phase, ns per pop)

| variant | k | order | cells | beam | lists | continuation | pop | R2 |
|---|---|---|---|---|---|---|---|---|
| code | 10 | D | 6 | 157.6 | 111.4 | 154.2 | 905 | 0.990 |
| code | 100 | D | 3 | 64.9 | 158.6 | 161.5 | 877 | 0.992 |
| code | 100 | kk | 4 | 183.4 | 416.3 | 196.3 | 1125 | 0.997 |
| code | 256 | D | 7 | 165.1 | 94.6 | 174.0 | 1000 | 0.996 |
| ft | 10 | D | 6 | 159.8 | 106.3 | 154.6 | 913 | 0.987 |
| ft | 100 | D | 3 | 117.3 | 114.4 | 158.1 | 984 | 0.991 |
| ft | 100 | kk | 4 | 145.7 | 378.4 | 158.7 | 1039 | 0.996 |
| ft | 256 | D | 7 | 143.6 | 143.6 | 175.2 | 959 | 0.996 |

### Speed ratio HRNN ms / arc ms, reference fast (fastest timed HRNN cell at any K), count ratio, cost ratio (fastest cell of each side reaching the target)

| k | target | HRNN cell | HRNN ms | HRNN ns/ndc | code arc ms | code ratio | code count | code cost | ft arc ms | ft ratio | ft count | ft cost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.9 | K500 ef50 th300 m10 | 0.535 | 122.6 | 0.403 | 1.33 | 1.79 | 0.74 | 0.402 | 1.33 | 1.79 | 0.74 |
| 10 | 0.95 | K500 ef50 th300 m10 | 0.535 | 122.6 | 0.403 | 1.33 | 1.79 | 0.74 | 0.402 | 1.33 | 1.79 | 0.74 |
| 10 | 0.98 | K500 ef100 th300 m30 | 1.255 | 132.4 | 0.872 | 1.44 | 1.88 | 0.77 | 0.871 | 1.44 | 1.88 | 0.77 |
| 10 | 0.99 | K500 ef100 th300 m30 | 1.255 | 132.4 | 0.872 | 1.44 | 1.88 | 0.77 | 0.871 | 1.44 | 1.88 | 0.77 |
| 100 | 0.9 | K500 ef100 th256 m30 | 1.120 | 130.5 | 0.959 | 1.17 | 1.63 | 0.72 | 0.934 | 1.20 | 1.63 | 0.73 |
| 100 | 0.95 | K500 ef100 th256 m30 | 1.120 | 130.5 | 0.959 | 1.17 | 1.63 | 0.72 | 0.934 | 1.20 | 1.63 | 0.73 |
| 100 | 0.98 | K500 ef10 th256 m100 | 2.594 | 145.1 | 1.643 | 1.58 | 1.99 | 0.79 | 1.639 | 1.58 | 1.99 | 0.80 |
| 100 | 0.99 | K500 ef10 th256 m100 | 2.594 | 145.1 | 1.643 | 1.58 | 1.99 | 0.79 | 1.639 | 1.58 | 1.99 | 0.80 |
| 256 | 0.9 | K256 ef100 th256 m50 | 1.577 | 135.6 | 1.586 | 0.99 | 1.46 | 0.68 | 1.562 | 1.01 | 1.46 | 0.69 |
| 256 | 0.95 | K256 ef100 th256 m50 | 1.577 | 135.6 | 1.586 | 0.99 | 1.46 | 0.68 | 1.562 | 1.01 | 1.46 | 0.69 |
| 256 | 0.98 | K256 ef200 th256 m150 | 3.642 | 146.1 | 2.575 | 1.41 | 1.95 | 0.73 | 2.555 | 1.43 | 1.95 | 0.73 |
| 256 | 0.99 | K256 ef200 th256 m150 | 3.642 | 146.1 | 2.575 | 1.41 | 1.95 | 0.73 | 2.555 | 1.43 | 1.95 | 0.73 |

### Speed ratio HRNN ms / arc ms, reference dp6 (smallest served K >= 256 reaching the target, else plain K = 500), count ratio, cost ratio (fastest cell of each side reaching the target)

| k | target | HRNN cell | HRNN ms | HRNN ns/ndc | code arc ms | code ratio | code count | code cost | ft arc ms | ft ratio | ft count | ft cost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 0.9 | K256 ef100 th100 m30 | 0.606 | 119.9 | 0.403 | 1.50 | 2.07 | 0.73 | 0.402 | 1.51 | 2.07 | 0.73 |
| 10 | 0.95 | K256 ef100 th100 m30 | 0.606 | 119.9 | 0.403 | 1.50 | 2.07 | 0.73 | 0.402 | 1.51 | 2.07 | 0.73 |
| 10 | 0.98 | K256 ef200 th256 m30 | 1.265 | 124.3 | 0.872 | 1.45 | 2.01 | 0.72 | 0.871 | 1.45 | 2.01 | 0.72 |
| 10 | 0.99 | K256 ef200 th256 m30 | 1.265 | 124.3 | 0.872 | 1.45 | 2.01 | 0.72 | 0.871 | 1.45 | 2.01 | 0.72 |
| 100 | 0.9 | K256 ef100 th256 m30 | 1.133 | 132.0 | 0.959 | 1.18 | 1.63 | 0.72 | 0.934 | 1.21 | 1.63 | 0.74 |
| 100 | 0.95 | K256 ef100 th256 m30 | 1.133 | 132.0 | 0.959 | 1.18 | 1.63 | 0.72 | 0.934 | 1.21 | 1.63 | 0.74 |
| 100 | 0.98 | K256 ef10 th256 m100 | 2.602 | 145.5 | 1.643 | 1.58 | 1.99 | 0.80 | 1.639 | 1.59 | 1.99 | 0.80 |
| 100 | 0.99 | K256 ef10 th256 m100 | 2.602 | 145.5 | 1.643 | 1.58 | 1.99 | 0.80 | 1.639 | 1.59 | 1.99 | 0.80 |
| 256 | 0.9 | K256 ef100 th256 m50 | 1.577 | 135.6 | 1.586 | 0.99 | 1.46 | 0.68 | 1.562 | 1.01 | 1.46 | 0.69 |
| 256 | 0.95 | K256 ef100 th256 m50 | 1.577 | 135.6 | 1.586 | 0.99 | 1.46 | 0.68 | 1.562 | 1.01 | 1.46 | 0.69 |
| 256 | 0.98 | K256 ef200 th256 m150 | 3.642 | 146.1 | 2.575 | 1.41 | 1.95 | 0.73 | 2.555 | 1.43 | 1.95 | 0.73 |
| 256 | 0.99 | K256 ef200 th256 m150 | 3.642 | 146.1 | 2.575 | 1.41 | 1.95 | 0.73 | 2.555 | 1.43 | 1.95 | 0.73 |


# n2f_sift

## n2f_sift / s1 (1,000,000 x 128, 5000 test queries; variants ft; node45, AMD EPYC 7313 16-Core Processor)

- check_timing: all checks passed (WARN = not decidable or informational)
- merge: hosts {'node45': 133}
- ft / source job s1_sift (original decode) ms over 68 common cells: median 1.096, range 0.843-1.267.
- Anchor (b): ft / n2c2 job ft ms over 68 common cells: median 1.120, range 1.005-1.295.
- Anchor (c): HRNN cells / src job ms over 65 common cells: median 0.999, range 0.989-1.024; per K 100: 1.010 (1.001-1.020), 256: 0.997 (0.992-1.016), 500: 1.001 (0.989-1.024).
- Anchor (c): HRNN cells / n2c2 job ms over 16 common cells: median 1.004, range 0.998-1.024; per K 100: 1.009 (1.005-1.013), 256: 1.003 (0.998-1.012), 500: 1.008 (1.004-1.024).
- ft records vs original-decode records of the source job s1_sift (every field but ms, 68 cells x 5000 queries; 0 cells not comparable): 339991 differing records.
- ft records vs original-decode records of the n2c2 job (every field but ms, 68 cells x 5000 queries; 0 cells not comparable): 0 differing records.
- dist_ns of the job (lifted d+2 hot / cold): 16.9 / 71.4.

### ns per distance computation (median over the timed cells)

| k | continuation order | cells | ft ns/ndc | code(src) ns/ndc | ft / code(src, other node) | col / code |
|---|---|---|---|---|---|---|
| 10 | none | 1 | 152.7 | 120.3 | 1.270 | - |
| 10 | D | 5 | 160.5 | 154.2 | 1.041 | - |
| 10 | kk | 11 | 173.7 | 157.9 | 1.100 | - |
| 50 | none | 1 | 148.8 | 122.3 | 1.217 | - |
| 50 | D | 11 | 179.1 | 159.4 | 1.123 | - |
| 50 | kk | 5 | 187.9 | 161.7 | 1.162 | - |
| 100 | none | 1 | 154.4 | 132.3 | 1.167 | - |
| 100 | D | 7 | 189.9 | 172.3 | 1.102 | - |
| 100 | kk | 9 | 185.3 | 213.2 | 0.869 | - |
| 256 | none | 1 | 144.9 | 141.9 | 1.021 | - |
| 256 | D | 4 | 198.6 | 188.7 | 1.052 | - |
| 256 | kk | 12 | 185.6 | 210.6 | 0.881 | - |

### Per-query split of the time (ns per distance computation by phase, ns per pop)

| variant | k | order | cells | beam | lists | continuation | pop | R2 |
|---|---|---|---|---|---|---|---|---|
| ft | 10 | D | 5 | 169.2 | 426.8 | 144.4 | 835 | 0.972 |
| ft | 10 | kk | 11 | 177.7 | 340.0 | 162.6 | 628 | 0.992 |
| ft | 50 | D | 11 | 106.4 | 152.2 | 167.4 | 551 | 0.985 |
| ft | 50 | kk | 5 | 125.1 | 265.0 | 176.9 | 442 | 0.995 |
| ft | 100 | D | 7 | 54.9 | 222.8 | 183.6 | 522 | 0.989 |
| ft | 100 | kk | 9 | 107.0 | 148.1 | 178.6 | 277 | 0.991 |
| ft | 256 | D | 4 | 102.5 | -1.6 | 181.6 | 524 | 0.989 |
| ft | 256 | kk | 12 | 76.4 | 164.1 | 171.3 | 558 | 0.990 |

### Speed ratio HRNN ms / arc ms, reference fast (fastest timed HRNN cell at any K), count ratio, cost ratio (fastest cell of each side reaching the target)

| k | target | HRNN cell | HRNN ms | HRNN ns/ndc | ft arc ms | ft ratio | ft count | ft cost |
|---|---|---|---|---|---|---|---|---|
| 10 | 0.9 | K256 ef20 th256 m5 | 0.221 | 108.9 | 0.155 | 1.43 | 2.10 | 0.68 |
| 10 | 0.95 | K256 ef50 th100 m20 | 0.337 | 111.9 | 0.226 | 1.49 | 2.33 | 0.64 |
| 10 | 0.98 | K256 ef50 th200 m20 | 0.539 | 119.2 | 0.301 | 1.79 | 2.37 | 0.76 |
| 10 | 0.99 | K256 ef50 th256 m20 | 0.641 | 121.1 | 0.446 | 1.44 | 1.84 | 0.78 |
| 50 | 0.9 | K256 ef50 th100 m20 | 0.342 | 113.4 | 0.277 | 1.24 | 2.05 | 0.60 |
| 50 | 0.95 | K256 ef50 th200 m20 | 0.543 | 120.1 | 0.393 | 1.38 | 2.22 | 0.62 |
| 50 | 0.98 | K500 ef50 th300 m20 | 0.759 | 129.5 | 0.517 | 1.47 | 2.02 | 0.73 |
| 50 | 0.99 | K500 ef100 th300 m30 | 1.064 | 129.0 | 0.736 | 1.45 | 2.01 | 0.72 |
| 100 | 0.9 | K256 ef50 th256 m10 | 0.412 | 115.3 | 0.338 | 1.22 | 1.87 | 0.65 |
| 100 | 0.95 | K256 ef50 th256 m20 | 0.650 | 122.9 | 0.502 | 1.29 | 1.95 | 0.66 |
| 100 | 0.98 | K500 ef50 th300 m30 | 0.992 | 133.2 | 0.688 | 1.44 | 2.00 | 0.72 |
| 100 | 0.99 | K256 ef100 th256 m50 | 1.283 | 128.9 | 0.973 | 1.32 | 1.94 | 0.68 |
| 256 | 0.9 | K256 ef20 th256 m20 | 0.588 | 124.2 | 0.543 | 1.08 | 1.58 | 0.69 |
| 256 | 0.95 | K256 ef50 th256 m30 | 0.853 | 127.0 | 0.766 | 1.11 | 1.61 | 0.69 |
| 256 | 0.98 | K500 ef20 th300 m50 | 1.391 | 137.9 | 1.028 | 1.35 | 1.82 | 0.74 |
| 256 | 0.99 | K256 ef20 th256 m100 | 1.962 | 133.7 | 1.325 | 1.48 | 2.04 | 0.73 |

### Speed ratio HRNN ms / arc ms, reference dp6 (smallest served K >= 256 reaching the target, else plain K = 500), count ratio, cost ratio (fastest cell of each side reaching the target)

| k | target | HRNN cell | HRNN ms | HRNN ns/ndc | ft arc ms | ft ratio | ft count | ft cost |
|---|---|---|---|---|---|---|---|---|
| 10 | 0.9 | K256 ef20 th256 m5 | 0.221 | 108.9 | 0.155 | 1.43 | 2.10 | 0.68 |
| 10 | 0.95 | K256 ef50 th100 m20 | 0.337 | 111.9 | 0.226 | 1.49 | 2.33 | 0.64 |
| 10 | 0.98 | K256 ef50 th200 m20 | 0.539 | 119.2 | 0.301 | 1.79 | 2.37 | 0.76 |
| 10 | 0.99 | K256 ef50 th256 m20 | 0.641 | 121.1 | 0.446 | 1.44 | 1.84 | 0.78 |
| 50 | 0.9 | K256 ef50 th100 m20 | 0.342 | 113.4 | 0.277 | 1.24 | 2.05 | 0.60 |
| 50 | 0.95 | K256 ef50 th200 m20 | 0.543 | 120.1 | 0.393 | 1.38 | 2.22 | 0.62 |
| 50 | 0.98 | K256 ef100 th200 m30 | 0.790 | 121.4 | 0.517 | 1.53 | 2.24 | 0.68 |
| 50 | 0.99 | K256 ef100 th200 m50 | 1.090 | 126.9 | 0.736 | 1.48 | 2.09 | 0.71 |
| 100 | 0.9 | K256 ef50 th256 m10 | 0.412 | 115.3 | 0.338 | 1.22 | 1.87 | 0.65 |
| 100 | 0.95 | K256 ef50 th256 m20 | 0.650 | 122.9 | 0.502 | 1.29 | 1.95 | 0.66 |
| 100 | 0.98 | K256 ef50 th200 m50 | 1.007 | 129.9 | 0.688 | 1.46 | 2.08 | 0.70 |
| 100 | 0.99 | K256 ef100 th256 m50 | 1.283 | 128.9 | 0.973 | 1.32 | 1.94 | 0.68 |
| 256 | 0.9 | K256 ef20 th256 m20 | 0.588 | 124.2 | 0.543 | 1.08 | 1.58 | 0.69 |
| 256 | 0.95 | K256 ef50 th256 m30 | 0.853 | 127.0 | 0.766 | 1.11 | 1.61 | 0.69 |
| 256 | 0.98 | K256 ef200 th256 m50 | 1.431 | 126.1 | 1.028 | 1.39 | 2.05 | 0.68 |
| 256 | 0.99 | K256 ef20 th256 m100 | 1.962 | 133.7 | 1.325 | 1.48 | 2.04 | 0.73 |


# n2f_t2i

## n2f_t2i / s1 (998,000 x 200, 1000 test queries; variants ft; node09, AMD EPYC 7313 16-Core Processor)

- check_timing: all checks passed (WARN = not decidable or informational)
- merge: hosts {'node09': 130}
- ft / source job s1_t2i (original decode) ms over 62 common cells: median 1.117, range 0.913-1.184.
- Anchor (b): ft / n2c2 job ft ms over 62 common cells: median 1.093, range 1.070-1.108.
- Anchor (c): HRNN cells / src job ms over 68 common cells: median 1.010, range 0.994-1.091; per K 50: 1.002 (0.994-1.002), 100: 1.002 (1.002-1.010), 256: 1.010 (0.995-1.091), 500: 1.013 (1.003-1.023).
- Anchor (c): HRNN cells / n2c2 job ms over 16 common cells: median 1.004, range 0.988-1.013; per K 50: 0.988 (0.988-0.988), 100: 1.006 (1.006-1.006), 256: 1.005 (0.998-1.013), 500: 1.004 (1.002-1.007).
- ft records vs original-decode records of the source job s1_t2i (every field but ms, 62 cells x 1000 queries; 0 cells not comparable): 0 differing records.
- ft records vs original-decode records of the n2c2 job (every field but ms, 62 cells x 1000 queries; 0 cells not comparable): 0 differing records.
- dist_ns of the job (lifted d+2 hot / cold): 25.4 / 129.3.

### ns per distance computation (median over the timed cells)

| k | continuation order | cells | ft ns/ndc | code(src) ns/ndc | ft / code(src, other node) | col / code |
|---|---|---|---|---|---|---|
| 10 | none | 1 | 163.8 | 138.3 | 1.184 | - |
| 10 | D | 11 | 182.9 | 159.9 | 1.144 | - |
| 10 | kk | 5 | 188.4 | 169.5 | 1.111 | - |
| 50 | none | 1 | 166.0 | 141.4 | 1.174 | - |
| 50 | D | 10 | 190.5 | 167.0 | 1.141 | - |
| 50 | kk | 3 | 186.3 | 167.7 | 1.111 | - |
| 100 | none | 1 | 169.1 | 148.3 | 1.140 | - |
| 100 | D | 9 | 193.8 | 173.0 | 1.120 | - |
| 100 | kk | 4 | 199.6 | 207.7 | 0.961 | - |
| 256 | none | 1 | 177.3 | 169.7 | 1.045 | - |
| 256 | kk | 16 | 210.0 | 224.0 | 0.938 | - |

### Per-query split of the time (ns per distance computation by phase, ns per pop)

| variant | k | order | cells | beam | lists | continuation | pop | R2 |
|---|---|---|---|---|---|---|---|---|
| ft | 10 | D | 11 | 170.9 | 183.0 | 171.5 | 566 | 0.985 |
| ft | 10 | kk | 5 | 195.4 | 235.2 | 180.9 | 543 | 0.995 |
| ft | 50 | D | 10 | 176.9 | 153.7 | 173.4 | 496 | 0.995 |
| ft | 50 | kk | 3 | 188.4 | 205.5 | 187.8 | 673 | 0.988 |
| ft | 100 | D | 9 | 169.7 | 178.6 | 176.0 | 484 | 0.993 |
| ft | 100 | kk | 4 | 187.6 | 158.2 | 183.7 | 562 | 0.987 |
| ft | 256 | kk | 16 | 214.7 | 131.8 | 188.5 | 503 | 0.991 |

### Speed ratio HRNN ms / arc ms, reference fast (fastest timed HRNN cell at any K), count ratio, cost ratio (fastest cell of each side reaching the target)

| k | target | HRNN cell | HRNN ms | HRNN ns/ndc | ft arc ms | ft ratio | ft count | ft cost |
|---|---|---|---|---|---|---|---|---|
| 10 | 0.9 | K256 ef20 th100 m5 | 0.133 | 141.4 | 0.087 | 1.53 | 1.76 | 0.87 |
| 10 | 0.95 | K256 ef10 th256 m5 | 0.204 | 155.1 | 0.121 | 1.68 | 1.86 | 0.90 |
| 10 | 0.98 | K50 ef50 th50 m50 | 0.345 | 163.7 | 0.181 | 1.90 | 2.15 | 0.88 |
| 10 | 0.99 | K500 ef10 th100 m50 | 0.501 | 176.8 | 0.246 | 2.03 | 2.10 | 0.97 |
| 50 | 0.9 | K256 ef20 th200 m5 | 0.195 | 152.6 | 0.139 | 1.41 | 1.72 | 0.82 |
| 50 | 0.95 | K100 ef50 th100 m20 | 0.316 | 158.9 | 0.244 | 1.29 | 1.49 | 0.87 |
| 50 | 0.98 | K256 ef20 th200 m30 | 0.519 | 176.1 | 0.351 | 1.48 | 1.60 | 0.92 |
| 50 | 0.99 | K256 ef100 th256 m30 | 0.727 | 172.1 | 0.379 | 1.92 | 2.27 | 0.84 |
| 100 | 0.9 | K500 ef20 th300 m5 | 0.261 | 164.0 | 0.189 | 1.38 | 1.59 | 0.87 |
| 100 | 0.95 | K256 ef10 th200 m20 | 0.409 | 176.5 | 0.330 | 1.24 | 1.35 | 0.92 |
| 100 | 0.98 | K256 ef50 th256 m30 | 0.666 | 182.2 | 0.450 | 1.48 | 1.57 | 0.94 |
| 100 | 0.99 | K500 ef100 th500 m20 | 0.915 | 180.9 | 0.627 | 1.46 | 1.59 | 0.92 |
| 256 | 0.9 | K500 ef20 th500 m5 | 0.371 | 171.3 | 0.397 | 0.93 | 1.10 | 0.85 |
| 256 | 0.95 | K500 ef50 th500 m10 | 0.589 | 176.2 | 0.543 | 1.08 | 1.27 | 0.85 |
| 256 | 0.98 | K256 ef100 th256 m50 | 0.938 | 180.9 | 0.716 | 1.31 | 1.51 | 0.87 |
| 256 | 0.99 | K256 ef100 th256 m100 | 1.337 | 190.0 | 0.951 | 1.41 | 1.57 | 0.90 |

### Speed ratio HRNN ms / arc ms, reference dp6 (smallest served K >= 256 reaching the target, else plain K = 500), count ratio, cost ratio (fastest cell of each side reaching the target)

| k | target | HRNN cell | HRNN ms | HRNN ns/ndc | ft arc ms | ft ratio | ft count | ft cost |
|---|---|---|---|---|---|---|---|---|
| 10 | 0.9 | K256 ef20 th100 m5 | 0.133 | 141.4 | 0.087 | 1.53 | 1.76 | 0.87 |
| 10 | 0.95 | K256 ef10 th256 m5 | 0.204 | 155.1 | 0.121 | 1.68 | 1.86 | 0.90 |
| 10 | 0.98 | K256 ef50 th100 m30 | 0.382 | 166.0 | 0.181 | 2.11 | 2.35 | 0.90 |
| 10 | 0.99 | K256 ef20 th200 m30 | 0.513 | 174.4 | 0.246 | 2.08 | 2.19 | 0.95 |
| 50 | 0.9 | K256 ef20 th200 m5 | 0.195 | 152.6 | 0.139 | 1.41 | 1.72 | 0.82 |
| 50 | 0.95 | K256 ef20 th256 m10 | 0.321 | 163.9 | 0.244 | 1.32 | 1.47 | 0.90 |
| 50 | 0.98 | K256 ef20 th200 m30 | 0.519 | 176.1 | 0.351 | 1.48 | 1.60 | 0.92 |
| 50 | 0.99 | K256 ef100 th256 m30 | 0.727 | 172.1 | 0.379 | 1.92 | 2.27 | 0.84 |
| 100 | 0.9 | K256 ef10 th200 m10 | 0.261 | 168.2 | 0.189 | 1.38 | 1.55 | 0.89 |
| 100 | 0.95 | K256 ef10 th200 m20 | 0.409 | 176.5 | 0.330 | 1.24 | 1.35 | 0.92 |
| 100 | 0.98 | K256 ef50 th256 m30 | 0.666 | 182.2 | 0.450 | 1.48 | 1.57 | 0.94 |
| 100 | 0.99 | K256 ef100 th256 m50 | 0.949 | 183.0 | 0.627 | 1.51 | 1.63 | 0.93 |
| 256 | 0.9 | K256 ef50 th256 m10 | 0.380 | 162.6 | 0.397 | 0.96 | 1.19 | 0.80 |
| 256 | 0.95 | K256 ef20 th256 m30 | 0.607 | 179.0 | 0.543 | 1.12 | 1.29 | 0.86 |
| 256 | 0.98 | K256 ef100 th256 m50 | 0.938 | 180.9 | 0.716 | 1.31 | 1.51 | 0.87 |
| 256 | 0.99 | K256 ef100 th256 m100 | 1.337 | 190.0 | 0.951 | 1.41 | 1.57 | 0.90 |

