# Updating a reversible total and caching only the missing information

A point replacement often lets us update part of an answer by subtracting
the old row's contribution and adding the new one. The rest may depend on
order or on a threshold. Here the design question is what information must
remain available once the new total is known.

The shared rule applies when a projection of the sequence is a sum in a
commutative group. Replacing one term then updates the projection regardless
of its position. A cached field can be dropped if the answer and every
subsequent cache extension can be recovered from the projection and the
remaining fields. Both conditions matter because future edits can expose
information hidden in today's answer.

The starting methods are the movable prefix and suffix split, its segment
tree fallback, and the independent guarded prefix depths, endpoint rotation
and biased binary count planes. This implementation keeps the split for
ordered data and uses unbiased planes for unordered counts. Each application
has a specific proof of which cached information can be omitted or left
alone. Associativity alone would only justify the original split.

`improved((tag, initial, edits))` takes a nonempty sequence and absolute
zero-based `(index, replacement)` pairs. Text uses a string of parentheses
and dots. Routes use tuples of `(quarter turns, x, y)` with counterclockwise
turns from zero to three. Rosters use tuples of nonnegative 168-bit masks.
The respective tags are `text`, `route` and `roster`.
It commits the first edit before
building summaries, answers before taking the next edit, and returns every
reply in an immutable tuple. Equal replacements repeat the previous answer.
Empty edit streams return an empty tuple. All state is local to the call.

## Text

Treat an opening parenthesis as +1, a closing parenthesis as −1 and a dot
as zero. Maintain total depth D. Just before the edited character, store the
number C of unmatched closes to its left. Just after it, store the number O
of unmatched opens to its right. Each cached boundary needs one integer.

The lowest prefix depth through the left part is −C. Every later prefix
ends at depth D minus the sum of the unused suffix. The largest such suffix
sum is O, including the empty suffix. The whole answer therefore has
`closes = max(C, O - D)` and `opens = D + closes`. For example, replacing
the dot in `(.)` with a close gives D = −1 and C = O = 0. The result is
`(1, 0)`.

The cursor also tracks the depth before the edited position. Moving right
extends the minimum with one more prefix. Moving left extends the maximum
with one more suffix, whose sum is the old total minus the current prefix
depth. Movement completes before the total changes. Repeated edits at one
position need no boundary writes.

In the 180-character repeated-position check there are 120 replies and
79 changes after initialization. This method writes 179 directional values
during construction and none afterward. It still updates totals and
combines the two views for each real change. The movable split uses 181
initial joins and 158 later joins. Guarded prefix depths act on 181 lanes
of 16 bits each. Those are different units of work.

## Route

Quarter turns add modulo four. Maintain this total directly. A prefix
through the edited leg needs its pose, but the suffix only needs its local
displacement. If the prefix ends at P with heading a and the remaining
displacement is V, the endpoint is P plus V rotated by a. No suffix turn
total enters this formula.

Prepending a leg with displacement U and turn t to a suffix gives
`U + rotate(t, V)` because movement precedes turning. The cache stores
`(x, y, -x, -y)` so indices `-t` and `1-t` give the two rotated coordinates.
These extra signs cost memory. Forward extensions store ordinary poses.
A right move by d positive positions extends d prefixes including the
new leg. A left move by d extends d suffixes and writes one prefix.

The 65-leg forward sweep builds one prefix and 64 suffixes, then writes
64 more prefixes. Each of the 65 replies still needs the rotated suffix
addition. Endpoint rotation instead walks to a pivot and corrects the old
endpoint. It requires little extra storage and can win on short jobs.

## Scattered edits

For n rows let h be the ceiling of log base two of n. Charge only the
part of each changed cursor distance above h against a budget of n.
Before exceeding the budget, commit that edit and switch permanently to
a segment tree. Accepted distances sum to at most n plus h per changed
edit. Tree construction costs n − 1 joins. Later changes take at most
h joins and stop early on equality.

In a one-based tree with leaves at slots n through 2n − 1, let s be the
smallest power of two at least n. The deepest leaves from s through
2n − 1 appear first in left-to-right traversal, followed by the shallower
leaves from n through s − 1. Loading rows in that order preserves even
noncommutative products without padding. Alternating endpoints can still
pay for both the initial cache and the rebuild. A tree from the start
avoids that duplication.

## Roster

Each hour has an exact binary count. A plane holds one digit for all
168 hours. A full adder takes the existing parity and two new masks at
a time during construction. Its carry is the majority of those three
bits. Further carries increment higher planes.

The low four digits represent counts modulo 16. Keep the union of all
higher planes as a single test for counts of at least 16. That test needs
refreshing only when some count crosses a multiple of 16. The union of
every plane except parity identifies counts of at least two. Adding parity
by bitwise OR identifies counts of at least one.

On replacement, removing the old mask by XOR from parity gives the parity
of all other rows. Only a changed hour with odd remaining parity crosses
a multiple of two. At each higher digit, an increment propagates through
a new zero and a decrement through a new one. XOR with the new row
selects exactly these cases under the incoming carry mask. Thus additions
and removals at different hours can share the same pass.

Two checks use 65 rows and 64 changes after the first reply. Toggling
between counts one and two touches just one plane above parity per change.
The biased count planes cross their guard and touch seven, giving 64
versus 448 higher digit updates. Toggling between 15 and 16 reverses the
advantage. Here four higher digits change and the upper union is rebuilt
each time, while the biased representation changes just one higher digit.
Neither count includes setup, branching or result construction.

## Scope and checks

The ordered cases use O(n) working slots and O(m) output slots for m
edits. A local change at distance d needs O(1 + d) operations before
fallback. Scattered sequences cost O(n + m(1 + h)) operations in total.
Large coordinate arithmetic still depends on integer width. The roster
uses O(log(n + 1)) planes in addition to the rows, and a carry can touch
all of them. Its construction is linear for a fixed number of hours since
each hour's higher digits receive geometrically fewer carries.

The text calculation also applies to signed changes in a reservoir. A
revised inflow or withdrawal changes the final volume additively. The
same two extrema give the minimum initial volume needed to avoid running
dry. A process that clips volume at capacity would require a different
proof because clipping can change subsequent totals.

Run `python3 -B check.py TRIAL_MODULE COMPETITOR_MODULE` with reviewed
Python source files. The checks compare every ordered reply and type
against direct evaluation, including saved replies, both visible seeds,
small enumerations, wide coordinates, irregular trees and simultaneous
carry and borrow. These checks make no elapsed-time comparison.
