# Reuse either endpoint of an ordered query

The engine accepts the same pure scan and associative join as `Interval`.
A scan must expose the entire outgoing state, and adjacent results must
compose in order with the right scan starting in the left result's state.
Items and contributions can be opaque and unhashable. The engine uses
only integer addresses and states as keys.

## Sparse tables at binary splits

For a long interval, find the highest bit where the first and last included
positions differ. Its place value identifies the boundary between two
adjacent halves. At that split, keep two arrays of dictionaries indexed by
entering state. A left entry describes a suffix ending at the split. A right
entry describes a prefix starting there. The key in each dictionary is
the distance from the split. Two hits answer a previously unseen interval
with one ordered join and no scan.

For example, two requests starting at 103 and ending at 900 and 950 cross
the same split at 512. With the same incoming state they share their entire
left calculation. A different start can still reuse the right calculation
if it reaches 512 in the same state.

On a miss, clear the lowest set bit of the distance as in a Fenwick tree.
Also round down to a multiple of one eighth of the largest power of two at
most the requested block width, with minimum spacing one. This groups short
steps into a single scan. If a cached distance one shorter can be used
immediately, take that step instead.

On the left, scan each missing outer piece first to learn the incoming
state for the shorter suffix. Save the pending pieces and prepend them in
reverse order. Only the one-state case can take the adjacent shortcut here
without first determining a new state. On the right, the entering state
at the split stays fixed. Find a shorter cached prefix and extend it in
order. These paths visit only reached states. The gaps on either side
are disjoint. A cold query scans at most its length in O(log n) pieces.

## Other operations and limits

The split index applies to ranges longer than one block with at most eight
possible states. For shorter ranges or more states, exact misses use the
scanner directly. A stateless whole-array query uses a separate lazy
reduction tree over blocks of the requested width. Edits invalidate
only the paths of touched leaves in that
tree. Each affected binary split drops the side containing a change, even
if some entries on that side remain correct. The opposite side still has
its own state keys. Dense edits can clear all splits.

Repetition stores power-of-two results by item index and entering state.
Each doubling runs the second half from the first half's outgoing state
at the same absolute index. For S states and count c this needs at most S
one-item scans and O(S log(c + 1)) work on a cold request. An edit drops
powers of the edited position. Repeated edits commit in order.

Setup retains the input tuple until the first nonempty edit copies it.
Up to 256 exact replies are shared between range and repetition calls,
with distinct key spaces. For grain G equal to the largest power of two
at most width, the engine clears split entries after exceeding the larger
of 8,192 and 8S times (1 + floor(n/G)) insertions. The power cache similarly
uses the larger of 16,384 and 63S. Both limits count entries.
A request can exceed a limit before cleanup. Releasing large contributions
can be costly. The trusted-input implementation omits validation and
reentry checks.

## Reproduction

Run `python3 -B check.py /path/to/interval.py` with Python 3.10 or newer.
The check compares the original class and this candidate on 4,096 values
at width 64. Each triple counts items passed to scans, scan calls and join
calls, including initial misses. The grid pairs 18 starts with 16 ends.
All queries in each multi-query stream have distinct ranges.

| Stream | States | Original | Candidate |
|---|---:|---:|---:|
| 192 moving intervals | 1 | 18601 / 431 / 1526 | 5738 / 384 / 574 |
| 192 moving intervals | 3 | 25513 / 539 / 1622 | 15569 / 491 / 677 |
| 288 grid intervals | 1 | 25408 / 604 / 1749 | 3277 / 57 / 343 |
| 288 grid intervals | 3 | 31168 / 694 / 1827 | 9971 / 171 / 453 |
| First interval only | 1 or 3 | 3345 / 1 / 0 | 3345 / 13 / 12 |

A single request illustrates the cost of splitting without reuse. Widely
scattered endpoints, frequent edits, cheap bulk scans or expensive joins
can favor direct evaluation. The counts exclude slicing, lookups and
allocation. Separate tests compare ordered traces against literal replay,
exercise all ranges on a small edited sequence, and check large repeats.
