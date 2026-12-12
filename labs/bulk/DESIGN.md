# Exactness and costs

These arguments concern the Python indexes in [cohorts.py](cohorts.py), [windows.py](windows.py) and [facets.py](facets.py). The separate guides explain [weighted ranking](topk/README.md), [paired tables](pairwise/README.md) and [native sums](native/README.md).

## Records and numeric planes

For n records, the universe is the integer with its low n bits set. A set of records is its characteristic mask in this universe. Intersection and union are bitwise AND and OR. Complement within the universe is XOR with the universe. Each record contributes to exactly one posting per categorical column. A category is keyed by both type and value, with a missing key grouped with null. A rare category can be stored as positions and converted back to a mask on demand. This avoids allocating a long mostly empty integer for every distinct identifier.

For a numeric column choose offset a equal to the smaller of zero and the least observed integer. A known record i stores the nonnegative integer xᵢ − a across planes. Its bit in plane b is that integer's bit b. Unknown records have zero on every plane and are absent from the known mask K. For selection S the exact signed sum is

~~~text
a × popcount(S & K) + sum over b of 2^b × popcount(S & plane[b]).
~~~

The transpose reads a sequence of bytes as one little-endian integer. Inside each eight-byte block, bit 8r + c belongs to input row r and bit position c. For j in 0, 1, 2, exchange bit j of r with bit j of c. The distance between the paired bit locations is 7 × 2^j. The masks in `_swaps` choose the lower member of each differing pair. XOR with the shifted difference changes exactly the pairs whose data bits differ. No pair straddles a block. After all three exchanges, bit 8c + r holds the original bit at 8r + c. Gathering byte c from every block therefore produces plane c. Extra bits of the last block start zero. Wider columns perform the same procedure on successive bytes of each integer.

To compare all records with threshold k, subtract a from k. A nonpositive threshold selects K. A threshold exceeding the unsigned representation selects nothing. Otherwise process bits low to high. The initial empty suffixes are equal. At a threshold bit of one, the current record bit must be one and the lower suffix must already be at least the threshold suffix. At a threshold bit of zero, either the record bit is one or the lower suffix suffices. These are AND and OR. Every plane is a subset of K so unknown records stay excluded. The inclusive range [l, h] is the lower comparison with the comparison against h + 1 removed.

## Three-valued votes

A vote has disjoint true and false masks. Its unknown mask is the remainder of the universe. Given m votes, a record with y true and z false votes certainly passes a k-of-m test if y ≥ k. It certainly fails if z ≥ m − k + 1. Otherwise there are fewer than k known successes and enough unresolved positions to reach k. This is the semantics of the count of supplied votes. It does not try to infer logical relationships between unknown subexpressions.

A full adder takes three masks A, B, C of the same significance. Each row gets a sum bit A XOR B XOR C and a carry bit

~~~text
(A AND B) OR ((A XOR B) AND C).
~~~

The carry has the next higher significance. For each row, sum plus twice carry equals the original number of true bits. The two-input version uses XOR and AND. Repeated application reduces m masks to the binary expansion of the row counts. This requires O(m) mask operations. The conventional reference recurrence for an at-least-k test updates k nested sets for each vote, and can take O(mk) mask operations. A prepared ballot stores O(log(m + 1)) masks for each outcome and supports new thresholds without rescanning the original inputs.

For weighted reports, intersect each weight plane with the cohort once. Then count its intersections with the true and false masks. The unknown mass is the cohort mass minus the two disjoint masses. A complete vote needs only one additional intersection per plane. Unit weights need no second tally.

## Sorted windows

Each partition has its own stable increasing order by the signed numeric key. Rows with missing keys are omitted. Binary searches for the first key at least l and the first key above h give a half-open interval [i, j), including all occurrences of a repeated endpoint. Its mask is 2^j − 2^i when j > i. Remove the union of excluded tag masks. The dense implementation stores true bits in the low half of an integer and false bits in the upper half. Full adders use only bitwise operations and store carries in a separate mask. Neither outcome can contaminate the other. The two comparisons above select the true and false halves for scoring. A short interval or a small number of survivors can be scored directly with the same inequalities.

For n records, d metrics, m selected metrics, b bits of weight and p rows in a queried partition, sorting costs O(n log n) in the worst case. Building also inspects nd Boolean entries. A wide query uses two binary searches plus O(m + b) operations on masks of length proportional to p, excluding the cost of looking up the tags and receiving the list of field names. The simple path scans the selected interval and uses popcounts on the chosen fields of each record. A frozen rule keeps six prefix totals, once for each partition and once for each record's tag. Subtracting prefix values at two positions gives an exact interval sum. Different tags are disjoint, and exclusions are deduplicated before subtracting their counts. A fixed-rule query therefore takes logarithmic searches per requested tag, after additional linear storage and preparation.

## Wildcard tables

For d Boolean fields, make a table indexed by d base-three digits. Each exact record has digit zero for unknown, one for false or two for true. Every cell starts with the count and weight sum for that exact pattern. Process one axis at a time. Replace digit zero by the sum of the three digits on that axis, leaving the other two cells unchanged. After each step the processed zero digits mean unrestricted, and the unprocessed digits retain their original exact meaning. This follows because the three old cells partition the possibilities on the current axis. At the end every filter made of required true, required false and unrestricted fields has exactly one answer cell.

Let b be at least one and large enough to represent the total number of rows. Store a cell as count + 2^b × weight. Allocate enough whole bytes per cell for b plus the bit length of the total weight. Every intermediate sum is over disjoint records and fits both bounds. While processing an axis with stride s cells, the integer shifts bring cells i+s and i+2s into position i. Those two cells differ on the current, still-exact digit wherever both exist. Even before masking to wildcard positions, their sum fits one cell. The wildcard positions then combine three disjoint digit classes. Consequently neither a count-to-weight carry nor a carry across neighboring cells is possible.

Building the full table takes 3^d cells and d packed passes over them. Querying with two valid d-bit field masks uses two precomputed mask-to-ternary lookups and one table access. The auxiliary lookup has 2^d entries. For a small number of filters or many fields, columns of record masks often use less space. The separate [facet benchmark](bench_facets.py) includes that alternative.
