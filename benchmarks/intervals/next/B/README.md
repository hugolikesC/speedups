# Repairing an ordered reduction after scattered edits

`candidate.make(base, items, scan, join, identity, width=128, states=1)`
builds an independent evaluator for trusted inputs. It implements `query`,
`repeat`, `replace` and `clear`. The base class is used by the checks only.
The caller supplies a deterministic scan with absolute offsets, finite
states and an associative ordered join with a two-sided identity.

## Edits and queries

The original tuple stays intact. The first change to a block copies only
that block to a private list. Later writes use the same list, in order.
Scanning a changed block passes a tuple to the callback. For block width w
and d newly touched blocks, copying involves at most d times w references.
The original tuple remains live, and many small changed blocks can cost
more space than one list.

A flat binary tree has one byte per slot for absent, present or queued.
A one-state node stores the contribution itself, including a possible
`None`. In a complete one-state reduction, an edit queues a leaf just once,
even across several batches. The next whole query processes that queue,
appending affected parents. All nodes at a depth precede their parents.
Each parent therefore reads up-to-date children and runs at most once.
If the new contribution is the same object as before, propagation from
that node stops. Immutability and the single possible state justify this
test. No equality or hashing of items or contributions is required.

For partial reads and multiple states, invalidation instead drops cached
paths from changed leaves up to the first gap. Every cached parent requires
its present children. A node keeps one incoming state and its answer.
The left result supplies the right input. Unaligned edges use their real
offsets. A separate cache holds up to 256 exact requests. Two binary
searches in the sorted edited positions determine whether an edit falls
in each half-open range. A nearby edit outside the range leaves it valid.

For B blocks the tree uses fewer than 4B slots when B is positive.
Repairing d distinct cached leaves visits at most their paths to the root,
or O(d log(1 + B/d)) nodes for d positive. Many fresh outputs can require
every affected join. The exact request cache adds sorting and filtering
cost on writes. Alternating incoming states can evict useful node results.

## Repeated visits

Each visited item has a column of powers of two for each reached starting
state. Double a power by following its outgoing state to the equally long
second half. Combine the requested powers in order. Each step keeps the
original item offset. Editing an item discards just its repetition profile.
With S states and count c greater than zero, a cold request needs at most S
singleton scans and O(S log(c + 1)) power entries. Each profile also keeps
up to 32 exact replies. The power cache clears when it exceeds the larger
of 8,192 entries and 63S. Large contributions can still dominate memory.

## Reproduce the checks

Run `python3 -B check.py path/to/interval.py` with Python 3.10 or later.
Tests include unhashable values, noncommuting ordered traces, empty ranges,
duplicate edits, clipped blocks, saved replies and counts through 2^63 - 1.

The whole-array example uses 2,048 items in blocks of eight. After a cold
query it changes an unmarked item and queries again. The next two batches
write 24 times to eight scattered blocks before the repair query. The
selector returns the first marked object. Each edited right block has a
left sibling whose selected object survives. The fresh sum always allocates
a new contribution. Each cell shows positions passed to the scanner and
join calls, in that order.

| Phase | Reference | Candidate |
| --- | ---: | ---: |
| First whole query, either rule | 2048 / 0 | 2048 / 255 |
| Selector through second query | 4096 / 255 | 2056 / 255 |
| Selector repair only | 64 / 47 | 64 / 8 |
| Fresh sum through second query | 4096 / 255 | 2056 / 263 |
| Fresh sum repair only | 64 / 47 | 64 / 47 |
| Separate partial-range replay | 168 / 48 | 64 / 12 |

The partial example repeats 16 ranges after 20 edits, only four of which
lie inside a query. The counts omit Python bookkeeping, slicing and memory
management. A single whole query pays for immediate indexing, and a cold
scan can be preferable when joins are expensive.
