# Sharing work across overlapping ranges

A batch may contain many questions about the same event, each with a different start and end. If a range has a small summary and adjacent summaries can be joined in order, two outward scans can answer an entire group while reading each covered position once. This works even when there is no way to subtract a prefix.

Run `python3 -B check.py` with Python 3.10 or later. The checks compare all answers with independent calculations, exercise empty, repeated and crossing intervals, recheck earlier replies and print work counts. No external packages are needed.

## Try it

```python
from trial import direct, strong, optimized

readings = (16, 12, 8, 3, 10, 6, 1)
windows = ((2, 7), (0, 5), (1, 6), (2, 7))
job = ("pressure", readings, windows)
expected = ((1, 10, 9), (3, 16, 13), (3, 12, 9), (1, 10, 9))
assert direct(job) == strong(job) == optimized(job) == expected
```

The first answer describes a low of 1, a high of 10 and a largest drop of 9 from an earlier reading. All four windows include `[2, 5)`. Direct scans cover 20 positions counting repeats. Sharing the middle and caching whole extensions covers 9. Extending the previous summary by one gap at a time covers 7.

## Contract

Each input is `(operation, data, windows)`. Supply the windows together as a tuple of half-open integer pairs with `0 <= start <= end <= len(data)`. Results form a tuple in request order, including duplicates. Each call uses its own immutable input snapshot and builds and discards all working state.

| Operation | Data | Result per window |
|---|---|---|
| `queue` | Ordered pairs of nonnegative integer release time and duration on one machine | Total busy time and earliest finish starting at time zero |
| `lines` | ASCII text with LF line breaks | Break count, first and last line lengths, longest line length |
| `pressure` | Tuple of integer readings | Minimum, maximum and largest drop from an earlier peak, or `None` if empty |

The queue summary `(d, f)` maps a start time `t` to `max(t + d, f)`. Adjacent text fragments can form a longer line at their seam. Across pressure fragments, the largest new drop is the left peak minus the right low. These rules preserve order and let all three applications use the same batching code.

## How the comparison works

* `direct` scans each range independently with the same raw kernels as both other methods.
* `strong` deduplicates requests, sorts them by start and groups consecutive ranges while they share a nonempty intersection. It scans that intersection once. Each distinct left or right extension is scanned once in full. Equal starts are adjacent, so only one left result needs to stay live.
* `optimized` uses the same groups. It sorts distinct right boundaries, scans the gaps in ascending order and saves the growing right summaries. Then it visits starts in descending order and prepends only the new gap to the left result. Each answer combines that result with its requested right extension.

For a group with common interval `[L, H)`, distinct starts `S` and ends `E`, both batching methods call the raw kernel `|S| + |E| − 1` times. The strong control reads `H − L + sum(L − s) + sum(e − H)` source positions, summing over the two sets. The outward scans read `max(E) − min(S)`. They pay for sorting the right ends and up to `max(0, |E| − 2)` additional joins. Different groups can cover some of the same positions.

With `q` requests and `u` distinct ranges, sorting and lookup cost `O(q + u log u)` under ordinary dictionary assumptions. The methods return `q` answers and use `O(u)` auxiliary entries plus temporary slices and line fragments. The disjoint excerpt case shares no work. Both batching methods bypass the joins after checking the sorted ranges, so setup remains a cost. Direct execution is a good choice when the caller already knows ranges are short or disjoint.

`cases(seed)` generates two changeovers, two text edit regions, one pressure event and the separate short excerpts. The printed units count input positions passed to raw kernels, with scans and joins reported separately. They do not predict elapsed time.
