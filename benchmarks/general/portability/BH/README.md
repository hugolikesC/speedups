# Room calendar dispatch

A coordinator opens a calendar grid to see the first pending action in each
room and day. Each batch uses a frozen queue for one week. The queue puts
higher priorities first, breaks ties by ascending ticket number and processes
a removal before publication on the same ticket. Reprioritizing work produces
a new snapshot. Looking up a cell leaves the queue intact.

A row holds seven integers in this order.

| Fields | Meaning |
|---|---|
| 0, 1 | Current priority and ticket number |
| 2 | Action, 0 for removal or 1 for publication |
| 3, 4 | Previous day and room |
| 5, 6 | New day and room |

Days run from Monday 0 through Sunday 6. Rooms 1 through 48 occupy four
floors of twelve rooms. A missing endpoint uses two values of -1. The
endpoint selected by the action must exist. A move creates two actions
with both endpoints populated. For a move from Monday room 1 to Sunday
room 48, the removal belongs to cell 1 and the publication to cell 648.

`project(row)` packs the selected endpoint as 100 times the day plus the
room. For each requested integer, `special(rows, requests)` returns the
first matching zero-based row index or -1. Repeated cells retain their
places in the answer tuple. Out-of-range keys and unused addresses miss.

## Generated inputs

`cases(seed)` uses a local pseudorandom generator. The ordinary queue covers
336 to 399 weekday tickets for bookings, cancellations and moves. Monday
tickets get a priority boost. The display includes four pinned cells and
one floor's seven-day grid, including a quiet weekend.

The adverse queue comes from closing a floor for five weekdays. Each
affected room has six to eight meetings per day to relocate to a backup
floor or cancel. Earlier dates get higher priority on average. An incident
view covers all 48 rooms for two adjacent weekdays. Actions cluster on two
floors and many requested cells have no work pending.

## Baseline and checks

The baseline allocates 700 entries per call and scans the queue backwards.
Each write replaces the index for its cell, so the earliest occurrence
survives. With R rows and Q requests this takes O(700 + R + Q) work and
700 index entries plus the answer. The table depends on a small fixed
address range. Sorting is part of preparing the supplied queue. The task
does not allocate rooms, check time conflicts or maintain a live index.

Run `python3 -B check.py` here. The checks compare exact answers against
a forward search on day and room pairs for both seeds and priority changes.
