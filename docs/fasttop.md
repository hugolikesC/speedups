# Ordered rankings with an optional C backend

A dashboard that repeatedly shows the highest scores can update a small set of candidates. It needs to know both when a new entry could win and when the stored candidates can no longer prove the answer. This implementation returns exactly the same ordered IDs as [TopK](ranking.md) on valid inputs. It accepts Python integers of arbitrary size. There is no conversion to floating point.

## Use an explicit build

A regular GIL-enabled CPython 3.10 or newer, C11 compiler and Python headers are required on macOS or Linux. Compile into a new or empty directory. Load only trusted binaries built for the current interpreter and platform. Neither importing the package nor installing its wheel runs a compiler.

~~~python
from speedups import fasttop

library = fasttop.build("ranking-build")
make = fasttop.load(library)
leaders = make((7, 8, 7, 0), 2)
first = leaders.apply(())
assert first == (1, 0)
assert leaders.apply(((2, 10), (1, 1))) == (2, 0)
assert leaders.apply(((3, 2**100),)) == (3, 2)
assert first == (1, 0)
~~~

Use plain tuples and plain integers. The initial scores are nonempty, k is in 1 through the table length, and each batch is a tuple of distinct (ID, replacement score) pairs. Pass arguments positionally. The lowest ID wins a tie. Empty batches request the current answer. Type errors raise TypeError. Invalid sizes, IDs and duplicate IDs raise ValueError. A failed update leaves the scores unchanged. Keep a separate instance for each independent stream. No concurrent or reentrant use of the same instance.

## Index policies

The default `make(initial, k, "front")` chooses the leading k entries plus up to 64 reserves on its first query. It remembers the worst retained score and ID as a pair. Every untracked entry ranks strictly below this pair. A single ID that no longer holds the score can still define the threshold. Moving that ID never changes the saved threshold.

A small batch sorts only the changed entries meeting the threshold and merges them with the untouched part of the stored order. If the result is too long, it tightens the threshold to the new last retained entry. If the result has fewer than k entries, a fresh bounded heap over all current scores selects the next group. Every entry absent from a successful merge was already below the threshold or just moved below it. Those entries cannot precede any of the k replies. A batch exceeding a quarter of the entire table instead requests fresh selection on any effective change.

Two other modes use the same validation, score representation and reply code. `"rebuild"` selects k winners again after an effective change. `"order"` stores the order of the whole table and merges changed elements into it. These modes are useful controls for identifying where incremental maintenance saves work.

An edit takes space proportional to the batch for rollback. The persistent table and scratch arrays use linear space in the number of IDs. A fresh selection of r candidates from n scores takes O(n log(r+1)) comparisons in the worst case. A successful sparse merge with u changes takes O(r + u log(u+1)) comparisons and visits. An edit strictly below the retained threshold can finish after validation and the change tests. Comparisons on very large integers may cost more than comparisons on machine integers. A changed reply needs space for k IDs.

See the [differential and rollback checks](../tests/test_fasttop.py) and [implementation](../speedups/top.c). Compilation and loading are separate one-time costs. The pure Python [TopK](ranking.md) remains available without a compiler.
