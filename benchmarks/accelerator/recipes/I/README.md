# Releasing print jobs after proof changes

A small print shop receives a complete export of its production board
whenever a job or proof changes. Several jobs can use one design. The
desk requests a list of job slots, possibly empty or repeated. The reply
contains one byte string per request in order.

The payload gives fixed positive design and job counts, then a sequence
of pairs of journal bytes and requested slots. Slots start at zero. Each
snapshot supplies every field. Records use ASCII, single spaces, LF
separators, no blank lines and an optional final LF. The last record
for each key wins. Here is a one-job journal.

```text
proof-0 7 5
approved-0 7
job-0 0 10 2
```

Design 0 is at revision 7 with five pages. Approval must match that
exact revision. Job 0 calls for ten copies printed on two sides.
The reply is `RUN 0 v7 10x 2-sided 30 sheets`. Round up each copy
separately so that the next copy starts on a fresh sheet. All numbers
use canonical decimal notation. Revisions, pages and copies are
positive and sides are 1 or 2. Use approval 0 before the first sign-off.
A new proof gives `WAIT` until its approval arrives.
A record such as `job-0 hold` returns `HELD`
without consulting any design.

## From journal to tickets

The direct path splits the whole journal into a dictionary and computes
only requested tickets. The document reducer keeps the first and last
line fragments and collapses the enclosed lines by key. A join completes
one line between two LF boundaries, or extends a fragment if one piece
has no LF. Ordered dictionary updates preserve first insertion order
and the final value even when a key repeats across blocks. The completed
summary supplies a fixed tuple of current fields.

The query engine receives only fields that changed since the previous
snapshot, even on an empty request. An active job asks a shared proof
question selected by its current design. A new design can change the
dependencies even if the ticket still says `WAIT`.

Local edits leave other histories and many active questions intact.
Turnover opens a fresh batch with new histories and requests. Block
matching, dictionary merges, comparing every field and tracking reads
can outweigh a fresh calculation, especially on small or unrelated
boards.

Run `python3 -B -S check.py` with the supplied package on `PYTHONPATH`.
