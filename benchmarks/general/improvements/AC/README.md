# Share range scans across a whole batch by indexing query boundaries

An immutable byte buffer can support many different questions about the
same positions. A short request can end a group of queries sharing a pivot
even when the next group needs almost all the same data. Instead, sort
nonempty requests by start and keep extending a component while the next
start is strictly below the **furthest** end seen in it. Each extension
overlaps a covered byte, so the component covers its whole span. Once a
component closes, no later request can use any of its bytes. This gives a
bound on the total length processed even for arbitrarily interleaved
requests.

For example, take the half-open spans from 0 to 2, 0 to 100, 2 to 4 and
2 to 100. No byte occurs in all four. The boundaries 0, 2, 4 and 100
divide the data into three pieces. Every request is a concatenation of
whole pieces. The last 96 bytes need only one summary.

## Choosing a representation

The implementation uses standard coordinate compression, ordered segment
trees and prefix sums. It adapts the consecutive pivot sweep and the
rival's dense local range indexes. It keeps the original position of each
query, so a repeated token never overwrites another answer. Empty ranges
return zero. An initial order check lets disjoint ordered batches skip
sorting and all indexes. Isolated stock requests use the rival's signed
byte translation and cumulative minimum.

**Width** uses one running sum per component. Let P(t) be the sum of
pair advances whose second glyph lies before t, starting with the first
internal pair. For a span from a to b, P(b) minus P(a + 1) keeps exactly
its internal pairs. Add the row zero advance of glyph a. Store totals
only for the needed positions, including a + 1. Each distinct start gets
one adjustment. Singleton glyphs therefore work even when the row zero
advance is nonzero. Strict overlap ensures every internal pair belongs
to some request.

**Stock and rise** have a cheaper path when the greatest start p is at
most the smallest end. Every request splits at p, possibly with one
empty side. Scan to the right in increasing end order, saving results
at the distinct ends. Scan backwards in decreasing start order and
emit answers immediately. Both scans extend scalar state directly.

* For stock, each delta is the byte minus 128. Let S be the left total
  and H its largest suffix sum including zero. Each left prefix is S
  minus a suffix, so its lowest value is S minus H. If R is the right
  opening requirement, the lowest prefix reaching the right is S minus
  R. The answer is max(H, R) minus S.
* A rise lies wholly in a half or crosses the cut. Compare both internal
  answers and the right maximum minus the left minimum. Empty halves
  use extrema outside the byte range so they cannot improve the result.
  Once a half achieves 255, its extrema and answer are fixed, so later
  extensions of that half can skip their bytes.

**Overlaps without a common cut** use a segment tree for stock or rise.
Each leaf summarizes one gap between sorted distinct boundaries. For
stock, concatenate by adding totals and taking the smaller of the left
minimum prefix and the right minimum prefix shifted by the left total.
For rise, combine extrema and use the same crossing rule as above.
Both summaries describe concatenation exactly and therefore associate.
The query loop appends nodes on the left and prepends nodes on the right
to preserve order. Identical spans become adjacent and reuse one fold.

## Work and limits

Let Q count queries and U count distinct covered bytes. Sorting, component
discovery, endpoint preparation, scans, tree construction, queries and
ordered output together cost O(U + Q log(Q + 1)) for nonempty batches
under ordinary constant-cost integer arithmetic and dictionary access.
There are at most 2Q boundaries, and each tree fold uses O(log(Q + 1))
joins. Scratch storage is O(Q + B), including the largest temporary
slice of B bytes and any signed translation. Slices total at most U
bytes before translation. Translation can copy isolated stock slices
again. Width also reads the initial glyph at each distinct start.
Everything is rebuilt per call.

The rival sorts globally, then closes each group at its **nearest** end.
The original pivot sweep additionally limits groups by input order and
size. Both can scan a long suffix many times. For m successive starts
2i, request the next two bytes and then the suffix ending at n, with
n at least 4m. Each pair forces a new greedy group. Their lengths sum
to mn minus m(m − 1), while the union has length n.

For m = 32 and n = 2048 the following counts follow from the bounds
of the actual requests in the check. They describe input work only.

| Method | Byte positions covered by scans, counting repetitions |
| --- | ---: |
| Direct and consecutive pivot sweep using two-request groups | 64,608 |
| Dense local range indexes | 64,544 |
| Lazy aligned tiles including the short requests and partial edges | 3,104 |
| Compressed boundaries | 2,048 |

The tile method also visits 993 complete tiles counting cache hits.
Stock and rise here use 33 real leaves, a padded capacity of 64 and
63 construction joins, followed by 64 ordered folds. Width uses 2,047
pair advances and 32 initial advances. These counts exclude interpreter
costs and do not establish elapsed speed.

On both supplied seeds the greedy group lengths already equal U in
all four jobs. There is no reduction in group coverage there. Sparse
endpoint storage can save per-byte writes on long spans. Many tiny
sliding windows can make sorting and tree joins more expensive than
direct scans. A disjoint stock batch can pay more for translation than
it saves. A single late overlap can also waste most of the initial
order check.

This requires a fixed batch with independent replies. An example outside
these jobs is checking the balance and minimum nesting depth of parentheses
in many candidate source spans. Use increments of one and minus one
and the same ordered stock summary. Edits between queries would require
an update strategy or a rebuild.

## Checks

Run `python3 -B check.py TRIAL_FILE RIVAL_FILE` with the two reviewed
sources. The independent references check all five methods, including
ordered types and saved replies. Cases include both supplied seeds,
exhaustive short strings over four byte values, empty and repeated
spans, random and shared-cut batches, overlapping chains, saturation,
tile boundaries and the long suffix family. The coverage counts compare
interval lengths independently of evaluator output.
