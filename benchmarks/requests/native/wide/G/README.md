# Wide conditional query audit

Run the standalone self-test from this directory with CPython 3.10+.

```sh
python3 -I -B -S -bb -W error check.py
```

For a checked engine, import `exercise` from `audit.py` and call
`exercise(make)`. The factory receives `initial, count, compute` and supplies
`apply(edits, requests)` and `clear()`. Use the checked interface described
in [Nested queries](../../../../../docs/nested.md). The audit intentionally
exercises documented errors, so trusted or valid-input-only engines are
outside its scope.

Each successful batch gets a fresh reference calculation. Its memo lasts
one batch and records the longest active path through each question.
The audit compares exact tuple and scalar types, values and order. It reuses
the caller's edit dictionary and keeps old answers for later comparison.
The self-test uses a second evaluator that recursively recomputes even
shared children.

## What the cases distinguish

- Changing a selector can leave the answer equal while changing its inputs.
  A later write tests whether a parent follows the new branch. One gap
  starts with a silent relevant edit followed by 257 unrelated changes.
- Sixteen inputs share each of 32 residues modulo 1,024. Packing them into
  an integer exposes aliasing and pairs of simultaneous writes that cancel
  in an incorrectly maintained change mask.
- A 24-level graph routes through 192 active questions in 16,200 slots.
  A separate graph reaches 6,144 questions. Two binary reductions and a
  flat sum share 2,048 leaves. Opposite edits cancel in the ordinary sums
  and change the weighted result.
- A shortcut shrinks and restores a path without changing the answer.
  The audit requests each possible proper suffix before a 25-question path
  and checks the legal 24-question boundary. Cache reuse is optional.
- A weighted sum expands from a single read to the entire table at 15
  widths around 64, 128, 1,024, 4,096 and 16,384 inputs. A separate sparse
  check puts inputs at indices 0 and 65,536 in the same batch.
- Validation failures must preserve inputs. Errors during computation must
  leave the edits committed. The checks include reentry and recovery, two
  independent engines, empty requests, duplicates and resets.

A passing run covers 1,070 successful batches, including 497 with no requests.
It checks 2,812 answer positions and 72 expected failures. On GIL CPython the self-test
also rejects 26 deliberately faulty variants for the expected reasons.

Weak references check callable release, including a caller-created cycle.
On GIL CPython the audit additionally checks immediate acyclic release and
samples references to earlier caller containers. It cannot prove a memory
bound, determine which answers were reused or measure speed.
