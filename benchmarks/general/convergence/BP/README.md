# Closing stock and backorders

A shop reconciles a separate event log for each product. Its signed
balance ranges from 72 units on backorder to 144 units on the shelf.
Incoming units fill backorders first. The shop declines demand beyond
the queue limit and transfers excess receipts out of local stock. These
excess units leave the calculation immediately. State 0 represents a
full backorder queue, 72 an even balance and 216 a full shelf.

Each event adds a quantity and clips the result to the allowed range.

| Codes in order | Event | Units in order |
|---|---|---|
| 0–5 | Customer order | −1, −2, −3, −4, −6, −12 |
| 6–7 | Return | +1, +2 |
| 8–11 | Delivery | +12, +24, +36, +48 |

For example, starting at state 2 means 70 backorders. An order for six
fills the two remaining places and leaves four units unaccepted. A
delivery of twelve then leaves 60 backorders, so the final state is 12.

## Inputs

`cases(seed)` returns one table and 96 independent histories. Opening
balances include both limits, their immediate neighbors, zero net stock
and 91 uniform draws from the full range. Logs contain 384–1,663
events each. Small orders are common. Activity differs across products,
with variable delivery sizes and occasional long gaps between deliveries.
No event forces every possible balance to the same state.

## Manual calculation

`special` derives each signed change from the first and last entries of
its table row. If even the largest changes could not span the balance
range, it replays the log in order. Otherwise it reads backward and
tracks the total, largest and smallest suffix sums, including zero
for the empty suffix.

Before the bounds meet, a suffix adds its total to the entering state,
then clips to the interval from the largest suffix sum to 216 plus the
smallest. Prepending an event gives a new total T. As the entering state
ranges from 0 to 216, the new endpoints are T and T + 216 clipped to
the old interval. If T reaches or exceeds the old upper bound, every
input produces that upper bound. If T + 216 reaches or falls below the
old lower bound, every input produces that lower bound. Either condition
determines the final state without reading earlier events.

This rule requires bounded additive changes and only the final balance.
It does not recover lost demand or intermediate balances. Alternating
orders and receipts can require a full scan. Setup visits each event
type once. Each history uses constant additional working space.

Run `python3 -B check.py` with Python 3.10 or later. It compares both
seeds against chronological table replay and checks all single
transitions, empty inputs, saturation, cancellation and saved answers.
