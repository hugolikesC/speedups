# Which archive volumes need the most rescanning?

A digitization desk tracks the number of pages awaiting a rescan in each
bound catalogue. At each refresh it displays the twelve volumes with the
largest backlogs. Smaller volume IDs come first on ties. If volumes 2, 5
and 8 tie for the last two places, 2 and 5 appear.

## Workload

`cases(seed)` returns one job containing initial scores, the display size
and 48 batches for 3,600 synthetic volumes. Most volumes have no outstanding
pages. A few have longer runs of bad scans after a feeder problem. Those
volumes receive additional follow-up checks throughout the shift.

The first refresh opens the queue. Later refreshes report zero to three
distinct IDs. A repair reduces the backlog and a new finding increases it.
Each pair gives the volume ID and its replacement count. Even an empty
batch requests a complete answer.

## Maintaining the display

`special(initial, k)` creates an independent queue. Its `apply(batch)` method
applies all replacements before returning a tuple of IDs. The initial copy
and all indexing happen inside the queue. The first call groups volumes by
their updated scores, keeping the score levels sorted and the IDs at each
level in ascending order.

The queue reserves a place for zero between positive and negative scores.
It builds the list of zero-score IDs from the current counts only if the
display reaches that level. This also handles signed scores beyond the
nonnegative counts in the example.

Small batches move IDs between lists using binary search. If every edit
stays strictly behind the previous last place under both the old and new
scores, the same ordered tuple remains valid. Otherwise the queue reads
groups from highest score down until it has all `k` IDs.

Grouping scans the scores and sorts the distinct levels. Binary search
finds positions, but list insertions and removals can still move many
entries. A batch touching at least a quarter of the archive triggers a
rebuild. This cutoff is a heuristic. The first request reaching zero can
require another scan, and a large display can require copying many IDs.

Run `python3 -B check.py` with Python 3.10 or later. The checks compare
every batch with a stable full sort, interleave two queues and revisit
earlier answers. They cover both seeds, ties, empty batches, signed score
limits, bulk changes and displays spanning the entire archive.
