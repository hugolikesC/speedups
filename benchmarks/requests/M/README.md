# Two tournament feeds

`workload.cases(seed)` builds two fictional seasons. Each value contains
`(initial, count, compute, frames)`. For each frame, apply the input edits
first and answer the requested question numbers in order. The pure function
`compute(q, read, ask)` reads the current inputs and can ask lower-numbered
questions. It has no access to the update schedule.

| Feed | Inputs | Questions | Frames | Requests | Reached pairs | Max depth |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `cup-scoreboard` | 509 | 381 | 129 | 11,719 | 22,636 | 8 |
| `meet-seeding` | 384 | 160 | 112 | 5,740 | 13,678 | 6 |

Counts apply to seeds 1 and 2. A reached pair means one distinct question
needed in one frame, including nested calls. Depth includes the outer call.
Among questions reached on two consecutive frames, about 98.5% kept the same
answer in the cup and 66% did so at meets. An unchanged answer can still
require work to establish, particularly if its dependencies have switched.

## Cup scoreboard

A 128-club knockout cup numbers games 0 through 126 by round. Game 64
takes the winners of games 0 and 1. Each report records the two club IDs in
bracket order and a signed margin. A positive margin favors the left club.
A missing or tied result advances nobody. A report counts only while both
live participants match the posted IDs in order.

The first 128 inputs are club names, followed by three slots per game.
For game `g`, question `g` returns the winner ID or `None`, `127 + g` gives
the fixture with placeholders, and `254 + g` gives the winning club and
margin or `None`.

The feed starts with 16 posted results. A rolling scoreboard overlaps a
last-sixteen panel and a ticker, so clients often request the same cards.
Most updates post a single result. Six reviews temporarily reverse an
opening score between polls. The next poll must reflect that change even
though the reversal frame had no requests. Reports further up the bracket
become valid again when the original score is restored. This case favors
reuse across stable branches.

## Meet seeding

The same 96 runners compete over 14 weekends in 12 heats of eight. Four
columns of 96 slots hold a form estimate, two qualifying times and a time
penalty, all in integer milliseconds. A missing attempt has no time.
A missing penalty means disqualification. A runner needs one valid attempt.
Ties go to the lower runner ID.

| Question IDs | Result |
| --- | --- |
| 0–95 | Best attempt plus penalty, or `None` |
| 96–107 | Up to two qualifiers per heat in time order |
| 108 | All qualifiers in adjusted time order |
| 109–132 | Runner ID by final and lane, or `None` for a vacancy |
| 133–156 | Projected time for that lane, or `None` |
| 157–159 | Projected winner ID of each final, or `None` |

The heat and seed lists use one byte per runner ID. Seeds fill the three
eight-lane finals in alternating A-B-C and C-B-A order. A projection takes
two parts current form and one part best raw time, rounded down. Penalties
affect qualification only. The selected runner determines which form and
qualifying time the projection reads.

Three heats report together. Some polls show only local results, others
feature one final or all three. Late attempts can move many runners between
lanes, and each new weekend clears the prior attempts and updates form.
This challenges reuse even when a viewer keeps asking about the same lane.

## Verification and limits

Run `python3 -B -bb check.py` with Python 3.10 or newer. The check rebuilds
the cup round by round and the meet with independent heat selection and a
fixed seed-to-lane table. It verifies every question on every frame, then
traces the dependencies of requested results to count reached pairs.

The schedules are synthetic. The cup has no byes and the meet projections
are illustrative. The counts describe demand and dependency changes. They
do not measure execution time or establish a performance advantage.
