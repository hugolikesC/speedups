# Planning transfers when running times change

Two journey planners share a 13-stop layout. Stop 0 is the terminal, four
interchanges form a ring and eight neighbourhoods each have two routes to
the ring. Each frame is a revised forecast for an upcoming service period.
The clock does not advance past scheduled trips between frames.

| Case | Inputs | Questions | Frames | Passenger requests |
| --- | ---: | ---: | ---: | ---: |
| `airport-arrivals` | 232 | 428 | 96 | 7,902 |
| `evening-deadlines` | 320 | 524 | 80 | 9,363 |

## What passengers ask

**Airport arrivals.** Given a neighbourhood and a time when a passenger
can leave, find the earliest airport arrival. The board mixes a regular
group of searches with changing visitor requests. Each update revises at
most three inputs. Popular routes can share the same onward journey.

A passenger at stop 5 at 06:00 initially reaches the airport at 06:30.
The bus arrives at interchange 1 at 06:12. A three-minute walk just catches
the 06:15 train. A one-minute slip makes the 06:04 bus via interchange 2
the better choice, reaching the airport at 06:35. Cancelling that connecting
train pushes arrival to 06:42. While the first train is unreachable, its
forecast changes. When the bus recovers, the answer must be 06:31. Restoring
both trains returns the answer to 06:30.

**Evening deadlines.** Given a neighbourhood and an arrival deadline,
find the latest departure from the city terminal. Each active batch selects
112 of 208 deadline searches and repeats eight. The first three batches
also track a journey to stop 5. A 20:00 departure just meets the 20:36
deadline. A one-minute delay loses the connection, then a shorter platform
walk restores it. Subsequent traffic forecasts commonly replace arrival
estimates for two or four corridors, covering 158 or 316 trips at once.

## Model and ordering

`workload.cases(seed)` returns two samples of the form
`(initial, count, compute, frames)`. The first input slots hold trip arrival
forecasts in minutes after midnight. A cancelled trip has value `None`.
The last four inputs give interchange walks of two to six minutes.
Passenger answers are also minutes after midnight, or `None` when no
journey qualifies. Both streams include duplicate requests and edits
applied while the request tuple is empty.

Only running times, cancellations and walks vary. Departures stay fixed,
waiting is allowed, and a passenger ready exactly at departure can board.
A later departure can arrive sooner. Each leg uses a separate vehicle.
The model omits fares, capacity, delay propagation between vehicles and
through-riding. It reports the best time, with no itinerary tie-break.

Trip questions come first and passenger searches follow them. The morning
planner numbers trips in decreasing departure order. After taking a trip,
it asks about catchable onward trips in chronological order. A departure
at or after the best known finish cannot improve it.

The evening planner numbers trips in increasing departure order. It
examines incoming services from latest departure to earliest. The parent
checks that the service operates and arrives by the deadline. Its child
finds the latest start that would reach that service's boarding point.
Once a departure is no later than the best start, no earlier candidate
can improve the answer.

Each transfer separates scheduled departures by at least eleven minutes
because the minimum ride is nine minutes and the minimum walk is two.
Every child therefore has a smaller question number, even on ring routes.
The longest timetable spans 172 minutes between first and last departure,
so any live path has at most 16 trips plus one passenger question.

## Verification

Run `python3 -B -bb check.py` with Python 3.10 or later. The check validates
types, requests, question order, path depth and regeneration on seeds 1
and 2. It compares every requested answer with an independent chronological
scan over the same timetable. For deadlines the scan reverses each live
trip and negates its times, then sorts by the new departure time. This
turns a latest-start problem into an earliest-arrival problem.

| Case | Seed 1 distinct frame and question pairs | Seed 2 pairs |
| --- | ---: | ---: |
| Airport arrivals | 26,134 | 26,780 |
| Evening deadlines | 28,591 | 28,507 |

These counts use a fresh memo in each frame. They describe the amount of
work reached by the generated requests. They do not measure performance.
