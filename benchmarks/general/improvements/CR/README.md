# Gathering byte records in verified runs

A projection can stay mostly regular even after an insertion, a block move or a change of direction. Consider a log export that asks for records 384 through 1023 followed by 0 through 383. Testing for a single arithmetic progression fails. A repair scheme that predicts the first stride runs off the end of the log. Two contiguous source views describe the entire answer.

`improved(payload)` takes immutable byte sources and returns an ordered tuple of complete byte strings. It preserves duplicates and all bytes within each record. Inputs have positive record widths, valid nonnegative indices, complete station steps and full equal-capacity rings. All planning, temporary views and sharing are local to one call.

## Discovering and using runs

The bulk projection method uses a strided memory view to copy whole rows. The sparse repair method predicts one stride and replaces exceptional fields. This implementation combines those methods with local arithmetic progression checks. It can use several different strides in one request.

1. Split explicit indices into windows of at most 256. Predict a difference from the first two indices. Check the endpoint and require exact equality to the entire proposed progression. Check failed large windows again in groups of 16. These sizes are heuristics.
2. Keep runs whose byte stride is divisible by the field width. Merge neighbors only when the difference also holds across their boundary. Extend into uncovered positions by testing each adjacent difference. An earlier run owns any gap positions it has already accepted.
3. Keep contiguous spans as source views until the final join. Gather strided spans by slicing rows, repeat a single field for zero stride and select remaining fields literally. For a wholly irregular order use the sparse repair method's dense unpacking table or direct field slices.
4. With more than two runs, a shared noncontiguous stride can be worthwhile. Infer a progression from the first verified run, which can start after an irregular prefix. Require all runs to have the same difference and the predicted first index at their own start. Check both extrapolated endpoints against every frame. Inspect the gaps for individual replacements. This path requires a pitch divisible by the width and uses the sparse repair method's limit of one replacement per 32 requests. Too many replacements leave the segmented plan intact.

### Why the shortcuts preserve order

For a run starting at source byte A with byte stride D and width W, write A as qW + r. A grid beginning at r has row q + j(D/W) starting exactly at A + jD. A negative stride reverses rows while preserving the bytes within them. A negative exclusive stop uses an open slice end to avoid indexing from the end of the source. Gaps and runs partition the output positions in their original order.

If a run and the proposed shared progression agree at its start and have equal differences, induction gives equality everywhere in that run. The two extreme indices bound every intermediate read. Replacements always read the immutable source, so a swap or a duplicate is independent of earlier replacements.

## Other layouts and reuse

Station streams already give the stride. The implementation reshapes the source once, or uses ordinary byte slices for single-byte lanes. A ring needs at most two reversed spans. A tile in a bitmap atlas needs one strided selection from its band. A dictionary gathers each requested tile ID once and restores request order. Repeated references to the same bank or frame object also share their complete immutable result. Equal contents in different source objects do not trigger a comparison or a cache hit.

For example, the repeated tile check requests 72 bitmaps of 91 bytes but names only four distinct tiles. The four gathers produce 364 bytes. The request tuple still holds 72 entries. The dense column method gathers all 24 tiles in the atlas and splits them into individual bitmaps. For unique requests the dictionary adds work and gathering whole columns may require fewer calls.

The same run representation can export fixed-size database rows after a page reorder or assemble an audio clip list with repeated and reversed sample ranges. Row boundaries must be known. Variable-length records require a separate offset map.

## Checks and limits

Run `python3 -B check.py trial.py competitor.py` with the reviewed source files as the two arguments. The checker compares complete replies and types with direct slicing, compiled extraction, bulk projection and sparse repair. It includes both visible seeds, tiny exhaustive index orders, wrap points, partial trailing rows, overlapping fields, negative strides and changes around window boundaries.

| Checked input | Work observed or implied by the verified runs |
| --- | --- |
| Both generated meshes | Each has 1,176 indices. Two runs cover 1,159, leaving 17 literal fields. Per frame the join receives 19 pieces. Bulk projection falls back to 1,176 fields. Sparse repair gathers one progression and replaces 12 fields. |
| Rotation of 1,024 packed records | Two contiguous views feed one join per distinct frame. The dense rival unpacks 1,024 fields per frame. |
| Wrong first index and 16 later changes | The 16 runs cover 987 of 1,024 positions. Checking the remaining 37 identifies 17 replacements. The initial two indices alone predict a negative final position. |
| One change inside every 16 positions | All 64 fine windows fail. The planner pays for discovery and then uses dense unpacking. |

For N explicit requests, verification compares at most two windows per position before boundary extension. Prediction tuples have at most 256 entries. Extending into gaps and testing potential repairs take linear work in total. Setup can still retain O(N) descriptors. With F frame references and U distinct source objects, expected work including dictionary lookups is O(N + F + U N W) for positive N and ordinary machine-sized indices. Materialized strided pieces may be copied again by the join. Sparse repairs require a writable intermediate and an immutable result.

The generated meshes illustrate a tradeoff. Two strided reads and a join can lose to a single strided read plus a few repairs. Highly fragmented data can make validation pure overhead. Unique banks and ordinary interleaved streams offer little opportunity beyond existing bulk copies. These counts establish which operations occur and give no elapsed-time comparison.
