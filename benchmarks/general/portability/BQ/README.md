# Inbound bus status pages

Each export covers every listed boarding stop on six routes to a central
station. Riders can see the predicted wait and two single fares to the
station. Closed stops and stops without an eligible bus keep their places
on the page.

## Feed and output

`cases(seed)` returns ordinary and adverse jobs as `(rows, ())`. Each
immutable row has ten integer fields in this order.

| Fields | Meaning |
| --- | --- |
| 0, 1 | Positive route and stop numbers |
| 2 | Page time in minutes from midnight |
| 3, 4, 5 | Fare boundaries to cross (0–3), express flag, closure flag |
| 6, 7 | First scheduled minute and delay |
| 8, 9 | Later scheduled minute and delay |

Flags are 0 or 1. Page and scheduled times are in 0–1439 on one service
day. A delay of −1 cancels a trip. Other delays are nonnegative minutes.
The display considers only these two slots. Ignore cancellations and
predictions strictly before page time. Show the earliest remaining
prediction, breaking ties by the earlier schedule.

`compute(row)` returns six integers in order. They are route, stop, status,
minutes to departure, adult cents and reduced cents. Status 0 means less
than five minutes late, 1 means at least five minutes late, 2 means no
eligible trip in the feed and 3 means the stop is closed. Closure takes
precedence. The last three fields are −1 for statuses 2 and 3.

A ticket costs 225 cents plus 50 per boundary and 75 for express service.
Add 40 for scheduled departures in [420, 540) or [960, 1080). The reduced
fare is half, rounded up to a multiple of five cents. Delays do not change
a trip's tariff. For example, `(18, 307, 419, 2, 1, 0, 416, 7, 425, 0)`
gives `(18, 307, 1, 4, 400, 200)`. The bus due at minute 423 was scheduled
before the morning peak.

## Traffic and checks

Each job has 12 full pages at three-minute intervals, with eight stops
per route in travel order. The feed retains the most recent scheduled
slot at each stop and the next slot. The same vehicle carries one delay
or cancellation across its stops. A vehicle delayed beyond this two-slot
window disappears from the feed. These synthetic times and fares model
one display policy.

The ordinary feed has occasional cancellations and one temporary stop
closure. The disrupted feed has more cancellations, delays of up to 25
minutes and a temporary closure on each line. Predictions can change
the order of buses. Both jobs share a timetable for a given seed.

`special(rows, requests)` builds a 16-entry fare chart on each call,
unpacks the feed in one pass and returns the complete ordered tuple.
Work and result size are linear in the row count, with constant extra
space apart from output construction. Run `python3 -B check.py` here
on Python 3.10 or later to compare both implementations with an
independent reference on seeds 1 and 2 and on boundary cases.
