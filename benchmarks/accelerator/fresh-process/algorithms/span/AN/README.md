# Range statistics with two monotone stacks

The solver answers each distinct half-open interval once and restores request
order and multiplicity. It scans short windows directly. It also scans the
longer windows directly if their total length is at most twice the length
of their enclosing span.

For heavier overlap, it groups requests by their last complete block.
A left-to-right sweep keeps block minima in increasing order, allowing ties.
When a smaller minimum arrives, each larger entry it displaces points to
the new block. That block wins for every start represented by those entries.
Following links from the first complete block gives the current minimum.
Path halving shortens later searches. A second stack reverses the comparison
for maxima.

Prefix differences give whole-block sums. Scanning the two uncovered ends
completes all three answers. Wider blocks reduce stack work but increase
edge scans. Storage is linear. Widely separated clusters can waste work
on untouched blocks between them.
