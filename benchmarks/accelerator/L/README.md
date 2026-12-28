# Ranking transfers on a model railway

A preview board shows eight proposals with the most time to spare on a
bidirectional loop. Each proposal is evaluated independently against the
same timetable. Accepting a proposal and reserving track are outside the
preview. A frame applies all its edits before replacing the board.

## Requests and ranking

The fixed field `stops` gives a ring size of 3 to 31. Track i connects stop i
to its clockwise neighbour, including the last link back to zero.
`limit_i` sets the maximum car count from 0 to 4. Zero closes the link. For trains
with 1, 2, 3 or 4 cars the pace multiplier is 1, 1, 2 or 3 respectively.
Travel across a usable track costs the multiplier times `run_i` (1 to 12
ticks), plus `wait_i` (0 to 36 ticks). A transfer also pays `dock_i` (0 to
60 ticks) once at its destination.

Read an unsigned ticket from the low bits up. Five bits encode the target,
five the origin, two the car count minus one and nine the time budget.
Both stops must exist. The raw margin is the budget less docking and the
cheaper feasible arc. A stationary train pays only docking. If both arcs
are blocked the margin is −2298, below every feasible margin even after
grouping into five-tick bands.

The grade is the margin divided by five and rounded down, so a one-tick
overrun grades −1. Higher grades win. Within a band earlier positions win,
even if a later train has a larger raw margin. Each answer contains eight
zero-based positions in that order. Duplicate tickets have separate places.

## Sharing work across deadlines

The scalar calculation walks the shorter arc by track count first. A closed
track ends the attempt. Positive running times allow the other arc to stop
as soon as it cannot improve the current best.

The specialist builds four rows of track costs per job. It substitutes 2233
for each unusable track. Even 31 open tracks at 72 ticks each cost only
2232. The absolute difference of two prefix sums gives one arc cost and
subtracting it from the row total gives the other. Their minimum is exact
when either arc works. A minimum of at least 2233 detects two blocked arcs.

All edits enter the field table, including waits changed during closures.
Only touched tracks need new costs. A row loses its prefix sums only when
an effective cost changes. The next surviving request for that row rebuilds
them. Setup and retained route data scale with four times the stop count.
A dense edit can require rebuilding every row.

A heap keeps the best eight pairs of grade and negated position. Once full,
a later ticket must reach at least `5 * (g + 1)` ticks of margin to beat
the worst grade g. The budget alone bounds the margin from above. Since
it occupies the high bits, a single integer comparison can skip a ticket
before decoding the route. Subtracting the dock wait tightens that bound.

A reusable runtime could let the application declare how to split a
request. Here the class chooses a shared index, the endpoints select two
entries and the budget only changes the final subtraction. The runtime
could propagate changes through those stages until an output stays equal.
It could also pass a ranking threshold upstream to a cheap upper bound.
The prefix formula needs a symmetric loop. Pruning needs the stated tie
order, monotone grading and nonnegative costs. An opaque scoring function
alone supplies none of those guarantees.

## Checks and limits

Run `python3 -B check.py` in this directory. It compares every scalar margin
with an independent two-way walk and every board with a full stable ranking.
It also checks a hand-worked closure and reopening, all 125 capacity triples
on a three-stop loop and a 31-stop boundary case.

Routine service repeats routes with varied deadlines and sparse timetable
edits. On seeds 1 and 2, 4216 of 4885 and 4395 of 5075 tickets respectively
were distinct. The budget bound alone ruled out 5681 of 9960 proposals
across those streams. The busy-day stream changes many tracks and lists
local transfers in increasing deadline order. The same bound ruled out
zero of 9841 proposals there. These counts describe the generated inputs.
They do not measure elapsed time or account for index and heap costs.
