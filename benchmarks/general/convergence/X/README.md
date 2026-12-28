# Product stock and backorders

A shop reconstructs the closing balance of each product from a starting
balance and a chronological transaction log. Its bin holds 96 units and
it accepts up to 24 units on backorder. Incoming stock fills backorders
first. Surplus stock goes elsewhere. An order uses available stock and
then open backorder capacity. The shop declines any remaining quantity.

The state is net stock plus 24. State 0 means 24 units owed, 24 means
neither stock nor debt, and 120 means a full bin. Each event adds its
signed quantity and clips the state to the inclusive range 0 through 120.
The only requested result is the final state for each log in input order.
The model does not retain lost sales, overflow totals or individual orders.

| Event code | Transaction |
|---|---|
| 0 through 3 | Order for 1 through 4 units respectively |
| 4 | Return of one saleable unit |
| 5 through 7 | Delivery of 12, 24 or 36 units respectively |

Starting at state 27, an order for four units leaves one on backorder.
A delivery of 12 then leaves 11 in stock, so the answer is 35.
No single event forces a common state. Five successive deliveries of
24 units fill the bin from any start.

## Synthetic logs

Each seed generates 16 independent products. Each starts uniformly over
the 121 states and undergoes 312 two-day cycles. A delivery opens each
cycle, with probabilities 10%, 80% and 10% for one, two and three cartons.
Each day brings six to ten orders, uniformly distributed in count.
Order quantities from one to four have probabilities 60%, 30%, 8% and
2%. Each day ends with a 10% chance of a return. Deliveries follow a
standing schedule independent of the balance.

## Specialist

For this table the signed shift equals the sum of the first and last
entries in an event row minus 120. The specialist derives the shifts
on each call. It reads each log backward and tracks the cumulative
shift, its peak and its trough, including the initial zero.

The processed suffix maps an incoming state to that state plus the
cumulative shift, clipped between the peak and 120 plus the trough.
Initially this is the identity. Prepending an event adds its shift.
The old output bounds already lie inside the shifted range of valid
inputs, so clipping at the prepended event cannot alter the result of
clipping to the old bounds. Restricting the new input to valid states
can raise the lower bound or lower the upper bound.

If the cumulative shift reaches the old upper bound, every earlier
state produces that upper bound. If the shift plus 120 reaches or
falls below the old lower bound, every earlier state produces the lower
bound. In either case the specialist can stop. Otherwise it updates
the extrema and continues, using the initial state if it reaches the
beginning.

Setup and extra storage scale with the number of event types. Each log
needs constant working space and work linear in the suffix inspected.
Balanced orders and returns may require the whole log, with more arithmetic
per event than a forward table lookup. The proof depends on clipped
additive transitions and does not cover arbitrary state tables.

Run `python3 -B check.py` here to compare against chronological replay.
