# Warehouse balances and workshop kits

Run `python3 -B -bb check.py` in this directory with Python 3.10 or later.
Both graphs use only the standard library. The generator uses a private
integer sequence so that the same seed gives the same records and edits.

| Case | Inputs | Nodes | Targets | Frames | Node calls in one full replay |
| --- | ---: | ---: | ---: | ---: | ---: |
| `depot-balances` | 444 | 576 | 144 | 112 | 64,512 |
| `workshop-bundles` | 108 | 336 | 120 | 80 | 26,880 |

`workload.cases(seed)` maps each name to `(initial, nodes, targets, frames)`.
Input positions come first, followed by nodes in dependency order. Each node
pairs a callable with its parent indices. Each frame replaces the indicated
inputs and requests a complete tuple in target order. The first frame is
empty and produces the initial answer. All inputs and nodes reach a target.

The two graphs put different limits on how much work an edit can affect.
These counts include every downstream computation, even when an intermediate
value stays equal and later work could be skipped.

| Edited record | Downstream nodes |
| --- | ---: |
| One product at one depot | 9 of 576 |
| One product's safety floor | 48 of 576 |
| One project-specific supply bin | 21 of 336 |
| One shared supply bin | 126 of 336 |
| Daily refresh of all bins | 336 of 336 |

For seeds 1 and 2, respectively, 37 and 36 of the 111 depot updates leave
the entire answer unchanged. Each of the 79 workshop refreshes changes at
least one target on both seeds.

## Sparse updates to a depot network

A distributor carries twelve products in twelve depots across three regions.
Each product has a safety floor shared by all depots. Each depot records stock
on hand, reservations and units held for inspection. Reservations can exceed
usable stock when an order is backlogged.

Subtract reservations, holds and the floor from each local stock count.
A positive balance is available to promise. A negative balance gives the
local replenishment need. The dashboard reports three quantities for each
product, first for each region and then for the whole network.

1. The sum of positive balances gives capacity when orders can be split.
2. The largest available balance gives capacity for a single shipment.
3. The sum of local deficits gives the replenishment need before transfers.

Seven days of updates include reservation changes, receipts, inspection holds,
safety reviews and idle polls. A dispatch reduces stock and reservations by
equal amounts. Two inputs can therefore change while every answer stays
the same. Reviewing one safety floor can affect all twelve depots.

## Broad updates to shared supplies

A supplier packs eight school projects in five class sizes from 4 to 12.
Each project uses four dedicated supplies. All projects draw labels, bags,
table mats and wipes from four shared bins. A kit for eight students needs
nine labels because the carton takes one too.

The ledger reserves one class per project each day. After shipping those
bookings it restocks from fixed delivery lots and accepts the next bookings.
Common supplies reorder below one maximum day's use. Specialist supplies
reorder below one and a half days and arrive in larger lots. Each refresh
reports stock and bookings for all 36 bins, even when a field is unchanged.

The catalogue quotes extra kits after deducting bookings and a buffer of
one quarter of peak daily demand. Guaranteed bookings can use that buffer.
For each class size and then each project, targets give the maximum kit
count, the first limiting bin and a stock label. Ties follow the shared bin
order and then the recipe order. Zero kits means sold out, one or two means
low, and three or more means ready.

**These are alternative quotes.** A customer could order any one quoted
quantity at that instant. Simultaneous orders would need a new allocation
of the shared bins.

## Verification and limits

The checks regenerate seeds 1 and 2, count the downstream nodes, replay every
frame and compare repeated calls on the same arguments. They compute national figures
directly from depot records and check dispatch conservation. They also
assemble the kits one student at a time, reconcile the daily bookings and
deliveries, and verify that the quoted count fits while one more kit would
exceed the first reported constraint.

Both histories are synthetic. They use small integer quantities and short
labels with fixed recipes and regions. They omit transit delays, substitutions
and delivery routing. Node counts describe full recomputation. No execution
time or speedup is inferred from them.
