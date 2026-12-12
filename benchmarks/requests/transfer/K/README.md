# Assigning warehouse totes

A dispatcher reviews the proposed next batch for 48 robots at eight packing
stations. Totes within a station are interchangeable for planning. Each
station has a first-in, first-out queue, a gate and a per-robot capacity.

A robot qualifies at its current station if it is ready and its battery is
at or above its reserve. A paused gate keeps the roster but assigns no work.
With an open gate, a station schedules the smaller of its backlog and its
total eligible capacity.

Eligible robots take turns in increasing ID order starting at the station's
cursor, wrapping around at 48. The work divides evenly, with one extra tote
for the first few robots when necessary. Each gets a contiguous slice of the
queue. For example, with eligible IDs 0, 1 and 47, cursor 47, five totes and
capacity two, robot 47 gets the first two, robot 0 the next two and robot 1
the last one. Reading a plan never removes work. An outbound scan explicitly
advances the queue.

## Interface and schema

```python
from workload import cases, special

initial, count, compute, frames = cases(1)["tote-dispatch"]
planner = special(initial, count, compute)
for edits, requests in frames:
    answers = planner.apply(edits, requests)
```

Each edit replaces an input. Apply the entire dictionary before answering
the ordered request tuple, including duplicates. Empty pages still take edits.

- Robot `r` has four slots beginning at `4*r`. They hold station 0–7, mode
  (`ready`, `busy` or `charging`), battery and reserve. Both percentages are
  integers from 0 through 100.
- Station `s` has five slots beginning at `192+5*s`. They hold the first local
  tote number (0–10¹²), pending count (0–10⁶), capacity (1–12), cursor
  (0–47) and gate (`open` or `paused`). All numbers are plain integers.

| Question IDs | Meaning |
| --- | --- |
| `r` | Eligible station for robot `r`, or `None` |
| `48+s`, `56+s` | Membership bitmask and eligible count at station `s` |
| `64+s`, `72+s`, `80+s`, `88+s` | Scheduled count, base share, number receiving one extra tote and unscheduled remainder |
| `96+r`, `144+r`, `192+r` | Zero-based rank, assigned count and first local tote number |
| 240–242 | Fleet totals for eligible robots, scheduled totes and pending remainder |

Bit `r` denotes robot `r`. Ineligible robots have no rank or count. Eligible
robots can receive zero. A first tote number is present only for a positive
assignment. Zero is a valid station, rank and tote number.

## Two ways to get the plan

The callback asks lower-numbered questions. It counts members with IDs below
the robot and subtracts the number below the cursor. Taking this difference
modulo the roster size gives the robot's rank even when the cursor points to
an absent member. For rank `k`, the preceding robots collectively take
`k * base + min(k, extra)` totes.

The specialist instead updates each touched robot's membership once after
all replacements. Both stations affected by a move need a new plan. Before
the next nonempty request, the specialist visits each affected roster once
in cursor order and advances a local tote number by each assigned count.
That running total gives the same disjoint queue slices. A flat answer array
supports arbitrary pages. The page cache holds one multi-question selection
and its current reply. A battery change that leaves membership unchanged
needs no allocation work.

## Check

Run `python3 -B check.py` with Python 3.10 or later. Each seed has 128 frames,
6,692 individual requests and eight updates with the display asleep. The
first eight scans of each 16-scan visit monitor nearby stations. A transfer,
outbound scan, gate pause and recharge then change the allocation. Each
visit ends with a fleet overview.

The check uses fresh recursive memoization each frame. It also audits every
question on separate pages and independently deals single totes in rounds.
It tests simultaneous swaps, empty and full rosters, cursor wrap and edits
during empty pages.

Across consecutive quiet scans, 5,277 of 5,278 shared questions kept the
same answer for seed 1 and 5,270 of 5,271 did for seed 2. This counts each
question reached on both scans once per comparison, including nested queries.
These counts describe synthetic demand. The plan assumes uniform tote effort
within a station and omits routing and travel time.
