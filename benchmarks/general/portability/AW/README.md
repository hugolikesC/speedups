# Calendar blocks for room booking revisions

A conference center receives a full booking snapshot after each edit.
For every snapshot it needs the room's blocked interval on a quarter-hour
calendar and any seat shortage. Each answer describes one revision.
The calculation does not merge bookings or check conflicts between events.

## Snapshot and answer

The input is a tuple of 128–768 snapshots and the empty request tuple.
Each snapshot contains twelve plain integers in the following order.

| Index | Meaning |
|---|---|
| 0, 1 | Positive booking number and revision number |
| 2 | Positive room number |
| 3 | Day offset from a fixed origin, 0–36,500 |
| 4, 5 | Start minute within the day, 0–1,439, and duration, 1–1,440 minutes |
| 6 | Status, 0 tentative, 1 confirmed, 2 cancelled |
| 7, 8 | Nonnegative accepted guest count and positive room capacity |
| 9 | Layout, 0 standard, 1 classroom, 2 banquet |
| 10, 11 | Portable display and catering flags, each 0 or 1 |

All fields fit signed 31-bit integers. Days contain exactly 1,440 minutes.
The result is a tuple of five integers per row, in input order. It gives
the booking number, room number, first occupied slot, exclusive end slot
and excess guests. Slot zero begins at midnight on day zero.

* A tentative hold covers the scheduled meeting only and reports no excess.
* A confirmed meeting adds setup and reset time. Standard layout adds none,
  classroom adds 15 minutes before and 10 after, and banquet adds 30 before
  and 20 after. A display adds another 10 minutes before and catering adds
  20 after. Excess is the positive part of guests minus capacity.
* A cancellation returns the booking number followed by four zeros.

Round starts down and ends up to slot boundaries. Intervals can cross
midnight, including into the day before the origin. For example,
`compute((104, 8, 3, 1, 605, 45, 1, 27, 24, 1, 1, 1))` returns
`(104, 3, 134, 142, 3)`. Setup moves the start to minute 580 of day one
and cleanup ends at minute 680.

## Workload and baseline

`cases(seed)` creates 14 reservations with 28–44 revisions each. The
ordinary archive groups revisions by booking. Most edits are individual
registrations or withdrawals. Other edits change meeting details, confirm
a hold or cancel a reservation. The adverse feed interleaves the same
snapshots by simulated edit time while preserving each booking's history.
Edit times only determine ordering. Each row is independently usable.

`compute` converts one snapshot. The hand-written `special` baseline
unpacks each row once, rounds times relative to its day and adds the day
offset in slots. It takes linear work, constant scratch space per row
and linear space for the results. Neither function retains booking state.

Run `python3 -B check.py` here with Python 3.10 or later. The checks use
both generated seeds and a separate interval intersection calculation for
every status, layout, service combination and seat boundary in a small
grid of meeting times.
