# Reading overlapping assignments

A turn on one line uses the original horizontal position to compute the vertical position. Splitting the same formulas across two lines makes the second assignment read the updated position. The first two cases isolate this difference.

Other blocks copy one offset into two destinations that later diverge, rotate position and velocity in a different order from the declared names, and reset a source after copying it. Similar names distinguish case, digits and underscores at the coefficient limits. A twelve-line block mixes augmented updates with repeated writes. A ten-way cycle ends with a smaller overlapping turn.

Run `python3 -IBS -bb check.py`. The checker walks the arithmetic syntax on integers. Zero and the standard basis recover every affine row and check bounds after each line. Another 32 distinct vectors per block compare the recorded rows with direct numeric results.
