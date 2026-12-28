# Compact packed rows in one call

If adjacent records often survive a filter together, describe each surviving range once. Reuse those ranges across columns and give the final join contiguous views of the original bytes. A script can discard the entire plan as soon as the call returns. There is no training, retained cache, index build or dependence on a second request.

```python
from experiment import select

flags = bytes([1, 0, 1, 1])
assert select(flags, b"AaBbCcDd", b"1234") == (b"AaCcDd", b"134")
```

## Contract

Pass an exact `bytes` mask of N binary bytes (values 0 and 1) and at least one exact `bytes` column. Each column holds N fields of a fixed positive byte width inferred from its length. Widths may differ. An empty mask requires empty columns. Wrong types or missing columns raise `TypeError`. Invalid lengths and mask values raise `ValueError`.

The result is a tuple of packed bytes in input column order. Row i contributes its original bytes exactly once in ascending order if its flag is 1. Selecting every row reuses the input bytes. Selecting none yields empty outputs. The contract starts with a mask and packed data already in hand. Packing objects or evaluating N predicates just to use this method could cost more than it saves. If the caller already knows the ranges, skip mask discovery.

## Where the work goes

Let K be the number of selected rows, R their number of maximal runs, C the column count and M the total result length in bytes.

* Checking shapes costs O(C). Counting ones and confirming the remainder are zeros costs 2N mask positions, or N if all rows survive. All policies share these costs.
* With K known, find the next one, then the first zero before the remaining ones could all fit. If there is no such zero, the remaining ones fill that interval exactly. Otherwise resume after that zero. The resulting disjoint intervals cover every selected row in order. Scaling both endpoints by a column's width therefore preserves every field boundary.
* One selected row takes one search. One run needs one final slice per column. Otherwise the planner spends two searches and one pair per attempted run, scanning a prefix of length P at most N. It stops if another run would exceed `max(1, K // 8)`.
* If the first eight runs contain fewer than 64 rows, m remaining ones and z remaining zeros permit at most `min(m, z + 1)` further runs. If the budget might be exceeded, count adjacent 0,1 pairs from the preceding gap through the suffix. Each remaining run contributes exactly one such pair and pairs cannot overlap. This extra scan has length G at most N. It can avoid building thousands of rejected pairs. A fragmented prefix alone never decides the result.
* For multiple accepted runs, use one root `memoryview` per column and one subview per run if its mean payload is at least 256 bytes. Join them once. Shorter spans use bytes slices or, at width one, `bytes(compress(data, flags))`. On rejection, filter offsets per column and use row slices for widths 2 through 255, row views for wider fields and direct compression for single bytes. The thresholds are heuristics for descriptor cost.

Processing one column at a time needs O(C + R) live metadata for accepted runs, or O(C + K) in row fallback, plus outputs and any temporary slices. Time is O(N + CR + M) with all columns using ranges and O(CN + M) in the worst case. A rejected plan still pays P + G positions and its attempted pairs.

## Deterministic comparison

Run `python3 -B experiment.py` and `python3 -B -bb -W error check.py` on Python 3.10 or later. Each policy starts from the same synthetic inputs and produces the full output. Checks include an independent bytewise reference, every mask through length ten, generated masks, errors and decision boundaries.

| Single call | N | K | R | C | P | M | Row slices | Row views | Run slices | Auto views |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Sensor recording | 16,384 | 9,216 | 4 | 1 | 15,248 | 36,864 | 9,216 | 9,217 | 4 | 5 |
| RGB crop | 30,720 | 21,504 | 96 | 1 | 30,672 | 64,512 | 21,504 | 21,505 | 96 | 97 |
| Inventory export | 8,192 | 4,096 | 8 | 3 | 7,776 | 98,304 | 12,288 | 12,291 | 24 | 27 |

In the script, `rows` is `direct`, `borrow` is `borrowed_rows`, `slices` is `sliced_runs` and `auto` is `select`. The table counts intermediate slices and view descriptors separately from `planned` interval pairs. The script reports final bytes written separately from `temporary` bytes. Reusing a whole input increases `returned` without increasing `written`.

The applications retain four sections of a two-channel recording, crop each row of a 320 by 96 image to 224 pixels and export selected product codes, quantities and bin labels. Each run method builds 108 pairs in total. Each row method filters 71,680 mask positions after 110,592 common validation positions. Each run method searches 53,696 positions with G equal to zero.

Across these calls, joining slices writes 199,680 temporary bytes and reads them again. Both view methods skip those two transfers. All methods read 199,680 selected source bytes and write 199,680 result bytes. Grouping cuts 43,013 row view descriptors to 129 including roots. Grouped slices need only 124 pieces but still copy the full temporary payload.

For these multibyte, multi-run view paths, counting mask positions and payload reads and writes equally, the break-even tests are `P + G < CN + 2M` against row slices, `G < 2M` against run slices and `P + G < CN` against row views. Counts are logical byte transfers and search extents. They exclude allocator internals, integer and list bookkeeping, join metadata, hardware traffic and timing. Small slices can be cheaper than views. No elapsed speedup follows from these counts alone.

## Where a simpler method wins

An alternating 8,192-row mask rejects after eight pairs, adds 16 search and 8,177 suffix positions, then still performs the original 8,192-position filter and 4,096 slices. Seven kept rows per gap also miss the threshold and produce 7,168 row slices where unconditional grouping takes 1,024. Even six flags with two isolated survivors add three search positions. Conversely eight isolated rows followed by 8,176 consecutive survivors require just nine runs and no suffix count.

This combines familiar run-length grouping, shared selection vectors and late materialization in column stores, scatter/gather processing and Python's buffer protocol. The examples and code are self-contained. No novelty claim is intended.
