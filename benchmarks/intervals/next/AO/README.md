# Reusing interval slots and sharing repeated state cycles

`candidate.make(base, items, scan, join, identity, width=128, states=1)`
constructs a private evaluator for valid calls. The implementation does
not instantiate the reference class. It assumes immutable items and
contributions, deterministic callbacks, associative ordered joins with a
two-sided identity, and the interval split law. It uses only integer
positions and states as keys. A replacement is skipped only when the item
is the identical object.

## Editable ranges

A lazy binary tree stores incoming states, outgoing states and contributions
in three parallel lists. Integer node positions replace dictionary keys.
A negative incoming state marks a free slot, so even a contribution of
`None` is unambiguous. A filled slot has filled descendants. Editing a
leaf clears its path up to the first invalid slot. The lists can then
serve further edits without allocating node records or result pairs for
internal joins. The first actual edit converts the input tuple to a list.

To fill a node, compute the left child first and pass its outgoing state
to the right. A clipped last leaf keeps its actual offset. A query joins
its partial edges and aligned nodes from left to right. Short ranges go
straight to the scanner. Longer misses accumulate a quarter of the array
length in requested work before tree allocation. Heavy edits can trigger
a whole-array scan and discard the tree. These policies affect cost only.

For B blocks, the tree uses fewer than 4B slots per list when active.
A covered range with matching states takes O(log(B+1)) node visits plus
at most two edge scans. An isolated edit can invalidate one path and a
stateless whole-range refresh then scans at most one block on the indexed
path. Each node keeps only one incoming state. Alternating starting states
on slightly different intervals can force repeated full scans.

## Repeating a fixed item

Repeating an item keeps its original offset. Its outgoing state therefore
defines a deterministic transition. A single visit uses a cached step.
Short counts use lazy binary jumps. For longer requests with at least
as many visits as states, follow transitions to a known
route or the first repeated state. Each newly reached state gets a
distance and an ordered contribution leading to a common cycle origin.
Build these by walking the path backward and prepending each step.

All routes into that cycle share prefix contributions and powers of one
complete lap. Subtract the distance, divide the remaining count by the
period, then join the lead, whole laps and tail in that order. The tail
length indexes the final state. A known route also works for a shorter
count that reaches its origin. No inverse or commutativity is needed.

A cold long repeat on S states uses O(S + log(count)) transition and join work,
assuming constant-cost callbacks and dictionary access. Further starts
share discovered routes. For a 31-state cycle and a first request for
2⁵⁰ visits, both algorithms scan 31 single steps. The reference binary
tree needs 1,426 joins. At level j it reaches `min(31, 2**(50-j))` different
states because 31 is odd. The cycle method needs 114 joins, comprising 30
to build prefixes and the full lap, 29 for return paths, 45 doublings,
nine joins of selected powers and one tail. These are structural counts
for the cycle example in the check.

## Storage and limits

The range cache keeps up to 512 keyed replies plus the last whole answer.
At most 256 item positions retain repeat data, with a smaller cap for
large state spaces. Each holds up to 128 exact repeat replies, at most
63 jump levels per state, one route per reached state and up to 63 powers
per cycle. Replacement evicts the affected items and clears range replies.
`clear()` releases all summaries and keeps the edited data.

The bounds count references. Large contributions, transient paths,
eviction, tree setup, slice copies and cache disposal can dominate.
The evaluator trusts valid calls and omits input validation and reentry
checks. Run `python3 -B check.py /path/to/interval.py` with the trusted
reference file and Python 3.10 or newer.
