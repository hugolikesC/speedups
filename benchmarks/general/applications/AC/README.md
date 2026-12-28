# Ranking scanned manuals for OCR correction

A document archive shows the 25 manuals with the most pages that still
need optical character recognition (OCR) correction. Each manual keeps
its positional ID. The score is the number of flagged pages. The board
ranks higher scores first and breaks ties by the smaller ID. It always
fills the requested number of slots, even if some scores are zero.

## Workload

The synthetic archive contains 4,000 product manuals. Most have 8 to 72
pages and the longer ones have 80 to 479. An audit draws a flagged count
from zero through one twentieth of the page count, rounded down. About
one eighth of the manuals use a higher ceiling of one third throughout.

Each job covers 56 daily updates starting on a Monday. On ordinary
weekdays, corrections or newly reported problems affect 3 to 18 distinct
manuals. Sampling by page gives longer documents more chances to appear.
Two Friday audits replace all scores, including any that stayed the same.
Weekends request the board without changing it. Every update supplies
absolute replacement scores. The generator supplies no ranking.

## Manual implementation

`special(initial, k)` creates an independent queue. Its `apply(batch)`
method takes the next update and returns an immutable tuple of IDs.
Only the current update is available to the queue. The implementation
also handles signed scores from −10¹² through 10¹² and arbitrary valid k.

For n documents, choose the smallest power of two B at least n. Encode
each document as ID minus B times its score. Lower keys rank first because
a one-point score difference dominates the entire ID range. The low bits
recover the ID even when the key is negative.

Keep a sorted list of up to 2k leading keys. After selection, its worst
key sets an inclusive limit. If every ID fits, the limit covers all legal
keys. Every key outside the list is strictly worse than the limit.
A small batch removes and inserts qualifying keys by binary search under
that fixed limit. Trimming excess keys tightens the limit. As long as k
keys remain, the first k are exact. If every changed ID has both its old
and new keys worse than the previous kth key, the old reply remains valid.

The first request, a batch touching at least a quarter of the archive,
or a depleted list triggers fresh selection. For a small candidate list
this takes linear heap construction and up to 2k minimum removals.
For a larger list the implementation sorts all keys. Setup and storage
are linear in n. Edits that stay outside the list only update keys. List
insertions and deletions can shift many entries, and a changed reply
takes O(k) work to materialize. Repeated demotions can force frequent
rebuilding.

Run `python3 -B check.py` with Python 3.10 or later. The checks compare
each reply with stable full sorting, including ties, signed score limits,
empty requests, reversed update sequences, independent queues and saved
replies.
