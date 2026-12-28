# First matches with a lazy prefix index

A search that stops on its first match also proves that every earlier candidate failed. Save that prefix, update only its affected entries and defer the rest of the search until the prefix contains no match.

## Jobs and answers

`cases(seed)` supplies four independent jobs. A payload is `(kind, rule, initial, writes)`. Apply each `(index, new_value)` assignment to a private copy of the initial sequence. Return a tuple containing the initial first matching index and one answer after every assignment, including repeated answers. Positions are zero-based. Absence is −1.

| Kind | Data and rule | Match at j |
| --- | --- | --- |
| quote | Ranked carrier offers of (capacity, price) and a rule of (load, budget) | Offer j has sufficient capacity and costs at most the budget. |
| room | Appointments of (start, finish) in start order and a changeover time | Finish j plus changeover exceeds start j + 1. |
| quota | Daily production quantities and a three-day quota | The sum starting at j strictly exceeds the quota. |

The four workloads cover temporary carrier discounts, blocks of rescheduled meetings, overlapping rush orders and a short plan with frequent revisions near its start. They use plain integers, tuples and valid nonnegative write indices. Room changes preserve start order. Each rule is fixed for the whole job. Positions do not shift.

## Example

```python
from trial import direct, strong, optimized

job = ("quote", (1, 5), ((2, 1), (0, 1), (2, 9), (2, 3)),
       ((3, (1, 7)), (2, (1, 5)), (0, (0, 1)), (2, (0, 1)), (1, (1, 4))))
assert direct(job) == strong(job) == optimized(job) == (0, 0, 0, 2, -1, 1)
```

The first two edits affect offers beyond the first winner. When that winner disappears, the suspended search sees the revised offer at index 2. After the last match disappears, a change at index 1 creates a new winner.

## Methods

`direct` runs a specialized short-circuiting loop after each write. `strong` indexes every match in a bytearray. It recomputes only the affected entries and uses the native byte search when the first answer might change.

`optimized` uses the same byte representation. A single forward iterator discovers candidate starts up through the first hit. All flags before its stopping boundary are exact. For a predicate of width w, a write at i can affect only starts from i − w + 1 through i, clipped to valid starts. Update their intersection with the discovered prefix. If the write lies beyond all windows in that prefix, the assignment alone suffices. If a winner can change, search the prefix. When it has no hit, resume the iterator over the current data. Each newly encountered failure already has a zero flag. Record the first new success and move the boundary. Unseen windows require no maintenance because the iterator reads them only upon discovery.

## Costs and limits

For M input cells, N candidate starts and R writes, all methods copy M references and materialize R + 1 answers. Direct tests at most (R + 1)N candidates. Both indexed methods allocate N zero or initialized bytes. The full index evaluates N predicates initially and at most w per write. If D starts are ever discovered, lazy indexing evaluates exactly D discovery predicates plus one per affected, previously discovered start on each write. Both indexes can still search a linear byte span per edit. The lazy method adds iterator and boundary checks. A short hot prefix with dense edits can favor the direct loop. Early exhaustion can leave the lazy method doing all the work of the full index plus extra bookkeeping.

This method needs side-effect-free predicates of fixed local width. Insertions, rule changes or a predicate depending on earlier history invalidate the update rule.

Run `python3 -B check.py` from this directory with CPython 3.10 or newer. The checks compare full ordered replies with an independent oracle on both seeds, short and empty inputs, changes beyond the current winner and all pairs of reversible bit flips on five-cell examples.
