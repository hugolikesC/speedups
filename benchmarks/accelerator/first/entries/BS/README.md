# Stable ranking of equal runs

The first frame starts with a private field dictionary and no score index. Two
short probes look for adjacent equal items. If both probes agree within their
own stretch, the processor groups the actual input by consecutive equal keys.
For a full reply it repeats each result by the length of its run. For ranking
it records the final score, start and end of each run. A stable descending
sort orders these records by score. Expanding their position ranges stops
as soon as the reply contains k positions.

For example, one check uses runs of 80 sixes, 30 fours, 80 sevens, 18 nines
and 22 sixes. The score is the input and the second stage divides by two
with rounding down. The first frame needs four distinct scores and sorts
five runs. For 150 winners, positions 190 through 207 come first, then
0 through 79 and 110 through 161. The separated runs of sixes and sevens
tie after rounding. Stable sorting preserves their input order, and each
range emits positions in increasing order.

The same run test applies to projected scores when distinct inputs produce
long stretches of equal results. This still pays for projection. A single
winner uses the first maximum. For a short reply from a long sequence,
enough copies of the maximum let successive searches emit just those
positions. Each search resumes after the last hit. Otherwise the general
fallback sorts positions stably. A uniform input verified by a full count
can return the first k positions without evaluating a callback.

## Setup and edits

Scattered duplicates in a prefix or hits at both ends of an existing table
also select memoization. The table gathers results in input order and
shares the post calculation by exact raw integer. Other frames can go
straight through both callbacks. Sampling only selects a method. It
never certifies equality of unexamined values.

Watched table misses register the source key with every field read.
A changed field removes all its registered keys before evaluation.
An unaffected key must follow the same branch because every read on its
previous path still returns the same value. Old registrations on other
fields can cause extra removals after a branch switch. Consecutive equal
requests reuse the entire reply only if no field value changed.
All state belongs to one call.

## Costs and limits

For n items and r runs, grouping scans n items and ranking takes
O(r log r + k) work after grouping, excluding callback costs. With m
positions different from a common score, the projected sequence has at
most 2m + 1 runs. The probes can miss this structure. They can also land
on isolated repeats, leaving almost n runs to process. A repeated prefix
followed by unique keys can make the dictionary more expensive than
direct evaluation.

The run iterator temporarily materializes one run to count it. Storage
also includes the run records, replies and any projected tuple. Job-local
tables can grow with distinct keys, raw results and observed key-field
pairs. Lookup costs assume ordinary integer hashing. Large integers or
many collisions can add work.
