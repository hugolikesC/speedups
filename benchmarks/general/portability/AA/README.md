# Calendar conflicts in divisible meeting rooms

A venue has eight adjoining 25-seat rooms. Movable partitions let one event
occupy several rooms. A scheduler compares a proposed booking against each
confirmed booking on the same day. A shared room is unavailable during setup,
the meeting itself and cleanup. Different groups can use disjoint rooms
simultaneously.

## Row and answer

Each row contains eleven integers. The first five describe the fixed booking
and the next five describe the proposal. Each group of five contains an
eight-bit room mask, start minute, end minute, service tier and attendance.
Bit zero denotes the first room. The last field is the proposal's maximum
permitted delay in minutes. Masks are nonempty, starts precede ends, and
attendance is positive and within the selected rooms' capacity.

| Tier | Service | Setup minutes | Cleanup minutes |
| --- | --- | ---: | ---: |
| 0 | Self-service | 0 | 0 |
| 1 | Presentation equipment | 10 | 5 |
| 2 | Catering | 20 | 15 |
| 3 | Full production | 45 | 30 |

For tiers 2 and 3 add five minutes to setup for each started group of
25 people beyond the first 25. Add five minutes to cleanup for each started
group of 50 beyond the first 50. Occupancy intervals are half-open, so
cleanup can finish exactly when the next setup begins.

The answer is a pair of integers giving the decision and minimum delay.
Decision 0 means no move, 1 means a delay within the allowance, and 2 means
the required delay exceeds the allowance. Even for decision 2 the answer
includes the full required delay. Only a later start is allowed. Duration
and service stay fixed. For example, if cleanup ends at minute 695 and a
meeting at minute 719 needs 25 minutes of setup, delaying it one minute
prevents the overlap.

## Traffic and baseline

Each seed produces two ordered streams of 324 comparisons and an empty
request tuple. Each of twelve days has three sessions. For each session,
four contiguous groups of rooms are formed and three are booked. Each day
has three independent proposals per stream, each compared with all nine
confirmed bookings. The streams share the confirmed calendar. Ordinary
meetings use one to three rooms for 45 to 105 minutes. The adverse stream
uses five to eight rooms for conferences lasting 390 to 480 minutes with
catering or full production.

`compute` checks one pair. The batch baseline `special` unpacks each row,
checks for common rooms and tests whether the proposal fits before the
fixed booking. Otherwise it calculates the earliest start after cleanup
that allows setup. Both use constant extra space per comparison, excluding
the ordered outputs. A suggested delay resolves only that pair. A scheduler
must check the moved proposal against the rest of the calendar. Staff,
travel time and opening hours are outside the model.

Run `python3 -B check.py` in this directory. The reference expands both
occupancy intervals and shifts the proposal one minute at a time.
