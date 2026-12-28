# Range indexes for a complete batch

The competitor sorts nonempty ranges by start and groups them while the
largest start lies before every end in the group. The largest start is a
shared byte. Singleton ranges use direct evaluation. All other groups build
dense local indexes and write results back by original position, so repeated
tokens, empty spans and arbitrary query order are safe.

- **Stock** uses signed byte deltas and prefix balances. Subtract the lowest
  balance from the opening prefix balance. Two running-minimum arrays cover
  the prefix positions on either side of the shared byte.
- **Width** subtracts the prefix through the first glyph from the end prefix,
  then adds the first glyph's standalone advance.
- **Rise** stores the best increase on either side, including the shared byte,
  and checks the right maximum minus the left minimum for a crossing pair.

For Q queries and group lengths U, work is O(Q log Q + sum U). Extra space
is O(Q + max U). The specialized formulas trade memory for constant-time
answers after indexing. Sparse endpoint summaries can be cheaper on long
regions with few requests. Disjoint ranges offer no reuse and still pay for
sorting.

**The main transfer risk is query order.** Suppose two disjoint regions each
contain many ranges covering a shared point. Alternating between regions
forces a method restricted to consecutive overlapping ranges to rescan every
request. Global sorting recovers two groups regardless of interleaving. This
requires an immutable batch with permission to reorder evaluation. It does
not extend to online edits or operations with observable evaluation order.

Run `python3 -B check.py /path/to/trial.py` with the reviewed module to
compare complete outputs, including reordered batches and small independent
oracles. No runtime ranking is inferred from the work bounds.
