# Popular documents in a catalog archive

A digitized trade catalog archive keeps 32 frequently requested documents
ready for browsing. It ranks documents by activity over the last hour.
A preview adds one point. Opening a full scan adds five points instead.
Each quarter hour the oldest interval expires and a new one enters.
Ties favor the smaller accession ID.

## Synthetic day

The archive contains 32 collections of 128 consecutive IDs. The initial
scores include four prior intervals. Each browsing session opens one to
ten adjacent documents in a collection. A featured guide directs some
sessions to eight nearby starting positions. Other sessions start at
random valid positions throughout the archive. A fifth of visits select
the full scan in expectation.

Six two-hour periods change the featured collection and reading pattern.

| Period | Nominal sessions per quarter hour | Guided share |
|---|---:|---:|
| Opening | 8 | 20% |
| First release | 64 | 75% |
| General browsing | 24 | 25% |
| Second release | 80 | 70% |
| Featured reading | 40 | 55% |
| Closing | 12 | 15% |

Session counts vary by up to 25% around the nominal level. Each update
contains only IDs whose net score changed, with the new absolute score.
The initial display and two later refreshes request the current ranking
without changes. The resulting job has 4,096 documents and 51 requests.
The payload contains no session logs or ranking index.

## Manual ranking

`special(initial, k)` takes scores in ID order starting at ID zero.
Each `apply(batch)` accepts a tuple of `(ID, replacement score)` pairs
with distinct IDs. It returns the leading k IDs as a tuple after all
replacements, in descending score order and ascending ID order within ties.

For k below half the archive size, the scoreboard starts with two pages
of k candidates each. It freezes the score and ID of the last candidate
as a threshold. Each edited document
enters or leaves the set by comparison with that fixed pair. Changing the
boundary document itself does not move the threshold. Every candidate
still outranks every excluded document. As long as at least k remain,
sorting just the candidates suffices. The implementation first sorts
their IDs, then stably sorts by descending score.

When fewer than k remain, the scoreboard rebuilds from all current scores.
If enough scores are positive to fill two pages, only those IDs need
sorting. More than four pages of candidates trigger trimming to two and a
new threshold. An update wholly below the visible score cutoff can leave
the previous answer intact. For a batch or a display covering at least
half the archive, the implementation rebuilds directly.

Setup and rebuilds cost at most O(n log n). A batch of u replacements
without a rebuild costs O(u) expected for membership changes plus up to
O(c log c) to rank c candidates. State uses O(n) space. Broad turnover
can repeatedly exhaust the reserve. The method accepts ties, arbitrary
ID order and negative scores as well as the generated nonnegative data.

Run `python3 -B check.py` here with Python 3.10 or later. It compares
every reply with a stable full sort, interleaves separate scoreboards
and checks retained replies, ties, empty batches and score extremes.
