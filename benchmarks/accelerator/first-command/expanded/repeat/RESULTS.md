# A second look at the cost of adding two commands

[Predeclared follow-up](PLAN.md) · [Main comparison](../RESULTS.md) · [Source](audit.py) · [Timings](measurements)

Across the four comparisons, 0 exceeded the 5% slowdown threshold. The aggregate changes ranged from -1.58% to -0.73%. The first experiment flagged two slowdowns and remains part of the evidence. The repeat spreads each input across nine blocks and gives each version the same mean launch position.

Every time below is in milliseconds. A positive change means Packet 1.2 took longer. The first two times are means of 24 per-input medians from 18 launches each. The aggregate change uses sums of those medians. The median and range describe the 24 individual changes. The last two columns give the nearest-rank 95th percentile of all 432 launches for each version in that row.

| Lines | Pass | 1.1 ms | 1.2 ms | Change | Flag | 1.2 wins / ties / losses | Median change | Range | 1.1 p95 | 1.2 p95 |
| ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 1 | 8.718 | 8.594 | -1.43% | No | 15 / 0 / 9 | -1.77% | -7.65% to +5.13% | 13.348 | 13.677 |
| 1 | 2 | 8.390 | 8.329 | -0.73% | No | 13 / 0 / 11 | -0.60% | -7.51% to +9.33% | 11.800 | 11.948 |
| 32 | 1 | 9.142 | 8.997 | -1.58% | No | 14 / 0 / 10 | -1.27% | -7.37% to +8.64% | 14.357 | 15.251 |
| 32 | 2 | 8.420 | 8.344 | -0.90% | No | 16 / 0 / 8 | -0.62% | -8.05% to +7.03% | 11.305 | 11.021 |

All 3,456 launches produced the expected output. The same Apple Silicon Mac and measured binaries were used. Files could remain in memory. Neither pass establishes equivalent speed on other inputs or machines. The two new operations are outside this follow-up.

Use the [1.1 executable](https://github.com/hugolikesC/speedups/releases/tag/packet-v1.1.0) and [1.2 executable](https://github.com/hugolikesC/speedups/releases/tag/packet-v1.2.0) on Apple Silicon. From this directory the first command verifies the records using Python alone. The second collects a new set.

~~~sh
python3 -IBS -bb audit.py verify
python3 -IBS -bb audit.py time --old "$PACKET11" --new "$PACKET12" --dest "$(mktemp -d)"
~~~
