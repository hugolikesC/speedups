# Cache capacity and list boundaries

`grid.cases(k)` yields ten deterministic `(name, evaluate, batches)` triples for each of 16, 64, 256 and 1024 entries. Every request is a fresh five-digit ASCII string. The cheap evaluator converts it to a decimal integer. Build the lists before timing and start each stream with an empty cache. No seed or external data is needed.

Run `python3 -B check.py` here with Python 3.10 or newer. It checks all four capacities, the exact request order and list boundaries, fresh objects, decimal answers and the peak number of reusable IDs. It runs no cache implementations or timings.

## Reading the grid

A lap visits IDs in increasing order. There are `4096 / k` laps in each cyclic stream. P is the largest number of distinct IDs in the union of a list and the incoming least recently used cache of capacity k.

| Name | Construction | P |
| --- | --- | --- |
| `q-below-single` | Cycle through k − 1 IDs, one per list | k − 1 |
| `q-fit-single` | Cycle through k IDs, one per list | k |
| `q-over-single` | Cycle through k + 1 IDs, one per list | k + 1 |
| `q-over-lap` | Same requests as over-single, one lap per list | k + 1 |
| `q-over-wide` | Same requests in two equal lists, each containing at least two laps | k + 1 |
| `q-over-gaps` | Same laps as over-lap with 1,025 empty lists interspersed | k + 1 |
| `q-pulse-single` | Insert a fresh outsider before the third of every four k-ID laps, one request per list | k + 1 |
| `q-pulse-lap` | Same requests, each outsider starts the list for its lap | k + 1 |
| `q-cold-bursts` | Warm k IDs, then alternate disjoint cold bursts and three hot probes | 2k + 1 |
| `q-cold-only` | Vary list width from one through k + 1 with no ID reuse | 2k + 1 |

The four `q-over-` streams have identical flattened request order. The gap variant starts with an empty list and adds `k / 4` empty lists after every lap. Comparing it with `q-over-lap` isolates the extra empty lists.

The cold bursts have widths k − 1, k and k + 1 in turn. Each probe list asks for the last hot ID, the first hot ID and the last again. That leaves the last ID most recent. A burst of k − 1 new IDs preserves it, while the next two widths displace it.

These are controlled stress cases. The working set and list lengths change with k, so comparisons across capacities also change the input. In the below-capacity case P is smaller than k because the entire stream uses only k − 1 IDs. The grid says nothing about the prevalence of these patterns or the cost of expensive evaluators.
