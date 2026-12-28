# Customer support handover

A triage board shows the first 50 open tickets during a shift handover.
Higher scores appear first. Ticket IDs are positions in the original
queue, starting at zero, and the smaller ID wins a tie. Each request
replaces the scores of distinct IDs and asks for the complete ordered
list of leading IDs after all replacements.

## Synthetic traffic

Each job starts with 2,800 to 3,600 tickets. An active ticket gets 16
points per urgency level from zero through three, plus one point per
full 15 minutes waiting for support, capped at 48 waiting points.
A ticket waiting on the customer scores -1. Waiting time starts at
zero when the ticket returns to support.

The generator simulates 48 one-minute intervals. Each interval has
12 to 28 reviews that can change urgency, restart a wait or move a
ticket between support and customer queues. Every twelfth interval
adds 80 reviews during a group handover. Most score changes come from
tickets reaching their next waiting milestone. Updates contain only
the final changed score per ticket. A second poll after each group
handover has no edits, giving 52 requests in all.

## Manual implementation

The board copies the scores and sorts once. It keeps the leading IDs
and a reserve, at most twice the requested count in total between
updates. Each entry is ordered by negative score and then ID. The
last retained pair defines an admission boundary.

During an update the board holds this boundary fixed. It uses binary
search to remove each old qualifying entry and insert each new one.
All pairs at or before the boundary are therefore present after the
batch, even when the ticket that set the boundary moved. If too few
remain to fill the display, the board rebuilds from all scores. If
too many remain, it trims the reserve and tightens the boundary.
A batch touching at least a quarter of the queue triggers a full
rebuild instead of many individual list shifts.

A previous answer is reusable when all changed pairs stay strictly
behind the old last visible entry. For example, with scores
`(9, 7, 7, 3)` and two visible rows, the answer is `(0, 1)`. Raising
ticket 3 to 7 leaves that answer intact. Lowering ticket 1 to 6 then
brings ticket 2 onto the board.

Setup and rebuilds take O(n log n) time and O(n) space for n tickets.
An update scans all replacements. Each qualifying change can shift a
linear number of retained entries, including temporary admissions
before trimming. Returning a new tuple costs O(k) for k displayed
tickets. Large displays and frequent demotions can erode the benefit
of keeping a reserve. The method supports the full score range and
uses no future requests.

Run `python3 -B check.py` here with Python 3.10 or later. The check
compares every response with a stable full sort, interleaves independent
boards and rechecks saved answers after later updates.
