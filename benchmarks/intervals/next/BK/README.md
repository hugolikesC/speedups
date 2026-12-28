# Indexed interval summaries and shared cycle powers

`candidate.make` implements ordered interval scans, fixed-offset repetition,
replacement and clearing for trusted inputs. It assumes immutable data, pure
deterministic callbacks, a two-sided identity and the interval split law.
Splitting a scan must pass the left result's state to the right scan and
join the contributions in that order. Values can be opaque and unhashable.

## Small state spaces

For up to 128 states, each tree level uses a list of results and a byte of
metadata per node. A tag distinguishes an empty slot, one incoming state,
or a vector indexed by state. The second distinct incoming state triggers
promotion to a vector. With only one state, the node stores the contribution
directly, even when it is None. There are no per-node dictionary keys.

A whole query uses the root. Long partial queries combine aligned nodes
from left to right between any two raw edges. Short partial queries scan
directly. A cached ancestor always has both present children cached, so
invalidating every state on an edited leaf's path can stop at the first
empty slot. Repeated edits commit in order. A change also drops recent
range replies and the corresponding repetition bank. Clearing retains
the current data. Above the state cutoff the factory uses the supplied
sparse implementation to avoid large dense vectors.

## Sharing work across starting states

One fixed item at one offset defines a function on S states. The first
repeat of length at least S from an unknown state follows that function
to a known path or a cycle. Choose one anchor on the cycle. Store the
ordered contribution from each visited state to that anchor, every proper
prefix of a lap starting there, and powers of one full lap.

For example, in a cycle A to B to C to A, eight steps from B first take
B to C to A and then two complete laps from A. Reversing that order
would generally change the answer. A repeat reaching the anchor always
joins the approach, full laps and final prefix in that order. Two parity
slots retain the exact last even and odd lap counts and their products.
For a fixed length and starts on the cycle, at most two consecutive lap
counts are needed. Short requests that cannot use a known anchor use lazy
binary lifting. All singleton scans keep the original offset.

A cold long run of length L uses at most S singleton scans and O(S + log L)
joins. The powers belong to the anchor, so they need no copies at other
phases. Each resident item has seven exact-count slots per incoming state,
at most O(S log S) short jump entries and at most 63 powers per cycle.
Direct mapping caps the number of resident items at floor(2048 / S).
Collisions can discard useful work. Releasing discarded tables and the
cost or size of each opaque contribution are additional costs.

For B blocks the range index has O(B) slots and at worst O(BS) results,
plus 32 recent partial replies. Its first indexed query allocates the
levels. A warm range needs O(log B) nodes and at most two edge scans.
Sparse edits invalidate O(log B) nodes each, plus a one-time conversion
to mutable storage. A single cold query or dense rewrites may leave no
opportunity to recover construction costs.

## Checks

Run `python3 -B check.py /path/to/interval.py` on Python 3.10 or later.
The checks include opaque ordered logs, all three-state transition maps,
huge repeat counts, duplicate edits, offsets, independent engines and
retained results. Diagnostic counts are callback invocations, excluding
allocation and dispatch costs.

With one 31-state cycle and length 2^63 − 1, the first start took 129
joins here and 1,886 in the supplied evaluator. Across all 31 starts in
one engine the totals were 201 and 3,844 joins, both with 31 singleton
scans. For a single 512-item query of width eight the new tree required
64 scans and 63 joins while the supplied evaluator used one scan and no
joins. On requery after editing one position the respective scan lengths
totaled eight and 512 items. These counts depend on the access pattern.
