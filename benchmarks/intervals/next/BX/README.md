# Editable intervals with demand-driven subdivision

`candidate.make(base, items, scan, join, identity, width=..., states=...)` returns a fresh evaluator for trusted inputs. It implements the four operations independently and leaves the base class unused. The scanner must be deterministic, take absolute offsets and compose exactly over splits. Joins preserve operand order and have a two-sided identity. Only integer positions, counts and states form keys. Items and contributions can be opaque and unhashable.

## Moving between ranges

Construction retains the source tuple and initializes empty tables. The first whole-range query scans it once. A cold aligned subtree can also be one scan. A cached parent need not have cached children.

Sparse edits mark paths from affected blocks to the root, **including missing nodes**. A marked node has only marked ancestors, so marking can stop at an existing mark. Rebuilding a marked subtree descends along the marked paths, consuming every mark below it. Unaffected siblings supply a cached answer or one scan. This preserves the invariant even when a single cold summary has to split after an edit. Each right child starts in the state returned by its left sibling. The final block may be short.

Partial queries use two generations of at most 128 exact replies each. The last admitted partial reply can grow by up to one block at either end. Appending uses its outgoing state. Prepending reuses it only when the new prefix reaches its original incoming state. Otherwise the old portion is rescanned with the correct state.

For other long requests the engine uses aligned power-of-two spans and scans partial edges. On a jump away from the active interval, the first miss in a new region uses a single direct scan. The region is the start bucket at the largest power of two no greater than the request length. Any two ranges in one bucket overlap. Remembering those buckets permits a return to an earlier region after many unrelated calls. Short misses go directly to the scanner.

The first nonempty replacement batch copies the tuple to a list. Ordered writes skip identical objects and retire powers only for changed positions. Exact range replies expire except for a disjoint last admission. Changing at least a third of the blocks and at least two blocks discards the range tree and region history. Clearing drops both indexes and all admission history while keeping the current data.

## Repeating an item

Each position has a separate doubling table. A ladder for one starting state stores the results for 1, 2, 4 and successive powers of two visits at the original offset. Its next rung uses the previous result followed by an equally long walk from that result's outgoing state. Selected powers concatenate in traversal order.

For multiple states and counts at least the larger of 64 and eight times the state count S, the engine follows one-step transitions to a known route or a repeated state. It chooses one anchor per cycle. Every discovered starting state stores its forward distance to that anchor. Walk this prefix, use shared powers of whole laps from the anchor, then walk the remaining steps. The prefix is essential because starting a lap elsewhere can change its contribution. This uses no inverse or equality test on contributions.

## Costs and limits

Let B be the block count. A cold range can read every requested item. Once partitioned, one changed leaf on a cached path costs a block scan and O(log B) joins for a single-state whole query. Moving to a previously unsplit region can require scanning that entire region. State changes can force fresh work farther to the right. Sliding windows that discard elements cannot generally reuse a whole previous answer. The design also pays for input slices, indexing, invalidation, eviction and result storage.

There are O(B) structural nodes and region buckets. The multi-state tree clears above max(4096, 4B) cached pairs after a query. Ordinary doubling takes O(S log(count + 1)) cold work. A fresh long orbit takes O(S + log(count + 1)) scan and join operations. The prefix, first lap and residual walk each span at most S steps. Later walks can still need previously unused rungs. Each position retains up to 32 exact replies. Beyond max(8192, 126S) stored rungs, old positions are evicted in insertion order, protecting the active one. These are entry bounds. Large contributions, cache churn and callback costs can dominate.

## Checks

Run `python3 -B check.py /path/to/interval.py` with the reviewed interval module. The test also counts callback work on synthetic inputs. Table entries give **scanned positions / joins**. The reference performs input checks that the trusted evaluator omits. Counts exclude Python overhead and cannot establish elapsed cost.

| Operation | Reference | Candidate |
| --- | ---: | ---: |
| Cold whole query, 4096 items, width 32 | 4096 / 0 | 4096 / 0 |
| First one-item change and whole query | 4096 / 127 | 4096 / 7 |
| Next change in that block | 32 / 7 | 32 / 7 |
| Change near the opposite end | 32 / 7 | 2048 / 7 |
| Next change in that new block | 32 / 7 | 32 / 7 |
| Fresh engine, 256 growing prefixes, width 64 | 12544 / 321 | 256 / 255 |
| Fresh 31-state cycle, 2⁶³ − 1 visits | 31 / 1886 | 31 / 102 |

For 48 different 400-item queries rotating through three disjoint regions, the reference scanned 3136 positions and this evaluator scanned 3184. The opposite-end edit and rotating windows illustrate costs of delayed subdivision. The control sizes are heuristic. No future edits or queries are available to the engine.
