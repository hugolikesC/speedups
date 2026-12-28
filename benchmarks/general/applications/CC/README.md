# Ranking transit gaps for dispatch

A dispatch board lists the 24 timing points with the largest gaps above
schedule. Headway is the interval between consecutive vehicles. The
score is forecast headway minus scheduled headway, in 15-second units.
Negative scores mean closer spacing than planned. The board still fills
all positions when fewer than 24 gaps exceed schedule. A tie goes to the
smaller permanent timing point ID.

## Synthetic feed

Each seed models 128 routes in both directions, with six timing points per
direction. IDs are positions in the initial tuple. The 1,536 scores use
scheduled headways from 5 to 15 minutes. At each reporting refresh, 12 to
28 directions submit replacement scores for all six points. Forecasts
usually drift by a shared adjustment and a small local correction. When
the forecast switches to a new pair of vehicles, the gap can change
abruptly. One of the 48 refreshes has no reports. Unreported forecasts
stay in effect.

## Manual ranking

Call `special(initial, k)` once, then pass each tuple of distinct ID and
score pairs to `apply(batch)`. Its reply is the ordered tuple of leading
IDs after the entire update. Empty batches return the current ranking.
No later batch is required.

A stable full sort initializes the board. For a small display the engine
keeps twice the display size as candidates, recording the worst retained
rank as a fixed cutoff. For n records, the ranking key is ID minus n
times score. A smaller key ranks first. One score unit outweighs every
possible ID difference.

Each replacement enters or leaves the candidate pool according to that
cutoff. Every excluded record ranks below every candidate. As long as
at least k remain, sorting the pool yields the exact leaders. With fewer
than k, the engine sorts all records again. Above three times k it keeps
the best twice k and tightens the cutoff. An update or display covering
at least half the records uses a full sort directly.

Setup takes O(n log n) time and O(n) space. For b updates and p candidates
afterward, the incremental path uses O(b) expected dictionary work and
O(p log p) sorting work if candidates change. Repeated demotions can
exhaust the reserve and force frequent full sorts. This policy assumes
fixed IDs and replacement scores. It does not expire forecasts on its own.

Run `python3 -B check.py` with Python 3.10 or later. The check compares each
reply with a fresh stable sort, including ties, empty batches, separate
instances, score extremes and retained results.
