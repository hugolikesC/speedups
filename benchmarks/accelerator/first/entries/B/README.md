# Reusing work inside the first job

`run(score, post, k, payload)` takes a complete job of integer requests.
With empty initial fields, the score takes one item. Otherwise it also
gets a reader for the current fields. Each batch replaces fields before
scoring. Both callbacks must be pure. The function returns every frame
in order and keeps no data for a future call.

## One table for a fixed calculation

A key can appear once per frame and still repeat many times over the job.
For plain jobs and watched jobs with no edits after the first frame, one
insertion-ordered dictionary collects the actual keys across all frames.
The first replacements take effect before scoring. The dictionary keeps
its original keys and order as its values are filled with final answers.
This needs one score per distinct key on the table path. No separate
array of unique keys or lists of duplicate positions are needed.

For changing fields, a dictionary computes missing answers on demand.
Each field records the keys that read it. Changing its value removes
those answers and drops that field's set. Other sets can retain old
entries. This can trigger an extra eviction when a branch changes, but
every field used for a current answer remains covered. A deterministic
score that sees the same replies must take the same branches. The raw
score alone determines the second stage, so its results remain valid
across edits.

`itemgetter` gathers the current answers in request order, including
duplicates. Repeated layouts reuse the gather operation. With no eviction
they can also reuse the entire immutable reply. Positive k selects the
highest final scores, breaking ties by earliest position. The code uses
stable sorting or heap selection. When enough positions share the
maximum, successive searches for that value scan disjoint ranges.

## Upfront work and trade-offs

Jobs with at most eight positions use a direct loop. On long jobs with
at most 128 frames, two strides sample up to 512 positions across the
job. A sample with no duplicates skips the full key index. Otherwise
the code generally counts distinct keys and takes the direct path if
more than seven eighths of positions are distinct. A heavily repeated
sample can skip that count on changing data.

The direct and fixed paths can also reuse projections. The first 32
scores of a sufficiently large evaluation pass feed the real output.
At most 24 distinct values in that prefix enable projection caching.
No extra callback calls are needed to make the decision.

For N positions across F frames, discovery and gathering use expected
O(N + F) work under ordinary hashing. Extra costs include callbacks,
field updates, recording reads and ranking. Each removed subscription
was previously inserted by a read. Ranking a frame of length n takes
at most O(n log n) work. Besides replies and the field snapshot, memory
can include the distinct source and raw keys, field and key pairs, F
frame references and a frame of temporary values.

A sample can miss later repetition. A repetitive prefix followed by
unique scores can grow an unhelpful projection table. Broad edits can
invalidate nearly every watched key. For cheap callbacks these costs
can outweigh reuse.

Run `python3 -B -bb check.py` for hand examples, seeded comparisons to
full recomputation and checks of empty, changing and ranked batches.
