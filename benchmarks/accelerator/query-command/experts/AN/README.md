# Counting parent directory bytes

Each link to a shallower page needs three bytes per upward step. Solve subtracts target depth from origin depth using field 2, sums positive differences with duplicates and triples the result.

Solve compares up to 64 pairs directly. Larger jobs try indexing the smaller table first. Swapping roles and negating depths preserves each difference. When either side fits the 64-level window centered on its first depth, cumulative frequencies give the cost at each level. Lower probes cost zero. Above the window each extra level adds one step per indexed row. This takes linear time and constant space.

Otherwise Solve sorts N combined events in O(N log N) time and O(N) space. Origins precede tied targets. Tagged depths fit signed 32 bits. Depth sums have magnitude at most 16,384,000,000 and each probe contributes at most 32,768,000,000 steps. At six million bytes per pair, even 16,384 squared pairs total at most 1,610,612,736,000,000. Signed 64-bit arithmetic suffices before conversion to a fresh big integer.
