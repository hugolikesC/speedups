# Ranking supermarket refills from sales counters

A handheld display shows the eight shelf tickets that need the most
six-unit cases. A change to one family’s sales counter can affect over a
hundred tickets. The display ranks case counts in descending order and
breaks ties by earlier position on the current board. It always returns
eight zero-based positions, including zero-case tickets if needed.
Identical tickets at different positions remain separate candidates.

## Inputs and rules

Each family has a nonnegative decimal ID and three fields. For family 7,
`sold_7` and `plan_7` are actual and expected unit sales in the same
rolling window. Both are nonnegative. `lines_7` is the positive number of
active product lines used in the forecast, independent of which tickets
are visible. Apply all replacements in a frame before ranking.

A ticket encodes the family above the low twelve bits. Bits 6 through 11
give the target and bits 0 through 5 give the observed shelf count, both
in units from 0 to 63. The base shortage is target minus observed count.
Sales at or below plan add nothing. Above plan, divide excess sales by the
active line count, round up and cap the allowance at twelve units. Only
this branch reads the line count. Add the allowance to the base shortage
to get the signed score. A positive score rounds up to whole cases and
any other score gives zero. For example, a shortage of five plus two
extra units calls for two cases.

The ordinary stream keeps a 256-ticket board with 128 tickets in one
busy family. Most changes update a single family’s counters. Occasional
recounts replace a few observations. In the adverse stream a mobile team
sees changing subsets in a fresh order, with more counters updated at
once. Both use the same ranking rules.

## Specialist

On a new board, one pass retains the first eight positions in each case
count from zero through thirteen. Later positions tied in the same bin
already have eight competitors ahead of them. An unchanged board with
unchanged allowances reuses the last answer. The first allowance change
on a repeated board builds an index inside the call.

For a board of length n, write the base shortage plus five as 6q + r
with 0 ≤ r < 6. Write the allowance as 6a + b in the same way. Before
clamping at zero, the case count is

    q + a + (1 if r + b >= 6 else 0)

All positions in one family with the same remainder r therefore move
together. Sort them by the integer key `position - n * q`. The smallest
keys rank first, since a one-case difference outweighs every possible
position difference. Keeping the best eight keys per remainder leaves at
most 48 candidates per family. Any discarded candidate that becomes
positive still has at least eight positive positions ahead of it. A base
shortage of −12 or less can never become positive, so the index omits it.

For each encountered b, shift the keys crossing the rounding boundary by
one case and save the best eight for that family. Subtract `a * n` from
each retained key to apply the uniform shift. A negative final key means
a positive case count. Sorting these keys across families gives the
winners, and taking the remainder modulo n recovers each position. If
fewer than eight keys qualify, fill from the earliest unselected positions.
This last step handles the tie among all nonpositive shortages, including
tickets omitted from the index.

Each changed family updates its own list. If neither its old nor its new
best key reaches the previous eighth-place cutoff, the change cannot
affect the winners. The updated list is still saved in case another
family later falls below it. A global selection sorts at most eight keys
per family. Building the index visits every ticket. Comparing equal
boards can also scan the entire tuple. A changed board discards the
index, and a brief period of reuse can leave its setup cost unpaid.

## Transfer and checks

A runtime could offer this rule for a declared sum of a fixed item value
and a shared group adjustment, followed by integer rounding and a zero
floor. For example, a dispatch queue could rank overdue pickups in
five-minute bands after updating each depot’s delay. The runtime needs
the rounding rule and the grouping guarantee. An arbitrary callback or a
cap that ties several high scores would require a separate proof.

Run `python3 -B check.py` with Python 3.10 or newer. The checks compare
complete rankings with fresh scoring and sorting on both streams for
seeds 1 and 2. They also cover a hand-calculated example, every pair of
allowances on three boards, conditional reads, changing board lengths,
and a family that improves below the cutoff before entering the winners.
