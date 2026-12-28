# Flat storage for editable reductions and finite walks

`candidate.make(base, items, scan, join, identity, width=128, states=1)`
accepts the trusted interval interface. The implementation ignores the
fallback class. Calls must be valid and sequential. Items and contributions
are immutable. The scanner must obey the split law with absolute offsets,
and the ordered join must be associative with a two-sided identity. The
engine never hashes or compares payload values. It can reuse the very same
object by identity. Validation, reentry checks and diagnostics are outside
this implementation.

## Array queries

A single exact reply handles immediate repetitions. Empty ranges return
the supplied identity. Short ranges use one scan. Longer ranges use the
following representations according to the information available.

* For a whole edited array with one possible state, each leaf holds one
  block's contribution. Internal cells contain just the joined contribution.
  Padding with the identity gives leaves of equal depth. Edits enqueue
  affected leaves once in a reusable array. A read drains the queue in
  breadth-first order, appending each affected parent once. Both children
  are current before their parent runs. If recomputation returns the same
  object, that child cannot change its parent's inputs.
* For other long queries, the engine waits until their accumulated lengths
  exceed the array length. With one state, a disjoint sparse table stores
  suffixes to the left and prefixes to the right of each aligned midpoint.
  The highest differing bit of the two end block numbers selects the split.
  Only missing cells between a requested block and its split are built.
  A warm interior takes at most one join. Partial edges are scanned directly.
* With multiple states, flat tiles store up to four incoming state tags per
  block and the corresponding scan pairs. A collision forces a scan. Passing
  the exact outgoing state to the next tile preserves left-to-right order.

For N items and width W, the editable tree has O(1 + N/W) cells and queue
slots. A point edit costs one block scan and at most a logarithmic path of
joins on the next full read. The first change copies the tuple to a list.
Static table blocks have width at least the bit length of N, bounding the
O(B log(B + 1)) table slots by O(N) for B blocks. Any changed position drops
the read tables and last reply. Rebuilding after frequent edits can be
wasteful. The clipped first or last block always retains its original offset.

## Repetition

A position owns one singleton tuple and a map of observed one-step results.
For an incoming state, extend a walk until the count is reached or a state
recurs. A recurrence fixes a transient prefix followed by a cycle. Combine
the prefix, powers of the complete cycle and a final partial lap in order.
No prefix is subtracted. Other starts on the same cycle can reuse its powers
after a suffix takes them back to its origin. Suffixes are built backwards
by prepending steps. Every scan uses the original position.

A cold count C takes at most min(C, S) one-step scans for S states and
O(min(C, S) + log(C + 1)) joins. Many starts can duplicate short walks.
Edits discard the affected position's walks. A generation charges new
positions, isolated steps, walk extensions and power extensions. At a
charge of max(8192, 4S) the next nonempty repeat discards that generation.
One operation can add O(S + 63) entries. Storage bounds count references
and exclude the size of contributed objects. Clearing releases all summaries
and keeps the edited data.

## Reproducible checks

Use `python3 -B check.py PATH/TO/interval.py` on Python 3.10 or later.
The script compares exact replies using independent expectations, including
opaque objects, multiple engines, saved results, mixed edits, noncommuting
joins and counts up to 2^63 − 1.

Each cell below gives scanner input items, scanner calls and join calls,
including initial construction from fresh inputs.

| Diagnostic | Original | Candidate |
|---|---:|---:|
| First item, 34 whole reads and 33 edits | 8704 / 289 / 511 | 8704 / 289 / 255 |
| 256 overlapping ranges | 16128 / 127 / 2150 | 16128 / 253 / 505 |
| One 127-state cycle, count 2^52 − 1 | 127 / 127 / 5886 | 127 / 127 / 178 |
| Same count from all 127 starts | 127 / 127 / 12954 | 127 / 127 / 1548 |
| 48 shifting three-state suffixes | 9880 / 141 / 313 | 12696 / 93 / 705 |

The first reduction returns the first item of each nonempty piece. Changing
only the final item leaves its block's contribution identical. The tree
stores 255 internal contributions directly, avoiding a state-result tuple
per internal cell. This early stop need not occur with freshly allocated
equivalent results. The overlapping ranges require more scan calls here.
In the last case the tiles both read more items and perform more joins.
These counts exclude engine bookkeeping, storage costs and callback internals.
