# Reusing ordered interval summaries at query boundaries

`make(base, items, scan, join, identity, *, width=128, states=1)` constructs an independent evaluator for valid calls. It uses the interval split law, associativity and the supplied identity. It never needs a contribution's value, type or hash. The base class is accepted for compatibility. This version omits input validation and reentry checks.

## How the evaluator chooses work

**Subranges.** Start with direct tuple scans. Retain recent replies keyed by endpoints and incoming state. When there is one state, long misses accumulate scanned length. After a budget of the smaller of the array length and 64 block widths, subsequent ranges of at least three widths use a lazy disjoint sparse table.

The highest differing bit of the first and last complete block numbers gives a boundary separating them. Cache suffixes ending there and prefixes starting there. Extend either side only as far as requested, prepending on the left and appending on the right. Within this table each complete block is scanned at most once per unchanged version. Once both sides exist, an aligned interior needs one join. Two partial edges can add two scans and two joins. Each endpoint determines its edge fragment, so repeated endpoints can also avoid those scans. Exact replies and fragments share a 512-entry cache. Stateful ranges use direct scans and exact replies only.

**Whole arrays with one state.** Scan once on first use. After an edit confined to one block, save the prefix and suffix outside that block. More edits there require one block scan and at most two joins. When edits spread, build a flat binary tree and update touched leaves and their distinct ancestors in batches. Half or more of the blocks dirty triggers a direct scan and drops the tree.

**Repeated items.** Cache pairs by position, count and incoming state. Split a count by peeling its lowest nonzero hexadecimal digit with its place value intact. Within one digit split off a set bit. Bisect powers of two. For example, 291 splits into 288 and 3, and 288 into 256 and 32. Evaluate the first part before the second, passing the outgoing state forward and preserving the original offset. A repeated exact request then needs no callback. An unseen count can reuse both pieces even if the complete answer has never occurred.

The first nonempty edit batch copies the backing tuple to a list. Writes are applied in order. Identity matches can be skipped. Changes discard range and edge caches, mark whole-array blocks dirty and remove repetition entries only for edited positions. Clearing retains the current data.

## Costs and limits

For B blocks the sparse table can retain O(B log(B + 1)) summaries. The whole-array tree uses O(B) and has logarithmic single-leaf repair. The repetition cache clears above 65,536 entries after a call. A cold count n can require O(S log(n + 1)) work and temporary entries for S states. Only powers of two can branch into many states within one build. Other splits partition the set bits of the original count. All bounds exclude payload size and callback costs.

Run `python3 -B check.py path/to/interval.py`. The checks cover immutable opaque objects, absolute offsets, noncommuting ledger contributions, independent instances, retained replies, mixed edits and counts through 2⁶³ − 1. The following counts use 1,024 items and width eight. Each cell gives original / candidate join calls.

| Requests | Startup jobs | Startup joins | Further jobs | Further joins |
|---|---:|---:|---:|---:|
| Ranges crossing one boundary | 2 | 126 / 125 | 100 | 860 / 100 |
| Same pattern with partial edges | 2 | 126 / 125 | 100 | 960 / 300 |
| Single-block edits and full reads | 2 | 127 / 2 | 100 | 700 / 200 |
| Four counts from seven states | 28 | 294 / 189 | 112 | 868 / 0 |

Partial edges required 200 / 20 further scans. Both methods scanned 2,048 items during the local edit startup. Moving the next edit to a different block forced a new tree, scanning 1,024 items against the original's eight. Frequent shifts in locality, short streams, large state sets or expensive retained summaries can outweigh reuse. These counts exclude Python dispatch, allocations and cache maintenance.
