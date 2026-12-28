# One cycle anchor per repeated action

`make(base, items, scan, join, identity, *, width=128, states=1)` builds an
independent evaluator for valid interval calls. The implementation uses
the supplied callbacks and does not need the reference class. State and
position are integers. Items and contributions may be unhashable. The
callbacks must be pure, with immutable results and an associative ordered
join satisfying the interval split law. Calls are sequential.

## Repetition

Repeating one item at its original offset defines a function from each
incoming state to its successor and one contribution. Follow the path
until the request ends, it meets a stored route, or a state repeats.
Cache each visited edge. Use direct state indexing through 256 states
and sparse dictionaries for larger domains.

The first repeated state becomes the cycle anchor. Store every proper
prefix from that anchor and one complete lap. Walk backward to build
routes **to** the anchor, prepending each edge contribution. Restart
that fold at the anchor so that the incoming path excludes the lap.
Other entry states on the same cycle can now use the same lap powers.

For example, suppose A, B and C lead cyclically to one another and emit
a, b and c. A has already been chosen as the anchor. T emits t and leads
to B. Eight visits from T emit `tbc` to reach A, then `abc` for one lap
and `ab` for the remainder, ending at C. Rotating a previously computed
lap by rearranging its contribution would require extra algebraic laws.

The initial route, whole laps and final prefix partition the visits in
order. If the count ends before the anchor, fold just those edges.
Otherwise use doubling and lazily combine nonzero four-bit digits of the
lap count. Each digit means a number of consecutive copies of the same
lap. This needs no inverse, equality test or arithmetic on contributions.

For S states and a positive count N, a cold run needs at most min(S, N)
one-item scans and O(min(S, N) + log N) joins. Discovery includes building
both prefixes and routes. A known route reaching the anchor uses at most
16 digit groups for a 63-bit count. Missing powers still need construction.
A long transient, small count or many distinct items can favor a simpler
method. Materializing large contributions adds their full storage costs.

The evaluator keeps 4 to 256 item graphs, budgeting roughly 8,192 states
before applying those limits. Each has at most S edges and routes, O(S)
cycle prefixes and 64 exact replies. Each cycle has at most 232 shifted
digit values and 16 recent composite powers. Evicting a graph also releases
its summaries.

## Editable ranges

The first long range allocates O(B) slots for B blocks. A lazy binary
tree threads state from left to right, including the clipped last block.
Ranges shorter than two blocks and partial edges go directly to the
scanner. Each node retains up to eight incoming states. There are also
128 exact range slots. A first nonempty replacement copies the input to
a list. Edits run in order, discarding changed positions' graphs, affected
block paths and the exact range cache. Only identical objects skip writes.
Clearing drops all caches and retains the edited data.

## Checks

Run `python3 -B check.py /path/to/interval.py` with Python 3.10 or newer.
The tests include opaque values, ordered traces and function composition,
absolute offsets, mixed edits, empty inputs, saved replies and large powers.

For a 37-state cycle and 2⁶³−1 visits, both evaluators made 37 scans.
The reference made 2,228 joins and this implementation made 160. Across
37 requests starting at successive states with counts decreasing by 17,
the totals were 4,426 and 465 joins respectively. Both made 37 scans.
In two passes of 300 distinct singleton positions, eviction led to 600
scans versus 300 for the reference. These diagnostics exclude allocation,
lookup, state bookkeeping and cleanup costs.
