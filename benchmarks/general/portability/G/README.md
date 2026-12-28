# Departmental parcel handoffs

A mailroom prints a routing label when a parcel arrives. The label gives the
earliest eligible handoff at the destination department or directs the recipient
to collect the parcel. Each decision uses the parcel measurements and the
department's receiving policy at scan time.

## Input

`cases(seed)` returns `ordinary` followed by `adverse`. Each value is a pair
`(rows, ())`. The rows form a tuple of records, each a tuple of 16 nonnegative
integers below 2³⁰.
Times are minutes after midnight. Codes identify the source records, while
the measurements and schedules in each row govern the decision.

| Positions | Fields |
| --- | --- |
| 0, 1 | Department and item codes |
| 2 | Scan minute from 0 through 1439 |
| 3 | Positive mass in grams |
| 4–6 | Three positive parcel edges in millimetres, in any order |
| 7 | Signature required, 1 for yes and 0 for no |
| 8–10 | Positive cabinet clearances in millimetres, shortest to longest |
| 11 | Cabinet mass limit in grams, zero if unavailable |
| 12, 13 | Two strictly increasing stop minutes from 15 through 1439 |
| 14, 15 | Desk opening and closing minutes, opening before closing within 0 through 1440 |

## Policy

`compute(row)` returns `(method, day, minute)`. A parcel over 15,000 grams
or with any edge over 800 mm goes to collection, encoded as `(0, -1, -1)`.
Otherwise use the cabinet, method 1, if no signature is required and the
parcel fits both the weight limit and the clearances under an axis-aligned
rotation. This allows either stop. Other parcels need a staffed desk,
method 2. Opening is inclusive and closing exclusive. If neither stop is
staffed, parcels requiring the desk go to collection.

Allow at least 15 minutes between scan and handoff. A scan at minute 525
qualifies for a stop at minute 540. A scan at 526 misses it. Choose the
first eligible stop today, day 0, or on the next service day, day 1.
Schedules repeat. Each parcel is independent. The model assumes available
space and ignores route delays, queues and competition for a cabinet.

## Streams and checks

A local seeded generator makes 60 department profiles and 360 chronological
scans. Each department has two stops and a desk shift of three to seven
hours. Each ordinary parcel has a 60% chance of being one of
five recurring supplies. The rest are individual orders. The adverse stream
replaces all stock parcels with individual orders, preserving scan times,
destinations and signature requirements. Individual cartons span a wider
size range, so this comparison can also change the handling mix.

`special(rows, ())` unpacks each record once, orders the edges with comparisons
and checks both stops directly. It returns a tuple of complete labels in input
order. It builds no persistent state. Joining the source records is outside
the task.

Run `python3 -B check.py` with Python 3.10 or later. The reference searches
up to six orientations and four stop times. Checks cover seeds 1 and 2,
repeated and reordered parcels, exact integer types, indexed access and
boundary cases for sizes, weights, lead time and desk hours.
