# Index intervals only after evidence of reuse

`candidate.make(base, items, scan, join, identity, width=128, states=1)`
implements the valid-input interval operations directly. The base argument
is unused. The caller supplies immutable items and summaries, pure scans
that respect absolute offsets and incoming states, and an associative
ordered join with a two-sided identity. The split law must hold at every
cut. The engine assumes sequential, non-reentrant use.

## Admission and retirement

* A first range uses one scan. The engine keeps up to 256 exact answers
  for singletons and ranges at least one block wide. For a growing range
  it can extend the previous long result by just the new ends. Prepending
  requires a single-state scan. Stateful extension requires the same left
  endpoint and incoming state.
* Ranges of at least two blocks can use a sparse segment tree when half
  or more of the requested range overlaps the previous long request or
  a tracked span of indexed requests. This is a prediction. Only an exact
  node with the right incoming state supplies an answer. Each node stores
  at most four states. Children compose left to right.
* An indexed call is cold if it scans at least three quarters of the
  requested items, counting partial edges. After more consecutive cold
  calls than the per-node state allowance, discard the tree. Delay another
  attempt by two eligible requests, doubling the delay up to 64 until a
  productive indexed call resets it. Poor predictions cost extra work.
* Replacements copy the backing tuple to a list on first use. Process
  edits in order, skipping only identical objects. Retire changed blocks
  and their ancestors. A cached parent requires the presence of each
  nonempty child, so a missing node ends the walk. Changes spanning at
  least a third of all blocks drop the tree. Two successive changes
  confined to the same block allow single-state whole-range reads to
  keep the two unchanged flanks. Subsequent repairs need at most two joins.

For B blocks, the array index uses O(B) entries. A cold build reads the
covered data and can scan once per block. A cached query visits O(log(B+1))
nodes plus at most two partial blocks. Each dirty block can remove a path
of that depth. Clearing costs the release of retained objects.

## Repeated positions

A single visit can use a singleton query. For counts above eight, follow
one-step state transitions at the original position until the request
ends, an existing route is reached, or a state repeats. At the first
repetition choose that state as a cycle origin. Store ordered prefixes
from the origin and fold the discovered path backward to obtain each
state's contribution up to the origin. Long requests join that path,
binary powers of the complete cycle and one final prefix. Short requests
ending before the origin can step directly.

With S reachable states and count C this costs O(S + log(C+1)) node work
on a cold long request. Reached cycles share their prefixes and up to 63
powers per cycle. Exact repeat answers are capped at 128 per position,
with at most 128 position caches. Editing a position retires its cache.
`clear()` drops all summaries and admission history while retaining items.
These bounds count entries. Large contributions can dominate storage and
join work. Long transients with varying short counts, scattered edits or
many incoming states can favor other methods.

## Reproduce

Run `python3 -B check.py /path/to/interval.py`. Checks use opaque affine
maps with noncommuting composition, absolute offsets, duplicate edits,
large counts, shared cycles, saved replies and independent instances.
The diagnostic prints item visits, scans and joins for the supplied
implementation followed by the candidate. It counts callback work only.

| Synthetic request sequence | Supplied items / joins | Candidate items / joins |
| --- | ---: | ---: |
| 16 disjoint ranges of 256 items | 4096 / 128 | 4096 / 0 |
| Grow a prefix from 256 to 4096 in steps of 16 | 6272 / 1119 | 4096 / 240 |
| Whole range, then 24 changes within one block | 9670 / 225 | 9670 / 115 |
| One cycle of 113 states, count 2^50 + 37 | 113 / 4989 | 113 / 292 |
| 32 shrinking ranges rotating through 17 states | 74224 / 1188 | 130672 / 1073 |

The last case shows the cost of retiring state variants before their
next use. Neither callback counts nor item totals include dictionary
operations, slicing, allocation or teardown.
