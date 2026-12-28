# Transit stop and fare previews

Each edit in a trip planner produces one full snapshot for a single rider
on a fictional rail corridor. `cases(seed)` returns `ordinary` and `adverse`
in that order. Both jobs contain a tuple of snapshots and an empty request
tuple. Each snapshot produces one ordered answer.

| Index | Integer field |
| --- | --- |
| 0, 1 | Origin and destination stop numbers, 0 through 24 |
| 2 | Departure minute after midnight, 0 through 1,439 |
| 3 | Day of week, Monday 0 through Sunday 6 |
| 4 | Prefer limited-stop service, 0 or 1 |
| 5 | Reduced fare eligibility, 0 or 1 |
| 6 | Pay by card for 1 or paper ticket for 0 |
| 7 | Card spending today in cents, from zero through the applicable cap |
| 8 | Minute of the tap that opened the transfer window, at most the departure minute, or −1 for no tap |

The reply contains service code, number of intermediate calls, ride minutes,
arrival minute, zones traversed and fare in cents. Arrival can exceed 1,439.
Matching endpoints return service 0, unchanged time and zero for all other
fields. Local service 1 calls everywhere. Service 2 calls at multiples of
three and is used only when preferred and both endpoints qualify. Travel
takes two minutes per adjacent stop pair plus one minute per intermediate
call. Waiting time and disruptions are outside the model.

Each consecutive group of five stops forms a fare zone. Every zone crossed
counts, including both endpoint zones. The fare is 200 cents plus 60 per
additional zone. Add 40 on weekdays from 07:00 to 09:00 or 16:00 to 18:00,
including each start and excluding each end. Eligible riders pay half.
A card transfer is free for the first 90 minutes after the opening tap.
Other card charges are limited to the unused portion of the 840-cent daily
cap, or 420 cents for reduced fares. Paper ignores card history. Previews
never debit the card.

For example, `(3, 12, 480, 1, 1, 0, 1, 780, 390)` returns
`(2, 2, 20, 500, 3, 60)`. The 90-minute window has just expired.
Only 60 cents remain before the cap.

The ordinary stream covers 24 drafts, each with an initial preview and
seven to ten edits to departure time, service preference, payment or stops.
The adverse stream models ten continuous passes of a destination selector
across all 25 stops in either direction. Card histories are synthetic
snapshots. A local seeded generator varies the trips and options.

`compute(row)` reads individual fields. The hand-written baseline
`special(rows, requests)` retains only the last route calculation within
the call and evaluates payment on each snapshot. It uses constant working
space beyond replies. Run `python3 -B check.py` for independent stop
enumeration, fare boundaries, both seeds, exact types and reply ordering.
