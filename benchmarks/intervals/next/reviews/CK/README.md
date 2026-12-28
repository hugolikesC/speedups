# Audit of editable stock ledgers and repeated demand

Run `python3 -B audit.py /path/to/interval.py /path/to/candidate.py` with
Python 3.10 or later. Both paths must point to reviewed, trusted modules.
The script compares each engine independently with a mathematical oracle.
An exception or a mismatch causes a nonzero exit.

## Ledger model

Each entry changes stock by a signed quantity. Every seventh absolute
slot incurs a two-unit dispatch. The phased ledger also subtracts demand
given by the current phase. Phases 7 through 11 count down to 6. Within
0 through 6, the entry advances the phase by its stride modulo seven.
A repeated entry always retains its original slot.

The summary records the length, net change, sum of closing balances from
zero, and first and last movements with their slots and incoming phases.
Joining two segments adds the left net change once per entry on the right.
Order matters. Both items and summaries are immutable, unhashable objects
that reject comparisons and truth tests.

The oracle weights movement j by the number of closing balances it affects,
including its own. For a run it handles startup individually and sums the
weights for each recurring phase as an arithmetic progression. This checks
counts through 2⁶³ − 1 without constructing a long trace or using cached
cycle products.

## Coverage

* The ordinary stream crosses the same range boundary from both directions.
  It repairs a report with clipped ends after changes inside and just
  outside those ends, rewrites positions twice, and rotates through more
  than 256 item indices.
* The adverse stream enters one cycle from different phases and startup
  paths. Counts cross multiples of 16 and 256 tours. Nearby counts exercise
  reuse of the high digits. A neighboring edit, a direct rewrite and a
  clear test which products remain valid.

Each engine received 196 queries, 779 repetitions, 28 replacements and
three clears. Both agreed with the oracle on these streams. The audit
also rechecked all 1,950 saved replies across both engines after releasing
the instances. It checks exact types, order and the supplied identity for
empty results.

The streams do not reach the 2,048-entry range cache rollover or exhaust
possible transition graphs. A walk that ends before reaching a known
cycle anchor can still require one transition per visit.
