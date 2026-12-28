# Local admission and repair for editable interval scans

`make(base, items, scan, join, identity, width=128, states=1)` creates an independent evaluator. Width and state count are keyword arguments. The implementation accepts trusted valid calls and leaves the reference class unused. It implements `query`, `repeat`, `replace` and `clear`.

A scan must compose exactly over adjacent pieces with the correct absolute offsets and the left result's outgoing state. Contributions form an associative operation with the given identity. They can be noncommutative and unhashable. Items and results must be immutable, and callbacks must be deterministic, pure and nonreentrant.

## Let locality expire

On an exact miss, a short query scans directly. A partial query spanning at least three block widths enters a region identified by its incoming state, the power-of-two range containing its length, and a bin for its starting point. For lengths from L through 2L−1, bins have width L/2. Queries sharing a region overlap by at least half the shorter length. A region must recur within two generations of 16 such misses before the engine uses aligned subranges. A burst of nearby queries therefore leaves unrelated regions cold.

A whole-array request uses one root. Each aligned cell initially costs one scan, even if it covers many blocks. Each holds just one incoming state and its reply. Edits invalidate every stored ancestor of the changed blocks, including ancestors separated by gaps in the cache. A single-block edit directs repair down to that leaf. Unchanged siblings with matching states return immediately. If edits move between blocks or touch several, newly exposed large siblings also split down to roughly the square root of the block count in blocks. This limits how much a subsequent distant edit may have to rescan inside those siblings. Changing at least half the blocks drops the array summaries.

On a stateless whole-array stream repeatedly editing one block, the first repair exposes one path and its siblings. Each further repair scans at most one block and joins along that path. A changed outgoing state can invalidate the usefulness of an unchanged sibling. Every composition still proceeds left to right.

## Repeat a single item

Follow its deterministic state trajectory at the original offset, recording prefix results and the first visit to each state. A revisited state identifies a cycle. Build its contribution from the recorded steps, double whole cycles by ordered joins and append the requested cycle prefix. The initial path is included once. This takes O(min(S, count) + log(count + 1)) work in callback units for S states, assuming constant-cost table operations. Distinct starts share one-step scans, but can build separate paths.

## Bounds and checks

For N items and B blocks, the array cache has O(B) entries. The first nonempty edit copies the items into a list. Sparse invalidation walks at most one logarithmic path per changed block, sharing common ancestors. There are at most 128 exact replies. A conservative allocation counter clears repetition paths after exceeding max(4096, 8S, 2N) units, with at most O(S + 63) additional units for one request. These bounds count records. Contribution sizes and callback costs depend on the application.

Run `python3 -B check.py /path/to/interval.py` to compare with the reference and independent scans. The checks cover opaque values, offsets, ordered composition, retained answers, edits, eviction and large repetitions.

Work counts below are scan calls, positions handed to scans and join calls, in that order. The array has 4,096 items and width 16.

| Stream | Reference | Candidate |
|---|---|---|
| 12 disjoint reads of length 256 after local traffic | 192 / 3,072 / 192 | 12 / 3,072 / 0 |
| Whole read followed by 32 changes at position zero and whole reads | 288 / 8,688 / 503 | 41 / 8,688 / 256 |
| Eight moving edits, each followed by a whole read | 263 / 8,288 / 303 | 51 / 9,728 / 67 |
| Cycle of 17 states repeated for 2⁶⁰ + 37 steps | 17 / 17 / 969 | 17 / 17 / 101 |

The moving edits illustrate a cost of coarse summaries. The candidate scans 1,440 additional positions. Queries just across bin boundaries can miss reuse, and switching incoming states can displace useful entries. Short trajectories can cost more to record than to traverse. These counts exclude dictionary operations, allocation and copying.
