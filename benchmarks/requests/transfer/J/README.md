# Morning train connections

A passenger planner combines six feeder lines and six onward lines at one
interchange. Local and express trains can overtake one another. Travellers
want to know which services to take, when they will arrive and how many
minutes they have to spare after the transfer walk.

Run the checks with Python 3.10 or later and the standard library.

```sh
python3 -B -bb check.py
```

```python
from workload import cases, special

initial, count, compute, frames = cases(1)["morning-train-connections"]
planner = special(initial, count, compute)
pages = [planner.apply(edits, requests) for edits, requests in frames]
```

Each call applies replacements before answering the ordered questions.
Repeated questions produce repeated answers. Edits persist even on empty
pages. A missing train, route or connection yields `None`.

## Timetable and questions

Times are integer minutes from the start of the service day and can exceed
1,440. A train can be boarded exactly at the required time. The first six
lines use train IDs 0–71, followed by the onward lines at 72–143. Each line
has twelve slots. A slot identifies a train within the current schedule.

| Input slots | Meaning |
| --- | --- |
| 0–143 | Forecast departure, or `None` for a cancellation |
| 144–287 | Positive ride duration for each train, retained during cancellation |
| 288–323 | Minimum walk by origin and destination, or `None` for a closure |

Origins, destinations and windows each run from 0 to 5. Window `w` starts
at minute `360 + 20*w`. Define `row = 6*origin + w` and
`trip = 6*row + destination`. The walk is at `288 + 6*origin + destination`.

| Question | Answer |
| --- | --- |
| `train` | Arrival minute of that service |
| `144 + row` | Feeder train ID for the earliest arrival at the interchange |
| `180 + trip` | Onward train ID for the earliest arrival at the destination |
| `396 + trip` | Destination arrival minute |
| `612 + trip` | Onward departure minus hub arrival and walk time |

Each leg breaks arrival ties by earlier departure, then smaller train ID.
Waiting is unrestricted. All trains for a given route pair use the same
transfer time. The earliest feeder can therefore catch every service that
a later feeder can catch. This argument would need revision for specific
train-to-train restrictions, limited seats or a maximum waiting time.

## Direct implementation

The callback scans a line and asks about arrivals only for eligible trains.
The specialist uses the timetable slots directly. It sorts each requested
line by departure and ID, then scans backwards to record the best train at
or after each position. On equal arrival times, the earlier sorted position
wins. A binary search finds the first feasible departure, so its stored
choice accounts for every later express. Building an index for `k` trains
costs `O(k log k)`. A fresh lookup costs `O(log k)`.

One journey lookup fills all three result fields. A feeder edit invalidates
one origin's windows, an onward edit one destination column and a walk edit
one route pair. Changing a cancelled train's duration affects only its saved
input until reinstatement. At eight or more edits the planner resets all
indexes and derived answers. This is a heuristic to avoid many overlapping
invalidations. Storage is bounded by the current timetable and answer table.

## Replay and verification

Each synthetic stream has 15 morning schedules with five small updates
apiece. The 14 schedule changes replace 284–305 of 324 inputs across the
two seeds. Local changes affect one or two slots. They include delays,
temporary cancellations, path closures and revised running times. The edit
generator targets a nearby departure, which a later express can beat.

Each seed has 90 frames, five empty pages and 7,045 requests. A fresh
recursive memo reaches 14,110 distinct frame and question pairs for seed 1
and 15,485 for seed 2. The checker also evaluates all 828 questions on every
frame, independently enumerates feasible train pairs, and tests a second
planner with a different request history. Fixtures cover ties, zero spare
minutes, hidden edits, reinstatement and a journey past midnight. The
counts describe demand. No runtime was measured.
