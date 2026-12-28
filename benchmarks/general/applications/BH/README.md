# Basketball possession time and distance

A live court dashboard summarizes the last two minutes of tracking. It
reports how long each roster slot controlled the ball and how far the
handler moved during those samples. Each refresh supplies the whole byte
window. A window can begin or end between the bytes of a sample.

## Format and result

At 20 samples per second, a sample consists of a byte from 128 through
255 identifying slot 0 through 127, followed by a byte from 0 through 127
giving speed in tenths of a metre per second. Slot zero represents a frame
without an assigned handler. The generator gives those frames speed zero.
Every adjacent high byte followed by a low byte counts, including for slot
zero. Ignore unmatched bytes. The rule works even for malformed streams.

The answer contains the first byte, last byte and a tuple of rows in
ascending slot order. Each row holds the slot, number of frames and sum
of speed readings. One frame represents 50 milliseconds and one unit of
the sum represents 5 millimetres of travel. Only slots with at least one
complete sample appear. Empty input returns `(None, None, ())`.

For example, bytes `(5, 130, 10, 131, 9, 130, 7, 133)` yield
`(5, 133, ((2, 2, 17), (3, 1, 9)))`. Slot 2 has two frames and 85
millimetres of travel. The outer bytes can complete samples in a later
merge.

## Workload and methods

Each seed generates two ten-minute periods, each starting with an empty
display followed by 24 refreshes about 25 seconds apart. Five slots on
each side are active at a time. A primary handler receives more touches
while substitutes rotate through the other positions. Some windows end
with half a second of provisional unassigned frames. A later refresh
includes the original observations.

A scan sums frames and distance by slot. A merge adds the two summaries
and inspects the only possible new sample, the pair across the join.
Every adjacent pair belongs either to one input or to that join. This
gives the same result under either grouping of three inputs.

The manual tracker retains the previous window and its totals. It searches
the new window for the old final 32 bytes and checks the entire proposed
overlap for exact equality. On a match it subtracts expired samples and
adds new ones, including one shared byte at each cut for crossing pairs.
It returns a fresh immutable summary when the data changes.

A repeated marker sequence can obscure a useful overlap, and corrections
can invalidate one. A failed check or a short window triggers a full scan.
Searching, verifying and slicing can still take linear work and temporary
space. The tracker keeps one window and at most 128 slot totals between
calls.

Run `python3 -B check.py` to compare against an adjacent-pair reference,
including arbitrary binary splits, maximum-size windows, independent
trackers and saved replies.
