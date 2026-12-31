# A block sparse table for range extrema and sums

Scan windows of up to 32 values directly. For longer windows, count the visits beyond the first and last 16 values. If that count totals at most twice the length of the region enclosing all long windows, scan every request directly. This heuristic accounts for two setup passes over the region.

Otherwise build signed 64-bit prefix sums and a sparse table over complete blocks of 16 values. Each level merges adjacent halves to double the width. Stop before exceeding the longest request.

Every long window contains a complete block. Take the largest power of two that fits its complete block count. Two runs of that size, one from each end, cover those blocks. Reading the first and last 16 values also covers any partial blocks. Overlap preserves extrema. Prefix subtraction counts each value once.

Blocking limits the table to 14 levels but requires those extra endpoint reads.
