# Reuse contiguous results and surviving top positions

The stream stores one ordered sequence of keys and its final values when
they fit. On an exact repeat it can return the saved result. Otherwise it
looks for unchanged ends or a sliding window. It verifies every proposed
slice by tuple equality. Repeated keys can mislead the anchor search, in
which case the ordinary mapping path is sufficient. The common-edge
search halves its uncertain interval and compares only undecided slices.
The total slice length is linear.

For cheap plain callbacks, a mostly distinct sample can select two direct
map loops. This defers creation of a dictionary until a later request
needs individual key lookups. On a local edit only the gap between
verified runs needs evaluation. Sample counts influence cost alone.

## Ranking a splice

Keep a few more leading positions than requested. Suppose s of those
positions survive in verified runs that preserve relative order. Every
survivor still precedes every copied position outside the old leading
set. Their final values are unchanged, and the position order that
resolves ties is unchanged too. Consequently the first s places in the
new ranking can all be found among those survivors and the inserted
positions. Translate the survivors to their new offsets, add the new
positions, put them in index order and stably sort by decreasing value.
Retaining the first s preserves the same guarantee for the next frame.

For example, with 128 positions and k equal to 7, a fresh ranking saves
15 leaders. Replacing one position leaves at least 14. At most 16
positions enter the reduced sort. The kernel falls back to a full sort
when too few survive, the edit is broad, k is large or a rotation
reorders the runs. Verified equal slices of final values also suffice
when the keys or dependencies changed. This last rule transfers to a
runtime that already computes transformed columns and wants to avoid
sorting them all again.

## Short periods

The kernel tries up to three candidate periods no longer than 128.
A full tuple comparison proves a repeat, including a possible partial
last copy. Evaluating one period suffices. For ranked output, sort its
offsets and group equal values. Visit the copies of each group in
increasing position order, omitting offsets past the end. This preserves
ties across copies. Only the period needs to fit for ordered reuse.

## Dependencies and limits

Each watched lookup registers its key against every field read. Changing
a field evicts its users and disables copying the old keyed runs. A
retained calculation would see the same replies up to any proposed
first different read, so deterministic branching makes that difference
impossible. Old branch subscriptions can cause extra evictions.
Postprocessing depends only on the raw score and has its own cache.

With capacity C and F fields, retained keys, ordered positions and
post inputs are each bounded by C. Overflow clears the relevant cache
or restricts it to the current unit. The reverse index can hold F times C
edges plus the field table. Capacity zero uses direct evaluation after
period detection. In-frame tables can temporarily grow with the current
request. No prior reply is mutated.

For n positions, copying and verification can still take linear work.
A full sort costs O(n log n). A splice with g inserted positions sorts
at most s + g candidates after scanning the saved leaders. Periodic
ranking of width p costs O(p log p + k) after verification. These bounds
exclude callback work, integer size and dependency maintenance. Hashing,
slicing, broad invalidations and repeated unsuccessful probes can
outweigh the saved calls.

Run `python3 -B check.py` for direct differential checks of both output
forms, field changes, cache limits, translations, periods and ties.
