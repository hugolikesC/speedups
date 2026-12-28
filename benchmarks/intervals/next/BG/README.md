# Reuse interval endpoints and finite state cycles

`candidate.make(base, items, scan, join, identity, width=128, states=1)`
implements the trusted interval interface. The engine handles valid calls
itself. It requires the position-aware split law, deterministic scans and
an associative ordered join with a two-sided identity. Its keys use only
positions, counts and integer states. It does not validate inputs or guard
against reentry.

## Queries and edits

A range of at most the smaller of 64 items and the requested block width
goes to the scanner on an exact miss. Once the array becomes editable,
these short answers live in groups by the 64-position tile containing
their left endpoint. A write checks the current and preceding tiles.
No other tile can start a short range covering the write. Each group
tracks its outermost endpoints. A write inside those bounds retires the
group, even if it lands between two requests.

Longer ranges split at the highest differing bit of the first and last
included indices. For example, every range from a start in 0 through 11
to an exclusive end in 114 through 125 splits at 64. At each cut the
engine remembers the left interval by its start and incoming state and
the right interval by its end and the state returned from the left.
With one state the endpoint alone suffices. This lets new combinations
of familiar endpoints use one join. A missing side splits recursively
only if longer than the block width.

For a cut whose lowest set bit has value R, each side lies within one
adjacent aligned block of R positions. At each power of two an edit
belongs to a single such block. Clearing its side of the corresponding
cut removes every affected summary. Batched edits share ancestor walks.
A dense batch can drop the whole index. Writes commit in order, including
duplicates. Even equal replacements can invalidate work.

## Repetitions

A repeated position defines a deterministic graph on the incoming states.
One-step scans always use the original absolute offset. Up to 64 possible
states use a directly indexed list of edges. Larger spaces use sparse
dictionaries. Short runs can stop before discovering a cycle.

On finding a cycle, choose one state on it as the anchor. For each
reached state, store the distance and ordered contribution to that anchor.
All paths into the same cycle share its prefixes and powers of a complete
tour. A long request joins the path to the anchor, whole tours by binary
doubling and the remaining prefix, in that order. A request ending before
the anchor follows individual edges. Editing the position drops this
graph. Clearing the engine retires all summaries and keeps current items.

For S states and C visits, a cold request takes O(min(S,C) + log(C+1))
edge and join work under ordinary dictionary costs. A known route reaching
the anchor needs at most logarithmic work. A short prefix of a long route
may still require a linear walk. Large contributions add their own cost.

## Costs and checks

The first edit copies the input tuple to a list. Cold ranges can scan
every item. An edit can touch logarithmically many cuts plus the cost of
releasing entries. Exact caches hold 512 general replies and up to 64
tiles of 64 short replies. The endpoint tables reset after a query exceeds
the larger of 8192 entries and eight per block. Up to 128 positions keep
graphs, each with up to 128 recent answers and at most 63 powers per
cycle. Storage also depends on reached states and contribution sizes.

Run `python3 -B check.py /path/to/interval.py` against the trusted reference.
The checks replay opaque ordered contributions, overlapping edits,
multiple states, retained replies, empty ranges and large repetitions.
The table shows callback work on small synthetic examples. Each triple
counts scans, items passed to scans and joins, including cold setup.

| Requests | Reference | Candidate |
|---|---|---|
| 16 fixed short ranges after each of 16 distant edits | 256, 4096, 0 | 16, 256, 0 |
| 144 endpoint pairs crossing 64, one state | 144, 16416, 0 | 24, 1368, 144 |
| Same ranges with three rotating states | 144, 16416, 0 | 48, 2700, 144 |
| 64 ranges of length 65 with unique endpoints | 64, 4160, 0 | 128, 4160, 64 |
| One run of 2⁶⁰ − 1 visits on a 31-state cycle | 31, 31, 1790 | 31, 31, 125 |

The unique endpoints force extra scans and joins without avoiding any
items. Dictionary access, slices, state discovery, invalidation and
allocation are additional work. Cheap scans, expensive joins and frequent
eviction can make direct evaluation preferable.
