# Skip repeated postprocessing and rank whole runs

The first batch pays for all setup. For a single short job returning every
value, the two functions run directly. Larger batches start with a small
sample of actual keys. Repetition, existing table hits or matching positions
in the previous batch can justify a lookup table. When switching from direct
evaluation, the preceding keys and their computed values can seed it.
Sampling only chooses a method. Every lookup uses the exact integer key.

The two stages have different lifetimes. A real field edit clears the
ordinary score table. A post result depends only on the raw integer, so
different items and different field states can share it throughout the job.
An identical raw sequence reuses the complete reply. When the full vector
of final values is available, equality there can also avoid another sort.

For a fixed item order with sparse edits and at least six frames remaining,
the evaluator can start recording which items read each field. A change
to any observed field triggers a fresh score and fresh reads even if the
answer stays equal. An old subscription can survive a branch change until
that field changes, causing an extra evaluation. Every current subscription
is present. Dropping the layout drops the tracking data.

## Stable ties

If all raw values agree, a ranking needs zero post calls. Otherwise, two
flat stretches at the edges can trigger a scan for exact contiguous runs.
For example, consider 12 copies of 4, eight of -7, 24 of 7 and 20 of 4.
With absolute value as the post function, a cold ranking needs three post
calls for these four runs. A request for ten winners returns positions
12 through 21. Stable sorting keeps the earlier run of -7 ahead of 7.
Expanding each winning interval from its start also preserves ties inside
a run.

## Costs and limits

For n positions and r runs, interval ranking takes O(n + r log r + k)
expected work plus callbacks. Ordinary sorting takes O(n log n), with a
linear scan for one winner. Hash operations assume typical integer keys.
Integer costs depend on bit length. Apart from answers, storage scales
with the largest frame, the fields and the distinct item and field pairs
observed on the current layout. Tables are local to one job.

A repetitive prefix can lead to many table misses later. Flat ends can
hide a highly fragmented middle. A single widely read field can force
all tracked items to run again. Cheap callbacks, frequent reordering or
a short job can leave too little reuse to cover these costs.
