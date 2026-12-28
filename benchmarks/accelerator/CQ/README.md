# Custom furniture assembly estimates

An order desk previews when each proposed job could finish if added to
the current assembly queue. The proposals are alternatives. They consume
no capacity and do not delay one another. Each refresh applies all field
replacements first, then returns one collection slot per proposal in the
order shown, including duplicates.

## Ticket and shop state

A ticket is an integer from 0 through 255. The integer quotient after
division by 32 selects a family. In order from zero, the families are
frame, drawer, shelf, door, leg, trim, fitting and seat. The remainder
plus one gives the number of five-minute labor units, from 1 through 32.

Each family has three fields. The crew size is zero through four. The free
time is the minute when its committed queue clears. The kit time is the
minute when parts are ready. Both times are measured from the same planning
origin and range from 0 through 1440.

A staffed station starts at the later of its free time and kit time. Zero
local staff directs the job to the shared relief bench with one to four
workers. In that case add the cart trip of 0 to 30 minutes to kit time and
use the relief bench's free time. The local free time is irrelevant until
staff return. The model assumes labor can be split evenly among the crew.

The score is the start minute plus labor minutes divided by crew size and
rounded up. The second stage rounds completion up to the next quarter-hour
boundary and returns its number, keeping exact boundaries unchanged.
For example, ticket 5 requires 30 worker-minutes at the frame station.
With two workers, parts ready at minute 54 and the bench free at minute
68, it finishes at minute 83 and goes in collection slot 6.

## Refresh patterns

The ordinary session starts with 160 to 192 proposals. Most use common
assembly estimates. A refresh revises a few lines, sometimes adds one,
and may change a queue time, a kit time or which station needs relief.
There are 32 frames.

The adverse session tests 28 staffing plans for the same committed work.
Three stations share a relief bench while the others get different crew
allocations. More tickets have custom labor estimates. Most proposals
stay in place, yet the same ticket can have a different completion slot
after each reassignment. Across the two checked seeds, 623 of 11205
unchanged ticket positions changed slots in ordinary sessions, compared
with 6999 of 8321 in adverse sessions. These are counts of output changes.

## Specialist

All 32 tickets in one family share a start minute B and crew size c.
By collection slot s the crew has enough time for u units exactly when
`c * (15*s - B) >= 5*u`. This inequality also accounts for rounding the
finish minute up because the boundary is an integer minute. Rearranging
gives `3*c*s >= ceil(B*c/5) + u`.

Build a sequence for each crew size used, repeating each slot number
exactly 3c times. Starting at zero-based offset `ceil(B*c/5)`, its next
32 entries give the answers in ticket order. Even the maximum finish
minute, 1440 + 30 + 160, fits in slot 109. Both tickets and answers
therefore fit in one byte.

The specialist builds the eight rows of a translation table on the first
frame. Local edits flag their own families. Shared edits flag the families
using relief after all replacements. A crew edit also flags any family
switching routes. With at least eight changes the specialist checks all
families. A row needs a new slice only when its crew or offset changes.
Byte translation then evaluates the current item tuple in order.

A general runtime could group inputs that share field reads, track changes
at group granularity and cache the final transformation for small finite
input ranges. Here the arithmetic also proves that one shifted sequence
serves many start times. That shortcut depends on uniform labor units,
constant crew productivity and fixed collection intervals. A larger
catalogue or sparse requests can make table setup expensive. Every frame
still needs a complete output tuple.

Run `python3 -B check.py` to check both seeds against fresh calculations.
The checks include exact rounding, branch-specific reads, a hand-worked
example, all ticket codes, every start-minute residue modulo 15, crew
changes, duplicate tickets, prefix replay and saved results.
