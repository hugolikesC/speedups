# Planning a die-cutting order

A press cuts several identical pieces from a sheet in one cycle. A planner
wants to know how many sheets to issue for each order in its assigned time
window. The final sheet can leave spare pieces.

`cases(seed)` supplies two jobs. Each is a tuple of rows and an empty request
tuple. Rows have eleven integer fields in the following order.

| Position | Meaning |
| --- | --- |
| 0 | Order state, 0 queued, 1 released for setup, 2 running, 3 on hold |
| 1, 2 | Target pieces and pieces already accepted, from zero through the target |
| 3 | Whole sheets available for this order |
| 4, 5 | Pieces per sheet and seconds per cycle, both positive |
| 6, 7 | Setup seconds and assigned window in seconds |
| 8, 9, 10 | Order number, press number and days until due |

Quantities and times are nonnegative. The last three fields identify and
prioritize work on the board. They do not affect what fits in a given window.

`compute(row)` returns a tuple giving sheets used, pieces credited to this
order, spare pieces and booked seconds. Queued and held orders return four
zeros. A released order needs setup once. A running order has already paid
that cost. Run whole cycles until the target is met or time or stock runs
out. If no sheet fits, book no setup. For example, with 17 pieces remaining,
five sheets available, six pieces per sheet, a 60-second setup and 20-second
cycles, a 120-second window gives `(3, 17, 1, 120)`.

The ordinary board has 24 presses with 18 orders each. One order per press
has a window. The adverse job considers every order separately as a candidate
for a window, assuming holds can be cleared. These are alternative proposals.
Adding their durations would double-count press availability. Each seed
varies order progress, stock, yields, cycle times, setup and windows.

`special(rows, requests)` initializes idle plans and fills productive entries
using integer division. It returns all answers in row order, including
duplicates. Each row is independent. The model assumes fixed yields, no
partial cycles, and stock dedicated to that order. It does not assign
windows, resolve material conflicts or sequence jobs.

Run `python3 -B check.py` with Python 3.10 or newer. It compares both paths
with a sheet-by-sheet simulation for seeds 1 and 2 and exercises setup
boundaries, spare pieces, missing stock and completed orders.
