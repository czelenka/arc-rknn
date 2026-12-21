# Arc built from HRNN's approximate kNN graph: time and recall (results\nd_sift\out)

Written by `rankdomain/nd_timed_readout.py`; conventions in its header. One job, one node: Arc (nd) in pass nd, HRNN (K = 256, 500) and Arc (exact) in pass exact, Arc (nd) re-timed in pass ndre. Compact tier, k_ref 100, W 64, k_pd 100, M 16, c2m48 with the stored first radii and the table decode; targets 0.9, 0.95, 0.98, 0.99; 3 Arc cells and 10 HRNN cells per (k, target). Node: node19 / node19.

## k = 10

| target | Arc (nd) ms, recall, precision, ndc | Arc (exact) ms, recall, precision, ndc | HRNN ms, recall, precision, ndc (K) | HRNN / Arc(nd) | HRNN / Arc(exact) | Arc(nd) / Arc(exact) | ndc nd / exact |
|---|---|---|---|---|---|---|---|
| 0.9 | 0.139, 0.9015, 0.9973, 963 | 0.140, 0.9026, 0.9978, 964 | 0.222, 0.9173, 0.9999, 2026 (256) | 1.59 | 1.59 | 0.995 | 0.999 |
| 0.95 | 0.204, 0.9502, 0.9972, 1317 | 0.199, 0.9513, 0.9975, 1293 | 0.338, 0.9606, 0.9999, 3013 (256) | 1.66 | 1.70 | 1.028 | 1.019 |
| 0.98 | 0.307, 0.9802, 0.9973, 1913 | 0.305, 0.9807, 0.9974, 1907 | 0.540, 0.9870, 0.9999, 4525 (256) | 1.76 | 1.77 | 1.007 | 1.003 |
| 0.99 | 0.445, 0.9929, 0.9973, 2830 | 0.444, 0.9929, 0.9974, 2833 | 0.642, 0.9924, 0.9999, 5291 (256) | 1.44 | 1.44 | 1.000 | 0.999 |

## k = 50

| target | Arc (nd) ms, recall, precision, ndc | Arc (exact) ms, recall, precision, ndc | HRNN ms, recall, precision, ndc (K) | HRNN / Arc(nd) | HRNN / Arc(exact) | Arc(nd) / Arc(exact) | ndc nd / exact |
|---|---|---|---|---|---|---|---|
| 0.9 | 0.241, 0.9010, 0.9972, 1450 | 0.314, 0.9495, 0.9974, 2010 | 0.342, 0.9101, 0.9998, 3013 (256) | 1.42 | 1.09 | 0.766 | 0.722 |
| 0.95 | 0.342, 0.9520, 0.9971, 2024 | 0.341, 0.9516, 0.9974, 2021 | 0.546, 0.9631, 0.9998, 4525 (256) | 1.59 | 1.60 | 1.004 | 1.001 |
| 0.98 | 0.458, 0.9809, 0.9970, 2864 | 0.458, 0.9806, 0.9973, 2864 | 0.765, 0.9803, 0.9996, 5865 (500) | 1.67 | 1.67 | 1.001 | 1.000 |
| 0.99 | 0.660, 0.9943, 0.9970, 4052 | 0.660, 0.9939, 0.9973, 4065 | 1.090, 0.9914, 0.9996, 8253 (500) | 1.65 | 1.65 | 1.000 | 0.997 |

## k = 100

| target | Arc (nd) ms, recall, precision, ndc | Arc (exact) ms, recall, precision, ndc | HRNN ms, recall, precision, ndc (K) | HRNN / Arc(nd) | HRNN / Arc(exact) | Arc(nd) / Arc(exact) | ndc nd / exact |
|---|---|---|---|---|---|---|---|
| 0.9 | 0.309, 0.9022, 0.9934, 1875 | 0.308, 0.9023, 0.9939, 1886 | 0.418, 0.9060, 0.9996, 3572 (256) | 1.35 | 1.36 | 1.004 | 0.994 |
| 0.95 | 0.448, 0.9550, 0.9931, 2684 | 0.449, 0.9545, 0.9937, 2691 | 0.657, 0.9595, 0.9996, 5291 (256) | 1.46 | 1.46 | 0.998 | 0.997 |
| 0.98 | 0.636, 0.9813, 0.9931, 3695 | 0.630, 0.9802, 0.9935, 3701 | 1.009, 0.9818, 0.9995, 7448 (500) | 1.59 | 1.60 | 1.010 | 0.998 |
| 0.99 | 0.886, 0.9929, 0.9930, 5041 | 0.879, 0.9928, 0.9934, 5058 | 1.295, 0.9912, 0.9995, 9957 (256) | 1.46 | 1.47 | 1.008 | 0.997 |

