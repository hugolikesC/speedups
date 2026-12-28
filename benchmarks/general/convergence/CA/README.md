# Product stock and backorders

A fulfillment bin holds up to 144 units. Orders beyond stock enter a
queue of at most 48 units. A receipt fills backorders before adding
stock. Excess demand or supply goes to another location and never
reenters this ledger. A product cannot have both stock and backorders.

The state is 48 plus the signed balance. State 0 means 48 units on
backorder, 48 means empty with no backlog, and 192 means a full bin.
Event codes 0 through 3 order 1, 2, 6 or 12 units respectively. Codes
4 through 7 receive those same quantities. Clip the state to 0 through
192 after each event. No single event resets every possible balance.

For example, begin at state 50 with two units in stock. An order for
six units moves the state to 44, representing four backorders. Receiving
twelve units moves it to 56, representing eight units in stock. The
answer is the final encoded state of each history in input order.

## Traffic

Each seed generates 60 independent products. Each product has eight to
ten cycles of alternating batches of receipts and sales, with three to
ten mixed transactions after each batch. A receipt batch covers 16 to
30 cartons of six, scanned individually or by carton. A sales batch
covers 96 to 190 units sold singly or in pairs. The scanning units and
the first type of batch can vary by product.

## Hand implementation

Each event adds a fixed signed quantity and clips. The implementation
recovers that quantity from the two table endpoints. To summarize a
suffix it tracks the function that adds a shift to an incoming state
and clips the result to a reachable interval. The empty suffix starts
with zero shift and the whole state interval.

Prepending an event adds its quantity to the shift. The reachable
interval tightens to the overlap with the shifted state range. If the
new range lies entirely at or above the upper endpoint, every earlier
state gives that endpoint. The lower endpoint works symmetrically.
Eight adjacent identical events can be combined because their changes
all point in the same direction.

The reverse scan stops on a fixed answer or after looking back roughly
twice the balance range. It can leave fewer than eight events for direct
replay. Any unexamined prefix runs forward through the table before the
suffix function is applied. This keeps the result exact even when orders
and receipts alternate without reaching a limit.

Worst-case work is linear in the number of events plus histories and
per-call setup is linear in the event alphabet size. No history index
is stored. The method requires clipped additions and only reports final
balances. It does not recover counts of redirected orders or receipts.

Run `python3 -B check.py` in this directory with Python 3.10 or later.
The checks compare chronological replay with both generated batches,
all single transitions, empty inputs, boundary runs and mixed histories.
