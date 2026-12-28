# When an ordered byte lookup transfers

The reusable condition is **one order shared by many byte fields**. A
256-byte source slice is a good lookup table when many consecutive outputs
use it. The main risk is losing that locality. Even a minimum number of
tables can leave an expensive Python planning pass, overlapping slices and
many fragments to join. A second risk is a small field count, which leaves
few opportunities to repay setup.

The competitor keeps byte translation where it fits, with different ways
to discover the order. For scheduling it clears weekends by strided writes
and uses `itertools.compress` for both the complete day list and offsets in
aligned blocks. For ranking it retains a stable sort. A narrow permutation
already fits a single table, leaving little scope for a different algorithm.

For a resize from width W to N pixels the planner knows the boundaries.
The first output sampling position L or higher is
`(N*L + (W-1)//2)//W`, clipped to N. To get the low bytes of all source
positions, put the odd numbers 1 through 2N−1 in separate integer digits.
With D equal to 2N, choose a power P of 256 at least D² and multiply by
`ceil(W*P/D)`. After scaling back down, the upward error for each odd
number is less than 1/D. The next integer is at least 1/D away, so every
floor is exact. Digits have base at least W times P to prevent carries.
This trades per-position Python arithmetic for a wide integer division,
multiplication and extraction. Their cost grows with the output size.

**A short outlier can hide useful locality.** For eight fields of 512
bytes, request index 511 once, then indices 0 through 255 four times.
The submitted planner declines at the second request and uses 8,200
scalar subscripts. The competing planner splits 16-bit indices into
page numbers and offsets. It accepts two runs of lengths 1 and 1,024
and uses 16 translations plus joins. This challenges the fallback rule.
It leaves the minimum-cover proof intact. The alternative uses a
three-position midpoint probe and a run budget, so a misplaced sample
or a cluster straddling a page boundary can still defeat it.

For scattered picks the competitor changes layout. It interleaves up to
eight fields, gathers entire unsigned words with one `itemgetter`, packs
in the same native order and extracts the lanes. Repeated positions remain
repeated. The eight-field warehouse job needs 3,000 word reads in place
of 24,000 individual byte reads. It also stages a 32,768-byte transpose,
boxes large integers and packs 24,000 bytes before separating the final
fields. Those costs can erase the gain, especially for sparse orders.
Small or sparse groups can use the scalar gather directly.

Run `python3 -B check.py path/to/trial.py` with the trusted reference.
The comparison checks exact types and full answers, including ties,
repeats and partial blocks. These work counts give no elapsed-time ranking.
