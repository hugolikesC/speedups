# Daily stock review for a book publisher

A print production desk reviews the 48 titles furthest below their target
stock levels. Each score is the target reserve minus copies on hand.
A sale raises the score and a delivery lowers it. Negative scores indicate
surplus stock. The report flags titles for review even when a reprint is
already scheduled.

## Workload

Each seed generates 3,200 to 4,000 titles and six weeks of closing balances.
Initial scores range from −45 to 5 copies. About a tenth of the catalog
forms a popular subset. On each working day the warehouse records 400 to
749 sales transactions, drawing 40 percent from that subset and the rest
from the whole catalog. Most sales move one copy.

A title starting at or below reserve has an open print job. After a sale
that leaves a title at or below reserve, a new job is scheduled if none is
pending. New jobs arrive in five to ten working days in lots of 50, 100
or 150 copies. The generator combines all activity for a title into one
replacement score per day. Sundays have no updates and still require a
report. The schedule and sales records are private to the generator.

## Online ranking

Call `special(initial, k)` once and pass each batch to `apply(batch)`.
A batch contains distinct pairs of title ID and replacement score, with
each ID appearing at most once. IDs start at zero. The answer is a tuple
of the first k IDs by descending score, with smaller IDs first on ties.

For example, scores `(7, 4, 7, 1)` give `(0, 2)` for two places. Replacing
title 1's score with 7 changes the answer to `(0, 1)`. An empty batch
preserves that order.

The first report ranks the full catalog after the first batch. The desk
keeps the leading 2k IDs, or all IDs if fewer, and a bound on the best
possible omitted rank. Rank comparisons use the pair of score and negated
ID. Later batches admit every changed title that reaches the bound. A
demoted title can stay in the set until trimming.

The implementation sorts candidate IDs numerically, then stably sorts
them by descending score. If the kth candidate reaches the bound, every
omitted title ranks below it. Otherwise the desk ranks the full catalog
again unless all titles are already present. When the set exceeds 3k
entries, it keeps the best 2k and takes the higher of the old bound and
the new cutoff. This covers both earlier omissions and newly removed IDs.

Storage is linear in catalog size. For m replacements and c candidates,
a normal update costs O(m + c log c) with expected constant-time set
operations. A full ranking costs O(n log n) for n titles. Large demotions
can force repeated full rankings. A large k also limits the benefit of
maintaining a separate candidate set.

Run `python3 -B check.py` here with CPython 3.10 or later. It compares
every reply with a stable full sort, including ties, empty batches, large
changes, interleaved instances and answers saved across later updates.
