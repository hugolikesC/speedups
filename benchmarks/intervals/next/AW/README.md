# Reusing ordered folds from both ends

`make(base, items, scan, join, identity, *, width=128, states=1)` implements
the trusted-input interval contract. Each call starts with an immutable
tuple and empty caches. The implementation is independent of `base`.
The callbacks must be pure, with the stated split law, associative ordered
join and two-sided identity. Items and contributions remain opaque. Only
object identity can skip a write. An equal but distinct integer may
therefore cause extra invalidation. Validation and reentry checks are
outside this implementation.

## Ranges and edits

The engine gives empty ranges the incoming state and identity. It caches
up to 128 exact nonempty replies and scans short misses directly. A miss
of at least two block widths activates indexing if it overlaps one of the
last four such misses by a block width or if cumulative long-miss lengths
exceed the array length. Activation allocates no array-sized directory.

* Tree nodes cache an ordered fold per reached incoming state. For general
  ranges the engine identifies aligned nodes from both ends. It delays the
  right side until the left side supplies its state. Partial blocks retain
  their absolute offsets. Whole-array queries can use one clipped root.
* For a single state and consecutive long misses without edits, split the
  complete blocks at the highest differing bit of their endpoint block
  numbers. Grow a left suffix by prepending blocks and a right prefix by
  appending blocks. Each side extends only as far as requested. Once both
  sides cover the endpoints, their interior costs one join. Noncommuting
  contributions always retain source order.
* For a single state and repeated edits to one position or one block,
  remember the requested boundaries. The second matching indexed miss
  computes the two unchanged exterior folds. A further edit confined to
  the same region needs only the middle scan and at most two joins. Any
  change of edit region retires the exterior pair. Only one pair is kept.

The first nonempty replacement copies the tuple. Writes proceed in order.
Changed positions lose their repetition caches. Any change clears exact
range replies and the directional tables. Tree invalidation stops at the
first absent node on each changed path because storing a parent requires
all its existing children. Changes touching at least half the blocks
retire the index and restart admission. Clearing preserves current data.

With B blocks the tree and directional tables each have a between-call
budget of max(1024, 4B) entries. Overflow drops the corresponding index
after the call. One range adds O(B) entries at most. Tree hits cost
O(log(B+1)) lookups for a general cover. Each newly grown directional
entry costs a leaf lookup and at most one join, plus a scan on a leaf miss.
Sparse retirement takes O(log(B+1)) node removals per touched block plus
release of discarded state variants, answers and directional tables.
A single edit can therefore release linear storage.

## Repeated visits

Each position has its own one-step map at the original offset. Longer
requests trace until the end, a known route or a repeated state. Choose
one origin per discovered cycle. Fold each route to that origin from the
back, preserving forward order. Also store every prefix of a lap. Requests
that reach the origin join their route, a power of the full lap and a
final prefix. Starting elsewhere on the same cycle shares the same powers.
Shorter requests step through the necessary prefix.

For S states and count C, discovery and composition cost O(S + log(C+1))
state and join operations, with at most S one-step scans per retained
position. Counts short of a cycle can still take linear work in C. A
known route reaching the origin takes O(log(C+1)) joins or at most two
when the whole-lap count is cached. The engine retains at most 64
positions, 128 exact answers per position and 16 saved lap counts per
cycle. Each cycle needs at most 63 binary powers. These limits count
entries. Caching prefixes of a growing string can consume quadratic bytes.

## Reproduction

Run `python3 -B check.py /path/to/interval.py` with Python 3.10 or later.
The checks compare complete ordered replies with the original engine
and independent replay or function composition. They exercise opaque
values, clipped blocks, edits, cache retirement and huge repetitions.

Each entry below gives scanner calls, positions sent to the scanner and
joins, in that order. Counts include cold work. Both methods use width 16.

| Diagnostic | Original | Candidate |
|---|---:|---:|
| 100 aligned windows spanning a common midpoint | 119 / 3632 / 917 | 119 / 3632 / 215 |
| 48 whole ranges after writes to one position | 175 / 4832 / 449 | 177 / 4157 / 226 |
| 17 starting states on one cycle, counts from 10¹² to 10¹² + 16 | 17 / 17 / 900 | 17 / 17 / 153 |
| 50 ranges visiting five regions in turn | 195 / 4475 / 337 | 50 / 17275 / 0 |

The last stream defeats the four-window history and never covers the
array in aggregate. Its extra scanning can dominate when individual
positions are expensive. The counts also omit dictionary operations,
allocation, interpreter dispatch and release. Constant-work callbacks,
uncorrelated edits and frequent changes of incoming state can leave
little reason to maintain the extra summaries.
