# Adapting ordered interval summaries to local edits

`candidate.make(base, items, scan, join, identity, *, width=128, states=1)`
returns an independent evaluator for valid `query`, `repeat`, `replace` and
`clear` calls. It uses the supplied split law, pure callbacks and an
associative ordered join with a two-sided identity. Only integer indices,
states and counts enter cache keys. No data values need hashing or equality.

## Locality and edits

The first nonempty edit copies the input tuple to a list. The first indexed
read allocates a flat binary tree. The block width is at
least the requested width and large enough to cap the array at 32,768 blocks.
Four blocks form a page. A cold page takes one scan. A single changed block
in a cached page triggers finer summaries on the next page read. Further
isolated edits reuse the other blocks. Several changed blocks in one page
call for one combined scan again. One byte per page records pending changes.
A batch touching at least half the blocks drops the tree and uses direct
whole scans until a sparser change.

Changed leaves and their pairs are invalidated even when the page had been
scanned whole. Above a page, each cached parent needed every present child,
so invalidation can stop at a vacant slot. With one state and a complete tree,
a change confined to one page can defer the path repair. On a whole read,
if the new contribution is the very same immutable object as before, the
unchanged sibling and identical input guarantee the old parent still holds.
Repair stops there. A partial miss or further edit discards the pending path.

Ordered folds pass the left output state into the right side. With just one
state, the highest differing bit of the first and last full block indices
determines their common midpoint. Either side can be cached by height and
endpoint. Many endpoint pairs can share these folds until an edit. Short
ranges and first visits to a new boundary with no full page scan directly.

## Repeated visits

For counts at least eight and at least the state count S, follow single
steps to a repeated state or a known route. Every discovered cycle gets
one anchor. Store the ordered contribution to that anchor from each visited
state, plus the prefixes of one lap. A request combines its route, whole
laps by doubling and a final prefix. The path to the anchor has fewer than
S steps. The first such request takes O(S + log count) steps and joins for
bounded-size contributions. Shorter requests use lazy binary powers.
Changing an item drops its repetition data. A very large state space can
still require one scan per visit before the first repeated state.

## Checks and limits

Run `python3 -B check.py /path/to/interval.py` with a trusted reference module
on Python 3.10 or newer. Checks include opaque values, noncommuting affine
maps, duplicate edits, retained replies and all 27 three-state transition
tables for a repeated item.

The following counts are triples of scan calls, items passed to scans and
joins. They include cold construction. Array examples use 4,096 items and
width 16. These are callback counts. They exclude slicing, index bookkeeping,
callback cost differences and output storage.

| Requests | Reference | Candidate |
| --- | --- | --- |
| Full reads around four local edits at two sites | 260, 8240, 279 | 74, 4256, 97 |
| Two 32-block bursts followed by local edits | 293, 8768, 321 | 90, 5280, 117 |
| Minimum with 32 changes away from the winner | 288, 8688, 503 | 99, 4656, 129 |
| Eight starts crossed with eight stops | 249, 6000, 773 | 97, 4480, 179 |
| 2⁶⁰ + 3 visits from every start on a 17-state cycle | 17, 17, 1054 | 17, 17, 173 |
| Eight isolated 126-item reads | 8, 1008, 0 | 8, 1008, 0 |
| Eight isolated 192-item reads | 8, 1536, 0 | 56, 1536, 48 |

The last case pays for summaries it never reuses. Cheap scans, expensive
joins and rapidly changing states can favour direct evaluation. Tree storage
is linear in block count, with up to four states per node. There are at most
256 recent ranges and 128 active repetition positions. Each position can
retain up to 63 power levels per state plus routes and bounded lap caches.
Large contributions, many states or frequent cache turnovers can be costly.
