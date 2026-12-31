# Round-trip travel for a tiled stair panel

The specialist reads the column count n from the outer bound. The expression supplies three distances in millimetres. Write A for the extra round trip per column, B for the extra round trip per row and C for the trip to the first tile.

Column i holds i + 1 tiles. Its row indices sum to i(i + 1)/2 and its repeated column index contributes twice that amount. Across the panel there are n(n + 1)/2 tiles. The row indices sum to (n − 1)n(n + 1)/6 by summing consecutive triangular numbers.

Multiplying the tile count by C and the row sum by 2A + B gives the two contributions. Factoring out n(n + 1) leaves one exact division by six. The formula includes empty panels and single tiles.

This constant number of integer operations assumes the generator’s triangular layout and expression order. Integer widths grow with the panel size.
