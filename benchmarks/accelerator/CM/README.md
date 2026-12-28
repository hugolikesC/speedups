# Shelving and reservation work at a city library

A work board shows the estimated effort for each book waiting to be
shelved or retrieved for a reservation. One frame is the complete list
currently on screen. Two books going to the same shelf still occupy two
positions. Each trip is estimated independently, so the board can be
reordered without changing a book's estimate.

## Tickets and estimates

A ticket is a 14-bit integer from 0 through 16,383. From high bits to low
it contains the task (one bit), aisle (four), bay (five), side (one) and
shelf level (three). All indices start at zero. Shelving trips start and
end at the returns desk by aisle 0. Reservation trips use the pickup desk
by aisle 15. Both desks are on the front walkway.

Aisles are two metres apart. Bay 0 is one metre into its aisle and each
further bay adds one metre. The model allows one second per metre in
each direction, plus 10 seconds for shelving or 20 for a reservation.
Reaching a shelf adds 8, 4, 2, 0, 0, 2, 5 or 9 seconds from bottom to top.
Both sides have the same cost. The second stage rounds the total up to
whole 15-second work units.

For example, ticket 35 means shelving on aisle 0, bay 2, side 0, level 3.
The six-second round trip and ten seconds of handling give 16 seconds,
so the board displays two units. These are synthetic planning allowances.
The model omits shared walks and routing between successive books.

## Two work patterns

The ordinary board cycles through four zones in changing order. Each
zone has four aisles and a queue mixing returns and reservations. Between
visits, completed tasks leave the front and new books arrive at the back.
Some arrive together for one shelf. The adverse stream processes fresh
carts and reservation lists at a central desk. A list can span the entire
building and is shown only once.

## Combining the two stages

The specialist builds a lookup inside each call. For each combination of
desk and aisle, the time at bay 0 before the reach allowance is an even
number. Each successive bay adds two seconds. Across the floor only 67
different subtotals occur, from 12 through 144 in steps of two.

A byte array indexed by seconds repeats each work-unit value 15 times.
For each shelf level, slicing that array with stride two starting at the
first subtotal plus the reach allowance gives all 67 answers. Copying
that column to both sides makes a strip of 16 entries per subtotal.
Each aisle takes 32 consecutive rows from the strip. Joining these slices
in ticket order gives 16,384 bytes. Gathering by the current frame's
tickets preserves repeats and order. No later frame is needed.

A general runtime could use this approach when a pure operation has
a small, declared integer domain. It can combine the final projection
with the score and store only the observable result. Equal strides and
irrelevant fields allow shared construction when their equivalence is
proved. Sampling a few matching answers cannot establish that property.
Even with little input repetition, tickets may share the same underlying
subtotals. A large or sparsely used domain can make building the full
table more expensive than evaluating the requested items.

Run `check.py` without arguments to check both streams, reversed frames,
a worked example and every legal ticket against direct evaluation and
an independent coordinate calculation.
