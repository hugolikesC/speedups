# Auditing ordered stock changes across edited intervals

Run `python3 -B audit.py interval.py candidate.py` with two trusted source files. Each engine gets the same requests in order. A mismatch raises an exception and exits unsuccessfully.

## Application and oracle

A dosing carousel executes a list of transfers. A command can home the carousel before rotating it a signed number of positions. Head h transfers h + 1 times the signed dose, with an additional correction of the absolute slot modulo five minus two. Repeating a command keeps its slot fixed.

The reply includes the outgoing head and a summary of the number of transfers, net change and lowest balance after any nonempty prefix. The first visit to that minimum records the tick, slot, head and Boolean homing flag. A join offsets the right minimum by the left net change and its tick by the left length. Ties favor the left side. This describes concatenation exactly, so grouping is immaterial and order matters. An empty request preserves the head and returns the supplied empty summary.

The oracle edits a plain list in order and enumerates the running balances directly. For repeats above 256 visits it uses the number of heads as a period. Multiplying the step by this period gives zero modulo the head count, and homing makes the pattern constant. For each phase the balances form an arithmetic progression. Its earliest minimum occurs at the last occurrence for a negative cycle total and the first otherwise. The check also compares this formula with direct replay on shorter repeats spanning at least one cycle.

## Stresses and limits

The ordinary stream edits a 71-command schedule with five heads and width 11. The adverse stream uses 149 commands and width 17. The single-head case exercises a clipped final block. At eight heads the stream crosses 256 distinct queries, then warms ranges split at 80, 96, 64 and 128. Changing slot 80 affects the right side at 80 and 64 and the left side at 96 and 128. Other edits change which head enters a retained right side. Nine heads exercise the direct range path and long repetitions at many slots. Tests include duplicate edits, dense replacement, empty requests, clears and counts through 2⁶³−1.

Items and summaries are immutable and unhashable. Their comparison and truth tests raise. The audit checks exact reply types, including integers and Booleans, checks mutators for `None`, and checks saved replies and inputs again at stream end.

Both engines matched the oracle on 964 operations each, including 714 queries, 206 repeats, 38 replacement batches and 6 clears. All 1,840 saved replies across the two engines still matched at the end of their streams.

The test covers the reported extrema and totals. Different traces can share these summaries. It does not establish correctness for every reducer. In the candidate, clearing one side of a split or removing powers during edits leaves the insertion counters high. Repeated sparse edits can therefore cause early eviction of useful unrelated entries. This is a potential cost even when answers agree.
