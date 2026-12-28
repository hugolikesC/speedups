# Product stock and backorders

Reconstruct the closing balance for each product since its last inventory
snapshot. Stock fills incoming orders first. Each unfilled unit becomes a
backorder up to a limit of 24. Further demand is declined. Receipts and
returns clear backorders before filling a bin that holds 96 units. Any
excess goes elsewhere. Partial quantities are allowed.

The signed balance ranges from −24 to 96. Add 24 to encode it as a state
from 0 to 120. In chronological order, each event changes the balance
and clips it to the permitted range.

| Event codes | Meaning in code order |
| --- | --- |
| 0 through 5 | Orders for 1, 2, 3, 4, 6 or 12 units |
| 6 | Return of one unit |
| 7 through 9 | Receipts of 12, 24 or 36 units |

For example, starting with two units, an order for four leaves two on
backorder. A receipt of twelve leaves ten in stock. The encoded history
starts at 26 and events 3 and 7 give the answer 34. No single event
sets the same balance for every starting state.

## Synthetic workload

Each seed mixes 64 independent products in shuffled order. There are 36
short logs of 0–12 events, 16 of 30–500 and 12 of 3,240–8,000. Opening
balances favor low stock. The sampling probabilities are 10% for backlog,
20% for zero, 55% for 1–24 units and 15% for 25–96 units.

Each product receives one to three cartons per delivery, twelve units per
carton. Intervals vary around seven customer transactions per carton.
A log may begin partway through a cycle. Most transactions are small
orders and 4% are returns. The model tracks net units only. It does not
retain order identity, rejected demand or the timing of fulfillment.

## Manual implementation

`special` returns a tuple of final encoded states in input order. It
reconstructs each signed increment from the table by adding its two
endpoint values and subtracting the state maximum C. This works for
clipped additions. Other transition rules require a different method.

For histories of at most C events it uses forward table lookups. This
cutoff is a heuristic. For longer histories it accumulates increments
backwards. Let T be the running sum, and L and H its minimum and maximum,
including the initial zero. The processed suffix takes an incoming state
x to x + T clipped to the interval from H to C + L.

Prepending an event adds its increment to T. The new extreme reachable
states come from x equal to 0 and C, clipped to the previous interval.
A new high can therefore raise the lower bound, and a new low can lower
the upper bound. If T reaches or crosses the previous upper bound, every
input maps to that bound. Crossing the lower bound works symmetrically.
The earlier history can then be skipped exactly. If the interval remains
open, apply the final clipped sum to the supplied initial state.

Balanced changes can require reading every event and paying for the extra
arithmetic. Worst-case work is linear in the number of event codes,
histories and event bytes combined. Extra storage covers one increment per
event code and constant working state per active history, plus the output.

Run `python3 -B check.py` with Python 3.10 or newer to compare against
chronological table replay for seeds 1 and 2 and boundary cases.
