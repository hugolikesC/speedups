# When one long preview makes every short preview expensive

Consider an event monitor with two controls per machine family. The current view uses only the odd-numbered controls. The operator previews one row N times while cycling among three saved settings tuples, then exports all N rows. Two presets agree on the first visible control and differ elsewhere. The third changes the first result. Each row contains three event bytes.

The batch contains only 2N requested cells. There are N groups and the settings tuples have length 2N. Input storage is linear because the requests refer to three immutable presets. The batch evaluator detects a wide panel and renumbers every group in the longest requested prefix. It then projects **every nonempty request onto all N groups** before collapsing equal profiles. That step constructs N(N + 1) control entries. Even the short requests retain their full projections together. The later median bands limit transposition work after this cost has already been paid.

## A bounded alternative

The adapter in `audit.py` groups positive prefix lengths by the position of their highest set bit before calling the unchanged evaluator. It passes each group only the rows up to its maximum length and restores answers by request index. Empty requests receive the empty tuple.

For any request of length n in a group with maximum length L, we have n ≤ L < 2n. At most L record groups occur in that input. Compaction therefore copies fewer than 2n controls per positive request. If compaction is skipped, the original settings tuple is already at most L entries long. Across the batch, projected control entries are bounded by twice the requested cell count. This bounds key lengths, leaving hashing, dictionary probes and sorting as separate costs.

Each request depends only on the fixed rows it sees and their controls. Moving it to another batch and cutting off later rows cannot change its value. Restoring results by position preserves duplicates and order. This also applies to a documentation generator preparing many short chapter excerpts and a single complete manual with per-section formatting controls.

## Test results

| Families | Returned cells | Original projected entries | Partitioned entries | Rows remapped before and after |
| --- | --- | --- | --- | --- |
| 32 | 64 | 1,056 | 64 | 32 to 33 |
| 128 | 256 | 16,512 | 256 | 128 to 129 |
| 512 | 1,024 | 262,656 | 1,024 | 512 to 513 |

These counts follow from the compaction branch and the input shapes. They exclude row evaluations, result cells, tuple headers, dictionary operations and adapter setup. They give no elapsed-time estimate.

The check enumerates every three-row assignment to two groups and every ordered pair of requests from four profiles and lengths zero through three, separately for packing, event counting and title clipping. That gives 6,144 small batches. Additional cases cover empty inputs, large integers, all 256 event codes, the 15, 16 and 17 live-code boundaries, shrinking plans, and skewed prefixes before and after a sparse renaming of the groups.

Run `audit.py` with the reviewed original module and then the reviewed batch implementation as its two arguments. A scalar reference checks each complete reply against direct evaluation, the batch evaluator and its partitioned version. The test rechecks the retained replies after all calls. All matched on 6,156 batches with 13,379 replies and 20,774 cells per method.

## Tradeoffs

Partitioning adds request lists, prefix slices and another output assembly pass. It can rebuild plans and evaluate an expensive first row once per occupied length group. One shared profile requested at lengths 1, 2, 4 through 128 could use one 128-row pass. Separate calls would visit 255 rows. A practical dispatch rule could keep a single batch whenever the maximum length times the number of positive requests is already at most twice the requested cell count. Both approaches require the complete batch and pure evaluations.
