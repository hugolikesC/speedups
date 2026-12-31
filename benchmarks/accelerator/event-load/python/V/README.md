# Measuring time at each signed load

When all endpoints fit in a span of at most four ticks per event, a difference array records each start and its opposite end change. Prefix sums give the occupied levels. The exclusive right boundary contributes no tick. Time outside this window goes to zero load. A distant empty event can prevent this shortcut.

For wider spans, sort references to the original events separately by start and end. Merge those streams, charging each positive gap to the previous load. Changes at the same instant consume no time, so their order cannot affect the histogram.

Integer table operations take expected constant time. To bound collision costs, flush partial totals to a list at 4,096 distinct keys, checking dense counts in blocks of 4,096 ticks. Each table therefore stays below 8,192 keys. Sorting and combining partial totals gives O(n log(n + 1)) worst-case time and O(n + 1) space.
