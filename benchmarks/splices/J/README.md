# Longest in-band sensor streak

A test stand records one unsigned byte per sample. Values from 96 through 159
count as acceptable. After each repair the operator needs the longest
uninterrupted interval in band and its starting sample. Offsets start at zero
and ties go to the earliest interval.

`cases(seed)["sensor-streak"]` models 16 holds with increasing target
durations. Each repair sequence removes duplicate packets, expands an erasure
marker, inserts a delayed transmission, recalibrates readings and fills missing
samples. Two recovered packets contain out-of-band readings. Edits use offsets
in the current log, so a correction can shift every later sample.

`scan` reports `(size, prefix, suffix, longest, start)`. The prefix and suffix
count consecutive acceptable samples at the two ends. The start is zero if
nothing qualifies. Replacing one bad sample with two recovered readings here
joins two tied streaks.

```python
from workload import merge, scan, special

log = special(bytes([120, 126, 255, 115, 100]), scan, merge)
assert log.value() == (5, 2, 2, 2, 0)
assert log.replace(2, 3, bytes([127, 130])) == (6, 6, 6, 6, 0)
```

## Combining intervals

The scanner translates each acceptable byte to `x` and every other byte to a
space. Splitting on whitespace leaves repetitions of one symbol, so the
lexicographic maximum gives the longest run. A search locates its first
occurrence. Splitting a highly alternating log can allocate many small tokens.

For a join with left length `n`, the best run is the left winner, the left
suffix joined to the right prefix, or the right winner shifted by `n`. The
bridge starts at `n - left_suffix`. These candidates have nondecreasing
starts, so replacing the winner only on a longer run preserves ties. Extend
the prefix across the join only if the entire left side qualifies. Apply the
symmetric rule to the suffix. This computes exactly the summary of
concatenation, giving associativity and the all-zero empty identity.

## Specialist

`special` stores one classification byte per sample in two buffers meeting at
the edit cursor. The right buffer runs backwards. A splice transfers the gap
between the cursor and the edit, trims both buffers and appends the new flags
on the left. A same-length change that preserves every flag needs no update.

The recorder saves cumulative summaries every 1,024 samples from each outside
end. It retains checkpoints in the untouched prefix and suffix, appends new
full blocks to the prefix and prepends new right blocks in chronological
order to the suffix. It then scans the exposed middle and joins all three
summaries.

For `k` inserted bytes and a gap of `d` bytes from the old cursor to the edit
interval, each edit sends **at most `k + d + 2046` flags** to `_measure`.
These cover the patch, the transferred gap and up to 1,023 extra samples per
side from rounding down to whole retained blocks. The gap is zero when the
edit straddles the cursor.

This bound counts input to the run finder. Distant jumps, discarding many
checkpoints or resizing buffers can still cost linear time. Setup and storage
scale linearly with log size. `value()` is constant time. The classification
alone suffices for this report and cannot recover raw readings.

Run `python3 -B -bb check.py` with Python 3.10 or later. It checks every edit
against both a full scan and an independent regular expression, including
arbitrary bytes, interleaved logs, repeated reads, ties and block boundaries.
Each seed has 96 edits. Summed snapshot sizes are 12,896,141 bytes for seed 1
and 12,888,516 for seed 2.
