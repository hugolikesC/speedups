# When a threshold decision can skip reading the edits

A replacement can move a sum by at most the range of one row score. With enough room between a threshold and the current bounds, even the indices in an edit batch can wait. This matters for collections with large initial states, short proofs or many changes that get overwritten before a close decision.

## Interface and scope

`improved(payload)` accepts an operation, initial rows and ordered frames as a tuple. Each frame gives an immutable batch of index and replacement pairs followed by an integer threshold. Last write wins at each index. The result is a tuple of Booleans, one per frame, saying whether the current sum reaches the threshold.

| Operation | Independent contribution | Minimum | Range width |
| --- | --- | --- | --- |
| `page` | Greedy line count for one to eight words of widths 1 through 24, one blank between words and a 24-column limit | 1 | 7 |
| `dispatch` | Whether the given jobs meet every deadline, working in order as early as releases and a start time of zero permit | 0 | 1 |
| `sensor` | Whether the mean absolute step between consecutive bytes of a trace with at least two readings reaches 80 | 0 | 1 |

The shared decision routine takes a pure scorer returning the excess above the minimum. It needs fixed row indices, explicit replacements, a known integer range and no visible effects from scoring. For example, an inventory panel could report whether enough warehouses can each fill an order independently. Transferring stock between warehouses during evaluation would invalidate that model.

## Deferring a whole batch

Let L and H bound the total just before the deferred batches. Let s be the range width and w the number of writes since then, including the current frame. Each write changes exactly one contribution by at most s in either direction. Adding these inequalities bounds the new total between L − sw and H + sw, even when writes repeat. Intersect this interval with the global minimum and maximum.

A threshold at or below the lower endpoint succeeds. One strictly above the upper endpoint fails. In either case the algorithm keeps a reference to each nonempty batch and reads no individual writes. It never looks at a later frame.

When the bounds straddle the threshold, replay the batches in order into a dictionary of unresolved positions. If the current batch alone contains every distinct index, discard all deferred batches. Every earlier write then has a newer replacement. Counting the raw writes would be unsafe here. Twenty writes to slot zero leave the other nineteen slots untouched.

## Paying for the remaining uncertainty

The initial collection stays in place. A cursor separates the visited prefix from the untouched suffix. A visited slot outside the dictionary has an exact saved contribution. Each other slot contributes its minimum to L and its maximum to H. The dictionary takes precedence over an initial row or a stale saved score. Updating an existing key preserves insertion order, so only newly appended keys in the visited prefix can invalidate exact scores. When the cursor has reached the end, H equals L plus s times the dictionary size.

For an ambiguous decision, let g be the smaller of the two gaps, target − L and H − target + 1. Resolving one row moves either bound by at most s, so at least the ceiling of g divided by s probes are required under these bounds. On a clean initial prefix the routine groups up to four times that number for bulk scoring. It then visits untouched rows individually as needed, passing over edited positions. If uncertainty remains, all unresolved rows are now in the dictionary. Near an endpoint it takes individual entries from the end. Otherwise it commits their scores together. The factor four trades some extra evaluations for fewer Python loops. Correctness is independent of this choice.

For a large batch with all slots unresolved and binary scores, the routine saves no snapshot. With N rows and a normalized target t, a decision requires t successes or N − t + 1 failures. Score a prefix of the smaller length, then seek whichever kind of witness needs fewer additional rows. If that search exhausts the stream, the opposite answer follows. The prefix can mispredict which side will finish first.

## Comparison and limits

The incremental total in `strong` scores every version. The queue in `optimized` already stops on sufficient bounds. The coalescing snapshot method in `competitor` supplies the ordered dictionary trick, the guaranteed first line per paragraph and a one-sided scan for binary scores. Here the scan chooses its direction after a compulsory prefix. The main extra savings come from the write-count bound, dropping shadowed batches and creating initial score state on demand.

With 512 qualifying crews, a target of one and three successive changes turning crews 0, 1 and 2 into failures, four initial successes prove every answer. The routine scores four rows and decodes zero writes. The queue also scores four rows, with a full row copy and queue setup. The coalescing snapshot scores 512. This example extends to arbitrarily large collections. In another check, 24 batches of 128 writes have thresholds outside the global range. A final batch covers all 128 indices. Only its 128 pairs need decoding out of 3,200 supplied.

For N rows, U writes and Q frames, bookkeeping takes O(N + U + Q) expected work with ordinary dictionary costs, including setup and release. Each initial version and each coalesced replacement is committed at most once. Each unsaved binary scan costs at most N probes and requires at least N current writes. This gives at most N + 2U row calls overall. State and output take O(N + Q) extra space plus one scorer's temporary storage. Trace scoring copies a byte slice. Row call costs can vary greatly.

## Checks and counterexamples

Run `python3 -B check.py trial.py competitor.py` with the original and competing modules as the two file arguments. An independent evaluator checks full ordered replies and exact types from all five methods. A separate pass counts callbacks through the shared routine. The control counts below model the queue and snapshot evaluation orders using independently recomputed scores. They exclude dictionary operations, setup and all other costs.

| Stream | Seed | Queue | Coalescing snapshot | Deferred writes |
| --- | --- | ---: | ---: | ---: |
| Page | 1 | 115 | 120 | 118 |
| Page | 2 | 118 | 120 | 110 |
| Dispatch | 1 | 119 | 121 | 112 |
| Dispatch | 2 | 85 | 104 | 87 |
| Sensor | 1 | 108 | 121 | 120 |
| Sensor | 2 | 118 | 121 | 120 |
| Full dispatch refresh | 1 | 484 | 526 | 499 |
| Full dispatch refresh | 2 | 480 | 529 | 494 |

Each ordinary stream has 40 decisions and each full refresh stream has 12. The queue uses fewer row calls in six of the eight streams. The counts establish no elapsed-time advantage.

When the first of 65 crews is the only success and its replacement still qualifies, the two decisions at target one take 66 probes here and two with direct scanning. A dense example with target nine starts with two successes, seven failures and then eleven successes. Choosing to seek failures after the prefix takes all 20 probes. The coalescing snapshot method seeks successes immediately and stops at 16. Tight thresholds, expensive speculative probes and bookkeeping on short histories can all erase the benefit.
