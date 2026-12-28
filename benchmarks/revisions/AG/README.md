# Maximum ordered rise

Each byte is an unsigned sample in time order. A summary is `(low, high, rise)`.
The rise is the largest later sample minus an earlier one, with zero allowed
when no pair increases. Empty input gives `(256, -1, 0)`.

```python
from workload import cases, special

scan, merge, documents = cases(1)["signal-rise"]
engine = special(scan, merge)
assert engine.apply(bytes([255, 9, 240, 0])) == (0, 255, 231)
```

The rise here is from 9 to 240. The maximum sample occurs before the minimum.

## Revisions

Each integer seed produces four independent recordings of 16 snapshots each.
A recording starts with 16,000–16,512 samples of linear ramps between random
levels in 4–251 with integer noise from −4 to 4. Each of three rounds sets one
sample to a value near either amplitude limit, inserts a segment, overwrites 2–64 and
then 2,048–6,144 samples, and deletes the inserted length at an independently
chosen offset. Insertion lengths range from 1 to a cap of 16, 256 or 1,536 in
successive rounds. All edit locations are drawn over the entire valid range.
The engine sees only the resulting byte strings.

## Algorithms

The scan tracks the minimum so far, the overall maximum and the best rise.
A merge takes the extrema across both pieces. The best rise lies within one
piece or crosses the split from the left minimum to the right maximum. The
empty sentinels make either cross term involving an empty piece negative.
Scanning takes linear time and merging takes constant time.

The specialist scans inputs shorter than 256 bytes directly. Otherwise it
finds the extrema by testing byte values from the ends of the alphabet.
It considers possible starting values in increasing order, keeping a prefix
that contains no smaller sample. The first occurrence of a value in that
prefix starts a suffix whose running minimum is exactly that value. For
this suffix the best endpoint is its maximum. Short suffixes use `max` on
a slice of at most 255 bytes. Longer ones use `bytes.find` in descending
order of the endpoint values that could improve the answer. The specialist
then removes this suffix from consideration. Once the global maximum minus
the next starting value cannot beat the current rise, it stops.

For alphabet size B = 256 and n samples, the prefix searches and disjoint
suffix searches each examine at most O(Bn) bytes. This is linear for bytes.
Both algorithms use constant auxiliary space. The specialist retains no
snapshots and exploits no similarity between revisions. Narrow ranges and
descending plateaus can require many unsuccessful searches.

## Replay

Run `python3 -B check.py` from this directory with CPython 3.10 or later.
The checks use seeds 1 and 2, a reverse scan as an independent reference,
split and merge tests, and saved results from interleaved engines.
