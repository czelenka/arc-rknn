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
