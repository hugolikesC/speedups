# Summing woven rug mass by backing width

This control assumes the fixed panel, roll, glue and tape columns and the original three comparisons. Rows may repeat. All arithmetic uses signed Python integers, including physically unlikely negative dimensions.

Group glue lots by surface. For each roll, add its number of compatible lots and their combined dry density, including the backing once per lot, to its width bucket. Group tapes by palette, recording their count, twice the sum of linear densities and the sum of each density times its own overlap.

Sort the compatible roll widths once. Assign each eligible panel to the narrowest sufficient width, caching that destination for repeated thresholds. Accumulate panel and tape mass plus area weighted by tape count, always using the original dimensions.

Sweep widths downward. Include equal rolls first. Multiply panel and tape mass by cumulative choice count and weighted area by cumulative density.

For N rows, W compatible widths and H distinct thresholds requiring binary search, expected work is O(N + (W + H) log(W + 1)). Auxiliary space is O(N). Unique widths limit reuse.
