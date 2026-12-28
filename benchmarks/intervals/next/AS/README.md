# Reusing both boundaries of an interval

`candidate.make(base, items, scan, join, identity, width=128, states=1)`
creates an online engine for `query`, `repeat`, `replace` and `clear`.
It accepts a reference class for interface compatibility and runs
independently. It assumes valid inputs, a single caller, immutable values,
and pure callbacks obeying the interval split law. Joining adjacent results
must be associative, with the supplied two-sided identity. Empty requests
return the incoming state and that identity. The engine has no validation,
reentry checks or diagnostics for misuse.

## Three places to reuse boundaries

**Overlapping queries.** Split a long range at the highest bit where its
first and last included indices differ. For example, with width 2 and
one state, both [3, 13) and [5, 14) split at 8. Cache pieces ending or
starting there by length and incoming state. After both requests,
[3, 14) needs just one ordered join.
A longer right piece can extend the nearest shorter prefix from its saved
outgoing state. A longer left piece can prepend a gap to an old suffix
only in the single-state case. With multiple states the left piece requires
an exact match. Its outgoing state always selects the right piece.

Short ranges up to the block width use one scan. A miss inside a wide gap
between lengths can leave extra checkpoints spaced about the geometric
mean of the gap and the block width. This limits rescanning on some
shrinking queries. Searching the length list is logarithmic, inserting
can shift the whole list, and a miss can still scan the entire range.

**Whole-array edits with one state.** A cold read of the unedited array
uses one scan. After sparse edits, build an ordered binary tree of blocks.
An unpadded heap stores its leaves in logical order starting at the first
power of two at least as large as the block count and wrapping back to
the block count. Changed paths share
ancestor repairs. On consecutive edits to one block, fold its unaffected
siblings into a left prefix and a right suffix. Later edits there need
one block scan and at most two joins. The block stays marked dirty so a
move to another region repairs the old path too. Touching at least half
the blocks discards the tree and uses a direct scan on the next full read.

**Repeated items.** At a fixed index each state has one successor. Walk
until the count runs out, a known path suffices or a state repeats. For
each cycle, retain prefixes and suffixes at one fixed cut. Any starting
position can reach that cut with a suffix, take whole turns by binary
powers and finish with a prefix. Join those pieces in chronological order.
A run ending before the cut can require individual steps because the
contributions have no assumed inverse. A cold run of length C with S
states takes O(min(C, S) + log(C + 1)) transition and join work, excluding
callback costs. A large state space can still require a long initial walk.

## Costs and limits

The first write copies the backing tuple. Ordered replacements skip only
identical objects. A change clears the interval pieces and exact replies,
and drops the edited index's transition graph. Clearing retains current
items. With B blocks the tree uses O(B) slots. Repairing P distinct
ancestor nodes uses P joins and O(P log(P + 1)) sorting work. Exact
query and repetition caches hold 256 replies each. Before a new miss the
engine resets the relevant index if it has reached max(1024, 4B) interval
pieces or max(2048, 2S) transitions. A call can add two arms including
their checkpoints or at most S new transitions, with up to 63 powers per
cycle. These bounds count entries. Large contributions and releasing old
entries can be expensive.

## Replaying the checks

Run `python3 -B check.py /path/to/interval.py` with the reviewed reference.
The checks include opaque values, offsets, duplicate edits, state changes,
retained replies and ordered joins. The range diagnostics use 4,096 items
and width 16. Counts include setup from fresh engines.

| Requests | Reference scans / items / joins | Candidate scans / items / joins |
| --- | ---: | ---: |
| 144 pairings of 12 left and 12 right endpoints | 510 / 9,776 / 1,490 | 43 / 6,215 / 184 |
| 24 successively shrinking ranges | 288 / 8,240 / 452 | 87 / 9,928 / 107 |
| Full read and 64 single-position edits with reads | 320 / 9,200 / 759 | 320 / 9,200 / 387 |

For a cold run of 2⁶³ − 1 steps with a four-state tail and a 31-state
cycle, both methods scanned 35 items. The reference made 1,944 joins
and the candidate made 133. Shrinking ranges illustrate the tradeoff
when fewer calls still process more items. Expensive scans, frequent
invalidation or cheap joins can outweigh the saved calls. These counts
exclude indexing, dispatch and copying costs.
