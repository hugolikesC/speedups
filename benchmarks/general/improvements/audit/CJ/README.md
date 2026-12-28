# When route edits leave every heading unchanged

The route algorithm caches poses on one side of an edit cursor and
signed displacements on the other. It tracks the sum of turns separately.
Two costs remain linked to the shape of the route. Large coordinates can
appear in many cached displacements even when the endpoint is small.
Moving the cursor can also trigger a complete tree rebuild when only
translations change.

## Large coordinates that cancel

Consider 257 legs with no turns. The first moves by (U, V), the last by
(−U, −V), and all 255 middle legs by (1, 1). Set U to 2^4095 plus twice
the route length and V to 2^4095 plus six times that length. The first
edit confirms the first leg, so the endpoint is (255, 255). A few small
changes to the middle keep both coordinates within nine magnitude bits.

At initialization each suffix has coordinates −U + k and −V + k for
one k from 0 through 255. The cache also stores both negations. The two
magnitude ranges are disjoint and every magnitude needs 4096 bits.
The 256 suffixes therefore contain 1024 distinct signed integers with a
combined magnitude length of 4,194,304 bits. The input needs only four
wide coordinate values. This count follows from the representation and
excludes object headers, references and allocation overhead.

For n legs and B-bit extremes sufficiently larger than n, this family
needs Θ(nB) cached magnitude bits. Taking B proportional to n gives a
quadratic bit volume even though the number of cache slots is linear.
The effect appears before any long cursor movement.

## A conditional update rule

The experiment in `audit.py` commits the first edit and records the
entry heading of every leg in a byte array. A balanced recursive fold
passes the exit heading of the left half to the right half and adds their
global displacements. Only partial sums along the active recursion path
need to remain live. In the cancellation example, only ancestors of the
two end legs add wide coordinates. At most twice the tree height such
additions of displacement pairs are needed.

Let R be the rotation at entry to an edited leg. If its turn stays fixed,
all entry headings remain unchanged because they depend only on earlier
turns. Replace the endpoint E by E + R(new displacement − old displacement).
This is one correction at any index. No later position needs repair.
The first changed turn after setup invalidates this rule. The experiment
installs that leg, builds an ordered segment tree from the current rows
and uses the tree for all remaining edits. It never looks ahead.

The fixed-turn phase costs n rotations, n − 1 pair additions and n heading
writes during construction, then constant arithmetic per change. It also
keeps a mutable copy of the row references and every requested reply.
Integer width still matters. An early turn change can pay for both builds,
and a later run of translations stays on the tree. The method applies to
other linear compositions. For example, in a calibration pipeline with
fixed gains, changing a stage offset changes the final reading by the
offset difference times the product of the downstream gains. Clipping
or rounding at intermediate stages can invalidate that calculation.

## Scattered and local changes

The tests use 256 legs with successive turns cycling through 0, 1, 2, 3.
Every displacement change alters each containing subtree's endpoint
because rotation preserves a nonzero difference. Equality cannot stop
tree propagation early. The tree height is eight.

* Alternating endpoints for 129 replies initializes 256 cursor entries,
  extends 255 of them on the second edit and triggers 255 tree joins on
  the third. The remaining 126 edits require 1008 parent joins. The
  fixed-heading method uses 128 endpoint corrections after setup.
* Alternating positions zero and eight never spends the movement budget.
  Each right move writes eight entries and each left move writes nine.
  This yields 1088 directional writes after setup for the same 129 replies.
* Stepping by 129 modulo 256 visits every position. Restoring the rows in
  reverse order gives 512 replies. The fourth edit triggers the rebuild,
  leaving 4064 parent joins. The fixed-heading method uses 511 corrections.

These are structural counts of different operations. They do not compare
elapsed time. Additional edits change a turn after 129 replies to verify
that the fallback preserves earlier displacements.

## Independent checks

Run `audit.py` with the original and proposed Python modules as its two
arguments in that order. The reference recomputes each answer by matching
parentheses with a stack, rotating integer basis vectors for routes or
counting occurrences separately for each occupied hour. Each complete
reply is checked against direct and proposed evaluation, including exact
tuple and integer types, order, duplicates and retention across later
calls. Every route is also checked against the conditional update rule.

The audit enumerates every pair of edits on all texts of length one
through three. Small route and roster alphabets cover replacements,
duplicates and reversions. Further tests reverse and swap parentheses,
split moves from turns, reverse roster rows and cross multiple powers
of two in opposite directions on different hours. Empty edits, end
positions and irregular tree lengths are included.

All 4180 jobs and 13,817 ordered replies agreed in this audit. The
enumerations cover bounded inputs and leave larger combinations untested.
