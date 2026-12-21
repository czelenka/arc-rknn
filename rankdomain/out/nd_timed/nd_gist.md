# Arc built from HRNN's approximate kNN graph: time and recall (results\nd_gist\out)

Written by `rankdomain/nd_timed_readout.py`; conventions in its header. One job, one node: Arc (nd) in pass nd, HRNN (K = 256, 500) and Arc (exact) in pass exact, Arc (nd) re-timed in pass ndre. Compact tier, k_ref 100, W 64, k_pd 100, M 16, c2m48 with the stored first radii and the table decode; targets 0.9, 0.95, 0.98, 0.99; 3 Arc cells and 10 HRNN cells per (k, target). Node: node42 / node42.

## k = 10

| target | Arc (nd) ms, recall, precision, ndc | Arc (exact) ms, recall, precision, ndc | HRNN ms, recall, precision, ndc (K) | HRNN / Arc(nd) | HRNN / Arc(exact) | Arc(nd) / Arc(exact) | ndc nd / exact |
|---|---|---|---|---|---|---|---|
| 0.9 | 1.161, 0.9142, 0.9939, 3772 | 1.152, 0.9136, 0.9975, 3856 | 3.750, 0.9033, 0.9950, 12362 (500) | 3.23 | 3.26 | 1.008 | 0.978 |
| 0.95 | 1.735, 0.9625, 0.9934, 5389 | 1.553, 0.9545, 0.9976, 5101 | 5.803, 0.9513, 0.9931, 19065 (256) | 3.34 | 3.74 | 1.118 | 1.056 |
| 0.98 | 2.611, 0.9850, 0.9929, 8481 | 2.812, 0.9880, 0.9979, 8889 | 8.783, 0.9817, 0.9953, 28254 (500) | 3.36 | 3.12 | 0.929 | 0.954 |
| 0.99 | 3.448, 0.9904, 0.9926, 10670 | 4.593, 0.9970, 0.9979, 14204 | 11.044, 0.9908, 0.9930, 35891 (256) | 3.20 | 2.40 | 0.751 | 0.751 |

## k = 50

| target | Arc (nd) ms, recall, precision, ndc | Arc (exact) ms, recall, precision, ndc | HRNN ms, recall, precision, ndc (K) | HRNN / Arc(nd) | HRNN / Arc(exact) | Arc(nd) / Arc(exact) | ndc nd / exact |
|---|---|---|---|---|---|---|---|
| 0.9 | 1.961, 0.9374, 0.9816, 6254 | 1.919, 0.9395, 0.9965, 6252 | 5.503, 0.9055, 0.9892, 17704 (500) | 2.81 | 2.87 | 1.022 | 1.000 |
| 0.95 | 2.473, 0.9645, 0.9800, 7949 | 2.425, 0.9625, 0.9966, 7862 | 8.551, 0.9513, 0.9820, 27297 (256) | 3.46 | 3.53 | 1.020 | 1.011 |
| 0.98 | 3.706, 0.9851, 0.9791, 11838 | 3.628, 0.9847, 0.9966, 11751 | 12.759, 0.9842, 0.9892, 40969 (500) | 3.44 | 3.52 | 1.021 | 1.007 |
| 0.99 | 5.992, 0.9957, 0.9782, 17544 | 5.814, 0.9961, 0.9966, 17399 | 16.431, 0.9913, 0.9893, 52296 (500) | 2.74 | 2.83 | 1.031 | 1.008 |

## k = 100

| target | Arc (nd) ms, recall, precision, ndc | Arc (exact) ms, recall, precision, ndc | HRNN ms, recall, precision, ndc (K) | HRNN / Arc(nd) | HRNN / Arc(exact) | Arc(nd) / Arc(exact) | ndc nd / exact |
|---|---|---|---|---|---|---|---|
| 0.9 | 2.707, 0.9458, 0.9740, 8334 | 2.631, 0.9432, 0.9930, 8114 | 6.373, 0.9104, 0.9881, 20483 (500) | 2.35 | 2.42 | 1.029 | 1.027 |
| 0.95 | 4.787, 0.9870, 0.9733, 14463 | 4.662, 0.9852, 0.9930, 14331 | 9.720, 0.9535, 0.9879, 31166 (500) | 2.03 | 2.09 | 1.027 | 1.009 |
| 0.98 | 4.787, 0.9870, 0.9733, 14463 | 4.662, 0.9852, 0.9930, 14331 | 13.421, 0.9816, 0.9877, 42710 (500) | 2.80 | 2.88 | 1.027 | 1.009 |
| 0.99 | 5.542, 0.9903, 0.9731, 16659 | 5.455, 0.9901, 0.9928, 16548 | 18.092, 0.9928, 0.9876, 57401 (500) | 3.26 | 3.32 | 1.016 | 1.007 |

