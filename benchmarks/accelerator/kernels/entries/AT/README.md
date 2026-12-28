# Deferred indexing for online maps and rankings

A cold frame runs two nested built-in `map` loops. For a watched score,
`itertools.repeat` supplies the same bound field lookup to every call.
When the frame fits, save its input tuple, final values and reply. An
identical valid frame needs only an equality check. For example, if a
caller sends the same keys ten times and then reverses them, the first
ten frames can avoid building a source index entirely.

On a different frame, probe up to three positions for overlap. If reuse
looks likely, build the index from the saved keys and final values, or
use the existing index. A single `operator.itemgetter` gathers a tuple in
input order. A dictionary's `__missing__` computes and inserts the final
value on the first miss. A singleton uses direct lookup. For a cold frame
of at least 48 items with at most 20 distinct keys in the first 32, map
the distinct keys once and gather the results. The probes select a method
only. Both methods evaluate every required position exactly, including
duplicates, under the pure callback contract.

## Watched fields and ranking

The stream owns a copy of the fields. A second dictionary records each
field's value on its first read across the whole cache. Repeated reads
use ordinary dictionary lookup. After applying replacements, check the
smaller of the changed and recorded field sets. If every recorded value
still agrees, deterministic evaluations follow the same branches and
read the same values. This explains why edits to unread fields are safe.
A mismatch discards all keyed results and the record of reads before
recomputation. Empty frames still apply edits.

Ranking works on positions. The first maximum, stable heap selection or
stable descending sort preserves the earliest position on ties. A saved
ranking remains valid when the complete new vector of final values
equals the old vector, even after a change in which fields were read.
In that case the new read record still governs future edits.

## Costs and transfer

For n positions, capacity C and F fields, persistent storage is O(C + F)
references. An index that grows beyond C is cleared. Every retained frame
has length at most C and its keys are included in any surviving index.
No intermediate score cache is kept. Zero capacity retains only callback
configuration and private field state. Temporary storage is O(n + C + F).

With ordinary hash costs, d field replacements take O(d) plus up to
O(min(d, r)) checks for r recorded fields. Clearing cached data can cost
O(C + F). Probing an unindexed frame or indexing it costs O(C) worst
case. Gathering costs O(n) expected plus one callback pair per distinct
miss. Direct mapping uses n pairs. Fresh ranking costs O(n) for k = 1,
O(n log k) for 1 < k < n / 16 and O(n log n) otherwise. Integer size
and callback work affect these bounds.

The deferred index can sit behind production input validation. It saves
index construction on one-off ordered frames and allows bulk lookup
after a reorder. Misleading samples can waste a scan or trigger many
Python miss calls. Frequent spills lose reuse. Local field changes can
invalidate unrelated keys, and distinct keys sharing a score still pay
separate post calls. These tradeoffs need workload measurements.

Run `python3 -B check.py` with assertions enabled. The checks compare
both output modes against direct evaluation and revisit saved replies
and inputs after later frames.
