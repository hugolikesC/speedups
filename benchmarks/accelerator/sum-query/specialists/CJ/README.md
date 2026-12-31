# Screen time for a book fair

The query pairs titles and cards by title ID, and walls and runs by zone. A wall accepts a card when its height reaches the card minimum. All four inputs may contain duplicates, signed integers and zeroes in arbitrary order.

First map each title ID to its dwell time. If the map has fewer entries than the input, rebuild it with a count and dwell sum per ID. Each card contributes that count and the dwell sum plus its extra reading time multiplied by the count.

For each zone, accumulate loops and the sum of loops times fade. Multiply both by each matching wall's screen count. Keep these weights alongside card totals in buckets keyed by height.

Visit heights in ascending order. Include new cards before processing walls at the same height. Multiply cumulative dwell by the current loop weight and subtract cumulative card count times the fade weight. This preserves every physical pairing even when signed loop counts cancel.

For N rows and H distinct heights, expected work is O(N + H log H) with O(N) temporary storage. Each call starts fresh.
