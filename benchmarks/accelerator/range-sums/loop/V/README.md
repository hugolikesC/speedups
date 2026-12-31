# Cutting layered bookmark samples from a ribbon roll

A workshop makes a display sample for each pair of distinct ribbon lengths in its catalogue. A long backing strip carries a shorter overlay. Both come from the same roll. The result is the total ribbon to unwind in millimetres, including a trimming allowance on each strip.

The catalogue starts at `base_mm` and adds `step_mm` for each successive length. For each backing index, the inner loop selects every smaller index. With three cut lengths of 82, 87 and 92 mm, the three samples consume 522 mm.

A catalogue of n lengths has n(n−1)/2 pairs. Each length appears n−1 times, so the average pair consumes twice the mean cut length. Equal spacing makes this the sum of the shortest and longest cuts. The specialist multiplies that sum by the pair count. Zero or one length produces no samples.

The model ignores roll changes, defects and reusable offcuts. Large catalogues exercise exact arithmetic beyond typical workshop sizes.
