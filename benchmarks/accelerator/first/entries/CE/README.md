# Share intermediate results and prune ties on the first frame

A batch can have distinct inputs and still need the same second calculation many times. The first frame in the collision example in `check.py` has 256 different positions numbered 0 through 255. The first function takes the remainder modulo eight. The second squares the difference between the remainder modulo five and two. The candidate makes 256 first-stage calls and eight second-stage calls. Independent evaluation makes 256 of each. For four winners the first maximum scores occur at positions 0, 4, 5 and 8. These are counts for that input, excluding the cost of building and reading tables.

## When to share

Each stage examines up to 64 actual inputs from the beginning and middle of its batch. At the second stage these are the values already produced by required score calls. No callback runs for sampling. Batches shorter than 12 go directly through the functions.

If at least a quarter of the sample repeats or matches earlier work, the stage finds the full set of missing keys. It can build a table from the preceding input and answer tuples at this point. If over four fifths of all positions still require calls, it abandons the table. Otherwise each missing key needs one call. Looking up answers in original order restores every duplicate. A fresh table whose answers are all equal can instead repeat a single value.

The source table holds final answers. Any effective field edit discards it before scoring, even on an empty frame. A pure post function can still reuse results for exactly equal integers across edits. Tuple equality also allows reuse of a previous reply for unchanged inputs and fields, a post batch for identical intermediate values or a ranking for identical final values. All history belongs to one call.

## Stable selection

One winner uses the first occurrence of the maximum. For small k in a larger frame, the algorithm sorts a prefix of length near sqrt(n * k) and keeps its leading k positions. Each discarded prefix position already has k predecessors in rank order. Every later position tying or falling below the cutoff also loses to all k, since earlier positions win ties. Only strict improvements from the suffix join the final stable sort, in increasing position order. A prefix with k copies of the global maximum already gives the answer. Other cases use a stable full sort or, for uniform scores, the first k positions.

## Costs and limits

For n items, ordinary integer hashing and bounded-cost comparisons, expected work outside callbacks and ranking is linear in n plus the number of field edits. With prefix width w and b strict improvements, selection takes O(n + w log w + (k + b) log(k + b)) work. The worst sorting cost is O(n log n). Space beyond replies is linear in the initial fields and largest frame. Tables larger than twice the next batch size are dropped when that stage plans a lookup.

A misleading sample can pay for a set and still require direct evaluation. Cheap callbacks, unrelated field updates, large integers and many unequal keys sharing a hash can make reuse costly. A weak prefix can admit the entire suffix. These cases affect the work while preserving the result.
