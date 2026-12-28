# Room calendar status pages

A building exports a complete room directory at each snapshot. Every room
appears, including closed and occupied rooms. Each page uses one local
minute of one day. Rows follow page order, then room number. The exporter
reads independent daily calendars and never creates reservations.

## Input

`cases(seed)` returns `ordinary` and `adverse` jobs. Each job is
`(rows, ())` with one tuple of 19 plain integers per room and snapshot.

| Fields | Meaning |
| --- | --- |
| 0 | Snapshot minute from 0 through 1439 |
| 1, 2 | Positive room number and seating capacity |
| 3, 4 | Opening and closing minutes, with 0 ≤ opening < closing ≤ 1440 |
| 5 | Nonnegative reset time in minutes after each booking |
| 6 | Booking count from 0 through 6 |
| 7 through 18 | Six start and end pairs, padded with −1 in unused fields |

Bookings are sorted, nonempty, half-open intervals within opening hours.
Each booking ends with enough time to reset before the next booking or
closing. Adjacent bookings are legal with zero reset time.

## Output and policies

`compute(row)` returns `(minute, room, seats, status, boundary, walk_in)`.
The boundary is a calendar event, so a walk-in limit may change before it.
A walk-in starts now and lasts a multiple of 15 minutes. Its reset must
also fit. The final field is the longest permitted duration in minutes.

| Status | Boundary | Walk-in |
| --- | --- | --- |
| 0 closed | Opening minute before opening, −1 at or after closing | 0 |
| 1 booked | Booking end | 0 |
| 2 resetting | End of reset | 0 |
| 3 short gap | Next start or closing | 0 |
| 4 available | Next start or closing | Largest fitting multiple of 15 |

For example, at minute 550 a room with a ten-minute reset and the next
booking at 600 has 50 minutes clear. A 30-minute walk-in fits. A 45-minute
one would overrun the boundary after reset. Room 202 with eight seats
therefore produces `(550, 202, 8, 4, 600, 30)`.

## Workloads and control

The 24 rooms occupy two floors. The ordinary day has 23 half-hourly pages
from minute 465 to 1125, giving 552 rows. Room hours vary. Booking proposals
arrive on quarter hours and are accepted in arrival order when they fit.
The conference day has six staggered sessions per room in 90-minute blocks.
Its 24 pages run every ten minutes from minute 840 to 1070, giving 576
rows. This stresses late-day lookups in full calendars. The bookings stay
fixed within each job.

The row function scans bookings chronologically until it can decide.
`special(rows, requests)` uses binary search directly on the populated
endpoints. The first endpoint strictly after the snapshot is either the
end of an active booking or a future start. In a gap the preceding end
determines whether reset is still underway. Both methods preserve all
rows in order and need constant working space beyond output construction.
There is no persistent index. Overnight bookings, cancellations during
export and time zone conversion are outside the model.

Run `python3 -B check.py` here with Python 3.10 or later. The independent
reference tries candidate walk-in lengths and checks interval conflicts.
