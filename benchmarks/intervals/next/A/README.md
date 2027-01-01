# Ordered interval reductions with flat blocks and shared cycles

`candidate.make` accepts the original class and the same arguments as its constructor. It builds a separate evaluator for trusted valid calls. The caller supplies pure scans over consecutive items, an associative ordered join and its identity. A scan of adjacent pieces must agree with a single scan at the original offsets. No inverse or commutativity is needed.

## Editable ranges

With one possible state, store a row of block contributions. For a whole range, pair neighbors into successively shorter rows, carrying any odd final entry forward. After edits, scan each dirty block once. Compact the sorted changed positions to distinct parent indices in place at each level. An identical immutable object needs no further propagation. Touching at least half the blocks drops the rows and favors a direct whole scan.

For partial ranges, first scan directly until long misses cover about the size of the input in total. The index uses the same bottom row. The highest differing bit of the first and last complete block numbers gives a midpoint separating them. At that midpoint grow a list of left suffixes and a list of right prefixes on demand. The two pieces are disjoint and cover exactly the interior. After those entries exist, a new interval needs at most one interior join and two partial edge scans and joins. Writes discard these lists. For B blocks the rows use O(B) entries and the midpoint lists can use O(B log(B+1)).

With multiple incoming states, scan blocks in order and cache up to eight incoming states per block. This can require a join for each block. The first real edit copies the item tuple to a list. Replacements run in order, including duplicate positions. Only object identity skips a write.

## Repeated visits

At one fixed offset, each incoming state has one successor. Follow those edges until the requested visits end, a known path is reached or a state recurs. Choose the recurring state as a common starting point for the cycle. A backward pass gives each visited state its distance and ordered contribution to that point. Store prefixes around the cycle and powers of the complete cycle product by squaring.

Long requests combine the path to that point, complete turns and one prefix, in order. Different starts share the powers. A request ending before that point can walk the cached edges. With S states and count n, a cold request uses O(min(S,n) + log(n+1)) operations on summaries. The count assumes constant cost per callback. The size of the actual contributions can dominate.

Exact reply caches hold up to 512 intervals and 1,024 repetitions. Per-cycle storage includes at most 63 powers and eight recent products. A budget of max(4,096, 2S) newly learned transitions triggers a reset on the next uncached positive repetition. A single request can add up to S transitions. Editing an item removes its transition data. Clearing an engine preserves the current items.

## Callback counts

Run `python3 -B check.py path/to/interval.py` with a reviewed source file. The check compares complete ordered traces, saved results and a separate doubling calculation. These counts include only calls to scan and join.

| Request | Original scans | Original joins | Candidate scans | Candidate joins |
| --- | ---: | ---: | ---: | ---: |
| First repetition of 2⁶³−1 visits on a 31-state cycle | 31 | 1,886 | 31 | 129 |
| First whole query on 64 blocks | 1 | 0 | 64 | 63 |
| New aligned interval after overlapping queries | 0 | 6 | 0 | 1 |
| Whole query after editing one block | 1 | 6 | 1 | 1 |

The range example keeps the first present item. A changed right child leaves its parent identical. Other joins may propagate to the root. A single whole query pays for every block even if no later call uses them. Short requests, frequent edits and many different incoming states can leave little work to reuse.
