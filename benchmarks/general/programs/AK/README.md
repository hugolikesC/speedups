# Sharing work across queued range requests

Each job is `(kind, rows, spans)` with immutable rows and an already available
tuple of half-open intervals `(lo, hi)`. All three methods return a tuple
of replies in request order, including duplicates. An empty interval returns
`None`. Indices satisfy `0 <= lo <= hi <= len(rows)`.

```python
from trial import direct, strong, optimized

job = ("audio", (3, -4, 1, 2), ((0, 2), (1, 4), (1, 1), (0, 2)))
expected = ((4, 25), (4, 21), None, (4, 25))
assert direct(job) == strong(job) == optimized(job) == expected
```

## Applications

* **Audio** returns peak absolute magnitude and total squared energy of
  integer samples. Candidate edits surround two transients.
* **Jobs** are integer pairs of processing duration and release time. A
  single machine processes them in order, waiting for each release.
  Durations are nonnegative. The reply gives total duration and earliest
  finish from time zero. On a nonnegative start t this segment acts as
  `max(t + duration, earliest_finish)`. The requests include a long job.
* **Paint** applies 128-bit monochrome strokes `(mask, bits)` in order.
  Masked pixels take the supplied bits. The result gives the union mask
  and final pixels on an initially blank strip. Scanning backward can
  stop once every pixel has been covered.
* The **adverse** audio job asks for aligned waveform bins at several
  zoom levels. Those bins favor a fixed block index.

## Methods and costs

`direct` scans each request independently. `strong` builds a fresh index
of complete 32-row summaries, combines whole blocks in order and scans
up to two partial edges. Both indexed and shared methods fall back to
direct scans when total requested length does not exceed source length.

`optimized` sorts nonempty requests by start and groups them greedily
while their intersection remains nonempty. The greatest start is a pivot
inside every interval of the group. Advance from the pivot to increasing
ends, saving replies at the original indices. Visit starts in decreasing
order and prepend each missing segment. Each scanned segment joins the
running summary in operand order. Exact associativity makes the result
independent of grouping, even for schedules and strokes. Only requested
endpoints need summaries.

For n rows, q requests and total requested length D, direct work is
O(D + q). With block size B, index work is O(n + qB + D/B). Sharing takes
O(q log(q + 1) + U), where U sums union lengths across groups. Different
groups can revisit rows. The index retains O(n/B) summaries and sharing
uses O(q) temporary indices and slots. Audio and job scans also copy a
slice of references up to the segment length. All methods build q replies
and assume bounded integer costs.

The technique requires a fixed queue, pure reductions and a stable input.
It can lose on short requests, early paint saturation or aligned bins.
The three favorable jobs deliberately cluster endpoints. Run
`python3 -B check.py` with Python 3.10+ for full-result checks on seeds 1
and 2, independent oracles, block boundaries, ties and retained answers.
