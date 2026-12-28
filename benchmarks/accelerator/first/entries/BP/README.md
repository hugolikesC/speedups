# Reuse scores and repair the previous ranking

A display may show the same ordered list for many revisions while a few
underlying values change. A change to a low scoring entry often leaves the
top positions intact. This implementation checks that possibility using the
last winning score as a threshold. Everything starts empty on each call.

## First frame and later requests

A single frame needs no dependency tracking. For 16 or more positions the
implementation builds a dictionary of distinct items. If at most half the
positions are distinct, it evaluates each key once and restores duplicates
by lookup. Otherwise it pays for that scan and evaluates directly. These
size choices are heuristics.

For longer jobs, each first lookup computes the item's final value and
records the item in a set for every field it reads. A second dictionary
shares the result of post across equal raw scores, including scores produced
by different items and revisions. A real field change removes its set and
invalidates those items. Multiple changes take effect together. Missing
items are evaluated only when requested.

A cached score stays valid if every field it read is unchanged. With pure
callbacks the same item then makes the same decisions, including which
field to read next. A newly evaluated item registers its current reads even
when the final result stays equal. An older branch can leave extra entries
in other field sets. They can trigger redundant work, and each drained
entry can be charged to a previous read. This avoids a second index for
removing obsolete dependencies.

## Reusing a reply

An equal item tuple preserves all positions, including duplicates. After
a layout change, a membership set is built only if that layout repeats with
invalidations. Inactive items are evicted when invalidated. For a request
for all values, any changed final value requires gathering the reply again.

For a ranking, suppose the last winning score is 10. An edit from 2 to 9
cannot add a winner. An edit from 12 to 14 may reorder winners. If every
changed value stays strictly on its original side of 10, positions tied
at 10 keep their places at the boundary. Only the old winners need sorting
when a higher value changes. Fresh ties use the original position. Any
change touching or crossing 10 triggers a full selection. Unchanged replies
can be shared because the output tuples and integers are immutable.

## Costs and limits

Even a replay may compare all n items. With ordinary hashing, gathering
and tracking take expected linear work in total positions, initial fields,
updates and recorded reads, plus callbacks. Large integers and hash
collisions can raise those costs. Selection uses a linear maximum for one
winner, a heap for 16k < n, or stable sorting otherwise. Their worst case
comparison costs are O(n), O(n log(k + 1)) and O(n log n). Repair sorts
at most k winners.

Beyond replies and one frame of working space, storage grows with distinct
items, raw scores, fields and recorded item and field pairs across the job.
Unique inputs with cheap callbacks can waste both dictionaries. Frequent
changes to a shared field can invalidate everything, and shuffled layouts
force gathering and selection even when individual scores are reusable.

The standalone check compares both modes with direct evaluation and full
sorting, including conditional reads, threshold ties and seeded jobs.
