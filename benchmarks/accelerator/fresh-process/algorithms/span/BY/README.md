# Range statistics from shared scans

Solve each distinct request once. Scan ranges of up to 32 samples directly.
Sort longer ranges by start and form at most three passes with nondecreasing
ends. Adjacent overlaps count all revisits in each pass. Share the scan
when these average more than 24 samples per request.

Cut newly covered data at request boundaries. Each window contains whole
pieces. Two monotonic deques track minima and maxima. A later piece with
a lower minimum expires no earlier, so it replaces the older candidate.
Reverse the comparison for maxima. Subtract cumulative sums at the endpoints,
skipping uncovered gaps.

If a fourth pass is needed, use direct scans unless combined lengths exceed
twice the span. Then use a sparse table for block extrema, prefix sums for
totals and direct scans of partial blocks. Logarithmic or larger blocks keep
space linear. Sorting and dictionary setup can outweigh savings on disjoint
or short ranges.
