# Mapping a cycle once

Each stage counts the first key. Its next two occurrences suggest possible
cycle lengths, including cycles where that key appears twice. Counts can
reject a shift cheaply. Exact equality of the overlapping slices proves
that the prefix repeats, possibly ending partway through a cycle.

For irregular data, repeats of the first key or nearby matches at the end
or middle can trigger an ordered dictionary. We map distinct keys if that
removes at least one eighth of the positions. Two-item batches use direct
comparisons.

The second stage runs on the reduced first-stage results. Replaying both
reductions in reverse order restores every position. Purity and homogeneous
primitive keys make sharing safe even when only intermediate values recur.

Two identical leading keys followed by thousands of unique ones cause the
mapper to build and discard a dictionary. Cheap callbacks can also make
the extra scans and temporary tuples costly.
