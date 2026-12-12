# Transfer planning and parcel sorting

Both applications use invented data and a local seeded generator. Each stream has fixed rules. The same request always gives the same answer, even if it returns much later.

## Transfer windows

`m-transfer-windows` represents a station planner processing one incoming train per batch. Each request encodes the service calendar, arrival minute, outgoing line and walking time. Two trains arrive together and a third follows a few minutes later. Passengers often prefer the same connecting lines, with some choosing other routes or needing more time to walk.

The answer is the first usable departure in minutes after midnight, or `None` if no connection fits within 35 minutes of arrival. Walking time counts toward that limit. Departures start at each timetable window's opening and exclude its end. Weekdays have peak and off-peak frequencies. Saturday service starts later and some lines close on Sunday. The model covers one service day without live delays, capacity checks or overnight transfers.

## Parcel sorting

`m-parcel-sort` represents seven loads, each with six trays of new parcels followed by an inspection sample drawn from those trays. A scanner can read a label twice or misread its check field before a clean scan. Repeated scans and inspections reuse the issued ticket string. Most tickets have a unique serial number, even though many parcels go to the same belt.

A fictional label contains a district, service class, weight in grams, serial number and two check digits. The digits encode the remainder modulo 97 of the concatenated numeric fields. A failed check returns `None`. Class 2 or weight over 18,000 grams returns `b"M"` for manual sorting. Otherwise the belt code combines an ASCII S or P with the district's first digit. This models routing after text recognition and omits device and transport costs.

## Input sizes

A repeat within a batch is any occurrence after the first in that batch. A revisit counts the first occurrence in a batch if an earlier batch already contained that ID.

| Seed | Application | Batches | Requests | Distinct IDs | Within-batch repeats | Revisits |
|---|---|---:|---:|---:|---:|---:|
| 131047 | Transfers | 54 | 1,692 | 643 | 894 | 155 |
| 700823 | Transfers | 54 | 1,645 | 643 | 860 | 142 |
| 131047 | Parcels | 49 | 2,004 | 1,761 | 108 | 135 |
| 700823 | Parcels | 49 | 2,027 | 1,780 | 98 | 149 |

## Checks

Run from this directory with CPython 3.10 or newer. Only the standard library is required.

~~~sh
python3 -B check.py
python3 -B check.py --time
~~~

The checks use explicit departure lists and a digit-by-digit remainder calculation. They verify the generated streams in both request orders and regenerate each seed. The optional timer measures direct evaluation and list construction with five measured rounds after two warmups. It excludes input generation and validation.
