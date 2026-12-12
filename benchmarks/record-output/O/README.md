# Inventory snapshots

Two synthetic stationery exports pair shared product descriptions with
frequently changing warehouse balances. They contain no customer records
or external data.

```sh
python3 -B check.py
```

`workload.cases(seed)` returns two lists keyed by case name. Each list
contains complete `(table, values)` snapshots. The table assigns a version
ID to each name. The second dictionary holds exactly the referenced payloads.
Each stream starts its own private random generator. All construction,
including version assignment, happens before serialization.

## Shop assortments

Eight shops each list six core products and nine of fourteen optional ones.
A name combines a shop and product code. Shops selling the same version
share its pack description and price in Australian cents. One promotion
applies everywhere at once. A second rolls out to two shops per day.
Each sale ends by restoring the original version. Every fourth day, one
shop swaps an optional product. Upload order varies even when the labels
stay the same. Seven adjacent pairs have identical canonical output.

## Bin balances

Each of twenty products has four bins. Transfers move available packs
between bins without changing the total for that product. A separate bin
can reserve or release packs. The first product reverses a six-pack transfer
in the next export. Each bin reuses its own version ID whenever the same
on-hand and reserved counts recur. Different bins have independent histories,
even if their counts match. These snapshots model a closed warehouse interval
without receipts or shipments.

## Verification

The checker uses complete compact JSON with ASCII escapes, names sorted
before escaping, and one final line feed. It compares payload bytes for every
recurring ID, checks both builds for shared mutable containers and verifies
stock conservation. The byte totals include every snapshot. A change counts
a surviving name assigned a different version since the previous export.
A return counts an ID seen earlier and absent in the immediately preceding
snapshot.

| Stream | Seed | Snapshots | Names each | Bytes | Changes | Returns |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Shop assortments | 1 | 21 | 120 | 442,808 | 32 | 2 |
| Shop assortments | 2 | 21 | 120 | 441,540 | 32 | 2 |
| Bin balances | 1 | 24 | 80 | 111,074 | 1,038 | 75 |
| Bin balances | 2 | 24 | 80 | 111,220 | 1,060 | 62 |

Each shop stream also adds five names and drops five. The bin names remain
fixed. These are workload properties. No timing was performed.
