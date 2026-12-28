# When to index an ordered range

A single integer per split decides whether to scan or start an index.
**Start when the excess cost of earlier scans covers the number of values
that this query would store.** Build only as far as the current endpoints.
A later query can extend either side independently. This works even when
no two queries ask for the same range.

## Contract

`Online(items, op, empty)` and `Direct(items, op, empty)` take a tuple of
immutable values, an exact associative binary operation and its identity.
`fold(lo, hi)` returns the ordered product on the half-open interval, or
the identity for an empty interval. `splice(lo, hi, items)` replaces that
interval with a tuple, including insertion or deletion. Indices refer to
the current sequence. Calls are sequential with valid bounds.

The operation must be pure, total and independent of object identity.
It can be noncommutative and need not have an inverse. Duplicates each
contribute once. Regrouping ordinary floating-point sums, replaying side
effects or returning mutable views would violate the contract. The cost
model assumes constant-size values and roughly uniform operation costs.

## A local decision with no lookahead

Keep pages of up to 64 items. Locate the first page by binary search on
cumulative lengths. Visit pages in sequence and join their answers in that
order. Scan pieces of length one or two. A whole longer page gets its
product saved on the first visit because it is already computed.

For a longer partial piece `[l,h)` in page coordinates, take the highest
differing bit of `l` and `h-1`. Round `h-1` down to a multiple of that bit's
place value to get split `p`. The common higher bits identify one binary
interval with a left and a right half. The two endpoints are on opposite
sides of its midpoint. The lowest set bit of `p` recovers the half-width,
so the split alone identifies the row within the page.

A row stores suffix products ending immediately before `p` and prefix
products starting at `p`, shortest first. Grow left by **prepending**
and right by **appending**. Join the requested suffix before the requested
prefix. These disjoint pieces reconstruct the original sequence in order.
No sorting, cancellation or removal of duplicates is involved.

Count one unit per input or summary read, product call or summary store.
For a piece of length n, direct work is 2n − 1. A covered lookup costs 3.
At a split without a row, keep the sum R of previous excess work 2n − 4.

* If R < n, scan and add 2n − 4 to R.
* Otherwise build both arms from the current piece. This takes the same
  n reads and n − 1 products as scanning, plus n stores. The new tips
  remain available locally. Discard the counter.
* For an indexed piece, read one summary per arm. If an arm is too short,
  use its old tip and extend it. Each additional cell costs one read,
  one product and one store. Join the two resulting tips.

For example, a 48-item scan leaves R = 92. A 47-item second visit at
that split qualifies even if its endpoints have moved. A single cold
partial visit never constructs a row.

## Bounds on the decision

No query makes more product calls than the flat fold. On a hit requiring
k new cells, k ≤ n − 2 because both arms already contain at least one
cell. Thus k + 1 ≤ n − 1. Bridging page answers accounts for exactly
the joins missing from the flat fold.

Over any prefix of calls, the counted data work is at most **1.5 times
flat work**. Each purchase adds n stores over scanning. Prior scans at
that split already cost at least n and this scan also costs at least n.
Together they cover twice the extra stores. Subsequent visits cost at
most 3 + 3(n − 2), below 1.5(2n − 1). Whole-page first visits add just
one store. These charges use disjoint groups of visits.

There is also a comparison with hindsight. Fix a nonempty stream of
eligible partial visits to one split before its page is replaced. The
comparator can scan everything or switch once at any visit j and extend
the same kind of row thereafter. Subtract the common 3 per visit. Let
R_j be rent before j and W_j the sum of the maximum left length and
maximum right length over the suffix beginning at j. Switching at j
costs R_j + B_j, where B_j = 3W_j − 4. The first indexed visit contributes
3n − 4 above the common 3, then each additional cell contributes 3.

The rule costs **less than twice the best such choice**.

* If it never buys, cumulative rent is below 3n − 4 at the last visit,
  since the prior rent was below n. Every suffix includes that visit.
* If it buys at t and j < t, prior rent R_t is below 3n − 4 for visit
  t − 1 by the same argument. Hence R_t < B_j and B_t ≤ B_j.
* For j > t, each earlier visit included in the suffix can increase
  its width by at most n − 2. Therefore B_t ≤ B_j + 1.5(R_j − R_t).
  Equal switch points have equal cost. The all-scan comparison follows
  from the 1.5 bound including the common 3.

