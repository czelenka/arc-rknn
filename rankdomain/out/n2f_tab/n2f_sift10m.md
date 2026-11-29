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
