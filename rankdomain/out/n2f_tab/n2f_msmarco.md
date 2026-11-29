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
