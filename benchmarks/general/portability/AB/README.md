# First scheduled manufacturing ticket by cell and service tier

A shift supervisor opens a board of work cells and turnaround commitments.
Each slot needs the first scheduled component ticket in that group. A
frame and an insert have separate tickets with the same order number and
promise. Consequently, an order appears in two cell groups. Supervisors
can also request the same group on more than one panel.

## Data and lookup

A row contains seven integers in this order.

1. Manufacturing order number
2. Component code, 1 for frame or 2 for insert
3. Positive work cell number
4. Batch quantity
5. Booking hour
6. Promised delivery hour
7. Planned start hour for this component

Hours share one origin. Turnaround is the positive difference between
promise and booking, measured in calendar hours. Tiers 1 through 6 have
inclusive upper limits of 4, 8, 24, 72, 168 and 720 hours. Tier 7 covers
longer commitments. The integer lookup key is ten times the cell number
plus the tier. A booking at hour 100 due at hour 108 in cell 3 belongs to
group 32, even if work starts at hour 107.

Each request returns the first zero-based row index with that key, or
−1 for an empty group. Results follow request order, retaining repeats.
The supplied schedule determines precedence, including ties. The lookup
does not allocate resources, consume tickets or change the schedule.

## Workloads

Each synthetic week has 384 orders and 768 tickets. Both components can
start independently. Rows are sorted by planned start, with ties in
order number and component order. The seed affects quantities, promises,
assignments, planned starts and panel ordering.

* Ordinary traffic combines four overlapping panels of four cells and
  four tiers each, for 64 requests. Cells 1 to 6 make frames and 7 to 12
  make inserts. A relief panel includes standby cell 13.
* A maintenance week closes cells 3, 6, 9 and 12 and accepts planned
  orders with lead times of 36 hours or more. The audit still covers all
  13 cells and seven tiers, giving 91 requests. Many empty groups force
  a per-request search to examine the full schedule.

## Baseline and checks

The baseline builds a dictionary during each call, retaining the earliest
position for each key. For N tickets, D distinct keys and Q requests, it
uses expected O(N + Q) work, O(D) temporary storage and O(Q) output.
Every ticket is classified even when a panel asks for only a few groups.

Run `python3 -B check.py` here with Python 3.10 or later. The check compares
both seeds against independent tier tests and sequential searches, including
boundary hours, missing keys, repeated group memberships and reordered requests.
