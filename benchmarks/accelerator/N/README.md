# Eight-store carton allocation

A distribution depot ships sealed cartons of six units to eight stores.
A dispatch sheet and scanner lookups ask for the number of cartons assigned
to each product and store. A second lookup of a row reports the same
shipment. It consumes no stock. Every frame returns all requested quantities
in input order, including duplicates and zeros.

## Allocation rule

Item `8*p + s` denotes product code `p` and stop `s` from 0 through 7.
Product codes are nonnegative, can be sparse and use decimal spelling.
Each product has ten integer fields.

* `need_p_s` gives the shortage in units at stop `s`. A surplus needs no
  shipment.
* `stock_p` gives available cartons, with negative stock treated as zero.
* `first_p` gives the first stop in the rotating delivery order, modulo eight.

Each store requests its shortage rounded up to whole cartons. Fill the
largest requests first. Equal requests follow the delivery order, wrapping
from stop 7 to stop 0. A store can receive a partial allocation of whole
cartons. The plan includes all stores even if the sheet shows only a subset.

`score` subtracts the requests ahead of this store and returns how many
units of its shortage the remaining supply covers. It can stop when stock
runs out and reads the route origin only on a tie. `post` rounds covered
units up to cartons.

For example, suppose stores 0, 1 and 3 need 12, 8 and 7 units, respectively.
All three request two cartons. With three cartons available, stop 1 first
and no other requests, store 1 gets two cartons and store 3 gets one.
Changing 8 to 11 changes the covered units but leaves the shipment intact.

## Maintaining the plan

For nonnegative shortage u and L available cartons,
`ceil(min(u, 6L) / 6) = min(ceil(u / 6), L)`. The priority comparison
also uses only the rounded request. The specialist can therefore round each
replacement once and ignore changes within a carton count. It stores one
plan per product and gathers replies by item ID.

When stock is scarce the plan records its last funded stop. Either of
these conditions lets the specialist skip a reorder.

* A previously unfunded stop that remains behind the last funded stop
  cannot affect any allocation. The same prefix still consumes the supply.
  The comparison includes the route order for ties.
* A stock adjustment can change only the last allocation if adding the
  adjustment to it leaves a positive quantity no larger than that stop's
  request. Every earlier stop stays fully served.

A route change alone has no effect with no stock or with every request
filled. Each accepted shortcut preserves a valid plan for the next edit.
When a check fails, the product is marked dirty. Further edits update its
inputs and the specialist rebuilds it once before gathering the frame.

A general runtime could offer a grouped priority allocation operator that
keeps the cutoff key and the remaining capacity at that key. It could also
place proven integer projections before change detection on the paths
that use them. An observer of raw covered units would still need raw
updates. Seeing the same answer twice cannot prove either shortcut.

## Checks and limits

Run `python3 -B check.py` with Python 3.10 or later. The checks compare
fresh row evaluations and the specialist with an independent assignment
of numbered carton intervals. They include a hand calculation, all 24
orders of a four-field update, reversed field lists, sparse IDs, extreme
integers and repeated lookups.

Both streams cover 12 products over 36 frames. Ordinary frames contain
local shelf corrections and occasional stock or route changes. Adverse
frames replace all fields after the initial sheet and reorder products.
A split tie means at least one funded and one unfunded store requested
the same positive carton count.

| Seed and stream | Row requests | Product plans at most | Winner set changes | Split ties |
| --- | --- | --- | --- | --- |
| 1 ordinary | 4046 | 68 | 20 | 267 |
| 2 ordinary | 4044 | 73 | 21 | 232 |
| 1 adverse | 4018 | 432 | 416 | 185 |
| 2 adverse | 3997 | 432 | 414 | 198 |

The upper bound counts the initial plans plus products with a projected
change, before applying cutoff checks. There are 432 product views and
420 comparisons to a preceding winner set per stream. The specialist
processes every replacement and writes every requested result. It may
rebuild unrequested products on sparse sheets. The counts do not measure
runtime.
