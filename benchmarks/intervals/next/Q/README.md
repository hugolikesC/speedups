# Reusing ordered interval products with suffix certificates

`candidate.make(base, items, scan, join, identity, width=128, states=1)`
implements the trusted interval operations `query`, `repeat`, `replace` and
`clear`. The implementation is independent of `base`. It assumes pure scans
with the split law, associative ordered joins with a two-sided identity,
immutable data and a single caller. It performs no argument validation.

## What the index can prove

Suppose a scan has followed one state path across consecutive chunks.
For each right endpoint, group consecutive starts by their suffix product.
The contribution of chunk j represents the group ending at j.
A bit at j records the end of that group. To append a chunk with contribution
y, visit the groups from right to left. Let x represent the current group.

* If `join(x, y) is x`, stop. Every longer suffix has the form p followed
  by x. Associativity gives the same product after appending y.
* If the join returns y itself, these starts can join the new group ending
  at y. Remove the old bit and continue.
* A third object ends the attempt for this page. Instead, the highest bit
  where the two inclusive endpoint indices differ selects a separating cut.
  Build suffixes to the left and prefixes to the right for this level on
  demand. The requested product is one ordered join of two disjoint pieces.

Induction gives the exact product for any start by taking the first set bit
at or after it in that endpoint's mask. A successful page uses at most twice
its length in construction joins. Each bit is pushed once and removed at most
once, with at most one stopping test per insertion. A page holds at most
1,024 chunks. A disjoint table needs at most ten
levels. Larger ranges combine two edge pages and a recursive table of whole
page products. No algebraic test uses equality of opaque values. Recreating
an equivalent object can cost a certificate without changing an answer.

## Online decisions and costs

A growing range can keep its previous answer when the incoming state at the
old left cut agrees. Only the added pieces need scanning. Otherwise a long
miss counts towards indexing. Once missed chunk lengths total at least
1.5 times their covering span, the evaluator indexes a padded neighborhood.
A chunk normally holds one eighth of the supplied width, rounded down with
a minimum of one. Nearby stateless reads may keep the shared middle in one
larger chunk. A later cut through it misses the index and can trigger a
finer rebuild. Stateless partial edges can reuse a scan by endpoint and a
join when its other operand is the same object. Stateful reads must match
the recorded state at entry. On mismatch the evaluator tries one chunk
for convergence and scans the remainder directly if that fails.

Stateless whole-array requests spanning several blocks use a tree. Replacements mark leaves,
and repairs stop at unchanged contribution objects. An edit inside an
indexed neighborhood discards it. Repeated visits to one position use
doubling by incoming state, with the same absolute offset on every step.
For S reachable states and positive count c this needs at most S scans and
O(S log(c + 1)) power entries for one position. Input changes retire its
powers. Exact range and repeat caches each hold at most 256 replies.
The edge cache holds up to 512 records. The power cache limits positions
to the larger of four and 1,024 divided by the declared state count,
rounded down. Storage also depends on the sizes of opaque results.

## Reproduction

Run `python3 -B check.py /path/to/interval.py` with a trusted reference file.
The checks include all 113 associative operations on three labelled elements
and every nonempty interval of every four-element word over them. Additional
checks cover state changes, noncommuting affine maps, offsets, multiple pages,
edits, saved replies, empty ranges and counts through 2⁶³−1.

These counts include construction and every callback on 4,096 synthetic
items at width 128, using CPython 3.15. Each triple gives positions passed
to scans, scan calls and join calls. The reference is `Interval`.

| Read pattern | Requests | Reference | Candidate |
|---|---:|---:|---:|
| Moving minimum | 256 | 39936, 538, 1925 | 11520, 568, 642 |
| Moving sum | 256 | 39936, 538, 1925 | 11520, 568, 883 |
| Minimum over a grid of cuts | 256 | 48640, 541, 2317 | 8336, 115, 172 |
| Expanding sum | 256 | 38912, 526, 1031 | 2558, 511, 510 |
| First two moving sums | 2 | 7182, 30, 28 | 7710, 91, 66 |

The two-read case spends more in every column. Even the longer moving
traces increase the number of scans. Repeated edits, diverse incoming
states, large contributions or expensive joins can make indexing a poor
choice. The counts omit Python dispatch, allocation, mask operations,
cache maintenance and disposal. They give no elapsed-time comparison.
