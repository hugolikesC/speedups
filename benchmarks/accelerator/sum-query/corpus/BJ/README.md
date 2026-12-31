# Comparing document lengths from every review point

An editor can start a side-by-side review at the top of either file or at any heading on either side. How much do document lengths differ across these possible starts?

For each ordered document pair, square the difference in line counts and count it once per starting point. The result is a sum of squared line gaps across review points. Files without headings still contribute one starting point each. Repeated rows count separately. The metric uses only metadata and cannot assess textual similarity.

The reference expands the square and collects counts, line totals and squared line totals for each collection, both unweighted and weighted by starting points. Combining those six sums per side takes constant work after a linear scan. Identical input objects share a scan.
