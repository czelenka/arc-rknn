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
