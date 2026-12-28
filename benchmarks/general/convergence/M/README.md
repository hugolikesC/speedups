# Closing stock and backorders for product bins

A distributor wants the closing balance for each of 40 products. A bin holds
24 packs, and the distributor accepts backorders for up to six more. An order
uses available stock first. Demand beyond the backorder limit is declined.
A delivery fills backorders first and sends any surplus beyond shelf capacity
elsewhere. This leaves either stock or backorders outstanding, never both.

State `s` is six plus stock minus backorders, so it ranges from 0 to 30.
Codes 0, 1 and 2 request one, two and three packs respectively. Codes 3 and 4
deliver 12 and 24 packs. Every event adds its signed change and clips to the
state range. Even a double delivery leaves states 0 and 6 distinguishable.
For example, start at state 7 with one pack. The sequence `(2, 3, 0)` leaves
two backorders, then ten packs in stock, then nine. The answer is state 15.

Each synthetic history starts uniformly over the states and covers 26 weeks
of five working days. A normal morning shipment has an eight percent chance
of delay. After a delay both cartons arrive together the next working day.
The daily order count is uniform from six to ten. Orders for one, two and
three packs occur with probabilities of 60, 30 and 10 percent respectively.

## Computing just the closing balance

`special` recovers each change by adding the two endpoint outputs of its row
and subtracting 30. For a positive change the top endpoint stays at 30, and
for a negative change the bottom stays at zero.

Read each history backwards. The processed suffix maps any incoming state
`x` to `x + shift` clipped to an interval. Initially the shift is zero and the
interval is `[0, 30]`. While the interval has positive width its endpoints are
the highest shift seen so far and 30 plus the lowest, including zero.

To see why, prepend an event. Its clipping would restrict the shifted result
to the old shift through the old shift plus 30. That range already contains
the suffix interval, so the outer clipping absorbs this restriction. Add the
event's change to the shift. The possible translated inputs now range from
the new shift through the new shift plus 30. If even the smallest input
after translation reaches the old upper bound, every result is that bound.
Likewise, if the largest is at or below the old lower bound, every result is
the lower bound. In either case earlier events can be skipped. Otherwise
intersecting the ranges gives the updated extrema rule.

The method holds one change per event type and a constant number of integers
per active history. Balanced movements can require reading every event.
This rule requires clipped translations and computes only closing balances.
It does not recover lost orders or the path taken.

## Reproduction

Run `python3 -B check.py` with Python 3.10 or later. The check compares table
replay, separate stock and backorder accounting, and the specialist. It also
composes full suffix tables independently to count the events read before
all incoming states agree or the history runs out.

| Seed | All events | Events in suffixes |
| --- | --- | --- |
| 1 | 46,478 | 5,179 |
| 2 | 46,234 | 5,746 |

These counts omit the extra arithmetic and comparisons in the reverse scan.
A breadth-first search checks one shortest sequence for each of the 8,848
reachable state maps, from every initial state. Other tests cover every
sequence of up to four events, empty batches, boundary crossings, saved
replies and a 65,536-event history that retains information about its start.
