# Selective interval refinement and cycle reuse

`candidate.make(base, items, scan, join, identity, width=128, states=1)`
accepts the trusted interval interface. The implementation is independent
of `base`. Use `query(lo, hi, state=0)`, `repeat(index, count, state=0)`,
`replace(edits)` and `clear()`. Inputs must already be valid. Callbacks
are deterministic and nonreentrant. A scan over adjacent pieces must give
the same result when the first exit state feeds the second scan and the
contributions are joined in order. Empty requests return the incoming
state and identity. Items and contributions are opaque immutable values.

## When to index

The effective block width is at least 32. Partial queries shorter than a
block go straight to the scanner. Up to 128 exact replies cover other
queries. On a miss, indexing requires at least four blocks of length and
either overlap with the previous long miss across half the new range or
cumulative prior long misses covering one array length in total.

A partial range uses three to seven aligned cells at a common power-of-two
scale plus at most two edges. A whole range uses a clipped root. A cell
stores one input state and the resulting pair. Cold cells take one scan.
After two partial covers without a matching cell, the next four long
partial misses go directly to the scanner.

Edits commit in order and skip only identical objects. Changes clear
exact replies and evict the edited positions' repetition data. Touched
blocks accumulate until an indexed query. If their nominal size reaches
a quarter of the array, discard the range index and restart admission.
Otherwise mark only their paths to the root for repair. Split a marked
span into adjacent halves, computing the left first. A clean sibling can
supply a cached pair or take one scan, regardless of its depth. Every
cache read checks the incoming state. This preserves ordering and offsets
even if a change affects all later states.

## Repeating one position

For S states and fewer than 2S visits, grow binary jumps only for reached
states and required levels. For longer requests follow the single-item
transition until it reaches a cycle or a previously traced path. Use one
entry state per cycle. Store the ordered contribution to that entry
from each reached state, the prefixes of a turn and powers of a full turn.
The path to entry has fewer than S steps and the cycle at most S. At
least one turn therefore fits. Join the path, whole turns and remaining
prefix in order, always using the original item offset.

A cold long run of length L needs O(S + log L) callback calls. Short jump
tables can use O(S log L) entries. The engine retains at most 64 positions,
each with at most 128 recent replies, reached-state data and up to 63
powers per cycle. Array nodes and pending blocks take linear space in
the block count. Account separately for contribution sizes, tuple copies
and the cost of each callback.

## Checks and limits

Run `python3 -B check.py /path/to/interval.py` on Python 3.10 or later.
The diagnostic below counts scan calls, items scanned and join calls.
The first five requests use a 4,096-item array and width 64.

| Request | Original | Candidate |
|---|---:|---:|
| First whole query | 1, 4096, 0 | 1, 4096, 0 |
| Edit first item and query | 64, 4096, 63 | 7, 4096, 6 |
| Edit first item again and query | 1, 64, 6 | 1, 64, 6 |
| Same query | 0, 0, 0 | 0, 0, 0 |
| Edit last item and query | 1, 64, 6 | 6, 2048, 6 |
| Separate 17-state cycle, 2^60 visits | 17, 17, 966 | 17, 17, 114 |

Deferring subdivision costs extra reads when edits move into cold
regions. Changing input states can displace usable summaries. Direct
scans may win on small requests, and cycle discovery adds bookkeeping
when few states or counts recur. These counts exclude interpreter and
allocation costs.
