# Delivery exceptions across five dispatch days

A depot monitors 2,560 recurring delivery stops on 64 routes. Each stop
keeps its integer ID throughout the week. Its score is the number of minutes
between its estimated arrival and the end of the promised delivery window,
positive for a late arrival and negative for an early one. Closing uploads
substitute actual completion times. The dispatch board shows the 24 largest
scores, even if fewer than 24 stops are late.

## Traffic

The initial snapshot is the previous day's close. Each day has nine
requests. A full route plan and revised departure estimates arrive first.
Five daytime polls update the remaining stops on a few routes. One poll
carries no changes. Two closing uploads together cover every stop once.
Forecasts share a route delay, drift along the route and round to five
minutes. Final deviations are in whole minutes. The records are synthetic.

`cases(seed)` returns a dictionary with one case name mapped to a tuple of
initial scores, board width k and chronological batches. Each batch holds
pairs of stop ID and replacement score, with each ID appearing at most once.
Scores may be unchanged. The stop ID is the index in the initial tuple.

## Online board

Construct a board with `special(initial, k)`. Each `apply(batch)` commits the
whole batch, then returns an immutable tuple of k IDs in descending score
order. Smaller IDs come first on ties. An empty batch still requests the
complete board.

The first request and large updates rebuild the board. For a narrow board
the rebuild first collects stops at least 15 minutes late, a dispatch
escalation threshold. If there are at least k, those stops contain the
entire answer. Otherwise it sorts all stops. Both paths start in ID order
and use a stable descending score sort. The threshold never changes which
stops qualify for the final answer.

For a small update on a narrow board, save the old kth score and ID. Compare each edited
stop before and after the replacement with that fixed boundary. If at
least as many outsiders enter as incumbents fall below it, k or more
stops still meet the old boundary. The previous winners and the entrants
then contain all possible winners. Sort these IDs in ascending order before
the stable score sort. If too many incumbents leave, rebuild to find the
best untouched outsiders. With no winner changes or entrants, the old
tuple remains valid.

For example, suppose the last visible stop is ID 17 at 20 minutes. An
outsider at ID 9 rising to 20 qualifies at the old boundary. ID 30 rising
to 20 does not. If ID 17 drops to 18 in the same batch, the comparison
still uses 20 and ID 17.

## Costs and checks

Construction copies N scores. Rebuilding after M edits costs O(M + N +
C log(C + 1)) for C sorted candidates. A successful small update with P
entrants takes O(M) for the scan plus up to O((k + P) log(k + P + 1)) to
order candidates. Storage is O(N) per board, excluding past replies held
by callers. The rebuild heuristics use batches covering at least one eighth
of all stops or a board wider than one quarter of the population. These
choices can do unnecessary work on unchanged uploads. Frequent drops near
the cutoff or very few escalations can require repeated full sorts.

Run `python3 -B check.py` here with Python 3.10 or newer. The reference
sorts every ID after every batch. Checks also interleave two boards and
retain old replies through later updates and board destruction.
