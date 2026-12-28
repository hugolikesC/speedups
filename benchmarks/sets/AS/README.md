# Describing batched top-k workloads

`analysis.describe(((initial, k), requests))` returns a fresh dictionary of
integer counts. `initial` is a nonempty tuple of scores in [−10¹², 10¹²].
IDs are zero-based indices and 1 ≤ k ≤ len(initial). Each request is a tuple
of distinct IDs paired with replacement scores in the same range. All pairs
take effect together. Higher scores rank first, then smaller IDs.

```python
from analysis import describe

stats = describe((((5, 5, 5, 1), 2), [(), ((3, 9), (1, 5), (2, 4)), ((0, 10),)]))
assert stats["updates"] == 4 and stats["changes"] == 3
assert stats["entries"] == 1 and stats["changed_positions"] == 4
```

The initial top two are (0, 1). The replies are (0, 1), (3, 0), (0, 3).
The last request swaps the two winners without admitting a new ID.

## Counts

A batch is one request. All counts cover the whole stream unless marked
as maxima. A maximum over no requests is zero.

| Fields | Meaning |
| --- | --- |
| `n`, `k`, `requests`, `updates`, `output_ids` | Initial item count, requested width, batch count, total pairs supplied, total IDs requested (k × requests). |
| `empty_batches`, `full_batches`, `max_batch` | Batches of size zero or n, and the largest batch size. |
| `changes`, `unchanged` | Pairs that change a score, and pairs that assign the current score. |
| `increases`, `decreases`, `abs_score_delta` | Counts by direction and sum of absolute score changes. |
| `no_change_batches`, `single_change_batches`, `max_changes` | Batches with zero (including empty) or one change, and the most changes in one batch. |
| `distinct_ids`, `max_updates_per_id` | IDs ever assigned and the largest assignment count for one ID. Include unchanged writes. |
| `id_runs` | Sum of the numbers of maximal contiguous ID ranges in each batch, ignoring pair order. IDs 4, 1, 3 contribute two. |
| `previous_batch_hits`, `repeated_batches` | Pairs whose ID appeared in the immediately preceding batch, and nonempty batches with the same ID-to-score mapping as their predecessor. Empty batches break adjacency. |
| `selected_changes` | Changes to IDs in the pre-batch top k. |
| `entries`, `entry_batches` | Total IDs entering the top k and batches with at least one entry. |
| `changed_positions`, `same_outputs` | Rank positions with a different ID and batches preserving the entire ordered ID tuple. |
| `cutoff_changes`, `boundary_ties` | Batches changing the kth score and batches ending with equal scores at ranks k and k+1. The latter is zero if k = n. |

## Method and limits

Compare consecutive committed states, starting with the initial ranking.
Stably sort IDs by descending score initially and after each batch with
changes. Reuse the ranking otherwise. An unchanged batch still contributes
a reply and can count toward boundary ties. Locality describes numeric IDs
and adjacent requests only. Counts describe the input and required results,
independent of how an engine produces them.

For R requests, U pairs and C batches with changes, expected time is
O((C + 1) n log(n + 1) + R + U) with ordinary dictionary and set costs.
Auxiliary space is O(n). Inputs are assumed valid.

Run `python3 -B check.py` from this directory on CPython 3.10 or newer.
The check uses a pairwise rank oracle, toy streams and seeds 1 and 2.
