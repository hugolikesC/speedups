# Bike availability from rental station logs

A rental operator needs the closing count of available bikes at each
24-dock station. Each independent record gives the opening count and a
chronological byte string of attempted transactions. Return one final
integer per record in input order. Stations never share state.

| Code | Attempt | Effect |
| --- | --- | --- |
| 0 | Rent one bike | Subtract one if a bike is available |
| 1 | Return one bike | Add one if a dock is free |
| 2 | Unload a van | Add as many as fit, up to four |
| 3 | Collect bikes | Take as many as available, up to four |

Every event adds a signed change and clips the result to the range
0 through 24. A refused transaction leaves the count unchanged. No
single event fixes the final count for every possible opening count.
Six consecutive unloads fill the station from any start. Two rentals
after those unloads leave 22 bikes regardless of the earlier log.

## Synthetic traffic

Each seed generates four weeks for 18 stations. A station's weekday
rental probability ranges from 25 to 75 percent in the morning and
reverses in the evening. Midday, late and weekend demand is balanced.
Stations with a directional bias of at least ten percentage points have
a 45 percent chance of a corrective van visit after each weekday peak.
The model treats demand as external. It does not track routes, the total
fleet or the number of customers turned away.

## Manual solution

The reference replays the supplied table forward. The specialist uses
that approach for logs of at most 24 events. For longer logs it reads
backward. It recovers each change by adding the table entries for an
empty and a full station and subtracting capacity. This relies on the
clipped addition rule.

Track the running sum of changes in reverse order and its largest and
smallest values, starting all three at zero. While at least two closing
counts remain possible, the lower bound is the largest sum and the upper
bound is capacity plus the smallest sum. The answer for the processed
suffix is its incoming count plus the running sum, clipped to these bounds.

Prepending a move shifts the unconstrained interval of opening counts.
The previously computed bounds already enforce the capacity limit at
the start of the processed suffix. Intersect the shifted interval with
those bounds. If the new sum is at or above the old upper bound, every
start yields that upper bound. If the new sum plus capacity is at or
below the old lower bound, every start yields that lower bound. In either
case the scan can stop, including when a van moves past the boundary.

Alternating rentals and returns can keep several starting counts distinct
for the entire log. Worst-case work is linear in the event count plus
the number of records. The scan uses constant extra space per record.
Only final counts are available from this calculation.

Run `python3 -B check.py` here with Python 3.10 or later.
