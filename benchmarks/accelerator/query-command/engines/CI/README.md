# Checked sums over parent key groups

Expand the expression into at most 64 signed products. Equal join fields share a variable, so equivalent products can cancel. Multiply repeated fields within each physical row. Child choices are independent given that row, so multiplying their sums accounts for every combination.

Each edge groups distinct reachable parent keys. Equality uses matching buckets. Disequality replaces one excluded bucket at a time. Ordered comparisons sort the keys and place each child at its first qualifying rank. Prefix sums then supply all parent answers. Unreferenced leaves count directly into buckets without storing child assignments. A branch reuses its previous totals while its factors remain unchanged.

For N rows and T products, expected table work is O(N log N + TN) with at most eight tables. Index storage is linear. Checked signed arithmetic requests a wider calculation on overflow. Intermediate sums can overflow even when later cancellation would leave a representable answer.
