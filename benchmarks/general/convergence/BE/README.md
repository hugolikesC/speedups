# Product stock and backorders between inventory counts

A shop needs the closing balance of each product after a history of orders,
receipts, returns and inventory counts. Deliveries fill waiting orders first.
A positive balance means stock on the shelf. A negative balance means units
on backorder. The model treats units as interchangeable and allows partial
fulfillment.

## Records and traffic

Each history has an initial integer state and a byte string of events.
State 16 is an empty shelf with no waiting orders. Subtract 16 from the
state to get the balance, which ranges from −16 to 48. Unaccepted demand
beyond the waiting list is declined. Excess stock stays with the supplier.

| Event codes | Effect in code order |
|---|---|
| 0–4 | Request 1, 2, 3, 4 or 6 units |
| 5–6 | Return 1 or 2 units |
| 7–9 | Receive 6, 12 or 24 units |
| 10–74 | Replace the state with the event code minus 10 |

A replacement is an authoritative reconciliation of physical stock and
outstanding orders. Every prior state has the same successor for that event.
For example, starting with three units on hand, a request for six leaves
three units waiting. Receiving twelve then taking an order for two leaves
seven on hand. Initial state 19 and events 4, 8, 1 therefore give state 23.

The seeded generator produces 48 independent histories of three or four
quarters with 58–65 selling days each. Products have different reorder
thresholds and daily order volumes. Replenishment is subject to availability,
small orders are common and some days include a return. At quarter boundaries
a count corrects the balance by up to three units. Each count is followed
by at least 232 transactions before the next count or the end of the record.

## Manual evaluation

The result is one integer state per history in input order. The reference
follows every table transition chronologically. The specialist uses the
fact that each row is a constant or a translation clipped to the range
from zero to 64. The sum of a nonconstant row's endpoint values minus 64
recovers its signed change. This decoding happens once per call.

Read the events backward, accumulating the signed sum and its highest and
lowest values so far, both initially zero. Until the two bounds meet, the
suffix maps an incoming state to that state plus the sum, clipped between
the highest sum and 64 plus the lowest sum. Prepending a transaction shifts
the sum. Its clipping at zero can raise the lower bound, and its clipping
at 64 can lower the upper bound. If the new lower bound reaches or passes
the old upper bound, every starting state gives the old upper bound.
Crossing in the other direction gives the old lower bound.

A count supplies the input to the accumulated suffix immediately. Otherwise
the initial state supplies that input if the scan reaches the beginning.
The rule requires clipped changes or constant rows. It does not cover
whole-order rejection or separate reservations that can coexist with
available stock. Work is linear in the number of event types, histories
and bytes actually visited, which can include the entire stream. Apart
from results the solver stores one decoded change per event type.

Run `python3 -B check.py` in this directory with Python 3.10 or newer.
