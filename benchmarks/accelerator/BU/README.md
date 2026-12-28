# Timetable slots for a model railway

A timetable editor needs the running time between each pair of successive
stops, rounded up to whole five-second slots. Each frame is a complete
plan. Trips are independent and stay in request order, including repeats.
The estimate covers travel only. It omits acceleration, waiting, station
stops and conflicts with other trains.

## Layout and requests

Two bidirectional loops meet at station 0. One visits stations 1 through
6 in order and returns to 0. The other visits 7 through 12 and returns
to 0. Sections 1 through 14 follow those two circuits in that order.
Each section has a length in millimetres and a local speed limit in
millimetres per second. One section may be out of service.

Each request packs four integers into a nonnegative integer below 2⁶³.

| Bits | Meaning |
| --- | --- |
| 0–3 | Destination station, 0 through 12 |
| 4–7 | Origin station, 0 through 12 |
| 8–11 | Closed section, 1 through 14, or 0 for none |
| 12 and above | Positive cruising speed in millimetres per second |

For each section the train uses the lower of its cruising speed and the
local limit. Round that section's time up to a hundredth of a second.
The score is the smallest sum of section times in those units. Staying
at the origin costs zero. The second stage rounds the trip total up to
five-second slots. For example, at 200 mm/s the trip from 1 through 0
to 7 takes 600 and 549 hundredths on its two sections. Together they
require three slots. Rounding each section to slots would give four.

## Traffic

Ordinary plans repeat two local services and two limited-stop services
for five to seven turns. A slower substitute train sometimes omits a
stop. Some plans include a turn with one section closed. These exceptions
break the repeating sequence and can shift later positions.

Open running is the adverse case. Each plan has 24 visiting trains with
independently chosen speeds and stop sequences. A section is often
closed for the plan. Exact trip requests recur less often. Both streams
have 32 frames with no separate mutable settings.

## Online solution

Positive travel times rule out an optimal detour that returns to the
same station. A same-loop trip therefore chooses between two arcs.
A trip across loops must pass through 0 and can minimize its two legs
independently. A closure rules out exactly one arc in its loop.

The specialist builds three kinds of reusable data on demand within
one call. It saves the final slot count for each complete request.
The two directions of a station pair share the same arc boundaries.
Each distinct cruising speed, capped at the highest section limit,
gets one prefix sum of the 14 rounded section times. Subtracting two
prefixes gives one arc's time. Subtracting that from the loop total
gives the other. The closure affects only the choice between them.

A general runtime could cache pure subexpressions by just the arguments
that determine them. In this case a new destination can reuse the speed
profile, and a new speed can reuse the route geometry. Reversal and speed
capping require the stated symmetry and limits. One-way sections or
departure-dependent costs would need different keys. The complete
request cache can cost more than it saves on mostly unique trips. All
tables start empty and are discarded after the last frame.

Run `python3 -B check.py` to check both streams, reversed requests, saved
answers and the worked examples. A separate graph calculation verifies
every station pair and every closure at eight speeds.