## k = 256

| target | Arc (nd) ms, recall, precision, ndc | Arc (exact) ms, recall, precision, ndc | HRNN ms, recall, precision, ndc (K) | HRNN / Arc(nd) | HRNN / Arc(exact) | Arc(nd) / Arc(exact) | ndc nd / exact |
|---|---|---|---|---|---|---|---|
| 0.9 | 0.511, 0.9126, 0.9945, 2972 | 0.509, 0.9118, 0.9956, 2973 | 0.600, 0.9054, 0.9986, 4731 (256) | 1.17 | 1.18 | 1.005 | 1.000 |
| 0.95 | 0.721, 0.9598, 0.9942, 4131 | 0.720, 0.9588, 0.9953, 4115 | 0.861, 0.9524, 0.9985, 6712 (256) | 1.19 | 1.20 | 1.000 | 1.004 |
| 0.98 | 0.971, 0.9812, 0.9941, 5482 | 0.973, 0.9804, 0.9952, 5483 | 1.409, 0.9804, 0.9988, 10087 (500) | 1.45 | 1.45 | 0.997 | 1.000 |
| 0.99 | 1.287, 0.9913, 0.9940, 7157 | 1.293, 0.9905, 0.9952, 7141 | 1.995, 0.9924, 0.9984, 14681 (256) | 1.55 | 1.54 | 0.995 | 1.002 |

## Summary

- Arc (nd) reaches the target in 16 of 16 combinations (Arc (exact) 16, HRNN 16).
- Arc (nd) reaches the target and is at least as fast as HRNN's fastest index in 16 of 16 (Arc (exact): 16 of 16).
- Median HRNN / Arc(nd) 1.51, HRNN / Arc(exact) 1.51, Arc(nd) / Arc(exact) 1.001 (range 0.766 to 1.028).
- Median distance computations Arc(nd) / Arc(exact) 0.999, HRNN / Arc(nd) 2.03.
- Precision of the fastest cells: Arc (nd) 0.9930 to 0.9973, Arc (exact) 0.9934 to 0.9978.

## Anchor: Arc (nd) re-timed after the exact pass (pass ndre, same cells)

- ms in ndre / ms in nd of the selected cell: median 1.000, range 0.989 to 1.005 (16 cells).
- With the ndre times: Arc(nd) / Arc(exact) median 1.000; HRNN / Arc(nd) median 1.50, at least as fast in 16 of 16.

## check_timing.py

- nd: all checks passed (WARN = not decidable or informational)
- exact: all checks passed (WARN = not decidable or informational)
- ndre: all checks passed (WARN = not decidable or informational)

## nd_gate.txt

```
col_k100 of the nd export: equal to the nd table True; differs from the exact table at 44817 of 1000000 points; mean nd / exact - 1 = 1.666e-05
```

## passes.txt

```
=== pass nd 2026-12-15T18:49:31+01:00 in /cluster/arc-rknn/runs/nd_sift/ndtree: HRNN=0 LOCAL_CACHE=
=== pass nd exit 0 2026-12-15T19:18:16+01:00
=== pass exact 2026-12-15T19:18:26+01:00 in /cluster/arc-rknn/rev/5834090cab1ec92d0a3346a1624ca3acb2cd79b8: LOCAL_CACHE=1
=== pass exact exit 0 2026-12-15T21:33:44+01:00
=== pass ndre 2026-12-15T21:33:45+01:00 in /cluster/arc-rknn/runs/nd_sift/ndtree: HRNN=0 LOCAL_CACHE= RESUME_FROM=/cluster/arc-rknn/runs/nd_sift/out/nd
=== pass ndre exit 0 2026-12-15T21:46:53+01:00
nd_timed done 2026-12-15T21:46:53+01:00
```
