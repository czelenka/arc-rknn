# A4 measured counterfactual: MSMARCO queries with and without same-document segments in the base

Source `rankdomain/a4od_table.py`; jobs s1_msmarco (Stage 1) and a4od_msmarco (queries `rankdomain/a4_outdoc_prep.py`, same base, indexes, lists and settings, KREF 100, compact tier). Ratio = HRNN ms / arc ms of the fastest cells reaching the target (test half), 'fast' against HRNN's fastest timed index, 'dp6' against the DP-6 reference; 95 % paired bootstrap as n2_kprofile.py. count = HRNN ndc / arc ndc, cost = HRNN ns per ndc / arc ns per ndc. Arc phases: beam / lists / continuation evaluations (members found); HRNN: navigation / candidates (yield = members / candidates).

## Target 0.9

| queries | k | mean answer | fast ratio (95 %) | dp6 ratio (95 %) | count x cost | arc phases (members) | HRNN cell | HRNN nav / cand (yield) |
|---|---|---|---|---|---|---|---|---|
| msmarco (out-of-document queries) | 10 | 2.4 | 0.96 (0.36-0.98) | 0.96 (0.36-1.21) | 1.10 x 0.88 | 615 / 53 / 391 (2 / 0 / 0) | K256 ef10 th30 m30 | 729 / 436 (0.005) |
| msmarco (Stage-1 queries) | 10 | 9.7 | 0.94 (0.92-0.96) | 0.94 (0.92-0.97) | 1.03 x 0.92 | 336 / 42 / 0 (9 / 1 / 0) | K256 ef10 th10 m5 | 362 / 25 (0.357) |
| msmarco (out-of-document queries) | 50 | 30.3 | 2.27 (1.55-2.35) | 2.27 (1.55-2.36) | 2.49 x 0.91 | 380 / 105 / 697 (14 / 7 / 8) | K256 ef50 th200 m20 | 1029 / 1916 (0.015) |
| msmarco (Stage-1 queries) | 50 | 49.5 | 1.18 (1.15-1.22) | 1.18 (1.15-1.22) | 1.28 x 0.93 | 336 / 74 / 24 (27 / 16 / 1) | K256 ef10 th100 m3 | 362 / 191 (0.238) |
| msmarco (out-of-document queries) | 100 | 69.0 | 2.15 (1.38-2.46) | 2.15 (1.39-2.50) | 2.26 x 0.95 | 448 / 47 / 1082 (30 / 8 / 28) | K256 ef50 th200 m30 | 1029 / 2530 (0.025) |
| msmarco (Stage-1 queries) | 100 | 99.1 | 0.77 (0.73-0.80) | 0.77 (0.74-0.80) | 0.86 x 0.89 | 388 / 66 / 408 (48 / 25 / 19) | K500 ef10 th200 m3 | 364 / 379 (0.243) |
| msmarco (out-of-document queries) | 256 | 197.1 | 1.96 (1.30-2.14) | 2.16 (1.32-2.21) | 2.03 x 0.96 | 507 / 59 / 2113 (65 / 17 / 102) | K500 ef50 th256 m50 | 1037 / 4401 (0.040) |
| msmarco (Stage-1 queries) | 256 | 254.7 | 0.41 (0.40-0.43) | 0.48 (0.46-0.50) | 0.51 x 0.81 | 546 / 49 / 1966 (109 / 27 / 107) | K500 ef10 th500 m3 | 364 / 947 (0.250) |

## Target 0.95

