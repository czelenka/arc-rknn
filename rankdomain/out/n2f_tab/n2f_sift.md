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
