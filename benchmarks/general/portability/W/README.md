# How much of a warehouse transfer can ship?

A planner checks proposed moves from regional hubs to receiving depots.
Each row is a separate availability quote at the stated stock and vehicle
capacity. A quote reserves nothing. Adding the quotes together can
overcommit a hub or vehicle.

## Inputs

`cases(seed)` returns ordinary and adverse streams in that order. Each
contains 288 rows and an empty request tuple. All fields are nonnegative
integers below 2^30. The two group flags are independent and may overlap.

| Index | Meaning |
|---|---|
| 0 | Service tier from 0 through 3 |
| 1 | Units requested |
| 2, 3, 4 | Units on hand, already committed, and held in reserve |
| 5 | Depot may draw on reserve for urgent service, 0 or 1 |
| 6 | Product must stay in sealed cases, 0 or 1 |
| 7, 8 | Units per case and cases per pallet, both positive |
| 9, 10 | Available pallet bays and carton spaces |
| 11, 12 | Positive gross grams per unit and remaining courier payload in grams |
| 13, 14, 15 | Sending hub, receiving depot and product identifiers |

The identifiers let a caller associate proposals with records. The row
already supplies the relevant product and depot policies.

## Release rules

`compute(row)` returns the largest shippable quantity, the unfilled
quantity and the number of handling pieces. Commitments always take
precedence. Protect the reserve too, except for approved depots using
tiers 2 or 3. If no free units remain, release zero.

| Tier | Service and packing | Capacity | Handling piece |
|---|---|---|---|
| 0 | Bulk, full pallets only | Pallet bays | Pallet |
| 1 | Standard, full cases only | Carton spaces | Carton |
| 2 | Same-day van | Carton spaces | Carton |
| 3 | Express courier | Payload in grams | Carton |

Urgent services can ship a partial case unless the product is sealed.
A partial case occupies one carton. Courier weight is proportional to
units, with no separate carton weight or carton limit.

For example, a courier request for 29 units has 32 on hand, 4 committed
and 12 in reserve. The depot may use the reserve. Cases of 12 units
can be opened. At 500 grams per unit, a 10,500 gram payload
allows 21 units. The answer is `(21, 8, 2)`.

## Traffic and checks

The ordinary wave covers three hubs, eight depots and twelve products.
It shares a stock snapshot across depots for each hub and product and
a departure schedule across products on each lane. The tier probabilities
are 20%, 50%, 20% and 10% in order. The adverse stream models
interleaved replanning after a disruption. It resamples inventory and
capacity for each proposal. Tier probabilities change to 12.5%, 12.5%,
25% and 50%. Product packaging and depot permissions persist.

`special(rows, requests)` is a single pass that unpacks each proposal,
caps the quantity and rounds it to the permitted handling unit. It uses
constant working space beyond the ordered answers. Run
`python3 -B check.py` here on Python 3.10 or later. The check searches
candidate quantities independently and tests both seeds, access rules,
type fidelity, ordering and packing boundaries.
