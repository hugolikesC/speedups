# Shared paths in a parent forest

A job is `(tag, root, nodes, wanted)`. The root has ID 0. Node i, starting
at 1, is `nodes[i-1] = (parent, change)` with 0 ≤ parent < i. Requests
are a batch of valid IDs. Return every requested value as a tuple in the
given order, including repeats. All inputs are immutable. A node's value
depends only on its parent value and local change.

| Tag | Root and change | Node value |
| --- | --- | --- |
| `drawing` | Integer affine transforms (a,b,c,d,x,y) | Parent composed with local, mapping (s,t) to (as+bt+x,cs+dt+y) for each transform |
| `draft` | ASCII directory text and (offset, replacement) | Replace exactly the length of the replacement within the parent's text |
| `jobs` | Initial ready time and (release, duration) in nonnegative integer ticks | Later of parent finish and release, plus duration |

The first three workloads request visible drawing parts, previews of
related draft versions and selected jobs in several workstreams. The
adverse workload asks for every production line's final job. Its paths
share only the root.

## Example and replay

```python
from trial import direct, strong, optimized

job = ("jobs", 0, ((0, (2, 5)), (1, (0, 3)), (1, (12, 4))), (3, 2, 3, 0))
assert direct(job) == strong(job) == optimized(job) == (16, 10, 16, 0)
```

Job 1 finishes at tick 7. Its two children finish at 10 and 16.
Run `python3 -B check.py` in this directory with Python 3.10 or later.
The checks use seeds 1 and 2, independent oracles, empty and repeated
targets, dense and sparse selections, and a 1200-node chain.

## Three implementations

* `direct` replays each requested path from the root.
* `strong` deduplicates targets. For sparse selections it estimates total
  replay steps from the first four distinct depths, or all if fewer.
  It chooses exact-target memoization when the estimate is below the
  largest requested ID. Otherwise it evaluates the topological prefix once.
* `optimized` reserves one reference per ID through the largest target.
  Starting at each target, it climbs to the first filled slot and evaluates
  the missing path in reverse, saving intermediate values. Every new value
  therefore sees its correct parent, and different targets share ancestors.
  Both indexed methods use the simpler forward sweep when twice the
  number of distinct targets reaches the largest requested ID. All
  state is local to the call.

For Q requests, let H be the largest ID and A the number of distinct
nonroot nodes on their paths. Direct work scales with summed path lengths.
The strong control pays for target discovery and sampling, then either
distinct path lengths or H steps. The selective method initializes O(H)
slots, performs A changes and O(Q+A) traversal and output operations.
It retains A nonroot values plus the temporary trail and output references.
The dense fallback performs H changes. A draft update copies up to the
whole text, whereas the other changes use fixed numbers of integer operations.

A large sparse ID range still costs space for empty slots. Disjoint chains
can make the selective method do all the sweep's changes plus extra walks.
The density test and the control's depth sample are heuristics. Neither
guarantees the cheapest choice. This technique requires deterministic
changes without side effects and stable parent links for the entire job.
