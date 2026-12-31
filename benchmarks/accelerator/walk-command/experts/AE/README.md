# Settling merchant markers by channel

Each harbor board contains at most 91 tiles. A proposed board can have 80 tiles and absorb another 11 at the end. Consecutive arrows form a run. Its final arrow returns to the first tile for the main channel or joins a strictly earlier run for a canal.

On first use, the solver records each tile's remaining departures and their signed sum through the run's final arrow. Subtracting two such sums prices a partial run. At the main channel, division counts complete laps and the remainder gives the destination. Large lap products use exact integers. Each answer owns independent storage.

Dense batches share the run index. Sparse batches reuse a window extending up to 90 tiles either side of each start. The board bound makes total work and storage linear in tiles plus requests. Arbitrary tile numbering would invalidate the run index.
