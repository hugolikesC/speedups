# Reuse the first batch while computing it

Call `run(score, post, k, payload)` with pure integer calculations. Each
frame replaces fields before any evaluation. A zero k returns all final
values. A positive k returns positions in descending final score order,
with earlier positions first on ties. All tables belong to one call.

## Where work is shared

A sample of at most 64 input positions suggests whether to group equal
keys. On a sufficiently large batch the processor also takes up to 64
**needed** raw scores from the iterator. It feeds those same values into
the second stage, followed by the untouched remainder. Frequent raw
repeats enable a separate table for `post`. During a full pass, adding
more than three new entries per four input positions retires that table.

For example, the first batch in the grid check repeats keys 0 through 63
four times. With a score equal to the remainder modulo eight, grouping
takes 64 score calls and the post table takes eight calls for the 256
positions. This follows from the sample and the exact keys in this example.

An unchanged order can reuse its reply. A changed order with apparent
overlap can keep the existing grouping or turn the previous ordered
answers into a lookup table. The decision examines the ends and sometimes
the middle of the new order. A sampled match never substitutes for a
lookup by the complete key.

## Edits and ranks

Before computing a watched batch without an active index, the processor
can inspect the next frame's edit count and key overlap. If an edit
touching at most half the fields is coming and overlap looks likely, it
records which keys read each field. Otherwise any effective edit discards
untracked source results. A pure post result remains valid for its raw
integer across field changes.

A changed field removes every cached reader. If no recorded read changed,
a deterministic calculation follows the same branch and obtains the
same result. Recalculation registers new reads even when its result stays
equal. Old links can cause extra invalidations.

When the index still covers exactly the same order, only invalidated keys
need repair. A changed value strictly below the old kth score both before
and after repair cannot move a winner. Changes touching the cutoff force
a fresh selection. Identical input keys necessarily tie. For small k,
enough copies of the maximum can fill all places in one forward scan.
Other rankings use stable heap selection or sorting.

## Costs and limits

With ordinary hash costs, mapping work is linear on average in initial
fields, frames, positions, edits and recorded reads, plus callback work.
Invalidations consume links created by those reads. Ranking n positions
costs up to O(n log(k + 1)) with a heap or O(n log n) with sorting.
Beyond the field state, largest batch and replies, storage is linear in
retained source keys, distinct raw scores and field-to-key links. Large
integers and hash collisions can increase costs.

A periodic input can fool the sample. Rare repeats can go unnoticed, and
a concentrated prefix can precede unique scores. Cheap callbacks, broad
edits or changing dependencies can make direct evaluation preferable.

Run `python3 -B -bb check.py` to compare against independent full evaluation
and sorting, including branch changes, ties at the cutoff and empty frames.
