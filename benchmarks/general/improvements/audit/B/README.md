# A shared boundary can replace a range tree

Consider a pressure trace with 512 readings. Show every window of 256
readings, shifting the start by one each time. The first window stops
where the last one starts. No sample belongs to every window, yet every
window can be split at boundary 256.

The proposed planner switches to a segment tree here. It reads each sample
once, but assembling answers costs **2,303 joins**. A sweep split at that
boundary also reads each sample once and costs **765 joins**. The audit
checks both counts with the same reducers for pressure, queues and text.
A join combines two ordered summaries. These counts say nothing about
elapsed time.

## How to use the boundary

Set aside empty windows and put p at the largest remaining start. If p
is at most the smallest stop, every proper window is a left part ending
at p followed by a right part starting at p. Equality is sufficient.
For instance, the window from 90 through 345 consists of readings 90
through 255 and then 256 through 345.

Build left summaries by visiting starts in descending order and prepending
each new gap. Build right summaries by visiting stops in ascending order
and appending each new gap. Repeated endpoints reuse the saved summary.
An empty arm simply returns the other arm. Restore empty replies and
duplicate requests in their original positions. In particular, an empty
pressure answer is never passed to a numeric join.

Each extension preserves source order. Induction on the extensions gives
the exact summary from every start to p and from p to every stop. The
two arms of a request meet without a gap or a repeated sample. For text
the join must account for a line spanning the cut by combining the left
tail with the right head. No shared line break is needed.

The demonstration in `audit.py` tests this condition on the whole batch.
It can run before tree construction and leave other batches to the existing
planner. A blind change from strict to inclusive endpoint search would
also require changes to the pressure sweep, which currently reads a sample
at its pivot. The cut can coincide with a window's exclusive end.

For q requests covering U positions, ordered endpoint lists give O(U + q)
work and O(q) auxiliary entries, plus temporary slices. Unordered endpoints
can require O(q log q) sorting. These bounds assume ordinary dictionary
costs, fixed size summaries and unit cost arithmetic. Large integers can
increase the cost of each join. Extra planning can lose on short batches,
and the cut test cannot handle arbitrary crossings. The tree remains
useful there.

## Accounting for the joins

Let w be a power of two with exponent m. Request every half-open window
`[i, i+w)` for i from zero through w. Both methods reduce exactly 2w
one-position gaps. The outer windows force the tree to build both halves,
which takes 2w − 2 internal joins. For each interior i the number of
pieces is the sum of the binary population counts of i and w − i.
Each set bit selects one aligned piece in a prefix or a suffix of a half.
Combining the pieces takes one fewer join than their number. Across the
interior starts the total number of pieces is mw, since each bit occurs
in half the integers from zero through w − 1.

This gives w(m + 1) − 1 tree joins. The cut sweep needs w − 1 joins on
each side and w − 1 to answer the interior requests, or 3w − 3 overall.

| Width | Windows | Positions | Tree joins | Cut joins |
| --- | --- | --- | --- | --- |
| 64 | 65 | 128 | 447 | 189 |
| 128 | 129 | 256 | 1,023 | 381 |
| 256 | 257 | 512 | 2,303 | 765 |
| 512 | 513 | 1,024 | 5,119 | 1,533 |

The original outward sweep groups the first w windows around their one
common reading, then scans the last w readings separately. It covers
3w − 1 positions counting repeats. Its first group needs w − 2 joins to
extend the right side, w − 1 to extend the left and w − 1 to compose
answers. At width 256 the tree therefore saves 255 position visits at the
cost of 1,539 extra joins relative to that sweep. Allocation, endpoint
sorting and lookups are additional costs.

A second test requests every nonempty prefix of w readings and adds
just one suffix starting at position 1. This removes the common sample.
The tree builds w − 1 internal nodes. Combining the prefix pieces adds
mw/2 + 1 − w joins and the suffix adds m − 1. At w equal to 512 that
gives 2,312 joins. Splitting at boundary 1 needs 1,021.

## Verification and scope

Run `python3 -B audit.py` with the original module and the proposed module
as the two arguments in that order. Independent references compute mandatory
idle time, compare each pressure sample with its suffix minimum and measure
gaps between LF delimiters.

The audit covers all 3,060 four-window multisets on five boundaries for
each operation. It changes request order and tests text blocks of lengths
128 through 131 around the excerpt cutoff. It also checks all 729 six-sample
traces over three levels, empty data, large integers, line seams and the
two families above. All 9,938 jobs matched direct execution and the
independent answers, including exact types. The cut demonstration applied
to 8,402 of those jobs. All 28,278 retained reply tuples passed a later
check. The counts come from passing counting wrappers through the
unchanged planner and the demonstration on the adversarial families.

The same approach applies to a drawing editor showing the combined effect
of consecutive scale and translation commands. Store each range as a scale
and an offset, then compose in command order. A zero scale discards prior
coordinates and still permits the two sweeps because no inverse is needed.
