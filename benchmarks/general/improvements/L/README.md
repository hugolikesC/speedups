# Compile short rules and checkpoint the running totals

A report adds contributions to a fixed set of groups at each integer position.
Think of resizing a panel with 128 small text cards and one long transcript.
Each small card fits in at most three lines. Turning the transcript into a
list of width thresholds could consume the entire indexing budget.

Compile the small cards anyway. At each new width recover their column
heights from the index and add the transcript height with one division.
The same split works for a utility bill with a few tariff breaks per account
and one meter charging in thousands of small blocks.

## Which rows to index

The joint snapshot index and the independent linked change buckets both
turn a rule into an initial total and changes at integer positions. This
implementation makes the admission decision separately for each row.
Rows excluded from the index contribute nothing to its initial totals.
Their original formulas supply the rest of each reply.

With N rows and Q requests, the event allowance per row is the smaller of
`max(2, Q // 3)` and `max(16, 131072 // N)`. This is a heuristic. Fewer than
six requests use memoized scans. Empty batches and empty row sets are
handled separately.

* Power switches on at the start and off at the end. An order price
  changes at each quantity break divided by the number of pieces per kit,
  rounded up. These rules each use two events.
* Cartons add one price at stock plus one and every pack size thereafter
  through the shelf limit. The number of events follows from the shortfall
  at the limit, so the allowance can be checked before enumeration.
* A card starts at its capped height. Put a equal to advance minus one
  and r equal to the line cap minus one. For each k from 1 to r, remove
  one line at inset plus one plus `a // k`. This is the first width at
  which k lines suffice. Equal quotients can remove several lines at once,
  using the quotient jumps from the linked bucket implementation.

For a card with more than the allowed number of individual line changes,
count distinct cuts first. Put s equal to the integer square root of a.
The quotients decrease strictly through denominator s because the real
difference between successive ratios through s exceeds one. If both r
and s exceed the allowance, reject the row immediately. Comparing a with
the square of the allowance plus one, `(allowance + 1) ** 2`, suffices.
Otherwise r exceeds s. The quotient at s + 1 is below the one at s
whenever s is positive. Indeed, if the former is s then a is at least
`s * (s + 1)`, so the latter is at least s + 1. From s + 1
onward each real decrease is less than one, so the integer quotients
visit every value through the last one. The exact count is therefore
`s + 1 + a // (s + 1) - a // r`. This also covers a equal to zero.
An excluded card emits no partial list.

## Recovering a reply

Sort the B admitted events by integer cut. The upper bound of a query x
in the cut list is exactly the number of changes through x. A checkpoint
after every S events stores the vector of G group totals there. For rank
i, start at checkpoint `i // S` and apply the next `i % S` events.
These two prefixes together contain each required change once. A checkpoint
can split a tie internally. The upper bound always includes the whole tie
or none of it, even when a query jumps backwards.

Without excluded rows, equal ranks share an immutable answer. With excluded
rows the memo key must be x itself. Two widths can have the same rank for
the small cards and require different heights for the transcript. Only the
batch length is needed in advance. All tables belong to one call.

The checkpoint spacing balances about BG/S copied slots against up to QS
replayed changes. Round the square root of BG/Q down and clamp it between
the ceiling of G/8 and G. The checkpoint vectors then use at most G + 8B
slots. For H excluded rows and D distinct memo keys, the checkpoint path
takes O(N + B log(B+1) + G + Q log(B+2) + D(G+H)) work with fixed cost
integer arithmetic and expected constant time memo access. This includes
sorting, replay, output construction and releasing the tables. Space
including answers is O(N + B + G + Q + DG). Wide integers increase
arithmetic, comparison and hashing costs.

## Small indexes and carton specialization

With no excluded rows, up to 65,536 vector slots and at most four events
per request, the implementation can freeze each event prefix directly.
Sorting by cut alone avoids ordering groups or prices inside ties. A short
coordinate span with many queries or dense ties instead gets a table of
references covering the integer gaps. Its length is bounded by half the
request count plus two. The outer entries handle queries beyond both ends.

For up to 32 depots the packed difference array from the independent
implementation gets the first attempt. Each depot uses a 32-bit field.
A conservative bound on the sum of all full shelf costs below 2³² and
nonnegative active costs prevent carries. Shared stock offsets and pack
sizes may allow division by a common stride. Rounding the relative request
and shelf limit up preserves every test for crossing a carton boundary.
A short table used by many requests is decoded once per coordinate.

The packed attempt limits both span and updates to the smaller of 32,768
and half the direct row visits. It pays for range discovery, any stride
conversion, a difference array, prefix sums and decoding. A rejected build
still pays for work up to rejection before the ordinary row split. The
sum bound may reject a batch the independent per-depot bound accepts.

## What the checks show

Run `python3 -B check.py` with the original module and the competitor
module as the two arguments. The checks compare all five implementations
on 768 jobs, including both visible seeds, with ordinary tuples and
one-pass requests. They also compare 5,812 card admission decisions with
enumerated cuts and recheck 210 saved replies. All checks agreed.

| Checked input | Work in the earlier methods | Work with the split index |
| --- | --- | --- |
| 128 short cards and one extreme card, 128 distinct widths | Both joint methods abandon setup and scan 16,512 rows | 256 sorted changes, 520 checkpoint slots, 154 replayed changes and 128 direct row visits |
| 512 power intervals, 128 groups, 256 distinct positions | Group tables make 32,768 searches. The linked buckets abandon setup and scan 131,072 rows | 1,024 sorted changes, 6,016 checkpoint slots, 256 searches and 2,676 replayed changes |

In the first case the original joint method discovers 4,129 changes before
falling back. The linked buckets admit 8,192 changes before giving up.
In the second case the returned vectors alone contain 32,768 slots.
The table reports checkpoint slots separately from these answers.

The supplied seeds exercise the small indexes. For power, cards and kits
combined, each seed uses 576 searches here and in the linked buckets.
The new implementation sorts 520 and 505 events against 490 and 486
distinct bucket keys respectively. Restocking uses the same 681 and 657
packed updates and 823 and 738 prefix additions as the packed rival.

Ties expose a loss. With 512 identical power intervals across 32 groups
and 512 requests, the compact domain test uses 96 vector slots. Moving
the common end far away leaves two distinct cuts but forces the flat
index to copy 32,800 slots. The linked buckets still copy only 96.
A stream repeating a single position can also favor a single memoized
scan. The work counts demonstrate a benefit for mixed rule costs and
wide vectors. They establish no general runtime advantage.
