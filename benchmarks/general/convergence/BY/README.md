# Parcels waiting on a sorting lane

A warehouse replays transfer requests to recover the number of parcels
waiting between a sorter and a loading station. The conveyor has 96
positions. A history starts with a known count from 0 through 96 and
returns one final count. Histories are independent and retain input order.

| Event codes | Transfer requests, in code order |
|---|---|
| 0, 1, 2, 3 | Admit up to 1, 2, 4, 8 parcels |
| 4, 5, 6, 7 | Collect up to 1, 2, 4, 8 parcels |

Each request moves only what fits or is available. Excess arrivals remain
upstream and unused pickup capacity expires. Starting at 95, events 3 then
5 leave 94 parcels. Reversing the requests leaves 96. The model tracks
occupancy only. It does not recover parcel identities or blocked volumes.

## Synthetic traffic

One replay starts at each possible load, including both endpoints, in
shuffled order. This samples the operating range without assuming how often
each starting load occurs. A history contains 400 to 1,299 requests.
Traffic changes in waves of 6 to 60 requests, truncated at the history end.
Each wave independently chooses an admission probability from 20% through
80% in steps of 10 percentage points. Request sizes 1, 2, 4 and 8 have
respective probabilities of 60%, 25%, 10% and 5%. No event resets the lane.

## Manual calculation

Every table row adds a signed move and clips the result to the lane limits.
Adding its outputs at 0 and 96 and subtracting 96 recovers the move.
The specialist does this once per call, then reads each history backward.

Let t be the sum of moves read so far and let H and L be its highest and
lowest values, including the initial zero. Until the output is fixed, the
processed suffix maps an entering count x to x + t clipped to the interval
from H to 96 + L. Initially this is the identity. Prepending a move d first
clips x + d to the physical limits. Adding the old t shifts those limits to
t and 96 + t, which already enclose the suffix output interval. Clipping to
that interval therefore gives the same result as using x + d + t directly.

The new total t + d and that total plus 96 bound the possible inputs to the
last clip. If both fall on the same side of the old interval, its nearer
endpoint is the final answer for every earlier history. Otherwise intersect
the two intervals by updating H and L. If the scan reaches the start, apply
the remaining clipped shift to the actual initial count.

The method uses constant working space per history and can read every event
when transfers balance. It relies on bounded additive moves and a final
count query. Run `python3 -B check.py` with Python 3.10 or newer for the
seeded replays, all zero-, one- and two-event histories and boundary tests.
