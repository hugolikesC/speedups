# Warehouse transfer status pages

A shift supervisor exports one line per transfer for a network of eight warehouses. A transfer covers one item measured in whole units. The export shows the route, the most urgent outstanding action and lateness against the promised closing day. Every transfer appears, including cancelled and closed records. The print layout takes 24 consecutive lines per page.

## Input and output

`cases(seed)` returns ordinary and adverse manifests in that order. Each pair contains a tuple of rows and an empty request tuple. Generated manifests contain 12 to 15 complete pages sorted by destination, promised day and transfer reference. The export preserves the supplied order.

The twelve fields of a row, from left to right, are

1. Transfer reference, source warehouse and destination warehouse.
2. Ordered, picked, shipped, received and damaged units.
3. Promised closing day, report day, actual closing day and cancellation flag.

All fields are plain nonnegative integers below 2³⁰. References, warehouse codes, ordered units, promised day and report day are positive. Endpoints differ. Quantities are cumulative and decrease or stay equal from ordered through damaged. Received stock includes damaged units. Closing day is zero for open transfers and otherwise at most the report day. Cancellation is 0 or 1 and requires zero shipped units and no closing day.

`compute(row)` returns six integers in order. They are the reference, source, destination, status code, affected units and days late. Lateness is the positive part of closing day minus promised day, using report day while open. Cancelled transfers have zero lateness.

| Code | Status | Affected units |
|---|---|---|
| 0 | Cancelled | Zero |
| 6 | Complete | Zero |
| 7 | Closed short | Ordered minus usable receipts |
| 4 | Inspect | Damaged receipts |
| 3 | Receive | Shipped minus received |
| 2 | Dispatch | Picked minus shipped |
| 1 | Pick | Ordered minus picked |
| 5 | Sign off | Zero |

A closed transfer is complete exactly when all ordered units arrived usable. For open transfers take the first positive quantity in the order inspect, receive, dispatch, pick. Otherwise sign off. For example, a transfer of 30 units with 28 picked, 20 shipped, 16 received and two damaged needs inspection of two units. If closed at those quantities, it is short by 16 units.

## Traffic and baseline

Both manifests use the same line count for a given seed. The ordinary shift mixes recent closures with movements still in progress. The adverse shift represents a staging backlog with more open split transfers, outstanding dispatches and overdue work. Local seeded draws vary routes, quantities, dates and progress.

`special(rows, requests)` unpacks each row once in a single loop and constructs the ordered tuple of lines. It takes linear work and stores the output plus a temporary list of line references. The workload covers the export calculations. It excludes document rendering, stock updates and reconciling separate transfers.

Run `python3 -B check.py` with Python 3.10 or later. A separate reference partitions the units outside usable stock into four balances. Checks cover both seeds, exact integer and tuple types, indexed reads, reversed input, saved answers, small quantity combinations and integer limits.
