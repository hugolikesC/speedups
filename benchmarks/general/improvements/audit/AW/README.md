# A single budget decision can still scan a large order

The shrinking budget range gave the same full replies as direct scoring
and independent oracles on the checks below. Its main limit here is the
work required **before a row enters a bin**. A single supplier, three
offers and two relevant caps can force a number of intermediate states
proportional to demand. Only one ID appears in the replies.

## An order that leaves two units uncovered

For a positive integer t, set demand N = 12t + 3. Offer packs of sizes 4,
6 and N − 2 in that order. First let each price equal its pack size.
Ask for one supplier at cap N and one at N + 1. At demand 195 the sizes
are 4, 6 and 193. The two smaller sizes sum only to even quantities.
One large pack leaves two units to buy and two large packs overshoot.
Exactly 195 units are impossible. Buying 49 four-packs covers the order
for 196, so the replies are `((), (0,))`.

The classifier chooses the four-pack as its base. Its lower and upper
bounds straddle the first cap. The largest pack makes the guaranteed
number of prepaid four-packs zero. Each partial order of k six-packs for
k from 1 through 2t leaves a distinct positive remainder. Its fractional
completion costs exactly N, so the cutoff cannot reject it. A whole
four-pack completion always costs more than N.

This gives 2t successful additions to the state dictionary and one failed
extension of the six-pack run. The last offer then sees 2t + 1 starting
states. Only the empty purchase can afford that offer. It tries a second
copy and fails. In all, the two inner loops test **4t + 3 positive copy
counts** and the dictionary grows to 2t + 2 entries. The second loop also
copies 2t + 1 dictionary entries into a tuple. These counts follow from
the loop conditions for this order of offers.

The test repeats the construction with strictly different unit prices.
Set P = 4t + 1. Charge P per unit plus a premium of zero, one or two per
pack in menu order. The first cap becomes NP + 2t, the second (N + 1)P.
The first cap covers the premiums on all 2t six-packs or one large pack.
Buying an extra unit costs more than this allowance, and the four-packs
still attain the second cap. Both the reply and loop counts persist.

## A replacement rule

Let the cheapest unit price belong to a pack of size s. For another size
u, put g = gcd(s, u). Replacing s/g copies of that offer with u/g base
packs delivers the same quantity and cannot increase cost. Applying this
rule one offer at a time leaves an optimum with fewer than s/g copies of
each alternative. This argument allows overdelivery and requires
unlimited interchangeable packs with fixed prices.

`bounded_packs` in `audit.py` demonstrates the rule. For each offer, keep
the old remaining-demand states separate while trying positive counts
below its replacement limit. Keep the lowest price for each remainder,
and complete with base packs by rounding up. The example needs at most
one six-pack and three large packs in this enumeration. Early termination
at the current best bill leaves four copy trials, including failures.

| Demand | Copy trials derived for the submitted loop | Copy trials checked in the bounded search |
| --- | --- | --- |
| 15 | 7 | 4 |
| 51 | 19 | 4 |
| 195 | 67 | 4 |
| 771 | 259 | 4 |
| 3,075 | 1,027 | 4 |

These are counts for one classification in the stated order. The
demonstration also selects a base by exact fractions, computes three
greatest common divisors and copies two small state layers. The submitted
method already has a bound for a fixed menu. Here one offer grows with
demand. Combining the replacement limit with prepayment and the budget
cutoff could preserve their benefits on fixed menus. Large relatively
prime pack sizes can still leave many choices and many reachable
remainders. The counts give no elapsed-time prediction.

The same distinction matters for a directory that filters storage plans
by the cost of covering a requested capacity. Placing each plan in one
budget bin helps when many users want overlapping lists. The classifier
can still dominate if every plan needs an expensive search. The
replacement rule transfers to independent, interchangeable capacity
blocks. Tiered discounts and limits on the cheapest block require a new
argument.

## Verification

Run `audit.py` under Python 3.10 or later with the reviewed `trial.py` and
`improved.py` as its two arguments in that order. It compares the full
nested tuples, integer types and order with both the direct method and
the proposed implementation. Saved replies are checked after later jobs.

The independent scoring methods explore purchases in increasing bill
order, enumerate monotone paths and wrap words one at a time. The checks
include all ordered two- and three-offer menus with sizes 2 through 4
and prices 1 through 3 for demands 1 through 9. They also cover offer
permutations, currency rescaling, all four-row sequences over three
costs with four quota choices per cap, interleaved bins with uneven
quotas, small binary grids, five-word descriptions, repeated requests,
empty batches and large integers.

All 6,041 jobs agreed across 41,759 requests. The replacement search
also matched the independent minimum on 28,192 pack rows. These finite
checks support the implementation on the tested families. The exchange
argument supplies the general justification for the offer limit.
