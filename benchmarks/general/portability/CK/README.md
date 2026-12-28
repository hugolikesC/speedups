# Warehouse transfer previews

A planner edits a proposed transfer of one product between two warehouses.
Each row is the complete form at that moment. A preview does not commit
inventory. Rows can therefore be evaluated independently, in input order.

## Fields

All fields are nonnegative integers below 2^30. Stock quantities use
individual units.

| Index | Meaning |
|---|---|
| 0, 1, 2 | Source on hand, units committed to orders, additional stock to protect |
| 3, 4, 5 | Destination on hand, inbound units already scheduled, storage capacity |
| 6 | Forecast demand in units per day |
| 7, 8 | Units per carton and cartons per pallet, both positive |
| 9 | Goal mode, 0 manual ceiling, 1 days of supply, 2 fill available space |
| 10, 11 | Manual ceiling and target days of supply |
| 12 | Handling unit, 0 single item, 1 carton, 2 pallet |

The source can release only units above commitments plus protected stock.
The destination must have room after all inbound shipments. An existing
shortage of protected stock or excess over destination capacity allows
zero additional transfer. Neither condition changes the recorded balances.

The manual goal is the entered ceiling. The fill goal is the available
space. In both modes, ship as many whole handling units as possible up
to the goal within the stock and storage limits. For days of
supply, the goal is daily demand times days minus destination stock and
inbound units, floored at zero. Ship the fewest whole handling units that
meet the goal, or the largest feasible shipment if it cannot be met.

`compute(row)` returns the units sent, handling unit count, remaining
source stock, projected destination stock, and goal minus units sent.
A positive last field is a shortfall. A negative one records excess due
to rounding up. For example, the following order needs 25 additional
items and takes three cartons of 12.

```python
from workload import compute

row = (100, 20, 10, 10, 5, 90, 8, 12, 4, 1, 40, 5, 1)
assert compute(row) == (36, 3, 64, 51, -11)
```

## Streams and checks

`cases(seed)` returns two pairs of an immutable row stream and an empty
request tuple. The ordinary stream opens 16 forms. Each starts with carton
handling and receives 8 to 14 changes to the goal mode, handling unit,
or active setting. The planner adjusts protected stock when filling space.
The adverse stream models two quantity slider sweeps of 96 ticks each,
one in items and one in cartons. Stock and space allow each new quantity.

`special(rows, requests)` is the direct batch baseline. It unpacks each
form once and rounds the constrained quantity once. Both implementations
use constant work per row for bounded inputs. The batch result occupies
linear space. The model excludes transit delays, partial receipt and
competition between products for storage.

Run `python3 -B check.py` here to compare the previews with an independent
enumeration of feasible shipments on seeds 1 and 2 and boundary cases.
