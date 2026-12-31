# Fixed choices for the new repeated-update applications

The [decision rule](https://github.com/hugolikesC/speedups/blob/2587348226bb28e3eb98d982a7a3183d023255c1/benchmarks/accelerator/periodic/README.md) selects the two smallest sums of familiar job medians. The [data](measurements/screen.jsonl) contain three randomized blocks per job and 6,912 calls. Times below sum one median per job, including all work inside the function. The implementations and tuple inputs were already in memory.

| Rank | Method | 12 ticks | 4,096 ticks | 200,000 ticks | 10¹⁵ ticks | Total ms |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | [BW](python/BW/README.md) | 0.271 | 0.548 | 0.529 | 0.575 | 1.922 |
| 2 | [BO](python/BO/README.md) | 0.383 | 0.753 | 0.755 | 0.869 | 2.760 |
| 3 | [BJ](python/BJ/README.md) | 0.612 | 0.821 | 0.811 | 0.939 | 3.182 |

The columns are rounded separately. Confirm BW as A and BO as B without retuning after opening the next set. The [24 familiar applications](applications) passed their own tests and the shared checks against literal updates and exact matrix powers. An additional adversarial check is required before confirmation.

## Why the first two can jump

At one fixed phase, a complete period is an affine map F(x) = Ax + b. Subtract its values at two states and b disappears. Consequently each successive displacement is the matrix A applied to the previous displacement. If a whole displacement vector repeats, every displacement afterward repeats at the same offset. The positions can continue to change with each period. The cycle’s accumulated displacement accounts for that motion. A comparison of only one field or selected summaries would not establish the recurrence.

The same proof works on differences of differences. If one of those vectors reaches zero, it stays zero. Binomial sums then yield the final state directly. BW also checks equal displacements over a fixed stride. Applying F repeatedly with that stride is itself an affine map. The test is exact even when intervening increments differ. If no shortcut applies, matrix powering handles the remaining complete periods and the original steps handle the final partial period.

These facts apply to the exact affine input format. Fitting a pattern to a list of observed states without a verified update rule would not justify extrapolating it. The specialist controls can use additional knowledge of an application’s schema. All final performance conclusions depend on the separate comparison.
