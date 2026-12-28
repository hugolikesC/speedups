# Choosing where to reuse work in a two-stage calculation

A batch of parcel counts may contain many copies of the same count. A later batch may contain distinct counts that map to just a few packing sizes. Reusing answers by count helps the first batch. Reusing the second calculation by packing size can still help the second batch.

## Decisions on the first job

A frame with fewer than 16 positions goes straight through both functions unless the preceding reply can be reused. For larger frames the planner examines up to 48 items from the beginning, middle and end. With sample size s and frame length n, it treats d duplicate positions in the sample as evidence for reuse when 4dn is at least s squared. This makes a single collision more informative in a large frame. A second signal is whether at least a third of distinct sampled keys appear in the preceding sample. Both rules are heuristics.

When the inputs look reusable, a job-local dictionary maps each item to its final value. A miss calls the score function and looks up the result in a second dictionary for the post function. With fixed inputs, overlap can justify inserting the preceding frame's already computed pairs directly. When there is no later frame and no existing item cache, duplicates need only a temporary dictionary.

When inputs look fresh, the planner computes the raw scores in order without recording dependencies. It applies the same duplicate test to those actual scores and checks for overlap with saved post inputs. If both signals are weak, it maps the post function directly. Every callback invocation contributes to an actual requested answer.

## Changing fields

Each field records which cached items read it. A real value change evicts those items before evaluation. The first read that could change a deterministic execution path must have happened on the old path too. A surviving entry therefore remains valid. Recomputing an evicted item registers its current reads even if its answer stays equal. Old links on other fields can evict extra entries, which is safe. The post dictionary needs no field tracking because its only input is the raw integer.

If the union of affected keys reaches half the item cache size, the planner drops that cache and its read records. It skips tracking while the same ordered list of field names continues to change. Repeated items can still share a result within each frame. A different edit pattern allows tracking again.

Consecutive equal item tuples share a reply when fields are unchanged, or when the preceding frame was fully tracked and no recorded item was affected. Equal final value tuples also share a ranking. For one winner the first maximum wins. For larger requests a stable descending sort preserves ascending positions on ties.

## Costs and limits

The job pays for field setup, the samples, dictionary insertion and lookup, and a possible pass over the preceding plain frame. Under ordinary hashing, work outside callbacks and sorting is linear in total positions, initial fields, edits and recorded reads. Each discarded link can be charged to an earlier read. Sorting a frame of n positions costs up to O(n log n). Hashing and comparing large integers also depend on their size.

In addition to replies and frame buffers, memory covers cached items, distinct saved raw scores and recorded field-item pairs. These can grow throughout a job. Clustered duplicates can mislead the sample, stale links can cause unnecessary flushes, and repeated edits can suppress useful tracking after a shift in read patterns. Cheap callbacks with distinct outputs can leave only extra work for the planner.

The standalone check compares complete replies against direct evaluation and an independent full ordering by negative value and position. It includes conditional reads, equal-valued branch changes, changing distributions, ties, empty frames and seeded random jobs.
