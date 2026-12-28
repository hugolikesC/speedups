# Cycling loop and rest stop previews

A route planner estimates the time to reserve for rides on a synthetic
loop of 24 equal-length sections. Each departure card selects a start
junction, a distance and one of three pace profiles. Cards at different
departure times can request the same estimate. Every refresh applies all
changed settings before evaluating the cards in display order.

## Rules

A request is `576 * profile + 24 * start + length - 1`. Profiles 0, 1 and
2 are easy, tour and fast. Starts run from 0 to 23 and lengths from 1 to
24. Section i runs from junction i to the next junction, wrapping at 24.
The 57 integer fields have these meanings.

| Field | Meaning |
|---|---|
| `leg_i` | Positive riding seconds for section i at the reference pace |
| `wait_i` | Queue seconds at junction i, or −1 if the stop is closed |
| `pace_easy`, `pace_tour`, `pace_fast` | Positive percentage of reference riding time |
| `min_easy`, `min_tour`, `min_fast` | Minimum riding seconds for a break, with zero disabling breaks |
| `pause_easy`, `pause_tour`, `pause_fast` | Nonnegative break duration in seconds before queue time |

Multiply the sum of the section times by the profile percentage and round
up to a whole second. A qualifying trip uses the first open stop after
covering at least half the sections, excluding the destination. Add the
pause and queue there. If no eligible stop is open, add nothing. The score
is total seconds. The displayed result is minutes rounded up to the next
multiple of five, leaving exact multiples unchanged.

For example, four one-minute sections from junction 22 at 100 percent
take 240 seconds. With a minimum of 180 seconds the planner checks
junctions 0 and 1 in order. A 120-second pause and a 240-second queue
at junction 0 give 600 seconds, displayed as 10 minutes. Increasing the
queue by one second changes the display to 15 minutes.

## Workloads

Both streams have 32 refreshes. The ordinary schedule contains overlapping
rides from three hubs with different volumes of departures, plus occasional
custom routes. Most changes adjust open-stop queues. Some refreshes change
availability, a section estimate or a pause, and some have no writes.

The adverse stream compares alternative operating plans. Every refresh
shows a grid of distinct trips across several starts, distances and all
three profiles. After the initial frame, several adjacent section times,
stop conditions and profile settings are reconsidered together.

## Specialist and transferable shortcut

Two copies of the loop turn a wrapping trip into a single interval. The
specialist builds prefix sums for riding time and scans backward to record
the next open stop at every position. Subtracting two prefix sums gives
the exact unscaled time. The stop at or after the rounded-up midpoint is
eligible exactly when its unwrapped index precedes the end.

The specialist caches requested results and records which cards selected
each stop, along with their totals excluding the queue. Changing a queue
from one nonnegative value to another cannot change the selected stop.
Only its previously selected routes need a new addition and rounding.
Changing availability, a section time or a profile clears the results and
their associations. Only the affected lookup tables are rebuilt.

A general runtime can separate a selection predicate from the value used
after selection. Here the predicate is whether the wait is nonnegative.
The runtime can keep a previous selection while that predicate remains
unchanged and reevaluate only the dependent arithmetic. A further check
is possible for a saved base of b seconds and a displayed duration of j
five-minute slots. Every integer wait from 300j − 299 − b through 300j − b
keeps the display unchanged, provided the stop remains open.

This reasoning assumes queue length never affects the choice between
open stops. A shortest-queue policy would need different dependencies.
The specialist may update cached cards absent from the current display,
and frequent structural changes discard earlier work. It reserves a slot
for each of the 1,728 possible itineraries.

Run `python3 -B check.py` for chronological replay, independent calculations,
a hand-checked example and all itineraries under changing settings.
