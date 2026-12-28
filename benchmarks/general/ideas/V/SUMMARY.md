# Stop pipeline recomputation when a layer returns the same values

A task takes three minutes and must wait for two deliveries. The first arrives at minute 0 and the second at minute 10. If the first arrival slips to minute 1, the task still finishes at minute 13. A scheduler must check the task again, but every later step that depends only on its finish time can keep the old answer.

Rounding can absorb a change to an invoice. A pixel adjustment can spread to its neighbors and then disappear during smoothing. Comparing values at each layer shows how far to carry an edit.

## Keep one previous evaluation

The first job evaluates every operation in order. Save each layer's output row and return an immutable tuple of the final values. On each later job, compare every input with its previous value. If all match, reuse the previous tuple.

When some inputs change, find the operations that read them. Build a reverse index the first time a partial change reaches a layer. Each input position gets a list of its consumers. Follow the lists for changed positions and mark each consumer once, even if several arguments changed. Recompute each marked operation using the updated row, preserving argument order and repetition. Clear its mark and pass only changed output positions to the next layer.

An unmarked operation has exactly the same arguments as before. By induction, each updated row equals the row a fresh pass would produce. If a row is unchanged, every remaining layer has the same inputs. If every value in a row changes, the implementation runs the remaining layers directly and refreshes their saved rows. This heuristic avoids queue work but may miss a later opportunity to stop.

## Conditions for exact reuse

Jobs run sequentially. The plan is immutable and operations read only their declared inputs from the preceding row. Operators must be deterministic, free of side effects and defined for all valid inputs. The demonstration uses plain integers. A different plan object or source length triggers a full rebuild. A change to code, configuration or dependencies requires a new plan or an explicit input. Hidden mutable state can produce stale answers.

## What the checks show

In `experiment.py`, each of three workloads ran 81 jobs including the initial evaluation, eight edits to one input each and 72 repeats. The direct baseline recomputed every job. A second baseline cached the last answer and recomputed after any edit. Both cached methods matched all direct answers, including saved replies checked after releasing the engines.

For 64 invoice lines grouped into 16 orders, direct evaluation made 18,144 operator calls. The simple cache made 2,016 and incremental evaluation made 288. For image smoothing, the corresponding counts were 163,296, 18,144 and 5,274. For scheduling, they were 93,312, 10,368 and 2,294.

The incremental invoice run needed 580 more source comparisons than the simple cache. It built 336 reverse entries, visited 64 and compared 64 candidate results. Each indexed layer needs a list per input and a flag per operation. Publishing a changed output copies the entire final row. A full rebuild discards the saved rows and the index.

One source can affect nearly every operation. Over nine jobs with a shared offset feeding 63 of 64 branches, incremental evaluation avoided only 96 of 6,912 direct calls and made 6,048 result comparisons. These counts describe the tested plans. Whether reuse pays depends on the cost of the skipped operations and the work of maintaining the cache.

## Sequential histories

The programs in `trial.py` track inventory after stock movements, cursor columns after keystrokes and display brightness mode after light readings. Each event exposes the complete state. Replay can start at the first correction and stop when the state matches the old history after the last edit. In the adverse case, a correction to the first stock movement persists because later balances stay away from both capacity limits.
