# Warehouse transfer reconciliation

A transfer line describes one item moving between two sites. Each revision
is a complete snapshot. Produce the inventory position at that revision in
individual units. A later recount can lower the cumulative quantity. Adding
successive snapshots would double count the shipment.

## Contract

`cases(seed)` returns ordinary and adverse streams. Each pair consists of a
tuple of rows and an empty request tuple. All 13 fields are nonnegative
integers below 2³⁰. Indices are zero based.

| Fields | Meaning |
| --- | --- |
| 0–3 | Transfer line number, source site, distinct destination site, item code |
| 4–5 | Positive units per carton and requested units |
| 6–7 | Positive revision number and processing stage |
| 8–9 | Loaded full cartons and loose units |
| 10–11 | Counted full cartons and loose units |
| 12 | Damaged units included in the counted quantity |

Loose units are fewer than one carton. Loading cannot exceed the request.
Counted units may exceed the shipment. Damage cannot exceed the count.
Receipt fields are zero before receiving and on cancellation.

`compute(row)` returns six integers in order. They are the source reservation,
gross units dispatched, units pending receipt, usable units received, damaged
units held separately, and signed receipt variance.

| Stage | Accounting rule |
| --- | --- |
| 0 Staging | Reserve the entire request while picking. Loaded counts are provisional. |
| 1 Dispatched | Release the reservation, including any unfilled balance. All dispatched units are pending. |
| 2 Receiving | Credit usable and damaged units separately. Leave any shortfall pending and report surplus as positive variance. |
| 3 Closed | Clear pending units. Report counted minus dispatched, including negative shortages. |
| 4 Cancelled | Cancel before dispatch and release the reservation. All outputs are zero. |

For example, with eight units per carton, three cartons plus two loose units
means 26 dispatched. If the dock counts 21 including one damaged, the open
position is `(0, 26, 5, 20, 1, 0)`. Closing at that count yields
`(0, 26, 0, 20, 1, -5)`.

## Streams and baseline

Ordinary traffic follows 16 transfer lines through carton scans, dispatch,
receipt and closure. One line is cancelled. Selected receipts include a
duplicate carton scan followed by a corrected tally. The adverse inbox
contains equally many snapshots, each from a different transfer, mixing
stages, carton sizes and discrepancies. Both streams use a local seeded
generator and synthetic counts.

`special(rows, requests)` reconciles each snapshot directly in one pass and
returns a tuple in arrival order. It takes linear work and constant auxiliary
space beyond output assembly. It assumes valid input and does not reconstruct
missing events, enforce revision order or reconcile site-wide stock.

Run `python3 -B check.py` here on Python 3.10 or newer. The checks use a
separate balance equation, hand-calculated examples and both stream types.
