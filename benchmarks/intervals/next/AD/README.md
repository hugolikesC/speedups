# Editable interval folds with deferred indexing

`make(base, items, scan, join, identity, width=..., states=...)` creates an
independent engine for the valid inputs of the interval API. It does not
invoke the reference class. A scan takes a nonempty tuple, absolute offset
and incoming state. Adjacent scans must compose exactly via the returned
state and an associative, ordered join with a two-sided identity. Items and
contributions are immutable and opaque. Bounds checks, reentry protection
and recovery from invalid callbacks are outside this implementation.

## When to allocate

Short partial ranges go straight to the scanner. A dedicated slot holds
the last whole-array reply and up to 32 other long replies use exact
endpoint and state keys. An uncached long request scans its slice until
cumulative miss lengths reach the array length. Only the next long miss
admits a block index. A long request spans at least two block widths.

For B blocks, round B up to a power of two P. The index uses 2P slots.
Each slot holds a contribution directly. A separate state tag
records the incoming state plus one, leaving zero for vacancies. Stateless
folds use one tag byte per slot. Stateful folds also store outgoing states.
There are no dictionary keys or wrapper pairs per tree node. Only reached
nodes are populated. A hit requires the same incoming state. On a miss the
left result supplies the right input, including at the clipped final leaf.

For stateless requests, repeated crossings of a common split can justify
two extra arrays of cumulative folds. One grows left by prepending blocks,
the other right by appending. A covered interior then needs one join. The
engine waits for another array's worth of request lengths since the last
edit and a second eligible crossing. It uses only the top two split levels
and at most 256 blocks per side. Range edges still need direct scans.

The first edit batch copies the tuple into a list. Writes take effect in
order, skipping identical objects. Each changed position loses its repeat
cache. Invalidation climbs from a changed leaf to the first vacant slot.
A cached parent always has present children for every nonempty half, even
if a child's incoming state has since changed. Edits drop exact replies
and the two-sided folds. If changed positions visit at least B/3 blocks
counting consecutive visits to one block once, the engine drops the index
and restarts admission. Interleaving two blocks can overestimate churn.
`clear()` drops all indexing history while keeping current items.

## Repetition

A cold singleton uses one scan. Short runs reuse individual transitions.
From eight visits onward the engine follows the orbit from the requested
start, extending stored prefixes until the request ends or a state recurs.
A recurrence at one fixed position implies identical future states and
contributions. The answer joins the transient prefix, complete cycles and
a final partial cycle in that order. Cycle prefixes are folded separately
when necessary, without requiring an inverse. Only the complete cycle
needs repeated squaring.

With S states and count C, a cold walk takes at most min(S, C) scans and
O(min(S, C) + log(C + 1)) joins. At most 32 positions keep transitions and
each retains up to eight starting walks of O(S + 63) entries each. Frequent
eviction, many states or short runs can waste setup. Contributions that
materialize long sequences can dominate both space and arithmetic.

For the cold 31-state cycle in the checks, `C = 2**62`. Both engines scan
31 individual transitions. The reference power recursion needs 31 joins
at each level 1 through 57, then 16, 8, 4, 2 and 1 at the remaining
levels. Powers of two visit every residue modulo 31 when used as strides.
That gives 1,798 joins. The orbit needs 30 joins for the first cycle, 57
doublings, 11 joins for the other set bits of the cycle count and one for
the four remaining steps, totaling 99. These are structural counts. For
changing range states, a single tag per node can instead force repeated
rescans. Dense edits and one-off ranges can favor direct evaluation.

Run `python3 -B check.py path/to/interval.py` with the trusted reference
module on Python 3.10 or later. The checks cover opaque ordered logs,
empty contributions, state changes, duplicate writes, clipped ranges,
dense replacements, repeated atoms, clear operations and retained replies.
