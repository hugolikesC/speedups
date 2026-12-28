# Propagating changes through a nearly flat ranking

The stream accepts plain or field-dependent scores and returns all final
values or the leading positions. Every callback sees the current frame.
All stored state belongs to one instance.

## Three equality checks

1. Apply every replacement before scoring. Only changed integers invalidate
   readers. Each field has a set of source keys. Reading a field registers
   the current key, including on a repeat calculation that returns the same
   score. If none of a key's previous reads changed, its deterministic
   execution follows the same path. Repeated keys share that execution.
2. Cache the post function by its exact integer input. Store only the final
   value per source key. With the same ordered items, equal final values
   let the stream return the prior tuple even when a branch or a raw score
   changed. For a new order, gathering values by key preserves duplicates.
3. For a nearly flat ranking, remember the frame length, the number of
   positions above the common score and the score-ordered list of all
   exceptional positions. Equality of these three pieces proves equality
   of the entire rank order, even on a different numeric scale.

## Ordering exceptions

For a large requested fraction of a retained frame, a sample proposes a
common value. An exact count must leave at most one exception per 32
positions. Sort exceptional positions by index, then stably by decreasing
score. Output the high exceptions, fill the middle with ascending intervals
of ordinary positions and append low exceptions as needed. For example,
scores of 7 everywhere except 11 at position 5 and 2 at position 1 begin
with positions 5, 0, 2, 3, 4, 6. The ordinary index prefix needs at most
k plus the exception budget. Later ordinary positions already have k
ordinary predecessors.

On unchanged items, revisit the old exceptions and locate newly exceptional
keys with tuple counts and forward index searches. This avoids storing a
position list per key. More than two entering keys or too many exceptional
positions triggers a fresh gather. The general alternatives are a maximum
scan, heap selection and stable sorting. Sampling can miss the dominant
value without changing any answer.

## Costs and limits

For n positions and e exceptions, discovery scans n values. Repair checks
e old positions and can scan the items twice per entering key. Ordering
costs O(e log(e + 1)) plus O(k) for a newly assembled reply. Equal rank
descriptions avoid that assembly. Comparing equal input tuples can still
scan n positions. Dense sorting costs O(n log n). These bounds assume
ordinary integer operations and expected dictionary costs.

Source retention takes the first distinct keys of the current order up
to capacity. Post retention is separately bounded. No ordered frame larger
than capacity survives a call. Zero capacity retains only the field values
and configuration. With F fields and capacity C, dependency sets can hold
up to FC memberships. Obsolete memberships in unchanged fields can cause
extra work until the field changes or the key leaves. This trades exact
removal for avoiding per-key read lists. A layout change may prune all
field sets. Temporary indexes may cover the whole frame.

A reusable production rule is to update dependencies before testing
downstream equality. Otherwise a switch between equal-valued fields can
hide a later update. Run `check.py` to exercise that switch, sparse rank
changes, capacity limits and direct comparisons in all four modes.
