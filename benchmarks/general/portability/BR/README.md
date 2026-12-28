# Exporting a support queue status page

A shift handoff shows one row per configured support queue. The three
columns show the longest wait for assignment, the longest time in progress
and the longest wait for a customer reply. Each occupied cell points to
one ticket so the renderer can show its number and time in that stage.
The export includes blank cells even for queues with no open tickets.

The input snapshot consists of four-integer records in the form
`(ticket_number, queue_number, stage, minutes_in_stage)`. Tickets and
queues have positive numbers. Stages 0, 1 and 2 follow the column order
above. The snapshot is ordered by decreasing minutes in stage, then
increasing ticket number. The first record for each cell therefore wins
ties by lowest ticket number. The lookup preserves the supplied order.

`project(row)` gives the integer cell key `3 * queue_number + stage`.
`special(rows, requests)` returns a tuple of zero-based record indices in
request order. A missing cell gives −1. For example, if the first two
tickets are both unassigned in queue 1 and the third is in progress in
queue 2, the keys `(7, 3, 4)` give `(2, 0, -1)` for that three-ticket snapshot.

## Generated snapshots

`cases(seed)` selects 16–24 queues and 768–1,152 tickets. Both exports
request all three stages for every queue in increasing queue order.
Each ticket has a 25% chance of routing directly to the general inbox.
Otherwise the generator picks uniformly among active queues, including
that inbox. The last queue is an idle reserve.

- The ordinary snapshot draws the three stages with probabilities 20%,
  30% and 50%. Elapsed times are uniform in whole minutes from zero
  up to, but excluding, 6 hours, 2 days and 7 days respectively.
- The adverse snapshot represents a batch of incoming tickets before
  triage. Every ticket is unassigned, leaving both later columns empty
  across the page. A separate linear search must exhaust the snapshot
  for each of those cells.

The hand-written baseline builds a dictionary in one pass, keeping the
first index for each occupied cell. With N tickets, Q requests and K
occupied cells, expected work is O(N + Q) and temporary space is O(K)
in addition to the Q replies. Each call rebuilds the dictionary.
The task starts with an ordered snapshot and ends with ticket references.
It excludes database sorting, page rendering and live updates.

Run `python3 -B check.py` from this directory with Python 3.10 or later.
The checks compare complete pages against independent per-cell scans,
including reordered requests, tied waits and missing cells.
