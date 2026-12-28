# A picking board for a community workshop

Before a two-hour session, the coordinator wants up to five outstanding
requests that can start soon. Each frame supplies a complete bin movement
log, four nonnegative tool release times in minutes from opening and a
queue of at least five tickets.
The reply gives complete packs in each bin and a shortlist of ticket
numbers, tools, earliest start minutes and pickups by bin.

Each ticket is an independent option. Selecting several for the board
does not reserve their stock or tools. A confirmed allocation must be
reflected in the next log and bookings.

## From bin scans to available packs

Each byte is one piece received (uppercase) or issued (lowercase).
Each material has a west and an east bin, in that order.

| Material ID | Stock | West | East | Pieces per pack |
| --- | --- | --- | --- | --- |
| 0 | Rails | A | B | 2 |
| 1 | Panels | C | D | 2 |
| 2 | Blocks | E | F | 4 |
| 3 | Dowels | G | H | 6 |

The document scanner counts net movements in A through H order. Adding
signed balances works for every split, even when a fragment starts with
an issue. Only after merging does the transformation clamp negative
balances to zero and count complete packs per bin. Pieces from different
bins cannot form a single pack. An extra loose piece can leave every
field used for ranking unchanged.

## From packs to a shortlist

A ticket contains its number and a request for one material ID, a positive
pack count, a tool ID and at least five minutes of tool use. Tool IDs 0
through 3 mean saw, sander, drill and bench. The saw and drill are west,
the others east. Release times follow the same order.

Gathering takes one minute per pack plus two minutes for the near bin,
six for the far bin or nine for both. Prefer one bin when possible and
exhaust the near bin first on a split. A job starts when both gathering
and the existing tool booking finish. Jobs with insufficient packs or a
finish after minute 120 are omitted. Earlier five-minute start windows
win, with queue order breaking ties.

The watched calculation gets the pack counts and bookings together.
It reads the far bin only on a local shortage and the tool only for a
fillable request. Ticket numbers do not affect this calculation. The next
stage needs only the start minute or an infeasible marker. Each feasible
job scores above the marker. The top five positions identify which plans
to reconstruct for display, keeping duplicate requests distinct.

## Running the checks

With the package on the import path, run `python3 -B -S check.py`.
The checks compare both paths to an independent enumeration of pickup
options. A hand example includes a booking change while stock is missing
and a swap of two identical requests with different ticket numbers.

Local updates append movements, correct scan order and revise individual
bookings or tickets. Turnover replaces the whole session. The direct path
counts bytes with built-ins and stably sorts feasible plans. Matching log
fragments, tracking fields and reconstructing finalists can cost more than
fresh calculation, especially when the session changes completely.
