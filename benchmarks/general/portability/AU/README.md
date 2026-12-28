# Fare previews on a live departure board

A transit app refreshes the ticket price alongside the predicted departure
and boarding bay. Each update is a complete snapshot. The fare follows the
published timetable, so a late train keeps its original price. A timetable
correction can change the price.

## Records and tariff

Each row has eleven integer fields in this order.

| Position | Meaning |
| --- | --- |
| 0–2 | Departure ID, boarding stop ID, destination stop ID |
| 3 | Bus 0 or rail 1 |
| 4–5 | Published origin and destination fare zones, each 1 through 8 |
| 6 | Weekend 0 or weekday 1 |
| 7 | Scheduled departure in minutes after midnight, 0 through 1439 |
| 8 | Operating 0 or cancelled 1 |
| 9–10 | Predicted departure minute, or −1 on cancellation, and boarding bay |

The synthetic tariff returns adult and concession prices in cents. A
cancellation returns (−1, −1). A bus costs 250 cents. Rail costs 260 plus
70 times the absolute zone difference. Add 50 for a weekday rail departure
in either minute interval [420, 570) or [960, 1110), then cap the adult
fare at 600. A concession costs half the adult fare rounded up to a
multiple of ten cents. A weekday train from zone 2 to zone 4 scheduled
at minute 569 therefore costs (450, 230), even if predicted at minute 575.
A corrected schedule of minute 570 changes the quote to (400, 200).

## Streams and baseline

Each seed generates 48 updates for each of 12 departures. Updates include
delay estimates, bay changes, two corrected destination zones, one revised
scheduled time and two cancellations. The ordinary stream follows one
departure at a time. The adverse stream replays the same records across
all departures at each refresh, as on a dashboard. Both have an empty
request tuple and require one answer per row in input order.

The hand implementation handles cancellations and buses immediately.
It keeps the last operating rail quote by zone pair, day type and scheduled
minute. The key is sufficient even when stop IDs change. This assumes one
fixed tariff with no route supplements, transfers or rider history. Each
call takes linear time and constant working space beyond the output.

Run `python3 -B check.py` in this directory with Python 3.10 or later. It
checks both streams for seeds 1 and 2, then tests peak boundaries, zone
differences, cancellation and rounding against a separate fare table.
