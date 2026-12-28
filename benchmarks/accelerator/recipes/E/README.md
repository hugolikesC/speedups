# Booking press time after proof changes

A small print shop makes folded booklets. Several orders can use the same
interior artwork with different covers. The scheduler reserves the longest
press windows first, but only after both current proofs are signed. Each
snapshot returns up to the requested limit of tickets in descending order of
five-minute blocks. Queue order breaks ties. A ticket is
`(job_id, sheets, blocks)`. If nothing is ready, the reply is empty.

## Data and booking rules

The setup holds proof rows, order rows and a positive booking limit. Row
numbers are stable zero-based IDs in each table.

* A proof row is `(revision, signed_revision, pages)`. A missing signature
  uses `None`. An old signature does not release a revised proof.
* An order row is `(body_proof_id, cover_proof_id, copies)`. Pages, copies
  and revision numbers are positive integers. The nested queries accept
  integer fields and results up to 10¹⁸ in this example.
* Each frame contains proof edits, order edits and an ordered tuple of
  distinct job IDs at least as long as the booking limit. Each edit replaces
  a complete row by ID. All edits take effect before the queue is read.

The interior and cover use the same stock. Each is imposed separately at
four pages per duplex sheet, rounding up before multiplying by copies. The
shop allows 30 sheets per minute rounded up to whole minutes, one minute per
250-sheet tray refill after the first load and three minutes for setup. For
90 copies with 12 interior pages and a four-page cover, 360 sheets take 12
printing minutes, one reload and three setup minutes. The shop books four
five-minute blocks.

## How the stages interact

`queries` gives each proof a question about signed sheets per copy. Each
job asks about its selected interior, then the cover only if the interior
is ready. A change to a shared proof can affect many jobs. Switching to a
different proof with the same page count can change future dependencies
even when the current answer stays equal.

The resulting sheet counts feed `map` for press minutes and `then` for
booking blocks. Different jobs can share sheet counts or round to the same
minute. `top` returns positions in the current queue. Held jobs score zero
and every ready job scores above zero, so removing zeroes from those positions
leaves the requested ready tickets. The display recalculates the duration for
those winners.

Local snapshots mostly retain the queue. Turnover snapshots replace many
proofs and orders and redraw the queue. The ordinary Python path updates
released sheet counts by row and stably sorts ready tickets. With short
queues or frequent edits, bookkeeping and converting rows into query edits
can cost more than these small calculations.

With the package on the import path, run `python3 -B check.py` for the hand
example and both generated streams under four accelerator configurations.