## k = 256

| target | Arc (nd) ms, recall, precision, ndc | Arc (exact) ms, recall, precision, ndc | HRNN ms, recall, precision, ndc (K) | HRNN / Arc(nd) | HRNN / Arc(exact) | Arc(nd) / Arc(exact) | ndc nd / exact |
|---|---|---|---|---|---|---|---|
| 0.9 | 2.869, 0.9029, 0.9634, 8592 | 2.744, 0.9006, 0.9952, 8336 | 8.467, 0.9034, 0.9790, 26962 (500) | 2.95 | 3.09 | 1.046 | 1.031 |
| 0.95 | 4.044, 0.9545, 0.9620, 12135 | 3.914, 0.9513, 0.9951, 11824 | 12.749, 0.9508, 0.9786, 40969 (500) | 3.15 | 3.26 | 1.033 | 1.026 |
| 0.98 | 6.663, 0.9882, 0.9603, 19528 | 6.450, 0.9852, 0.9950, 19159 | 18.093, 0.9815, 0.9775, 57401 (500) | 2.72 | 2.81 | 1.033 | 1.019 |
| 0.99 | 7.559, 0.9920, 0.9599, 22001 | 8.719, 0.9935, 0.9948, 25800 | 26.750, 0.9908, 0.9769, 83343 (500) | 3.54 | 3.07 | 0.867 | 0.853 |

## Summary

- Arc (nd) reaches the target in 16 of 16 combinations (Arc (exact) 16, HRNN 16).
- Arc (nd) reaches the target and is at least as fast as HRNN's fastest index in 16 of 16 (Arc (exact): 16 of 16).
- Median HRNN / Arc(nd) 3.18, HRNN / Arc(exact) 3.08, Arc(nd) / Arc(exact) 1.024 (range 0.751 to 1.118).
- Median distance computations Arc(nd) / Arc(exact) 1.009, HRNN / Arc(nd) 3.30.
- Precision of the fastest cells: Arc (nd) 0.9599 to 0.9939, Arc (exact) 0.9928 to 0.9979.

## Anchor: Arc (nd) re-timed after the exact pass (pass ndre, same cells)

- ms in ndre / ms in nd of the selected cell: median 1.002, range 1.002 to 1.008 (16 cells).
- With the ndre times: Arc(nd) / Arc(exact) median 1.026; HRNN / Arc(nd) median 3.16, at least as fast in 16 of 16.

## check_timing.py

- nd: all checks passed (WARN = not decidable or informational)
- exact: all checks passed (WARN = not decidable or informational)
- ndre: all checks passed (WARN = not decidable or informational)

## nd_gate.txt

```
col_k100 of the nd export: equal to the nd table True; differs from the exact table at 986082 of 1000000 points; mean nd / exact - 1 = 3.710e-04
```

## passes.txt

```
=== pass nd 2026-12-15T18:54:16+01:00 in /cluster/arc-rknn/runs/nd_gist/ndtree: HRNN=0 LOCAL_CACHE=
=== pass nd exit 0 2026-12-15T19:25:10+01:00
=== pass exact 2026-12-15T19:25:17+01:00 in /cluster/arc-rknn/rev/5834090cab1ec92d0a3346a1624ca3acb2cd79b8: LOCAL_CACHE=1
=== pass exact exit 0 2026-12-16T01:22:53+01:00
=== pass ndre 2026-12-16T01:22:53+01:00 in /cluster/arc-rknn/runs/nd_gist/ndtree: HRNN=0 LOCAL_CACHE= RESUME_FROM=/cluster/arc-rknn/runs/nd_gist/out/nd
=== pass ndre exit 0 2026-12-16T01:39:18+01:00
nd_timed done 2026-12-16T01:39:18+01:00
```
