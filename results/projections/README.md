# Number of projections

E2LSH4C with more projections than the default K = ⌈ln(2n)⌉. The column `rule` has four values:

| Rule | K | Depth |
| --- | --- | --- |
| `proof` | smallest K that the proof of Theorem 1 accepts | KΔ_L ≥ R_A + R_B |
| `submitted` | ⌈4 ln(8m²)⌉ of the first version, for a preset size bound m | KΔ_L ≥ R_A + R_B |
| `original` | as `submitted` | Δ_L ≥ 2 max(R_A, R_B), the rule of the first version |
| `depth` | default | Δ_L ≥ 2 max(R_A, R_B) |

[queries.csv](queries.csv) has the columns of [sampling](../sampling/README.md).
[timings.csv](timings.csv) contains the separate timing runs of the rule `proof`.
[projections_report.py](../../scripts/extra/projections_report.py) prints the errors and update times.
