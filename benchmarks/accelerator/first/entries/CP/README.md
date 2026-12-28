# Reuse the work exposed by each stage

Duplicate inputs and duplicate intermediate scores are two separate
opportunities. For example, a catalog can have distinct product IDs that
all produce the same box count. The planner can then evaluate the box
conversion once. When several orders also repeat a product ID, it can
share the product calculation first.

## First frame

A single short request of fewer than 16 positions takes a direct path.
Otherwise the planner looks for repetition in the input keys. For more
than 64 positions it first checks a short prefix and a spaced sample. If
those are all different, it skips building a full dictionary. A possible
repeat triggers an exact count of distinct keys. The grouped path needs
at least one quarter of the positions to be repeats. A full count can
also prove a sequence constant.

The resulting scores are the real inputs to the next stage. The planner
applies the same decision to those values without rerunning the first
stage. A lookup expands the converted results in the original order at
each grouped stage. Every position therefore receives the same value
as direct evaluation. The sample affects the work and never proves two
keys equal.

## Later frames

Reordering can justify turning the previous answer into a lookup. Three
membership probes decide whether to try this. Every missing key still
runs the calculation. A change to more than half the fields, or one
field with more than half the cached keys as readers, favors rebuilding.

On the first effective edit to a watched lookup, all entries without
read records are discarded. During reuse each field records the keys
that read it. A replacement invalidates those keys before the next
lookup. If no recorded field has changed, deterministic execution follows
the same branches and obtains the same values. A changed branch registers
its new reads. Old subscriptions on other fields can cause extra misses.
The conversion lookup remains valid across edits because its only input
is the exact score. All state belongs to one job.

Rankings use final values at the original positions, so repeated keys
occupy separate places. Selection sees positions in ascending order and
preserves that order for ties. An unchanged final tuple permits reuse
of the prior ranking.

## Costs and limits

For N positions, grouping and expansion take expected linear work under
ordinary dictionary costs, plus callbacks and processing field reads.
Ranking costs at most O(N log N) comparisons. Temporary tuples can hold N
entries. Across frames, storage includes the returned answers, retained
distinct keys and intermediate scores, and the recorded field and key
pairs. These sets can grow throughout a job.

A periodic sequence can hide repeats from the sample. A few apparent
hits can also precede a stream of misses. With cheap callbacks, building
tables, recording reads or even materializing the intermediate tuple can
cost more than the calls saved. The checks compare against fresh evaluation
and a full position sort on hand examples and seeded jobs.
