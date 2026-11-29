# P4 code arms: held-out precision / recall of the code alone, every k in 8..256 (micro; AG-P4c, `rankdomain/p4_code_arms.py`)

Arms: base = served c2m48 P1_KH64_drop; A = one-sided tail (same 15 stored knots 62..256, same P1 layout); B = served tail, uint16 head increments; AB = both. 'below' = base rows (entries x, k over k = 8..256) with decoded radius < r_k (1 - 1e-9).


## sift (5000 test queries)

| arm | row B | recall min (k) | recall k 10 / 65 / 100 / 256 | precision min (k) | precision k 10 / 65 / 100 / 256 | fp/q k 10 / 65 / 100 / 256 | below rows (entries) |
|---|---|---|---|---|---|---|---|
| base | 78 | 0.9967 (256) | 0.9998 / 0.9978 / 0.9982 / 0.9967 | 0.9900 (65) | 0.9971 / 0.9900 / 0.9937 / 0.9952 | 0.03 / 0.65 / 0.64 / 1.24 | 1000000 (66355969) |
| A | 78 | 0.9998 (10) | 0.9998 / 1.0000 / 1.0000 / 1.0000 | 0.9828 (147) | 0.9971 / 0.9853 / 0.9834 / 0.9869 | 0.03 / 0.96 / 1.68 / 3.43 | 4980 (7596) |
| B | 134 | 0.9967 (256) | 1.0000 / 0.9978 / 0.9982 / 0.9967 | 0.9900 (65) | 0.9971 / 0.9900 / 0.9937 / 0.9952 | 0.03 / 0.65 / 0.64 / 1.24 | 1000000 (66348373) |
| AB | 134 | 1.0000 (8) | 1.0000 / 1.0000 / 1.0000 / 1.0000 | 0.9828 (147) | 0.9971 / 0.9853 / 0.9834 / 0.9869 | 0.03 / 0.96 / 1.68 / 3.43 | 0 (0) |

## gist (1000 test queries)

| arm | row B | recall min (k) | recall k 10 / 65 / 100 / 256 | precision min (k) | precision k 10 / 65 / 100 / 256 | fp/q k 10 / 65 / 100 / 256 | below rows (entries) |
|---|---|---|---|---|---|---|---|
| base | 78 | 0.9966 (256) | 0.9998 / 0.9976 / 0.9981 / 0.9966 | 0.9905 (65) | 0.9970 / 0.9905 / 0.9935 / 0.9953 | 0.03 / 0.62 / 0.65 / 1.20 | 1000000 (66442414) |
| A | 78 | 0.9998 (53) | 0.9998 / 1.0000 / 1.0000 / 1.0000 | 0.9823 (139) | 0.9970 / 0.9859 / 0.9834 / 0.9872 | 0.03 / 0.93 / 1.68 / 3.34 | 4599 (55065) |
| B | 134 | 0.9966 (256) | 1.0000 / 0.9976 / 0.9981 / 0.9966 | 0.9905 (65) | 0.9970 / 0.9905 / 0.9935 / 0.9953 | 0.03 / 0.62 / 0.65 / 1.20 | 1000000 (66387349) |
| AB | 134 | 1.0000 (8) | 1.0000 / 1.0000 / 1.0000 / 1.0000 | 0.9823 (139) | 0.9970 / 0.9859 / 0.9834 / 0.9872 | 0.03 / 0.93 / 1.68 / 3.34 | 0 (0) |

## t2i_holdout2 (1000 test queries)

| arm | row B | recall min (k) | recall k 10 / 65 / 100 / 256 | precision min (k) | precision k 10 / 65 / 100 / 256 | fp/q k 10 / 65 / 100 / 256 | below rows (entries) |
|---|---|---|---|---|---|---|---|
| base | 78 | 0.9968 (256) | 1.0000 / 0.9979 / 0.9983 / 0.9968 | 0.9904 (65) | 0.9981 / 0.9904 / 0.9934 / 0.9951 | 0.02 / 0.64 / 0.67 / 1.29 | 998000 (65715195) |
| A | 78 | 1.0000 (8) | 1.0000 / 1.0000 / 1.0000 / 1.0000 | 0.9827 (159) | 0.9981 / 0.9860 / 0.9838 / 0.9871 | 0.02 / 0.94 / 1.69 / 3.43 | 686 (1242) |
| B | 134 | 0.9968 (256) | 1.0000 / 0.9979 / 0.9983 / 0.9968 | 0.9904 (65) | 0.9981 / 0.9904 / 0.9934 / 0.9951 | 0.02 / 0.64 / 0.67 / 1.29 | 998000 (65713953) |
| AB | 134 | 1.0000 (8) | 1.0000 / 1.0000 / 1.0000 / 1.0000 | 0.9827 (159) | 0.9981 / 0.9860 / 0.9838 / 0.9871 | 0.02 / 0.94 / 1.69 / 3.43 | 0 (0) |

