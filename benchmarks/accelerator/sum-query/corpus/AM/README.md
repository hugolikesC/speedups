# Line length variation at equal directory depth

How much do the longest lines differ between documents at the same directory depth? The query pairs each layout row with every matching row in the second input and sums squared differences in maximum line length, measured in bytes squared.

Equal depth can span different directories. Byte length does not measure rendered width. Large groups contribute more pairs. Repeated rows count separately. When both inputs describe the same snapshot, both directions count and each self-pair contributes zero.

The specialist groups the shorter input by depth, recording count, sum and sum of squares. Expanding the squared difference lets each remaining row use those three totals. Only identical tuple objects share the single-pass calculation. Otherwise the two inputs are processed independently in expected linear time.
