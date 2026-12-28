# Rainfall display for garden centre visits

Three wall signs and a scrolling planner show how much rain to expect
during a visit to the outdoor showroom. A tile represents an arrival time
and a visit length. Two signs may show the same tile. Each refresh returns
every tile in the requested order, including duplicates.

## Reading a tile

The eight-hour trading day has 32 quarter-hour slots numbered from zero.
An item is `8 * start + length - 1`. Length is one to eight slots and the
visit must end by closing time. For each slot i the feed supplies three
integer fields.

| Field | Meaning |
| --- | --- |
| `chancei` | Probability of rain in percent from 0 to 100 |
| `locali` | Local depth if it rains, in hundredths of a millimetre, or −1 if missing |
| `regionali` | Regional depth if it rains, in the same units |

The suffix i is the decimal slot number, as in `chance7`. Available depths
range from 0 to 1,000. At zero probability neither depth is needed.
Otherwise use the local value when available, including zero, and fall
back to the regional value when missing.

Multiply each probability by the selected depth and sum over the visit.
The score is expected rainfall in ten-thousandths of a millimetre. Divide
by 1,000 and round half up for the display in tenths. Round only once.
For example, two slots contributing 0.03 and 0.04 mm yield a display
value of 1, meaning 0.1 mm.

## Updates

Both synthetic feeds have 32 frames. The ordinary feed has one rain band,
occasional full revisions and corrections covering one to three slots.
Some refreshes only change the planner view. The adverse feed has multiple
moving bands, frequent local data gaps and a full forecast revision on
each of the 31 subsequent refreshes. Each frame replaces only fields
that changed.

## Sharing work

The specialist applies every replacement before consulting the forecast.
It evaluates all 32 slot contributions on the first frame and on frames
with changes. Prefix sums give an exact visit total by subtraction. A
256-entry table stores rounded answers on demand.

If a slot i changes its contribution, the earliest visit that can include
it starts at i − 7 and the latest starts at i. Clearing all start rows
from seven slots before the first changed contribution through the last
changed contribution therefore covers every possibly affected tile.
Overlapping windows share their slot calculations even on a completely
new forecast. Changes to unused sources remain in the feed for later
branch changes.

A general runtime could expose a sum over intervals of a shared pure
function. Track reads per slot, refresh the read set whenever the branch
changes and propagate only changed contributions to the interval layer.
For example, switching from a regional forecast to an equal local value
changes future dependencies while preserving every current total.

The fixed scan can waste work on sparse views. Two changes far apart
also clear many unaffected entries. The approach needs an additive
quantity and a known bound on visit length for this invalidation rule.

Run `python3 -B check.py` to compare with fresh evaluations on seeds 1
and 2, a hand calculation and all 228 valid windows. The printed slot
counts exclude updating the feed, maintaining the tables and emitting
the replies.
