# Museum staffing batches

A single relief query follows its route without allocating a station index,
circuit list or prefix sums. After the first departure it is on the gallery
circuit. One lap gives the cost of every further lap. Multiple queries
still share an index.

Staff rotations accumulate contact minutes while tracking the shift.
Returning to the original shift at a schedule boundary permits skipping
whole cycles without preparing phase offsets. A partial cycle can repeat
some work. Shows share one array of staff and preparation totals. Tours
use counts of intervals and transfers. These shortcuts assume the
generator’s fixed staffing rules.
