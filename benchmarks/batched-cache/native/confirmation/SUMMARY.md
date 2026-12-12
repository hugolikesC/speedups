# When the bigger cache wins

A museum prepares gallery labels. In one synthetic run, 36 proof sheets requested 835 labels for 231 objects. A cache with 16 permanent slots needed 699 evaluations. The [compiled batch method](../chain/README.md) waited until a sheet was complete before discarding entries. It needed 597 evaluations. Its busiest sheet briefly filled 55 slots. What if the ordinary cache gets to keep 55 answers all the time?

On that stream the bigger cache computed each label just once. It took 0.327 ms against 0.763 ms for the compiled method. On a [textile preview](I/README.md) with 1,728 requests, every method that cached answers evaluated just 15 colors. The compiled loop took 0.046 ms against 0.072 ms with ordinary caching. The first example rewards keeping more answers. The second rewards lower overhead per request.

## The test we chose

We [selected chain](PLAN.md) after seeing its results on twelve previous applications. We then built 24 new tasks, from transit displays and music queues to word forms and geometry. Each ran with two seeds. The question was whether a cache that briefly holds extra answers can beat Python’s built-in least recently used cache, or LRU, if the latter gets that much space permanently.

On CPython 3.15 the [sum of 48 medians](RESULTS.md) favored the larger cache. Chain took 27.35 ms against 25.36 ms for the larger LRU. Although chain won 34 individual comparisons, some of the fourteen losses were expensive. The larger cache also won on Python 3.10 and 3.13. It enjoyed advance knowledge of the maximum number of slots each stream would need. We charged it nothing for that information.

With both methods limited to 16 reusable answers between lists, chain beat LRU in 143 of 144 comparisons across the three interpreters. On Python 3.15 the 16-slot LRU took 34.58 ms. Direct evaluation took 47.92 ms overall but still won against chain 21 times. An unlimited cache took 23.74 ms. None of these observations establishes how frequently each workload occurs elsewhere.

## How much space is enough?

The 46,318 requests produced 32,439 calls with 16-slot LRU and 28,368 with chain. Giving LRU the largest temporary capacity used by chain cut that to 24,736. That peak varied from 13 to 107 entries. A fixed limit of 64 between lists changed the picture. The larger cache then saved only 261 calls over chain and lost the timing comparison on all three interpreters.

There is a [reason](A/README.md) the larger LRU can never need more calls than chain. Between consecutive uses of an answer that chain still has, every intervening distinct ID lies in the incoming cache or the current list. Their union fits inside the peak. Ordinary LRU with that capacity cannot have discarded the answer.

It sometimes takes fewer permanent slots to match the [number of calls](B/README.md) than to preserve every hit. That happened on twelve of 48 streams at 16 entries. Which requests miss matters if some answers cost much more than others.

With input lists `[a, b]` and `[a, c, b]` and one slot between lists, chain misses twice on `a`. Ordinary LRU with two slots misses twice on `b`. Both make four calls. If `b` costs 1,000 units and the other keys cost one each, the totals are 1,003 and 2,002 units.

## From slots to bytes

A [separate trace](MEMORY.md) supplied one list of 1,024 new IDs amid short lists. Every calculation produced a 1,024-byte label. Once the caller dropped the wide output on Python 3.15, chain retained about 20 KB of traced allocations against 1.18 MB for the larger LRU. Yet the peak while serving the stream was higher for chain, 1.35 MB against 1.20 MB. The trace excludes input strings and some native allocations.

Measure a direct loop and ordinary LRU first. Try delayed eviction when repeated work is expensive, lists are already available and retained space costs more than a temporary peak. The [protocol](README.md) includes cold caches, full ordered results and the limits of the timing comparison.
