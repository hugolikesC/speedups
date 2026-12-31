# Camera rental and equipment checks

The solver accepts the four fixed camera jobs in any order. It sorts tripod heads by capacity and admits rigs by increasing mass. Stock counts and weighted prices then cover every compatible pair in cents. A single class on either side only needs a scan.

For n settings there are n(n+1)/2 contiguous intervals. Counting each setting once per containing interval gives total length n(n+1)(n+2)/6. These counts price the storage in megabytes.

The carousel writes before rotating. Its final stage always rotates. Grouping writes between turns gives one amount per rotation. Across repeated periods each amount visits cards in one residue class modulo the greatest common divisor of card count and turns per period. A partial cycle needs explicit updates.

Each head tour has one optional lead-in and one cycle. Prefix sums and whole laps give signed milliseconds and destinations in query order. Branching routes would require different indexing.