The bounds concern data work. They exclude control flow, page navigation,
allocation and edits. The comparator uses the same splits and page
lifetimes. It cannot selectively skip extensions after switching.

## Maintenance and limits

Pack pages evenly, with at least 32 items unless there is only one page.
A splice repacks the two boundary fragments and replacement, absorbing
one neighbor if a small remainder needs it. Unaffected page objects keep
their local rows and counters even when their absolute positions change.
Removed pages release their rows. A page can retain at most one summary
per item per binary level plus its whole product, at most six times
the item count plus one. Split keys including counters take linear space.

For P pages and N items, construction is O(N + 1). A nonempty query
uses O(log(P + 1)) search work plus visited pages and the data work above,
assuming constant expected dictionary costs. This implementation rebuilds
the cumulative lengths on every nonempty edit. With page width L = 64,
inserting m and deleting d items costs O(P + m + (d + L) log L) including
discarded summaries. A flat list is preferable for frequent isolated
replacements, cheap operators or small queries. Large products such as
concatenated strings can make storing every prefix prohibitively costly.

The ingredients are familiar from ski rental, disjoint sparse tables,
blocked sequences, memoization and ordered monoid folds. The experiment
combines a local admission comparison with demand-driven arm extension
and page-local invalidation. No novelty claim is intended.

## Replay and evidence

Run `python3 -B experiment.py` and `python3 -B check.py` here with Python
3.10 or later. Each demonstration starts with 1,024 values. All three
methods receive identical calls. Every full reply and the final sequence
are compared. Whole saves complete page products but scans partial pieces.

| Trace | Queries / edits | Product calls flat / whole / online | Data units flat / whole / online |
|---|---:|---:|---:|
| Drawing transforms | 256 / 8 | 12,032 / 12,032 / 363 | 24,320 / 24,320 / 1,045 |
| Capped inventory | 128 / 16 | 96,464 / 11,666 / 5,504 | 193,056 / 23,491 / 12,168 |
| Word boundaries | 192 / 12 | 23,994 / 11,520 / 4,163 | 48,180 / 23,242 / 10,000 |
| One pass | 16 / 0 | 976 / 976 / 976 | 1,968 / 1,968 / 1,968 |
| Edit after admission | 128 / 64 | 5,952 / 5,952 / 5,952 | 12,032 / 12,032 / 16,000 |

Drawing composes local moves and quarter-turns across 256 distinct
selections while inserting at the front. Inventory composes shifts with
clipping at 0 and 40, preserving the entire stock response. Text counts
space-delimited words, correcting a joined boundary when both adjacent
characters belong to a word.

| Online maintenance | Page visits | Searches | Row probes / writes | Rows built | Slots written / discarded | Edit items packed / fragment copies | Cut entries rebuilt |
|---|---:|---:|---:|---:|---:|---:|---:|
| Drawing | 256 | 272 | 256 / 2 | 1 | 63 / 0 | 382 / 0 | 144 |
| Inventory | 1,628 | 160 | 1,623 / 106 | 30 | 1,032 / 63 | 1,088 / 1,056 | 272 |
| Text | 567 | 216 | 554 / 144 | 53 | 1,482 / 0 | 561 / 501 | 216 |
| One pass | 16 | 16 | 16 / 16 | 0 | 0 / 0 | 0 / 0 | 0 |
| Edit after admission | 128 | 256 | 128 / 128 | 64 | 3,968 / 3,968 | 4,096 / 4,032 | 1,088 |

Slots written are already in data units. Probes and writes count dictionary
operations, including rent and whole products. The program also prints
setup, callback categories, logical suffix shifts, pages created and
discarded, and released keys. These are logical counts, without allocation
capacity or interpreter costs. They do not establish elapsed-time gains.

The cold pass spends metadata on 16 counters with no savings. In the
last trace a 33-item scan gives exactly 62 credit, the next 62-item query
buys, then an edit destroys the row before reuse. Flat editing writes
only 64 replacement items. For such workloads leave partial indexing
off or use the flat implementation. The checks also compare 1,296 small
streams against every switch point, verify callback counts and preserve
entire duplicate-filled sequences through boundary edits.
