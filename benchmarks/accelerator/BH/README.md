# Book reprint planning board

A publisher compares proposals for the next press slot. Several desks
can nominate the same title under the same demand plan. The board keeps
each nomination in its submitted position. Proposals are independent
previews and draw no stock from one another.

## Rules

A proposal code is 20 times the plan number plus the title number.
There are 20 titles and eight plans, both numbered from zero. Each
field name ends in an underscore and the decimal title or plan number.
All 124 fields are present. A meeting applies every replacement before
ranking its nominations, including at the first meeting.

* For each title, `orders`, `stock`, `weekly` sales and `incoming` copies
  are integers from zero to one million. The delivery day `eta` ranges
  from zero to 365.
* A plan has a horizon of 1 to 90 `days` and a demand multiplier `lift`
  of 1 to 300 percent. A paused plan has `mode` 0 and scores zero.
  Mode 1 counts firm orders only. Mode 2 adds weekly sales times days
  times lift divided by 700, rounded up to whole copies.

Subtract stock and any delivery due on or before the horizon. The raw
score is the positive shortfall or zero. Round up to lots of 50 copies
and cap at the 32 lots that fit in the slot. Return the first eight
zero-based positions in decreasing lot count, breaking ties by earlier
position. For example, nominations needing 51 and 99 copies both need
two lots. The earlier one ranks first even if it requests fewer copies.

## Traffic

Ordinary meetings combine four overlapping lists. The desks review
their lists every one, two, four or seven meetings. Most order revisions
affect six front-list titles. Some meetings only change the nominations.
The adverse stream revises sales and orders across the entire catalogue,
replaces each plan's horizon and lift in a rolling forecast review and
draws a smaller shortlist with repeated nominations.

## Specialist

The specialist holds a grid of grades with one row per plan and one
column per title. Changing a title invalidates its column. Changing
a plan's effective horizon or forecast factor invalidates its row.
A firm-only plan ignores the lift. Pausing clears the row and reactivation
recomputes it. These are sufficient dependencies because each proposal
uses one title and one plan.

For each revised title, store the net orders before and after delivery
scaled by 700. Add weekly sales times the active forecast factor.
For a positive scaled gap g, the grade before capping is the ceiling of
g divided by 35,000. Indeed, a lot count m covers the rounded copy demand
exactly when 50 times m is at least the ceiling of g divided by 700.
This is equivalent to 35,000 times m being at least g. A nonpositive
gap gives zero. Early exits in the raw rule are safe because deliveries
cannot increase a shortfall.

The proposal codes and grades fit in bytes. A single translation
expands the grid into nomination order. Scanning grades from 32 down
and finding positions from left to right preserves ties and duplicates.
Only the winning positions are returned, as full integers.

The ordinary stream needs at most 1,120 grade calculations over at least
6,030 nominations. The first frame needs 140, up to 100 title edits
touch at most eight plans each, and nine plan edits touch at most
20 titles each. These bounds exclude setup, translation, scans and
output. The adverse stream can require up to 5,760 grade calculations
for at most 4,464 nominations because the grid includes absent options.

## Transfer and limits

A runtime with small integer keys and a bounded ordered output can use
the same translation and position search without knowing the scoring
formula. Reserve an unused byte for invalid entries, mark dependent keys
on edits, and resolve only distinct invalid keys present in the current
frame before translating again. This can avoid filling unused grid cells.
It requires tracking dependencies through branch changes. Large key
spaces need another representation, and many grade levels can make
repeated scans more expensive than a single selection pass.

Run `python3 -B check.py` to compare full results with fresh evaluation
and an independent rational calculation. Tests include same-grade ties,
paused plans, arrival dates, changed order, retained replies and winning
positions above 255.
