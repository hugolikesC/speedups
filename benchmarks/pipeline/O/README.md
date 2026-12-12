# Reordering yarn by shade

A shop plans orders for eight yarn lines, each supplied separately in twelve
shades. A sale may change the stock of several colours. It changes the proposed
order only when a shade needs another whole carton. One extra carton can also
put a supplier's entire order over the minimum.

## Replenishment rules

Each line starts with three inputs for units per carton, unit cost in cents and
minimum spend in cents. Each shade has four more for units on hand, confirmed
inbound units, forecast demand through the end of the week and desired closing
buffer. The shop calculates

```text
closing = on hand + inbound - demand
cartons = ceil(max(0, buffer - closing) / units per carton)
```

The report gives each shade's proposed carton count. It also gives each
line's total cartons, subtotal in cents, number of shades with negative
closing stock before reordering, gap to the minimum in cents and order status.
A zero order has a zero gap and a null status. A positive order below the
minimum is on `hold`. At or above the minimum it is `ready`. Two final fields
total all proposed spending and the amount ready to order. All arithmetic
uses integers.

A plan assumes deliveries arrive by the cutoff. It cannot detect a stockout
earlier in the week. The shop does not substitute colours or add cartons just
to meet a minimum. Proposals never update stock automatically.

## Running the check

Use Python 3.10 or later with the standard library.

```sh
python3 -B check.py
```

`app.case(seed)` builds 408 inputs, 442 calculation nodes, 138 named report
fields and 112 frames using synthetic data. The first frame requests the
initial report. Later frames replace up to three inputs at once. They include
sales limited by available stock, forecast and price revisions, incoming
orders, receipts, unchanged recounts and quiet periods. A receipt moves units
from inbound to on hand, preserving their sum.

`app.direct(initial, names)` stores the current inputs, fixed line layout,
name ordering and JSON encoder. Each `apply(edits)` recalculates all 96
quantities and the totals in a loop, then returns the complete sorted report
as compact ASCII JSON pairs with a trailing newline. Even an empty edit
requires a complete report.

The check compares every byte with a full graph traversal. It independently
checks that the proposed supply covers the buffer and that one fewer carton
would fail whenever the order is positive. Extra cases exercise receipts,
zero closing stock and a minimum missed by one cent.

| Seed | Updates after initial report | Unchanged inputs | Unchanged reports | Changed fields summed over updates |
| --- | ---: | ---: | ---: | ---: |
| 1 | 111 | 7 | 73 | 173 |
| 2 | 111 | 7 | 71 | 213 |

In 66 and 64 updates respectively, inputs changed while the full report
stayed identical. These counts describe the generated workloads. They do
not measure runtime.
