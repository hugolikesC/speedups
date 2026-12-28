# Daily dispatch for room finish repairs

A hotel group schedules cosmetic work such as paint touch-ups and trim
repairs. The dispatch board lists the first 24 rooms for review across
12 properties of 128 rooms each. A room's permanent ID is its position
in the initial score tuple. Ties go to the smaller ID.

A clear inspection scores zero. Otherwise the score is four times a wear
rating from 1 to 20 plus 0, 10 or 20 points for urgency before the next
booking. Reports replace scores outright. The board ranks priorities only.
It does not assign crews, constrain travel or infer that work was completed.

## Reports

The opening request has no changes. Each of four weeks has five routine
turnover reports, a busy checkout day and a full inspection of all rooms.
Each property draws a daily turnover probability of 30 to 60 percent on
routine days or 55 to 80 percent on the busy day. Every inspected room
gets a fresh assessment, including a 45 percent chance of a clear report.
An unreported room keeps its last score. The full inspections also replace
scores that happen to be unchanged.

## Ranking

`special(initial, k)` builds a private score array. Each call to
`apply(batch)` applies all replacements before returning an immutable
tuple of the leading k IDs. For the inspection scale, one byte holds
each score. Starting with the highest possible score for this update,
the board searches for one score at a time in descending order. Repeated
byte searches resume just past each match, giving increasing IDs within
each tier. The search stops as soon as k rooms are found.

The previous winner's score before the update bounds every unchanged
room. Taking the larger of that score and all new scores gives a safe
starting tier, even when the winner falls or every score is replaced.
The first request uses the initial maximum. An empty update can reuse
a completed board.

For n rooms, b replacements and t tiers searched, the byte representation
costs O(n) to build and O(b + tn + k) per update in the worst case, with
at most 256 tiers. A wide gap between occupied tiers can require many
scans. Any score outside 0 through 255 switches the instance to a list
of integers and stable full sorting. This preserves the entire signed
score range and all changes made earlier in the same batch. The switch
costs O(n) once and sorting takes O(n log n) worst-case work per changed
board. Neither representation needs future reports.

Run `python3 -B check.py` with Python 3.10 or later. The checks compare
each board to a full sort by descending score and ascending ID. They
cover both seeds, simultaneous independent instances, retained replies,
complete replacements, ties, signed scores and empty updates.
