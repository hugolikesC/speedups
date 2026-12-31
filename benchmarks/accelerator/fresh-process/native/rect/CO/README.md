# Index only blocks that many requests cover

Split rows into blocks whose width scales with the square root of the
row count. For each request with a nonempty key range, mark its whole
blocks in a difference array. Add one at the first and subtract one
after the last. A running sum gives the number of uses per block.

Scan small inputs directly. For larger inputs, sort a copy of each block
used at least twice the base-two logarithm of the width. This threshold
is a heuristic for repaying setup costs.

Store cumulative weights in key order. Two binary searches count keys
strictly below each bound. Subtracting the counts and corresponding
weight totals includes all lower ties and excludes all upper ties.
Direct scans cover the remaining rows exactly once per request.

Storage is linear. Short windows offer little reuse, while long windows
can require many searches.
