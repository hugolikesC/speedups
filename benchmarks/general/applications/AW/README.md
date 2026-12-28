# Golf qualifying cut

A multi-course golf competition takes each entrant's best net round.
The published score is par minus net strokes, so a round two strokes
under par scores 2. The first 144 entrants qualify. This competition
breaks ties by the smaller registration ID, including at the cut.

## Scorecard feed

`cases(seed)` returns one job containing the initial score tuple, the
qualifying field size and a tuple of batches. IDs are zero-based positions
in the initial tuple. Each batch replaces the scores of distinct entrants.
An empty batch requests the current field.

The generator assigns 2,400–3,200 entrants a starting card each.
A player's simulated form stays fixed while individual rounds vary.
Across four reporting days, each entrant has a 32% chance per day of a
new card and a separate, mutually exclusive 1% chance of a correction
to a best card. A correction can bring a previous card back into first
place for that entrant. Only changes to the best score reach the feed.

Each day has twelve polls. Opening audits and delayed clubhouse uploads
occupy the first two. The third poll falls in a reporting gap. The next
seven accept individual submissions and the final two receive closing
uploads. New cards go to these three reporting periods with probabilities
40%, 10% and 50%. The feed contains no round histories or future hints.

## Manual ranking

`special(initial, k)` copies the scores and groups IDs by score in sets.
Each `apply(batch)` updates every affected set and removes empty groups.
If all changed players scored strictly below the old cut both before and
after their changes, the old ordered tuple remains valid. The changed
scores still matter if the cut falls later.

Otherwise the implementation visits distinct scores in descending order
and sorts IDs within each visited group, stopping after the group that
fills the field. This includes all ties at the cutoff before truncation.

```python
from workload import special

field = special((4, 2, 2, 2) + (0,) * 252, 3)
assert field.apply(()) == (0, 1, 2)
assert field.apply(((0, 1), (3, 3))) == (3, 1, 2)
```

Setup and retained storage are linear in the number of players. With
ordinary dictionary and set costs, processing a batch takes expected
linear work in its size before any refresh. A refresh sorts the distinct
scores and the members of the selected groups, then copies the first k
IDs. Nearly unique scores or one large tie can require sorting almost the
entire field. The ranking accepts arbitrary signed replacement scores
within the interface limits and has no access to individual cards.

Run `python3 -B check.py` here with Python 3.10 or later. Checks compare
every batch with a stable full sort for both seeds, interleaved histories,
empty polls, ties, extreme scores and full replacements. They also verify
retained replies after the ranking objects are discarded.
