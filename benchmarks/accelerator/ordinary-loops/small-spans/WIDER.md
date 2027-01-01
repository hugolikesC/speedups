# Wider comparison across 192 programs

The [decision rule](WIDER-PLAN.md) requires a gain above 10% over 0.43 on all four small passes and a cost increase of at most 10% on every larger pass. Each pass compares the sums of the per-program medians. Ratios above one favour the trial.

The small-call requirement **failed**. The larger-call requirement **passed**.

## First call with imports ready

Times are mean microseconds per program. Reads count the calls sent to source analysis by 0.43. Saved counts the ones intercepted by the trial. Shortcuts count arithmetic replacements. The final column counts cases where the trial took less, equal or more time than 0.43.

| Size | Python | Pass | Reads | Saved | Shortcuts | Direct µs | 0.43 µs | Trial µs | Direct / trial | 0.43 / trial | Faster / tied / slower |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 8 | 3.13.18 | 1 | 45 | 1 | 0 | 0.824 | 60.526 | 59.515 | 0.0138× | 1.0170× | 14/0/178 |
| 8 | 3.13.18 | 2 | 47 | 2 | 0 | 0.802 | 61.686 | 59.969 | 0.0134× | 1.0286× | 10/0/182 |
| 8 | 3.15.3 | 1 | 46 | 1 | 0 | 0.782 | 63.468 | 62.948 | 0.0124× | 1.0083× | 11/0/181 |
| 8 | 3.15.3 | 2 | 48 | 2 | 0 | 0.756 | 66.591 | 64.975 | 0.0116× | 1.0249× | 10/0/182 |
| 4,096 | 3.13.18 | 1 | 141 | 0 | 133 | 442.752 | 279.890 | 281.787 | 1.5712× | 0.9933× | 54/0/138 |
| 4,096 | 3.13.18 | 2 | 141 | 0 | 133 | 430.031 | 273.941 | 276.183 | 1.5571× | 0.9919× | 31/3/158 |
| 4,096 | 3.15.3 | 1 | 141 | 0 | 133 | 377.814 | 279.518 | 282.094 | 1.3393× | 0.9909× | 38/3/151 |
| 4,096 | 3.15.3 | 2 | 141 | 0 | 133 | 376.105 | 280.323 | 282.267 | 1.3324× | 0.9931× | 44/0/148 |

## Variation by group

Every group has 24 functions. Each interval covers four passes. The last column lists the smallest individual 0.43/trial ratio, its function key and the Python version and pass.

| Group | Size | Reads saved | Direct / trial | 0.43 / trial | Worst vs 0.43 |
| --- | ---: | ---: | ---: | ---: | --- |
| [Expressions](../expressions/applications) | 8 | 1–2 | 0.0058–0.0078× | 1.0830–1.1511× | 0.6767× (AE, 3.15.3, 2) |
| [Expressions](../expressions/applications) | 4,096 | 0–0 | 2.1613–3.3063× | 0.9844–0.9944× | 0.9543× (CO, 3.15.3, 1) |
| [Remainders](../remainders/applications) | 8 | 0–0 | 0.0474–0.0497× | 0.8948–0.9184× | 0.6363× (BP, 3.15.3, 1) |
| [Remainders](../remainders/applications) | 4,096 | 0–0 | 0.6901–0.8901× | 0.9794–0.9908× | 0.8808× (CR, 3.13.18, 2) |
| [Routes](../routes/applications) | 8 | 0–0 | 0.0064–0.0073× | 0.9761–0.9845× | 0.6296× (AM, 3.15.3, 1) |
| [Routes](../routes/applications) | 4,096 | 0–0 | 1.8227–2.0502× | 0.9889–0.9940× | 0.9234× (AA, 3.13.18, 1) |
| [Transfer](../routes/transfer) | 8 | 0–0 | 0.0080–0.0094× | 0.9760–0.9862× | 0.6577× (AY, 3.15.3, 2) |
| [Transfer](../routes/transfer) | 4,096 | 0–0 | 1.5120–1.7273× | 0.9874–0.9911× | 0.8762× (CR, 3.13.18, 1) |
| [Combined](../combinations/applications) | 8 | 0–0 | 0.0073–0.0096× | 0.9681–0.9905× | 0.6514× (V, 3.15.3, 1) |
| [Combined](../combinations/applications) | 4,096 | 0–0 | 1.2425–1.5448× | 0.9868–0.9969× | 0.9562× (CJ, 3.15.3, 1) |
| [Field](../field/applications) | 8 | 0–0 | 0.0340–0.0466× | 0.9608–0.9763× | 0.6469× (BO, 3.15.3, 1) |
| [Field](../field/applications) | 4,096 | 0–0 | 1.0538–1.1260× | 0.9969–1.0004× | 0.9097× (BO, 3.15.3, 2) |
| [More combinations](../combinations/fresh) | 8 | 0–0 | 0.0217–0.0261× | 0.9758–0.9943× | 0.6365× (AM, 3.15.3, 1) |
| [More combinations](../combinations/fresh) | 4,096 | 0–0 | 1.0185–1.0553× | 0.9918–0.9976× | 0.8820× (V, 3.13.18, 2) |
| [Varied](../plain-sums/transfer/applications) | 8 | 0–0 | 0.0561–0.0610× | 0.9468–0.9564× | 0.6285× (BP, 3.13.18, 2) |
| [Varied](../plain-sums/transfer/applications) | 4,096 | 0–0 | 0.7709–0.8000× | 0.9905–0.9933× | 0.6471× (R, 3.15.3, 1) |
