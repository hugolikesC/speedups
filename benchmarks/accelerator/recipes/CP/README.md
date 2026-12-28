# Public library work orders by projected lateness

A supervisor needs the twelve most urgent work orders across twenty library
service desks. Orders cover printing shelf labels, staging books for holds
and preparing equipment kits for room bookings. Each forecast asks when
an order could finish if it went next at its desk. Selecting an order does
not reserve staff or equipment.

## Inputs and display

The setup contains the display size, desks and orders. Positions are
zero-based IDs. Each desk records staff on duty, returns awaiting check-in,
labels already queued, hold books already queued and room kits already
queued, in that order. Each frame replaces individual counts using
`(desk, column, value)` triples. All changes take effect together. Each
desk and column pair occurs at most once per frame.

An order is `(desk, service, units, due)`. Deadlines and finish times are
minutes from a common planning origin. The fixed estimates are as follows.

| Service | Work unit | Processing time |
| --- | --- | --- |
| 0 | Shelf labels | Two minutes per sheet of up to twelve labels |
| 1 | Hold books | Two minutes per book |
| 2 | Room kits | Five minutes per kit |

Each staff member checks in one return per minute. Crew availability
rounds up to whole minutes. The three service queues progress in parallel
with returns. A new order starts when both its queue and the crew are
free, then needs the processing time above for its own units.

The urgency band is the ceiling of `(finish - due) / 10`. Higher bands
come first, with smaller order IDs breaking ties. Each frame returns
`(order ID, finish minute, band)` for every displayed order. For example,
a hold due at minute 5 stays in band 1 when its finish moves from minute 7
to minute 8. The display must still show the new minute.

Staff counts and order quantities are positive. Backlogs and deadlines
are nonnegative. All counts and graph calculations fit signed 64-bit
integers. The display size ranges from one to the number of orders.

## From desk changes to ranked orders

The direct path calculates all waits and scores afresh and selects the
leaders with `heapq.nlargest`. The integrated path uses `engine.graph()`
to share each crew calculation across three start times. It groups orders
by service line once. Only a changed start time can alter that line's
scores. Only changed bands go to `engine.rank(initial, k)`. Finish minutes
always use the latest graph outputs.

Local revisions change one or two counts at a desk. An equipment delay
may absorb the entire change in crew availability. Turnover revisions
import alternative forecasts for every desk, so many lines can change
together. Graph setup, comparing all start times, maintaining the groups
and sending large ranking updates can outweigh the work saved.
