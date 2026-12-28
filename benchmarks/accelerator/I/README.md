# Garden centre rain display

A weather board highlights eight outdoor furniture display rows with the
highest rain badges. Several rows can share the same sensors and cover.
Each position represents a separate row, even when its code repeats.

## What a row means

Bays A through P have numbers 0 through 15. A row code is four times the
bay number plus a cover number. The fields `A_open` and `A_roof` are integer
wetness readings from 0 to 100 on an exposed plate and a sheltered plate.
The field `A_awning` is 1 when the awning is deployed and 0 otherwise.
Other bays use the same suffixes. Supply the fields that the selected
rows will read, including any channel used after an awning changes.

| Cover number | Row | Estimated percentage |
| --- | --- | --- |
| 0 | Open | Exposed reading |
| 1 | Slatted canopy | Mean of the two readings |
| 2 | Fixed roof | Sheltered reading |
| 3 | Retractable awning | Sheltered when deployed, exposed otherwise |

`score` returns twice the estimate to keep half points exact. `post`
rounds it to a badge from 0 to 4 in steps of 25 percentage points, with
halfway values rounded up. Readings of 65 and 87 on two open rows both
give badge 3. The earlier row wins that tie. A reading of 88 earns badge 4.

`cases(seed)` supplies two synthetic streams of initial fields and frames.
Each frame replaces the named readings before evaluating its row codes.
`special(payload)` returns a tuple of ordered, zero-based position tuples.
It ranks by decreasing badge, then increasing position.

* In the ordinary stream a shower moves along a ring of sixteen bays,
  covering three neighbours at a time. Each frame has 192 rows and at
  most two field replacements. At least nine open rows share the highest
  badge, so eighth place is always tied.
* In the adverse stream kiosks replay whole weather snapshots along
  changing routes. Changing the order or number of rows invalidates
  the previous position ranking.

## Reusing a ranking

There are 64 possible row codes. The specialist stores their final badges
in a byte translation table. A changed bay needs three conversions because
the adjustable row shares a reading with one of the fixed rows. Over 32
ordinary frames that gives at most 48 initial conversions plus 186 later
ones. Direct evaluation calls `post` for all 6,144 positions.

When a ranking is needed, `bytes.translate` maps the row codes to badges. Searching
that byte string from left to right at each level, starting at 4 and stopping
after eight hits, gives the exact required order.

For an unchanged layout, let the previous last winner have badge b at
position p. For each code whose badge changed, consider the higher of
its old and new badges. Above b, any occurrence could matter. At b, only
an occurrence at or before p could matter. Below b, no occurrence could
matter. If no changed code passes this test, all old winners retain their
badges and every other position still follows them. The table is updated
even when the old answer survives.

A general evaluator can use the same test with the first position of each
distinct item and any ordered final scores. It must still update recorded
field dependencies when a branch changes, even if the badge stays the
same. The byte table requires a small code space. Comparing layouts,
checking affected codes and translating or searching rows can all take
linear passes. Frequent layout changes leave less work to reuse.

Run `python3 -B check.py` with Python 3.10 or newer. The checks compare every
answer with fresh scoring and sorting. They include a hand-worked example,
both sides of the final tie, all 625 simultaneous transitions of two badge
groups and layouts from eight through 2,048 positions.
