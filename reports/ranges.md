# Exact percentiles without sorting every window

Suppose a log contains 32,768 request durations. An operator wants the median for one time window, the 90th percentile for a second, and the 99th for another. The windows overlap and arrive in no particular order. Sorting every slice separately is easy to check. It also processes the same observations many times. In the [recorded workload](../benchmarks/ranges.json), 256 wide windows cover 4,274,010 observations counted with repetition.

[RangeIndex](../speedups/ranges.py) builds a wavelet matrix. It keeps the order of the log while recording enough information to locate a chosen rank in any contiguous slice. Every answer is an actual input value. This is useful when approximating the tail of a distribution would change the result of a check. The same index counts observations below a threshold or inside a value band. A reader can ask new questions without declaring every window at construction time.

## Following one rank

Start by sorting the distinct input values once and replacing each observation with its position in that table. At the first level, split those codes into two groups by their highest bit. Keep the original order within each group. A bit per observation remembers which group it entered. Every 64 bits, record the cumulative number of ones so far. To count the ones before any position, read a counter and count the set bits in part of one word.

The difference between two such counts gives the number of ones in a window. Subtract it from the window length to get the number of zeros. If the chosen rank is smaller than that number, follow the zero group. Otherwise subtract the size of the zero group and follow the ones. Stability makes the selected observations contiguous in the next group. Repeat with the next bit. The final code points to the answer in the original value table.

For 1,316 distinct observations the path needs 11 decisions. The routing buffers in this example use 67,716 bytes. That number excludes the value table, Python object overhead and temporary buffers used during construction. The index is a snapshot. Frequent edits can make repeated reconstruction more expensive than direct selection.

## How much work is enough

Five timed trials on one arm64 machine gave a median of 793.70 milliseconds to sort the 256 wide slices. Constructing the index and answering all queries in ordinary Python took 42.33 milliseconds. Building the same structure with NumPy and traversing it in a batch took 6.71 milliseconds. All answers matched the sorted reference.

Sorting is an easy comparison to beat. A stronger test selects just the required rank with NumPy partition. That took 39.27 milliseconds. A histogram and cumulative count took only 11.25 milliseconds because this data is nonnegative and bounded by 2,047. The NumPy index was 1.68 times as fast as the histogram including setup. Reusing an existing index for the query batch took 0.77 milliseconds, but that figure omits a cost the first user has to pay.

A single wide query favored the histogram. For 256 short windows of 8 to 32 observations, sorting took 0.27 milliseconds and the array index including construction took 6.12 milliseconds. A good benchmark needs both of these losing cases. It should also include your own distribution of values and window lengths.

## Reproduction

Run `python3 -B benchmarks/ranges.py` for the pure Python comparison. With NumPy 2 or later installed, use `python3 -B benchmarks/ranges.py --numpy` to include both competing array methods. Input generation and imports are outside the timer. The totals start with Python lists and include conversion when a method needs arrays. The [guide](../docs/ranges.md) explains the nearest-rank convention, provides a file example and lists the bounds used by every method.

The tests compare every rank of small repeated sequences against sorting, then check integers, large values, word boundaries and empty slices with independent reference code.
