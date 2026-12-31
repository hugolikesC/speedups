# How far apart are page lengths?

For every page in the first collection, count the extra lines in each longer page in the second collection. Sum those gaps in lines across all qualifying pairs. When both collections contain the same pages, each unequal pair contributes once. For example, lengths of two, two and five lines give two gaps of three lines. The total grows with the number of pairs, even if the average gap stays unchanged.

The reference sorts the line counts. For each length in the second collection, it tracks the count and sum of smaller lengths in the first. Multiplying that count by the current length and subtracting the running sum gives the contribution. When both sorted lists match, each length instead gets a weight equal to the number of positions before it minus the number after it. Ties contribute zero.
