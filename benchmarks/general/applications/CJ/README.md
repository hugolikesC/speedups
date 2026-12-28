# Equipment rental priority queue audit

A rental desk reviews reservations for a shared equipment pool. Priority
tickets should precede standard tickets. Tickets on hold keep their places
outside the active order. Count one inversion for every standard ticket
ahead of a priority ticket. The count is also the minimum number of
adjacent swaps in the active queue needed to restore priority order while
preserving order within each class.

Each export contains 20-byte ASCII rows like `R000042|017|04|02|P` followed
by a line feed. Fields are a synthetic ticket number, depot, rental days,
units and status. The opening queue puts priority tickets first. Between
exports, one to four status changes and three to eight nearby moves reflect
priority upgrades, holds and pickup adjustments. Each seed produces 32
complete snapshots. No edit locations accompany them.

## Exact byte semantics

A vertical bar followed by S and a line feed marks a standard ticket. The
same marker with P marks a priority ticket. Everything else, including H
for a hold, contributes nothing. The audit recognizes these three-byte
markers anywhere in binary input, even with an incomplete record nearby.
It does not validate ticket numbers or inventory availability.

The ordered summary contains the standard count, priority count, inversion
count, first two bytes and last two bytes. For shorter inputs each edge is
the entire input. For example, statuses S, H, P, S, P give two standard
tickets, two priority tickets and three inversions.

The scan counts standard markers before each priority marker. When joining
two summaries, the saved edges identify any marker crossing the cut. At
most one can cross because no two markers overlap. Append it to the left
summary, then add the two inversion counts and the product of left standard
and right priority counts. Truncate the combined edges to two bytes each.
This accounts for every pair exactly once, so either grouping of three
pieces gives the summary of their concatenation.

## Manual implementation

The online audit checks for a line feed and separator at every expected
position and verifies that no extra line feeds occur. It can then extract
the status column by stride. Other inputs use a line scan that ignores the
unfinished final line. Only positions from the first standard ticket to
the last priority ticket can contribute inversions. The audit retains one
status sequence and its counts. Exact column equality allows count reuse
after a move, while the raw edges always come from the current snapshot.

Both scans take linear work and can use linear temporary space. The merge
uses constant space at these sizes. Even a repeated snapshot requires a
layout check and status extraction in the manual implementation.

Run `python3 -B check.py` to check both seeds, binary inputs, all short
strings over the marker alphabet, split records, regrouping and saved
replies against an independent reverse scan.
