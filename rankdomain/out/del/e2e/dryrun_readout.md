# Deletion runs /home/user/agm3b/job_out

## Deletions (one thread, CPU 0; start: the full index, code to k = 500)

| split | arc ms/deletion (p95) | search / rows / mark / re-encode | compaction ms/deletion | affected rows | recall at KQ / within r_K | re-encodes (rows) | ms per re-encode | buffer B/pt | export |
|---|---|---|---|---|---|---|---|---|---|

Settings: 

## HRNN deleteBatch (offline batch on the full layout, no refill; ms per deleted point)

| split | index K | k | one call with all of B, 1 thread | calls of 1000, 1 thread | calls of 1, 1 thread | one call, all threads | rows with fewer than k entries left | arc / HRNN (one call) | arc / HRNN (calls of 1) |
|---|---|---|---|---|---|---|---|---|---|

## Query time, del_clu (ft) vs rebuild_clu (ft) (test half, ms/query; recall)

| k | target | rebuild_clu | del_clu | ratio | within 5 % |
|---|---|---|---|---|---|
| 10 | 0.9 | 0.5118 (0.9930) | 0.4756 (0.9919) | 0.929 | yes |
| 10 | 0.95 | 0.5118 (0.9930) | 0.4756 (0.9919) | 0.929 | yes |
| 10 | 0.98 | 0.5118 (0.9930) | 0.4756 (0.9919) | 0.929 | yes |
| 10 | 0.99 | 0.5118 (0.9930) | 0.4756 (0.9919) | 0.929 | yes |
| 10 | 0.995 | 0.7642 (0.9985) | 0.7631 (0.9980) | 0.999 | yes |
| 100 | 0.9 | 0.9142 (0.9925) | 0.9393 (0.9906) | 1.027 | yes |
| 100 | 0.95 | 0.9142 (0.9925) | 0.9393 (0.9906) | 1.027 | yes |
| 100 | 0.98 | 0.9142 (0.9925) | 0.9393 (0.9906) | 1.027 | yes |
| 100 | 0.99 | 0.9142 (0.9925) | 0.9393 (0.9906) | 1.027 | yes |
| 100 | 0.995 | 1.3332 (0.9966) | 1.3313 (0.9950) | 0.999 | yes |

Same configuration in both groups (6 cells; del_clu / rebuild_clu):

| k | cells | ms ratio median [min, max] | ndc ratio median | recall diff mean [min, max] | max recall rebuild / deleted |
|---|---|---|---|---|---|
| 10 | 3 | 0.979 [0.929, 0.999] | 0.987 | -0.0052 [-0.0141, -0.0005] | 0.9985 / 0.9980 |
| 100 | 3 | 1.027 [0.999, 1.057] | 1.006 | -0.0087 [-0.0225, -0.0016] | 0.9966 / 0.9950 |

## Query time, del_uni (ft) vs rebuild_uni (ft) (test half, ms/query; recall)

| k | target | rebuild_uni | del_uni | ratio | within 5 % |
|---|---|---|---|---|---|
| 10 | 0.9 | 0.4727 (0.9934) | 0.4639 (0.9917) | 0.981 | yes |
| 10 | 0.95 | 0.4727 (0.9934) | 0.4639 (0.9917) | 0.981 | yes |
| 10 | 0.98 | 0.4727 (0.9934) | 0.4639 (0.9917) | 0.981 | yes |
| 10 | 0.99 | 0.4727 (0.9934) | 0.4639 (0.9917) | 0.981 | yes |
| 10 | 0.995 | 0.7391 (0.9985) | 0.7189 (0.9983) | 0.973 | yes |
| 100 | 0.9 | 0.8793 (0.9925) | 0.8824 (0.9906) | 1.004 | yes |
| 100 | 0.95 | 0.8793 (0.9925) | 0.8824 (0.9906) | 1.004 | yes |
| 100 | 0.98 | 0.8793 (0.9925) | 0.8824 (0.9906) | 1.004 | yes |
| 100 | 0.99 | 0.8793 (0.9925) | 0.8824 (0.9906) | 1.004 | yes |
| 100 | 0.995 | 1.2632 (0.9965) | 1.3158 (0.9951) | 1.042 | yes |

Same configuration in both groups (6 cells; del_uni / rebuild_uni):

| k | cells | ms ratio median [min, max] | ndc ratio median | recall diff mean [min, max] | max recall rebuild / deleted |
|---|---|---|---|---|---|
| 10 | 3 | 0.973 [0.923, 0.981] | 0.973 | -0.0046 [-0.0117, -0.0002] | 0.9985 / 0.9983 |
| 100 | 3 | 1.004 [0.967, 1.042] | 0.994 | -0.0072 [-0.0181, -0.0014] | 0.9965 / 0.9951 |
