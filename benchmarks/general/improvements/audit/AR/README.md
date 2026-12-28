# One extra space changes how many rows get decoded

Two corrections near opposite ends of an export can leave almost
every record unchanged. The mapper verifies a matching run on each
side, then decodes the entire gap. A successful repair can therefore
keep the row dictionary switched off precisely when it would save a
lot of repeated work.

## A threshold with a visible memory cost

Build twelve search views with sixteen records apiece. Each record
takes 256 bytes including its LF and contains 48 different words.
Only the second and penultimate records change. The intervening twelve
records are identical across views. Add seven spaces after the second
key in every view, then repeat the experiment with eight spaces.
Splitting the text into words gives identical answers for both jobs.

The leading and trailing matches each cover one whole record. The
probe finds the same first record, and the previous last record ends
the new view. The last digit before that record changes, so the suffix
cannot include a second whole record. The two matches total 512 bytes.

| Extra spaces | Bytes per view | Repair threshold | Live row tuples in improved | Live row tuples in direct |
| --- | --- | --- | --- | --- |
| 7 | 4,103 | 512 | 170 | 192 |
| 8 | 4,104 | 513 | 38 | 192 |

At seven spaces the matches meet the threshold of one eighth of the
shorter view, rounded down. Each of eleven updates decodes fourteen
rows after the initial sixteen. At eight spaces the first repair
fails. The mapper seeds its dictionary from the prior view and each
update needs just two fresh row answers. It still splits and looks up
records. With varying padding that shifts the middle, the same test
retained 74 row tuples.

The counts use object identity while all replies are live. They count
distinct retained record tuples, excluding cache entries, temporary
allocations and the references in the view tuples. Every view still
contains all sixteen requested positions. No timing follows from this
comparison.

## A bounded interior check

When two verified outer runs leave a gap in each version, locate the
end of its first row and the start of its last row. Try this only for
nonoverlapping source spans and a nonempty interior in each gap.
Check equal interior byte lengths and then compare the complete spans
at their respective offsets. If they match, reuse the corresponding
slice of the prior reply and decode just the two boundary rows. LF
alignment proves the row boundaries coincide. Pure, position-independent
row evaluation proves the values carry over. A change in the width of
the first edited row can shift the entire interior without invalidating
it.

The audit demonstrates this check for one unchanged record at each
outer edge. It verifies both edges and the full interior before reusing
anything. All three padding histories needed 38 decodes apiece and
produced exactly the same answers as the reference. A general mapper
could take the outer offsets from its existing repair and fall back to
the current gap decoder if verification fails. Comparing a long gap
still reads bytes, and copying a slice still moves references. Restricting
the extra probe to substantial gaps would limit overhead on small edits.

A similar pattern occurs in a dashboard export with a changing batch
summary near the top and an updated status near the bottom. The same
check can preserve expensive per-row conversions between them.
Conversions that depend on a running total would require additional
state validation.

## Reproduction

Run `python3 -B audit.py trial.py improved.py` with the trusted source
files. A separate reference splits on LF, rounds discounts by examining
the remainder, computes extrema from coordinate pairs and deduplicates
lowercase words before sorting. The audit compares every nested type,
value and position and revisits all saved answers after later calls.

For each operation, the audit exhausts triples of lists of zero to two
rows over two records with a shared ending. Each triple is replayed in
a six-view history with both forms of final LF handling. Other checks
cover empty batches, large integers, half-cent rounding, one-point
features, duplicate probes, resets and reversed windows. Both methods
matched the reference on 1,038 jobs, 6,276 snapshots and 9,576 row
positions per method. These finite checks leave longer histories and
other edit patterns open.
