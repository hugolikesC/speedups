# Updating a computation graph with bounded bitsets

Run `python3 -B -bb check.py` with Python 3.10 or later. Only the standard
library is required. Setup includes the initial computation.

```python
from candidate import make

graph = make((8, 3), ((max, (1, 0)), (lambda a: a + 4, (2,))), (3, 2, 0, 3))
assert graph.apply({}) == (12, 8, 8, 12)
assert graph.apply({0: 2}) == (7, 3, 2, 7)
assert graph.apply({}) == (7, 3, 2, 7)
```

Inputs come first, then each `(function, parents)` in topological order.
Parents can repeat. Targets can be empty or contain repeated indices. Each
call replaces the specified inputs and returns the full target tuple.
Earlier tuples remain usable. Use one caller per graph.

Values must be exact built-in signed 64-bit integers, strings, bytes or
`None`. Booleans are excluded. Callbacks must be total, deterministic and
pure. Equal values of the same type must be interchangeable. The evaluator
assumes valid data and compares values only after checking their types.

## Sparse propagation

A backward pass keeps the ancestors of targets. An operation without parents
runs once. For each producer the graph groups its live consumers by block
of 512 computation indices. The earliest index has the highest bit. A single
integer OR can schedule many consumers, including a join reached from several
parents. Repeated parent arguments still reach the callback in full.

The evaluator installs all actual input changes before running a callback.
A min-heap selects the earliest pending block. Within it, `bit_length()`
selects the earliest pending operation. A changed result adds its local
consumer bits and schedules later blocks. An equal result adds nothing.
It cannot cancel a different parent's request to evaluate a join.

All edges point forward. Newly added local work is drained before advancing
to the next block. A popped block can never receive more work, so each
scheduled operation runs once with final parent values. When no target
changes, the previous immutable answer is still valid.

## When most values change

If a sparse pass changes at least 32 operations and at least two thirds of
the live operations with parents, the next similar edit can use a straight
topological pass. For a single influential input it must change again.
Otherwise at least half as many inputs with live consumers must change,
with a minimum of two.

This pass computes every live operation with parents. It gathers the full
answer and checks up to eight rotating sample positions. If fewer than half
changed, the evaluator resumes sparse propagation. The sample affects only
the choice of future work. A prediction can waste calls on unaffected or
expensive branches, particularly when edit patterns change abruptly.

## Costs and checks

Setup and retained storage are linear in input and node count, parent
references and targets, plus the values and callbacks themselves. Masks
stay within 512 bits even for long chains. Only occupied blocks need heap
entries. No traversal uses recursion or retains previous edit dictionaries.

Sparse work covers edits, scheduled callbacks and their argument reads,
value comparisons, and the outgoing block groups of changed producers.
For *b* occupied blocks, heap work is O(*b* log(*b* + 1)). Rebuilding the
answer takes time proportional to the target count. Setup can dominate
short streams. Very cheap dense graphs can favour direct replay.

The tests compare against full replay and exercise equal-value cutoffs,
duplicate edges, unused operations, unhashable callbacks, mixed types,
wide joins, block boundaries and switches between the two paths.
