# Room and time-slot proposals

`cases(seed)` builds two invented scheduling journals with a local Python random generator. A proposal checks existing reservations. It never places a hold, so two proposals on the same screen may compete for one opening. Neither stream solves a joint assignment problem.

## Seminar rooms

A board refreshes 36 meeting cards across 36 frames. Each meeting specifies a weekday, a start and duration in 15-minute ticks, party size, required equipment bits and an entrance. Each entrance has a walking order through ten rooms. A room qualifies when its capacity and equipment suffice and every requested tick is clear. A missing room-day calendar means free all day.

The answer is the first suitable room code, an empty string if no room fits, or `None` for a vacant card. Edits add or cancel reservations and amend or clear cards. The opening example moves a Monday meeting from A to B after another channel takes A. The first answer needs no information from B. The second must read its properties and calendar.

## Adviser appointments

The desk shows 48 waiting tickets across 44 frames. Each ticket specifies one adviser, a consultation room, a half-open attendance window and a visit duration. A day contains 48 ten-minute ticks. Every visit needs both resources throughout and the room alone for one extra cleanup tick. Cleanup may follow the attendance window but must fit in the day.

The answer is the earliest possible start tick, including zero, or `None` if no start works. A set calendar bit means free. Intersecting shifted masks finds consecutive free ticks. Each refresh combines a burst of bookings or cancellations with turnover at the front of the queue. Six advisers and four rooms share the demand. Each live ticket reads the same three records even as the shared calendars change.

## Check

Run `python3 -B check.py` in this directory. It replays three seeds against independent tick-by-tick models, verifies exact answer types and the changing room reads, checks calendar accounting and enumerates 4,096 small appointment scenarios. The data are synthetic and the edit frequencies are illustrative.
