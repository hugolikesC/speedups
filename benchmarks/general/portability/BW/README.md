# Rental inventory pickup pages

A depot exports one status line for every equipment type before the pickup
cutoff. Staff need to see how many reservations rely on returns and
preparation, and whether any units can still be offered to walk-in renters.
The export retains lines with no bookings or no stock.

Each row has nine nonnegative integers in this order.

| Position | Meaning |
|---|---|
| 0 | Depot number |
| 1 | Product code |
| 2 | Total units owned |
| 3 | Units out on rent |
| 4 | Units unavailable for repair |
| 5 | Returned units awaiting preparation |
| 6 | Units out on rent expected back in time for preparation |
| 7 | Units staff can prepare for this product before the cutoff |
| 8 | Units reserved for pickup |

The three groups at positions 3 through 5 are disjoint and fit within total
stock. Expected returns are a subset of rentals. Each unit needs one
preparation slot. Repair units remain unavailable. Each product has its own
allocated slots. Counts may reflect delays or damage after booking.

`compute(row)` returns a tuple of six integers in order. They give the depot,
product, units ready on the shelf before pickup, uncommitted shelf units,
booked units dependent on preparation, and units still short. Existing
stock on the shelf covers bookings first. The remaining demand can use
the preparation queue and timely returns up to the allocated capacity.
Only spare shelf stock is offered for new rentals.

For example, `(4, 1005, 12, 6, 1, 2, 2, 3, 8)` gives
`(4, 1005, 3, 0, 3, 2)`. Three units are ready. Four more could pass
through preparation, but the depot has only three slots. Two of the
eight booked units remain uncovered.

`cases(seed)` gives an ordinary weekday and an adverse weekend changeover
for the same synthetic fleet. Each snapshot contains ten depot pages of
36 products in catalog order. The weekend has heavier rental activity
and tighter preparation capacity. Both exports process every line with
empty requests. They make no predictions about actual return times and
do not move stock between depots.

`special(rows, requests)` is a direct single-pass baseline. It unpacks
each row, computes the allocation and builds the complete ordered tuple.
Work and output storage grow linearly with the number of rows. There is
no index or retained state between calls.

Run `python3 -B check.py` in this directory with Python 3.10 or later.
The checks compare both exports against a unit-by-unit allocation on
seeds 1 and 2, small stock combinations, reordered pages and duplicates.
