# Parcel departures and delivery promises

A depot needs a dispatch time and a promised delivery deadline for each
parcel on a mixed pickup manifest. Parcels share a release time while
service tiers, destinations, Saturday coverage and handling needs overlap.

Each row contains seven integers in order. They give the nonnegative
release day (day zero is Monday), minute after midnight (0 through 1439),
depot (0 through 3), service
tier (0 through 4), route band (0 local, 1 nearby, 2 regional, 3 distant),
Saturday availability (0 or 1) and mass in grams (1 through 30,000).
The answer gives departure day, departure minute, delivery day and
delivery deadline minute in that order. One local clock applies throughout.

| Tier | Dispatch days | Base departure | Transit days by route band | Delivery by |
|---|---|---|---|---|
| 0 Saver | Mon, Wed, Fri | 14h | 3, 4, 5, 7 | 20h |
| 1 Ground | Mon to Fri | 16h | 1, 2, 3, 4 | 18h |
| 2 Priority | Mon to Fri | 18h | 1, 1, 2, 2 | 12h |
| 3 Overnight | Mon to Fri | 19h | 1, 1, 1, 1 | 09h |

Depots shift these departures by −30, 0, +15 and +45 minutes respectively.
Parcels over 15,000 g need 30 minutes of handling. A parcel ready at the
exact departure minute can board. Count transit days after departure,
Monday through Friday. Also count Saturday for tiers 2 and 3 when the
destination accepts Saturday delivery. A tier 3 parcel released at 19h
on Friday at depot 1 with Saturday coverage and no handling delay is due
Saturday at 09h. One minute later it departs Monday and is due Tuesday.

Tier 4 uses a separate local courier for band 0 parcels up to 5,000 g.
It leaves every 30 minutes from 08h through 18h inclusive every day,
including weekends. Delivery is due two hours later. The synthetic schedule
ignores holidays, capacity constraints, time changes and disruptions.

## Workload and checks

`cases(seed)` returns two streams of 448 rows, each paired with an empty
request tuple. Ordinary traffic covers two pickups daily over two weeks.
Each pickup releases 16 parcels at once. The tier weights are 3, 4, 2, 1
and 1. The adverse stream represents support tickets for unrelated bookings
in arrival order. It mixes release times across eight weeks and samples
all five tiers uniformly. Both use the same scheduling rules.

`compute(row)` rounds courier times or applies a weekday departure offset
and counts closed days across the transit interval. The hand baseline
`special(rows, requests)` unpacks each row once, applies the handling cutoff
and uses separate arithmetic for five-day and six-day delivery weeks.
It returns a tuple in input order and uses constant auxiliary state beyond
collecting results. The rules have no dependence on earlier parcels.

Run `python3 -B check.py` with Python 3.10 or later. An independent
day-by-day reference checks both streams for seeds 1 and 2, all weekdays
around dispatch cutoffs, the handling threshold and courier departures.