## msmarco_holdout (500 test queries)

| arm | row B | recall min (k) | recall k 10 / 65 / 100 / 256 | precision min (k) | precision k 10 / 65 / 100 / 256 | fp/q k 10 / 65 / 100 / 256 | below rows (entries) |
|---|---|---|---|---|---|---|---|
| base | 78 | 0.9920 (12) | 0.9953 / 0.9980 / 0.9980 / 0.9970 | 0.9866 (65) | 0.9986 / 0.9866 / 0.9934 / 0.9943 | 0.01 / 0.87 / 0.66 / 1.46 | 999000 (66762928) |
| A | 78 | 0.9920 (12) | 0.9953 / 1.0000 / 1.0000 / 1.0000 | 0.9798 (115) | 0.9986 / 0.9816 / 0.9831 / 0.9846 | 0.01 / 1.20 / 1.71 / 3.98 | 219552 (528887) |
| B | 134 | 0.9967 (161) | 1.0000 / 0.9980 / 0.9980 / 0.9970 | 0.9866 (65) | 0.9986 / 0.9866 / 0.9934 / 0.9943 | 0.01 / 0.87 / 0.66 / 1.46 | 999000 (66234041) |
| AB | 134 | 1.0000 (8) | 1.0000 / 1.0000 / 1.0000 / 1.0000 | 0.9798 (115) | 0.9986 / 0.9816 / 0.9831 / 0.9846 | 0.01 / 1.20 / 1.71 / 3.98 | 0 (0) |

## msong_holdout2 (1000 test queries)

| arm | row B | recall min (k) | recall k 10 / 65 / 100 / 256 | precision min (k) | precision k 10 / 65 / 100 / 256 | fp/q k 10 / 65 / 100 / 256 | below rows (entries) |
|---|---|---|---|---|---|---|---|
| base | 78 | 0.9969 (256) | 1.0000 / 0.9975 / 0.9984 / 0.9969 | 0.9900 (65) | 0.9960 / 0.9900 / 0.9935 / 0.9957 | 0.04 / 0.64 / 0.64 / 1.05 | 990272 (65225430) |
| A | 78 | 0.9999 (12) | 1.0000 / 1.0000 / 1.0000 / 1.0000 | 0.9830 (129) | 0.9960 / 0.9852 / 0.9841 / 0.9876 | 0.04 / 0.94 / 1.56 / 3.10 | 262 (856) |
| B | 134 | 0.9969 (256) | 1.0000 / 0.9975 / 0.9984 / 0.9969 | 0.9900 (65) | 0.9960 / 0.9900 / 0.9935 / 0.9957 | 0.04 / 0.64 / 0.64 / 1.05 | 990272 (65224574) |
| AB | 134 | 1.0000 (8) | 1.0000 / 1.0000 / 1.0000 / 1.0000 | 0.9830 (129) | 0.9960 / 0.9852 / 0.9841 / 0.9876 | 0.04 / 0.94 / 1.56 / 3.10 | 0 (0) |

## dbpedia_holdout (1000 test queries)

| arm | row B | recall min (k) | recall k 10 / 65 / 100 / 256 | precision min (k) | precision k 10 / 65 / 100 / 256 | fp/q k 10 / 65 / 100 / 256 | below rows (entries) |
|---|---|---|---|---|---|---|---|
| base | 78 | 0.9967 (256) | 0.9997 / 0.9979 / 0.9984 / 0.9967 | 0.9903 (65) | 0.9975 / 0.9903 / 0.9932 / 0.9951 | 0.02 / 0.64 / 0.68 / 1.25 | 973000 (63991017) |
| A | 78 | 0.9995 (11) | 0.9997 / 1.0000 / 1.0000 / 1.0000 | 0.9829 (134) | 0.9975 / 0.9861 / 0.9840 / 0.9866 | 0.02 / 0.92 / 1.62 / 3.47 | 8503 (13820) |
| B | 134 | 0.9967 (256) | 1.0000 / 0.9979 / 0.9984 / 0.9967 | 0.9903 (65) | 0.9975 / 0.9903 / 0.9932 / 0.9951 | 0.02 / 0.64 / 0.68 / 1.25 | 973000 (63977197) |
| AB | 134 | 1.0000 (8) | 1.0000 / 1.0000 / 1.0000 / 1.0000 | 0.9829 (134) | 0.9975 / 0.9861 / 0.9840 / 0.9866 | 0.02 / 0.92 / 1.62 / 3.47 | 0 (0) |

## Recall below 1 and precision floors per k range (all sets)

