# Meeting room previews

A meeting editor shows the proposed room hold, seat balance, conflicts
and nearest usable meeting time as the organizer changes options. Each
snapshot concerns one room and one free interval already supplied by
the calendar. The room is required for at least one person on site.

## Snapshot and answer

Each row contains twelve integers in this order.

| Positions | Meaning |
| --- | --- |
| 0–1 | Requested start and meeting duration in minutes |
| 2–3 | On-site and remote attendee counts |
| 4–5 | Workshop layout requested and whiteboard required |
| 6–7 | Start and end of the free interval |
| 8–9 | Seats in standard and workshop layouts |
| 10–11 | Camera available and whiteboard available |

Times are minutes after midnight on one local day. The requested meeting
and the nonempty free interval lie within 08:00–18:00 on a five-minute
grid. Intervals exclude the end. Duration is 15–120 minutes in 15-minute
increments. Counts are nonnegative, with positive on-site attendance
and positive capacities. Workshop capacity cannot exceed standard capacity.
Flags are 0 or 1. Workshop setup reserves ten minutes before the meeting
and cleanup reserves five after. Standard meetings need neither.

`compute(row)` returns five integers in order.

1. Add 1 for insufficient seating, 2 for remote attendance without a
   camera, 4 for a missing required whiteboard and 8 if the requested
   hold extends outside the supplied free interval.
2. Seats in the selected layout minus on-site attendance.
3. Requested hold start, including setup.
4. Requested hold end, including cleanup.
5. Nearest feasible meeting start in the interval, or −1 if no time
   there can satisfy all requirements. A feasible request keeps its time.

For example, `(600, 60, 6, 1, 1, 0, 600, 690, 10, 8, 1, 0)` gives
`(8, 2, 590, 665, 610)`. A ten-minute delay brings setup inside the gap.
The preview never changes the booking or searches other gaps.

## Streams and checks

`cases(seed)` uses a local pseudorandom generator. Each value contains
the immutable row stream and an empty request tuple. The ordinary stream
covers 16 editing sessions with 12–18 previews each. Edits change the
start, duration, attendance, layout, board requirement or selected room.
The adverse stream models a comparison pane. In six sessions it redraws
all ten room alternatives for each of 5–7 versions of a meeting.

`special(rows, requests)` unpacks each row once and derives the smallest
and largest permitted shifts from the margins of the requested hold.
It chooses the shift nearest zero if possible. It uses constant working
space beyond the collected answers and processes rows in order.

Run `python3 -B check.py` here with Python 3.10 or later. The reference
enumerates candidate start times at five-minute intervals. Checks cover
both seeds, exact types, combined conflicts, day boundaries, duplicate
snapshots, reversed streams and saved answers.
