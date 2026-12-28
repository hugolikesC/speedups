# Stock and backorders at a parts counter

A shop needs the closing balance of each product bin. Each bin holds up to
96 packs and accepts up to 32 backorders. An order takes one pack or adds one
backorder. A receipt fills the oldest backorder first. The shop routes further
orders or receipts elsewhere once the corresponding limit is reached.

A state is the signed balance plus 32. State 0 means 32 backorders, state 32
means an empty bin with no backlog, and state 128 means 96 packs in stock.
Each event occupies one byte.

| Code | Meaning |
| --- | --- |
| 0 | Subtract one, stopping at state 0 |
| 1 | Add one, stopping at state 128 |
| 2 through 130 | Replace the balance with the reconciled state given by the code minus two |

A reconciliation accounts for both physical stock and open orders. For
example, start with two packs in state 34. Three orders leave one backorder.
An audit coded 32 records two backorders in state 30. Three receipts then
leave one pack, so the answer for this bin is 33.

## Synthetic month

`cases(seed)` supplies 120 independent bins over 20 trading days. Each starts
between 12 backorders and 72 packs in stock. Each day brings 7 to 13 orders.
Deliveries arrive on alternate days in runs of 16 to 24 individual scans,
with a random split of orders before and after the delivery. Each bin has a
one in sixteen chance of an evening reconciliation each day. Its recorded
balance can differ from the expected balance by up to two packs. A month
can have several counts or none.

## Closing a bin

`special` finds the last reconciliation by stripping trailing order and
receipt codes with `bytes.rstrip`. Its table row gives the same result for
every prior state. With no reconciliation, processing starts at the supplied
opening state.

For the remaining scans, count receipts in a block and infer the order count
from its length. No prefix can subtract more than all the orders or add more
than all the receipts. If both extremes fit, the net change is exact. A
one-direction block that exceeds a limit ends at that limit. Other uncertain
blocks use the transition table in sequence. Order matters at a limit. From
state 0 an order then a receipt ends at 1, while the reverse ends at 0.

The block length is the distance to the nearer limit plus 16, capped at the
remaining length. The extra 16 permits progress at either boundary and lets
mixed blocks cover more scans. The bounds check works for any positive block
length. This method assumes the stated event encoding and a request for final
balances only. It still has linear worst-case work. Stripping can copy a
prefix, and replay can read a block a second time. No data persists between
calls.

Run `python3 -B check.py` with Python 3.10 or later to compare against a
chronological replay for seeds 1 and 2, every single transition, empty and
repeated histories, consecutive counts, boundary cases and saved replies.