| queries | k | mean answer | fast ratio (95 %) | dp6 ratio (95 %) | count x cost | arc phases (members) | HRNN cell | HRNN nav / cand (yield) |
|---|---|---|---|---|---|---|---|---|
| msmarco (out-of-document queries) | 10 | - | - (0.00-0.80) | - (0.00-0.81) | - x - | - | K256 ef50 th100 m20 | - |
| msmarco (Stage-1 queries) | 10 | 9.7 | 0.99 (0.95-1.03) | 1.01 (0.95-1.10) | 1.06 x 0.93 | 336 / 42 / 0 (9 / 1 / 0) | K500 ef10 th20 m3 | 364 / 36 (0.262) |
| msmarco (out-of-document queries) | 50 | 30.3 | 2.86 (1.67-3.06) | 2.86 (1.70-3.26) | 2.97 x 0.96 | 380 / 105 / 1246 (14 / 7 / 9) | K100 ef20 th100 m100 | 1741 / 3396 (0.009) |
| msmarco (Stage-1 queries) | 50 | 49.5 | 0.92 (0.79-1.14) | 1.12 (0.87-1.15) | 1.01 x 0.91 | 388 / 36 / 186 (31 / 11 / 5) | K500 ef10 th100 m5 | 364 / 251 (0.186) |
| msmarco (out-of-document queries) | 100 | 69.0 | 2.85 (1.38-3.09) | 2.87 (1.38-3.25) | 2.97 x 0.96 | 448 / 47 / 1881 (30 / 8 / 30) | K100 ef20 th100 m150 | 2395 / 4673 (0.014) |
| msmarco (Stage-1 queries) | 100 | 99.1 | 0.56 (0.54-0.64) | 0.64 (0.55-0.78) | 0.63 x 0.88 | 546 / 49 / 757 (62 / 16 / 19) | K500 ef10 th256 m3 | 364 / 486 (0.193) |
| msmarco (out-of-document queries) | 256 | 197.1 | 1.37 (1.24-2.50) | 1.42 (1.24-2.59) | 1.41 x 0.97 | 507 / 59 / 6231 (65 / 17 / 114) | K500 ef100 th500 m50 | 1735 / 7845 (0.024) |
| msmarco (Stage-1 queries) | 256 | 254.7 | 0.38 (0.35-0.57) | 0.72 (0.53-1.03) | 0.47 x 0.82 | 336 / 42 / 3323 (65 / 33 / 153) | K500 ef20 th500 m5 | 513 / 1226 (0.197) |

## Target 0.98

| queries | k | mean answer | fast ratio (95 %) | dp6 ratio (95 %) | count x cost | arc phases (members) | HRNN cell | HRNN nav / cand (yield) |
|---|---|---|---|---|---|---|---|---|
| msmarco (out-of-document queries) | 10 | - | - (0.00-0.00) | - (0.00-0.00) | - x - | - | K500 ef200 th100 m30 | - |
| msmarco (Stage-1 queries) | 10 | 9.7 | 1.03 (0.77-1.30) | 1.27 (0.81-1.55) | 1.13 x 0.91 | 336 / 42 / 29 (9 / 1 / 0) | K500 ef10 th50 m3 | 364 / 93 (0.102) |
| msmarco (out-of-document queries) | 50 | 30.3 | 2.50 (2.03-4.13) | 2.60 (2.05-4.18) | 2.52 x 0.99 | 615 / 81 / 3506 (20 / 3 / 6) | K500 ef200 th256 m100 | 3030 / 7561 (0.004) |
| msmarco (Stage-1 queries) | 50 | 49.5 | 0.60 (0.47-0.68) | 0.62 (0.54-0.88) | 0.67 x 0.90 | 443 / 58 / 896 (35 / 10 / 5) | K500 ef10 th300 m3 | 364 / 570 (0.085) |
| msmarco (out-of-document queries) | 100 | 69.0 | 2.77 (1.89-3.02) | 2.77 (1.94-3.03) | 2.91 x 0.95 | 615 / 53 / 3816 (39 / 6 / 24) | K256 ef400 th256 m100 | 5380 / 7651 (0.009) |
| msmarco (Stage-1 queries) | 100 | 99.1 | 0.63 (0.60-0.79) | 1.04 (0.67-1.09) | 0.70 x 0.89 | 546 / 49 / 1461 (62 / 16 / 21) | K500 ef20 th500 m3 | 513 / 937 (0.104) |
| msmarco (out-of-document queries) | 256 | 197.1 | 1.76 (1.64-2.88) | 2.08 (1.66-3.10) | 1.82 x 0.96 | 448 / 47 / 9338 (57 / 16 / 124) | K500 ef400 th256 m200 | 5377 / 12538 (0.015) |
| msmarco (Stage-1 queries) | 256 | 254.7 | 0.67 (0.65-0.84) | 1.34 (1.29-1.38) | 0.79 x 0.85 | 336 / 42 / 4828 (65 / 33 / 155) | K500 ef50 th500 m20 | 942 / 3182 (0.079) |

