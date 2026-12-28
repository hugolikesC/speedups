# Two-stage maps and stable selection on the first job

Call `run(score, post, k, payload)` with the initial field pairs and a tuple
of frames. Each frame contains replacements and an ordered tuple of integer
items. Empty initial fields select a one-argument score. Otherwise the score
receives the item and a reader for the current fields. Callbacks must be
pure and total. A zero k returns all final values. Positive k returns the
best k positions, with earlier positions winning ties.

## Spending work only within the call

A single short batch goes straight to the callbacks. Larger batches sample
16 keys across the beginning, middle and end. A nearly constant sample
favours a dictionary that computes the finished value on its first miss.
For mixed samples the code checks the actual distinct count before grouping
and restoring the original order. Overlap with the previous sample can
justify indexing the preceding batch of already computed values.

New keys can still produce repeated scores. On a plain batch the processor
takes the first 16 scores from a lazy map and joins them back to its
remaining iterator. A watched batch can instead sample the scored list.
If at least four of the 16 entries repeat, a separate dictionary computes
each transformation on demand. A disappointing probe defers the next one.
Without a probe or reuse, the plain path composes two maps and the watched
path calls both functions in a comprehension.

For example, the first batch in the phase check has 160 distinct inputs
with scores given by the remainder modulo four. All 160 scores are needed.
The first 16 already contain all four remainders, so just four calls to
the second function supply the row. This counts calls and excludes the
cost of sampling, hashing and gathering results.

Every effective field edit discards source reuse before evaluating the
frame, including when that frame is empty. The second function depends
only on its integer input, so its entries remain valid. Sample matches
only choose a strategy. Reuse always requires exact equality of keys or
entire rows. No table survives the job.

## Selection without a trained cutoff

For small k relative to a row of length n, sample final values with a
stride of `isqrt(n // k)`. The sample contains at least k positions because
the stride cannot exceed n divided by k.
Its kth largest value is a guaranteed lower bound on the true kth value.
Stably sort positions strictly above that bound, then fill any vacancies
with the earliest positions at equality. Successive tie searches continue
after the previous match, so together they scan at most one row.

## Costs and checks

Under ordinary integer hashing, mapping and gathering take expected linear
work in the number of positions plus field setup, edits and callback work.
Scratch storage scales with the field count and the largest row, apart from
the size of the integers and returned results. Sorting can still cost
O(n log n) when the sample lands on low values. Local field edits discard
unaffected scores too. Repetition outside a sample can go unnoticed, and
brief runs of duplicates can invite an index that rarely pays off.

Run `python3 -B -bb check.py` to compare against fresh evaluation and a full
position sort, including changes of branch, empty frames, large signed
integers, misleading rank samples and seeded random inputs.
