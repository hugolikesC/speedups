# Factoring editable scans around recurring boundaries

`candidate.make` accepts the interval factory arguments and provides
`query`, `replace`, `repeat` and `clear` for valid sequential calls. The
base class argument is unused. Scans must obey the split law at absolute
offsets. Contributions are immutable and join associatively in order, with
a two-sided identity. Only metadata such as indices and integer states is
used as keys. A write of the identical object can be skipped. Distinct
objects are treated as edits even if their values would compare equal.

## Whole-array edits

Two consecutive sets of edits can suggest a useful partition. Identical
sets can be widely spaced. Different sets must fit within one block width.
The evaluator groups nearby positions into short windows, allowing a little
room for a moving cluster. It rejects plans covering over a third of the
array and limits the number of windows to the bit length of the array size.
These choices affect work only.

The intervening gaps get separate summaries keyed by incoming state.
An edit outside all windows retires the partition at the next full query.
Until then, the normal range index has already invalidated all changed
paths. While the partition holds, each whole query scans the windows and
reuses a gap only for its actual entering state. A different state requires
a new evaluation of that gap. Induction over adjacent pieces gives the
same state and ordered contribution as a direct scan.

For one repeatedly edited interior item with stable boundary states, a
warm full query needs one item scan and two joins. More generally, h
windows covering d items require d scanned items and at most 2h joins
on gap hits. Each edit still pays for data maintenance, boundary checks
and ordinary index invalidation. A plan miss can read the entire array.

## Other boundaries

The fallback is a lazy tree of aligned blocks with one incoming state
cached per node. A dense edit can drop the tree. Before edits, a
single-state partial range can extend a pair of cached folds outward
from the dyadic boundary between its first and last full blocks. Joining
the two folds covers the interior without overlap. Partial edges are
scanned in place. The first edit or exhaustion of the fold budget
disables this shortcut until clearing.

For a repeated position, follow its transitions until the requested
length or a repeated state. A cycle has a fixed entry point. Forward
prefixes and backward suffixes let every start on that cycle reach the
same boundary. Compose the leading path, the suffix to that boundary,
binary powers of a full cycle and the remaining prefix in that order.
All visits retain the original item offset. With S states and count c,
a cold start takes O(min(S,c) + log(c+1)) callback work for compact
summaries. Other incoming states can share the cycle powers.

## Limits and replay

The first edit copies the input tuple. With B blocks, the tree has
O(B) slots. The extra fold budget is max(1024, 4B) entries plus at most
one request's growth. Exact range replies are capped at 128. Pending
positions are limited to the squared bit length of the array size.
Repetition storage is reset after its accounting exceeds max(4096, 4S).
One in-flight orbit can add O(S + log(c+1)) entries. These are entry
counts. Large contributions can dominate space and join costs.

Run `python3 -B check.py /path/to/interval.py`. It checks opaque unhashable
values, ordered concatenation, offsets, changed inputs, saved results,
periods with transient states, and counts through 2⁶³−1. The printed
range triples count items scanned, scan calls and joins cumulatively
after the first query, after two edits, and after all 24 edits.

For 4,096 integers, width 64 and a full sum after each edit, the checks
counted the following work across all 25 requests, including setup.

| Edits | Reference items / calls / joins | Candidate items / calls / joins |
| --- | ---: | ---: |
| One fixed position | 9,664 / 88 / 201 | 4,246 / 90 / 121 |
| Two fixed positions | 11,136 / 111 / 316 | 4,396 / 115 / 176 |
| One position advancing by one | 9,664 / 88 / 201 | 4,736 / 94 / 132 |
| One fixed and one roaming | 11,136 / 111 / 306 | 7,168 / 112 / 316 |

A single cold sum is adverse. The reference uses one scan and no joins.
The candidate uses 64 scans and 63 joins for the same 4,096 inputs. With
roaming edits it can also pay more joins overall. On the separate
31-state cycle repeated 2⁶⁰ times, both evaluated 31 transitions. The
reference made 1,736 joins and the candidate made 126. These counts omit
Python dispatch, memory management and cache maintenance. Cheap callbacks,
changing boundary states and edits spread across many blocks can leave
too little work to offset those costs.
