# Department room calendars

A facilities desk imports three weeks of room requests. Each department has its own rooms and office hours. The desk needs a calendar bar and a staffing note for every occurrence. A request may arrive outside normal hours or exceed the room’s seating capacity. Those requests stay visible in the review list.

## Record and answer

Each input row is a tuple of 13 signed 31-bit integers in the following order.

| Columns | Fields |
| --- | --- |
| 0–3 | Department, local day, room within department, series number or zero for a one-off |
| 4 | Status, with 0 for withdrawn, 1 for a meeting and 2 for a maintenance hold |
| 5–8 | Meeting start, end, setup minutes and reset minutes |
| 9–10 | Normal opening and closing times |
| 11–12 | Expected attendance and seat count |

Day zero is a Monday. Times are whole minutes from local midnight. Intervals include the first minute and exclude the end. Opening precedes closing. A meeting occupies the interval from start minus setup to end plus reset. Both intervals are nonempty and contained in one 1,440-minute day. Setup, reset and attendance are nonnegative. Capacity is positive.

The six answer fields are status, visible start, visible end, early minutes, late minutes and missing seats. Clip the occupied interval to office hours. A meeting entirely outside hours has equal visible bounds at the nearest boundary. Early and late count only occupied minutes outside hours. Missing seats are the positive part of attendance minus capacity. For example, a meeting from minute 480 to 540 with 15 minutes of setup, 10 of reset, office hours from 480 to 1020 and 12 people in 10 seats gives `(1, 480, 550, 15, 0, 2)`.

Withdrawals return six zeros. Maintenance covers normal hours with zero exceptions. Each answer stays aligned with its input, including duplicates. Recurrence expansion and conflict resolution are outside this review.

## Generated exports

`cases(seed)` returns ordinary and adverse batches. Each contains a tuple of records and an empty request tuple. Both use the same 24 departments with two rooms each. Office hours are fixed per department and seat counts are fixed per room. Eight departments have a weekly meeting on the same weekday for three weeks. All occurrences are already expanded. Rows are ordered by department, day, room and start.

The ordinary export adds 8 to 16 one-off requests per department. Timed one-offs start on quarter hours from 08:00 to 16:45 and use up to 15 minutes of setup. The adverse export adds 16 to 24 one-offs per department for public events. Timed one-offs start on a five-minute grid from 06:00 to 20:00, need 15 to 75 minutes of setup and have expected attendance of 50% to 150% of room capacity. In both exports, one draw per one-off assigns a 5% chance of withdrawal, 5% of maintenance and 90% of an active meeting.

## Baseline and checks

`compute(row)` handles one entry by integer subscripts. `special(rows, requests)` unpacks the export tuples in a single loop. Both share the calculation for meetings outside normal hours. Each call starts from the supplied rows and retains no state.

Run `python3 -B check.py` with Python 3.10 or later. The check compares exact types and ordered answers with an independent minute-by-minute calculation on seeds 1 and 2, all interval pairs within six minutes, day boundaries, reordered rows and duplicates.