| set | arm | k with recall < 1 (count; min) | k with recall < 0.998 | k with precision < 0.99 | mean fp/q k 65..256 | mean fp/q k 8..64 |
|---|---|---|---|---|---|---|
| sift | base | 198 k in 9..256; 0.99670 | 135 k in 65..256 | none | 0.85 | 0.10 |
| sift | A | 6 k in 9..15; 0.99975 | none | 192 k in 65..256 | 2.58 | 0.10 |
| sift | B | 192 k in 65..256; 0.99670 | 135 k in 65..256 | none | 0.85 | 0.10 |
| sift | AB | none | none | 192 k in 65..256 | 2.58 | 0.10 |
| gist | base | 208 k in 10..256; 0.99663 | 136 k in 65..256 | none | 0.84 | 0.11 |
| gist | A | 16 k in 10..64; 0.99979 | none | 192 k in 65..256 | 2.58 | 0.11 |
| gist | B | 192 k in 65..256; 0.99663 | 136 k in 65..256 | none | 0.84 | 0.11 |
| gist | AB | none | none | 192 k in 65..256 | 2.58 | 0.11 |
| t2i_holdout2 | base | 192 k in 65..256; 0.99677 | 124 k in 65..256 | none | 0.85 | 0.10 |
| t2i_holdout2 | A | none | none | 192 k in 65..256 | 2.56 | 0.10 |
| t2i_holdout2 | B | 192 k in 65..256; 0.99677 | 124 k in 65..256 | none | 0.85 | 0.10 |
| t2i_holdout2 | AB | none | none | 192 k in 65..256 | 2.56 | 0.10 |
| msmarco_holdout | base | 211 k in 9..256; 0.99200 | 138 k in 9..256 | 12 k in 65..76 | 0.88 | 0.10 |
| msmarco_holdout | A | 19 k in 9..27; 0.99200 | 9 k in 9..17 | 192 k in 65..256 | 2.77 | 0.10 |
| msmarco_holdout | B | 192 k in 65..256; 0.99670 | 129 k in 65..256 | 12 k in 65..76 | 0.88 | 0.10 |
| msmarco_holdout | AB | none | none | 192 k in 65..256 | 2.77 | 0.10 |
| msong_holdout2 | base | 194 k in 12..256; 0.99693 | 123 k in 65..256 | 65 | 0.80 | 0.09 |
| msong_holdout2 | A | 12, 18; 0.99992 | none | 192 k in 65..256 | 2.38 | 0.09 |
| msong_holdout2 | B | 192 k in 65..256; 0.99693 | 123 k in 65..256 | 65 | 0.80 | 0.09 |
| msong_holdout2 | AB | none | none | 192 k in 65..256 | 2.38 | 0.09 |
| dbpedia_holdout | base | 201 k in 9..256; 0.99669 | 129 k in 65..256 | none | 0.84 | 0.09 |
| dbpedia_holdout | A | 9 k in 9..21; 0.99953 | none | 192 k in 65..256 | 2.52 | 0.09 |
| dbpedia_holdout | B | 192 k in 65..256; 0.99669 | 129 k in 65..256 | none | 0.84 | 0.09 |
| dbpedia_holdout | AB | none | none | 192 k in 65..256 | 2.52 | 0.09 |

## Encoder records (data/cache/p4arm_<set>.npz, key stats)

| set | envelope rows widened Q 96 / 384 / 1536 | P1-infeasible rows (deltas < 0 / > 255) | rows raised after Q 384 | head16 max increment | head8 clipped rows |
|---|---|---|---|---|---|
| sift | 113 / 0 / 0 | 4189 (4195 / 0) | 0 | 1581 | 4980 |
| gist | 659 / 112 / 0 | 5851 (5570 / 555) | 239 | 17372 | 4599 |
| t2i_holdout2 | 239 / 10 / 0 | 3964 (3920 / 61) | 0 | 2156 | 686 |
| msmarco_holdout | 4233 / 1399 / 0 | 7742 (9139 / 2995) | 1132 | 9769 | 219552 |
| msong_holdout2 | 533 / 0 / 0 | 4294 (4295 / 0) | 0 | 1059 | 262 |
| dbpedia_holdout | 2515 / 137 / 0 | 5701 (4920 / 1395) | 207 | 1786 | 8503 |

## Reading

- One-sided tail (A): false positives per query 2.37-2.65x the served tail at k = 100 and 2.66-2.94x at k = 256 (K_stage0 expected about 2x; the envelope must also hold between the 15 knots, which this run does not separate from the lattice rounding); recall 1 at every k > 64 on every set; row unchanged (78 B).
- uint16 head (B): recall 1 at every k <= 64 on every set; +56 B per row (134 B). Only MSMARCO needs it (22 % clipped rows); elsewhere the clipped rows cost at most 0.0005 recall at k <= 64.
- End to end: arc_search answers d^2 <= r_hat^2 without verification against the exact radius ('verified': 0 in the timed records; 'rechecked' is only the float32 tolerance band), so the extra radius of a one-sided code returns non-members: lower precision of the answer, not extra verification work (the search may also evaluate somewhat more nodes before its patience stop).
