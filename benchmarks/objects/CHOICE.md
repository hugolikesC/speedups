# Select the stateless writer

The [decision rule](PLAN.md) selects [A](A/README.md) for both the new applications and the separate project exports. This decision uses only the [development results](development.json) for 12 streams, six synthetic programs with two seeds apiece. The [decision record](choice.json) binds the totals to the [source hashes](sources.json) published before timing.

| Checked writer | Sum of full medians in ms |
|---|---:|
| [A, stateless C](A/README.md) | **3.02481** |
| [B, previous field layout](B/README.md) | 3.21829 |
| [D, Python whole reply](D/README.md) | 33.37117 |
| [E, C field lookup](E/README.md) | 4.08977 |
| [H, Python field fragments](H/README.md) | 18.87821 |

All five passed the [shared checks](G/README.md) on CPython 3.10.22, 3.13.18 and 3.15.3. Each run covered 2,781 valid replies, 309 rejections, 47 clears and 18 checks of references. The writer comparisons use CPython 3.13.18 on one arm64 Mac.

Each development pass produced 1,728 replies and 6,000,517 bytes. Direct orjson took 3.10561 ms in total. A was faster in eight of twelve streams. A's 2.7% advantage in this one development run is small. Both B and E won against A on six streams. The station measurements favor a previous layout, while the shuffled integer buckets favor A. The largest loss to orjson was the long prose workload. No conclusions about new applications follow from these development observations.