## Target 0.99

| queries | k | mean answer | fast ratio (95 %) | dp6 ratio (95 %) | count x cost | arc phases (members) | HRNN cell | HRNN nav / cand (yield) |
|---|---|---|---|---|---|---|---|---|
| msmarco (out-of-document queries) | 10 | - | - (0.00-0.00) | - (0.00-0.00) | - x - | - | K256 ef200 th100 m150 | - |
| msmarco (Stage-1 queries) | 10 | 9.7 | 0.48 (0.33-1.39) | 0.55 (0.46-1.98) | 0.58 x 0.82 | 388 / 66 / 636 (9 / 0 / 0) | K500 ef20 th50 m5 | 513 / 123 (0.078) |
| msmarco (out-of-document queries) | 50 | 30.3 | 2.61 (1.11-4.17) | 2.61 (1.11-4.20) | 2.78 x 0.94 | 615 / 81 / 3506 (20 / 3 / 6) | K256 ef400 th200 m100 | 5380 / 6293 (0.005) |
| msmarco (Stage-1 queries) | 50 | 49.5 | 0.94 (0.68-1.15) | 1.11 (0.83-1.28) | 1.04 x 0.91 | 443 / 58 / 896 (35 / 10 / 5) | K500 ef20 th500 m3 | 513 / 937 (0.052) |
| msmarco (out-of-document queries) | 100 | 69.0 | 1.73 (1.69-3.23) | 2.02 (1.88-3.31) | 1.74 x 0.99 | 507 / 43 / 10016 (33 / 7 / 29) | K500 ef400 th500 m100 | 5377 / 12961 (0.005) |
| msmarco (Stage-1 queries) | 100 | 99.1 | 0.74 (0.52-0.87) | 0.98 (0.80-1.40) | 0.78 x 0.95 | 443 / 58 / 2567 (54 / 21 / 24) | K500 ef20 th500 m10 | 513 / 1872 (0.052) |
| msmarco (out-of-document queries) | 256 | 197.1 | 2.10 (1.78-inf) | 2.10 (1.78-inf) | 2.14 x 0.98 | 448 / 47 / 13727 (57 / 16 / 125) | K500 ef800 th500 m200 | 9615 / 20879 (0.009) |
| msmarco (Stage-1 queries) | 256 | 254.7 | 0.90 (0.86-0.95) | 1.31 (1.27-1.66) | 1.04 x 0.87 | 336 / 42 / 6896 (65 / 33 / 156) | K500 ef10 th500 m50 | 942 / 6587 (0.038) |

## DP-6 cells (k 10 / 50 / 100 / 256 x 0.9-0.99): cells where the arc reaches the target, cells at least as fast, median ratio, 95 % sides

| queries | HRNN comparator | arc reaches target | ratio >= 1 | median | 95 % above / below / straddle (reached cells) |
|---|---|---|---|---|---|
| msmarco (Stage-1 queries) | fast | 16 / 16 | 2 / 16 | 0.77 | 1 / 10 / 5 |
| msmarco (Stage-1 queries) | dp6 | 16 / 16 | 8 / 16 | 1.01 | 3 / 5 / 8 |
| msmarco (out-of-document queries) | fast | 13 / 16 | 12 / 13 | 2.15 | 12 / 1 / 0 |
| msmarco (out-of-document queries) | dp6 | 13 / 16 | 12 / 13 | 2.16 | 12 / 0 / 1 |
