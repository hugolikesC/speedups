# Billing credits

`workload.cases(seed)["billing-credits"]` returns `(spec, requests)` for a
synthetic service with three plans. Each request is an independent account
history starting with the current day already paid. Charges are integer cents.

A plan has a daily credit allowance, a daily fee and a price per excess unit.
The first plan starts at state zero. Each plan occupies `8 * (allowance + 1)`
consecutive states. Within its block the state offset is
`8 * remaining_credits + slot`, where slots 0 through 7 divide a day into
three-hour intervals.

- Events 0, 1 and 2 consume that many units in one slot. Credits cover
  demand first. After slot 7 the service bills the current plan's next daily
  fee, restores its full allowance and enters slot 0.
- Events 3, 4 and 5 immediately select the first, second and third plan
  respectively. They preserve the slot, cap the current balance at the new
  allowance and charge the new daily fee minus the old one. A downgrade can
  give a refund. An upgrade cannot restore discarded credits.

The two tables in `spec` give the next state and charge indexed by current
state and event. A request is `(start, ((event, count), ...))`. Each count
repeats its event in order. Empty runs and zero counts have no effect.
`workload.special(spec).apply(request)` returns the final state and net charge.
The generator varies tariffs and alternates plan selections with sustained
demand and brief changes in load.

## Example

With plans `((1, 10, 5), (3, 16, 4), (5, 20, 3))` in allowance, fee, price
order, state 95 has five credits in the last slot of the third plan.
Request `(95, ((3, 2), (5, 1), (2, 9)))` returns `(88, 76)`. Selecting the
first plan twice then restoring the third leaves one credit and no net fee
change. The last slot costs 3 in overage plus 20 for renewal. The next
eight slots cost 33 in overage plus 20 for renewal, leaving five credits
at slot 0.

## Specialist

The engine reads the full-balance state and fee from each plan's final idle
slot and the excess price from a one-unit slot with zero credits. It stores
the cost through the first renewal for each state and demand, plus the
eight possible daily prefixes and full-day cost shared within a plan and
demand. A run contained before renewal deducts credits directly. Longer
runs pay through renewal, then use the quotient and remainder of the
remaining slots divided by eight. Each complete day returns to the same
full-balance state. Any positive number of identical plan selections needs
one transition.

With the fixed event set and eight slots per day, setup takes O(S) time and
space for S states. A request of R runs takes O(R) arithmetic operations and
constant extra space apart from integer sizes. Counts through `2**63 - 1`
are supported. The shortcut relies on this state layout, linear excess
charges, complete daily refills and free repeated selections.

From this directory run `python3 -B check.py` with Python 3.10 or later.
The checks replay both generated samples step by step and use independent
cycle detection for very large test counts.
