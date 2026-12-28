# Equipment rental reservation staging board

A rental hub packs equipment for eight pickup counters. Staff want the
first k reservations that need staging. Pickup times are absolute
quarter-hour slots from the first opening, with 40 pickup slots per
business day and 96 slots between successive openings.

Each pending reservation scores its packing allowance plus its counter's
transfer allowance minus its pickup slot. A higher score means an earlier
packing deadline. Reservations outside the active queue score −10¹².
The board always returns k IDs, including inactive entries if necessary.
Ties go to the smaller ID.

## Sessions

`cases(seed)` makes a seven-day book of 2,560 to 3,584 reservations and
a board of 16 to 48 places. Four simulated morning hours each contain
several small desk edits, a van schedule change affecting one counter,
four pickup-window closures and an empty refresh. Desk edits change
pickup times, packing requirements or hold status. Only the initial
scores, display size and batches of replacement scores reach the board.

## Online ranking

Call `special(initial, k)` to create an independent board. Each
`apply(batch)` receives distinct ID and score pairs, applies all changes
and returns a complete tuple of IDs. For example, with k equal to two,
suppose IDs 0, 1 and 2 have scores 3, 3 and 2 and all other scores are
lower. The first empty refresh returns (0, 1). Putting ID 0 on hold and
raising ID 2 to 3 in the same batch gives (1, 2).

For n reservations the board stores the integer key `id - n * score`.
One score point outweighs the full range of IDs, so ascending keys give
the required order. The remainder modulo n recovers the ID even for a
negative key.

The first request includes its edits before selection. The board keeps
an exact sorted prefix of at most `min(n, max(32, 2*k))` keys. It selects
a small prefix by heapifying a copy of the keys and popping the smallest
ones. When the capacity covers at least a quarter of the book it sorts
the keys instead.

For later requests, every unchanged key outside the prefix is worse than
the old cutoff. The board filters obsolete entries from the prefix and
adds changed keys at or above the old ranking threshold. If k candidates
remain, those candidates contain the complete answer. Otherwise it selects
a new prefix from all current keys. Edits confined below the cutoff leave
the last reply valid.

Setup stores n keys. A heap selection costs O(n + r log n) for capacity r.
An update scans its batch and may filter r entries, sort the surviving
prefix with new candidates and materialize k IDs. Widespread demotions
can force repeated selections. A full sort costs O(n log n). Storage is
linear in n, excluding replies retained by the caller.

## Checks

Run `python3 -B check.py` here on Python 3.10 or later. It compares every
reply with a stable full sort, including interleaved boards, ties, empty
requests, extreme scores, complete replacement and saved replies.
