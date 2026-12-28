# Reusing an exact result by checking only the changed rows

A query ranks points by squared distance from the origin, breaks ties by row number and returns the first five. Suppose row 5 ranks fifth with a squared distance of 25. A more distant point in row 8 can move into a tie and stay off the list. A tie in row 0 displaces row 5. The last pair in the saved answer gives both parts of the cutoff.

Any change that keeps a point beyond the cutoff is safe. Even a winner can move along a circle centered on the origin because the answer contains only squared distances and row numbers. Returning coordinates would require a stricter test.

## When a write is safe

Start with a fixed-length list of immutable rows, its exact immutable answer and an independent, ordered batch of replacements. The computation must be pure and deterministic, with fixed query parameters. Report every write, keep each intermediate list valid and request only the answer after the batch.

Look for a cutoff, a bound or another fact in the result that can rule out a change. Supply a pure test using the saved answer, slot number and old and new rows. Acceptance must guarantee the same output values in the same order for every input consistent with that evidence. Object identity is outside the contract.

Read each slot just before writing it, including repeated writes. Each accepted write keeps the saved answer exact, so the next test can rely on it. If all pass, return it. On rejection, apply the rest and recompute once.

Checking each write against the original list can fail. Two delays of 10 run in parallel. Lowering either to 9 alone leaves the start time at 10. Lowering both moves it to 9. A conservative test lets a shorter delay grow up to the maximum but rejects a decrease to either tied delay.

## Work in short scripts

The first call computes the full answer without an index or read trace. Later batches cost a size check, the writes and a slot lookup per test. Bookkeeping uses constant space, though a rebuild can hold both answers. If the caller has only full snapshots, finding the edits may itself require a full scan.

In `experiment.py`, one baseline always recomputes. The other reuses only if each replacement equals the old row. All answers and final inputs agreed. Counts include the first call.

* Across three calls on 1,024 points with five writes, both baselines made 3,072 distance calculations. Four tests computed eight squared distances in addition to two full passes, for 2,056 calculations.
* Across four calls on 512 dependencies, six writes required six checks of endpoint times and 1,024 edge relaxations. Both baselines made 2,048 relaxations.
* A text preview strips comments and surrounding whitespace. Checking three writes to two of 1,024 lines added six line transformations. The second call reused the preview. Normalization processed 18,533 bytes including the checks, versus 36,857 with either baseline.

Above one write per eight slots, the method rebuilds without checking. Row counts miss uneven costs. Across two calls on one long line and 63 short ones, checking the long line raised normalization input from 32,900 to 49,224 bytes despite avoiding a rebuild. These counts apply only to the tested inputs. Reuse pays only when the saved work covers all checks, including failures.

## Repairing one exception

In `trial.py`, a temporary dictionary keeps the last assignment per slot in a sparse batch. Writes to distinct slots commute, so all accepted writes can be considered first. If one write remains uncertain, a repair can use the saved answer and the fully updated rows.

A terrain tool updates the upper convex hull when a peak changes. A scheduler revisits the affected task and its successors. A document search updates the first matching line numbers and byte offsets. An adverse case repeatedly changes two early matches together. This forces a fresh search. On the second such batch in a row, the search builds a match index for future edits.
