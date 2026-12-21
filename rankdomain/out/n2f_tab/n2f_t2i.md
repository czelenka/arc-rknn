# n2f_t2i

## n2f_t2i / s1 (998,000 x 200, 1000 test queries; variants ft; node09, AMD EPYC 7313 16-Core Processor)

- check_timing: all checks passed (WARN = not decidable or informational)
- merge: hosts {'node09': 130}
- ft / source job s1_t2i (original decode) ms over 62 common cells: median 1.117, range 0.913-1.184.
- Anchor (b): ft / n2c2 job ft ms over 62 common cells: median 1.093, range 1.070-1.108.
- Anchor (c): HRNN cells / src job ms over 68 common cells: median 1.010, range 0.989-1.076; per K 50: 1.003 (0.989-1.006), 100: 1.005 (0.999-1.005), 256: 1.010 (0.996-1.076), 500: 1.014 (1.004-1.026).
- Anchor (c): HRNN cells / n2c2 job ms over 16 common cells: median 1.003, range 0.999-1.009; per K 50: 1.002 (1.002-1.002), 100: 1.009 (1.009-1.009), 256: 1.003 (0.999-1.005), 500: 1.005 (1.001-1.008).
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
| 10 | 0.9 | K256 ef10 th200 m3 | 0.133 | 143.8 | 0.087 | 1.52 | 1.73 | 0.88 |
| 10 | 0.95 | K256 ef10 th256 m5 | 0.203 | 154.8 | 0.121 | 1.68 | 1.86 | 0.90 |
| 10 | 0.98 | K50 ef50 th50 m50 | 0.343 | 162.9 | 0.181 | 1.89 | 2.15 | 0.88 |
| 10 | 0.99 | K500 ef10 th100 m50 | 0.500 | 176.2 | 0.246 | 2.03 | 2.10 | 0.96 |
| 50 | 0.9 | K256 ef20 th200 m5 | 0.194 | 151.5 | 0.139 | 1.40 | 1.72 | 0.81 |
| 50 | 0.95 | K100 ef50 th100 m20 | 0.316 | 158.7 | 0.244 | 1.29 | 1.49 | 0.87 |
| 50 | 0.98 | K256 ef20 th200 m30 | 0.516 | 175.3 | 0.351 | 1.47 | 1.60 | 0.92 |
| 50 | 0.99 | K256 ef100 th256 m30 | 0.724 | 171.4 | 0.379 | 1.91 | 2.27 | 0.84 |
| 100 | 0.9 | K500 ef20 th300 m5 | 0.261 | 163.6 | 0.189 | 1.38 | 1.59 | 0.87 |
| 100 | 0.95 | K256 ef10 th200 m20 | 0.408 | 176.2 | 0.330 | 1.24 | 1.35 | 0.92 |
| 100 | 0.98 | K256 ef50 th256 m30 | 0.661 | 180.6 | 0.450 | 1.47 | 1.57 | 0.93 |
| 100 | 0.99 | K500 ef100 th500 m20 | 0.914 | 180.6 | 0.627 | 1.46 | 1.59 | 0.92 |
| 256 | 0.9 | K500 ef20 th500 m5 | 0.371 | 171.3 | 0.397 | 0.93 | 1.10 | 0.85 |
| 256 | 0.95 | K500 ef50 th500 m10 | 0.589 | 176.2 | 0.543 | 1.08 | 1.27 | 0.85 |
| 256 | 0.98 | K256 ef100 th256 m50 | 0.936 | 180.5 | 0.716 | 1.31 | 1.51 | 0.87 |
| 256 | 0.99 | K256 ef20 th256 m100 | 1.336 | 189.8 | 0.951 | 1.40 | 1.57 | 0.90 |

### Speed ratio HRNN ms / arc ms, reference dp6 (smallest served K >= 256 reaching the target, else plain K = 500), count ratio, cost ratio (fastest cell of each side reaching the target)

| k | target | HRNN cell | HRNN ms | HRNN ns/ndc | ft arc ms | ft ratio | ft count | ft cost |
|---|---|---|---|---|---|---|---|---|
| 10 | 0.9 | K256 ef10 th200 m3 | 0.133 | 143.8 | 0.087 | 1.52 | 1.73 | 0.88 |
| 10 | 0.95 | K256 ef10 th256 m5 | 0.203 | 154.8 | 0.121 | 1.68 | 1.86 | 0.90 |
| 10 | 0.98 | K256 ef50 th100 m30 | 0.380 | 165.1 | 0.181 | 2.10 | 2.35 | 0.89 |
| 10 | 0.99 | K256 ef10 th200 m30 | 0.512 | 173.8 | 0.246 | 2.08 | 2.19 | 0.95 |
| 50 | 0.9 | K256 ef20 th200 m5 | 0.194 | 151.5 | 0.139 | 1.40 | 1.72 | 0.81 |
| 50 | 0.95 | K256 ef20 th256 m10 | 0.320 | 163.5 | 0.244 | 1.31 | 1.47 | 0.90 |
| 50 | 0.98 | K256 ef20 th200 m30 | 0.516 | 175.3 | 0.351 | 1.47 | 1.60 | 0.92 |
| 50 | 0.99 | K256 ef100 th256 m30 | 0.724 | 171.4 | 0.379 | 1.91 | 2.27 | 0.84 |
| 100 | 0.9 | K256 ef10 th200 m10 | 0.261 | 168.0 | 0.189 | 1.38 | 1.55 | 0.89 |
| 100 | 0.95 | K256 ef10 th200 m20 | 0.408 | 176.2 | 0.330 | 1.24 | 1.35 | 0.92 |
| 100 | 0.98 | K256 ef50 th256 m30 | 0.661 | 180.6 | 0.450 | 1.47 | 1.57 | 0.93 |
| 100 | 0.99 | K256 ef100 th256 m50 | 0.947 | 182.5 | 0.627 | 1.51 | 1.63 | 0.93 |
| 256 | 0.9 | K256 ef50 th256 m10 | 0.378 | 161.6 | 0.397 | 0.95 | 1.19 | 0.80 |
| 256 | 0.95 | K256 ef20 th256 m30 | 0.602 | 177.6 | 0.543 | 1.11 | 1.29 | 0.86 |
| 256 | 0.98 | K256 ef100 th256 m50 | 0.936 | 180.5 | 0.716 | 1.31 | 1.51 | 0.87 |
| 256 | 0.99 | K256 ef20 th256 m100 | 1.336 | 189.8 | 0.951 | 1.40 | 1.57 | 0.90 |
