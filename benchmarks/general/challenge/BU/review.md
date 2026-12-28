# When moving totals transfer

The useful condition is an immutable source with exact additive
contributions and small endpoint movements. A shift from [x,y) to [a,b)
with x ≤ a < y ≤ b removes [x,a) and adds [y,b). When a − x ≤ y − a,
the two edges together are no longer than the new window. The reverse
shift follows by symmetry. Signed credits work because subtraction is
exact. A search for a multi-byte pattern could cross an edge and would
need extra boundary state.

The challenger uses a cursor per source instead of a fixed set of slots.
Sales resume only when a report grows from the same start. Text counts
use the native bounded byte counter. For local audio, short edges use
inline square updates. These paths need O(S) state for S sources plus
the output and any temporary slices. Concurrent readers of one source
can still displace one another.

For scattered audio the stronger alternative is **one sparse prefix
sweep**. Sort the distinct endpoints per source and maintain the number
of intervals covering the next segment. Sum its squares once if covered,
then save the running sum at the next endpoint. An uncovered gap lies
outside every requested interval, so its contribution cancels.
Return differences in original order. With Q queries, E distinct
source-endpoint pairs and U samples in the union, expected work is
O(Q + E log(E+1) + U + S). Index storage is O(E + S), plus temporary
slice space proportional to the largest covered segment.

**Main failure mode.** Independent seeks remove the locality required
by a moving sum. The submitted strategy can scan windows before paying
again for a full index. The challenger instead inspects up to 16 queries
before scanning audio. A local prefix followed by scattered seeks can
mislead it, and sorting many endpoints can cost more than a dense prefix.
For tiny byte windows even two native counts can cost more than one
direct count. No timing conclusion follows from these work bounds.

Run `python3 -B check.py path/to/trial.py` to compare full tuples with
an independent oracle, including source collisions, repeated endpoints,
empty windows, direction changes and locality reversals.
