# Static range-minimum workload statistics

`analysis.describe((values, requests))` returns a fresh dictionary of integer counts and sums. `values` is a nonempty tuple of integers. Each entry of the request list is an ordered tuple of half-open ranges `(left, right)` with `0 <= left <= right <= len(values)`. The first minimum is the leftmost minimum in the original array. All occurrences count, including duplicates. Missing observations give zero.

```python
from analysis import describe

sample = ((4, 1, 1), [((0, 3), (2, 2)), ((1, 3), (1, 3))])
s = describe(sample)
assert (s["intervals"], s["total_length"], s["tied_minima"]) == (4, 7, 3)
assert (s["covered_items"], s["request_coverage"], s["retained_coverage"]) == (3, 5, 2)
assert s["edits_preserving_min_index"] == 1
```

## Size and work

- `items` counts array entries. `equal_neighbors` and `descents` count adjacent array pairs with equal and strictly decreasing values, respectively.
- `requests`, `empty_requests`, and `max_request_size` describe batches. A batch containing an empty range still has a slot.
- `intervals`, `total_length`, and `max_length` describe all ranges. The length bins `empty_intervals`, `singletons`, `length_2_8`, `length_9_64`, `length_65_512`, and `length_513_plus` partition them with inclusive bounds. `full_intervals` separately counts ranges spanning the array.
- `tied_minima` counts ranges where the minimum occurs at least twice. `distinct_min_indices` counts different first-minimum positions across nonempty ranges.

## Coverage and repetition

- `covered_items` counts distinct array positions touched anywhere. `request_coverage` sums the size of each request's union of positions. `retained_coverage` sums intersection sizes of consecutive unions.
- `within_request_repeats` counts occurrences after the first of each exact range per request. `repeated_requests` counts adjacent equal requests, including order and multiplicity. `retained_intervals` sums multiset intersection sizes of consecutive requests, matching each copy at most once.
- `repeats_8192` counts occurrences with an identical range among the preceding 8,192 intervals in request order. `repeat_length_8192` sums their lengths. Both include repeats in the same request. For samples of at most 8,000 intervals, subtracting these from `intervals` and `total_length` gives the count and summed length of distinct ranges. Longer streams can lose matches beyond the window.

## Change and locality

Compare consecutive requests, including empty ones. The first request has no predecessor. Match slots by ordinal position.

- `slots_added` and `slots_removed` count unmatched tails. `slots_unchanged`, `slots_one_endpoint_changed` and `slots_both_endpoints_changed` partition matched slots by the number of differing endpoints.
- `edited_nonempty_pairs` counts changed slots with both ranges nonempty. `edits_preserving_min_index` counts the subset with the same first-minimum index.
- `endpoint_movement` sums absolute left and right endpoint differences over matched slots. `slot_overlap_length` sums their intersection lengths. `adjacent_endpoint_movement` and `adjacent_overlap_length` use the same definitions for successive intervals in the flattened stream, crossing request boundaries. Empty ranges contribute endpoint movement and zero overlap.

## Cost and checks

For N items, R requests, Q intervals and total length L, direct scans take expected O(N + R + Q + L) time with ordinary dictionary and set operations. Extra space is O(C + B + min(Q, 8192)), where C is the number of covered positions and B the largest request size. Overlapping intervals are scanned in full each time. Inputs must be valid. The statistics describe the sample independently of the query engine.

Run `python3 -B check.py` from this directory with Python 3.10 or later.
