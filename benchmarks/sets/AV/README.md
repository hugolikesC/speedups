# Exact top k after score changes

`Whole((initial, k))` and `Basic((initial, k))` each copy the initial scores and
compute the first answer. A score's zero-based index is its ID. Pass a tuple of
`(ID, new_score)` pairs to `apply`. It commits the entire batch and returns a
tuple of the first k IDs by descending score, with smaller IDs first on ties.
An empty batch returns the cached tuple. Earlier answers stay valid.

```python
from controls import Basic, Whole

for factory in (Whole, Basic):
    engine = factory(((7, 7, 1, -3), 2))
    first = engine.apply(())
    assert engine.apply(((3, 8), (0, 1))) == (3, 1)
    assert engine.apply(()) == (3, 1)
    assert first == (0, 1)
```

Both controls scan IDs in ascending order and use stable selection by score.
Every nonempty batch triggers a fresh selection, even for unchanged scores.

| Control | Selection | Worst-case time at construction or per nonempty batch | Selection workspace |
| --- | --- | --- | --- |
| Whole | Sort all IDs in descending score order and slice | O(N log(N+1)) | O(N) |
| Basic | Use `heapq.nlargest` with the score as key | O(N log(k+1)) | O(k) |

CPython can use a maximum scan for k = 1 or a full sort for k = N in
`nlargest`. Both controls retain O(N) space and take O(1) time for an empty
batch. Neither exploits sparse changes to avoid scanning all IDs.

Inputs are assumed valid. Use plain tuples and integers, 1 ≤ k ≤ N ≤ 2³¹,
scores from −10¹² to 10¹² inclusive, and distinct in-range IDs within a batch.
Calls are sequential. Available memory limits practical input sizes.

Run `python3 -B check.py` in this directory with CPython 3.10 or later.
The checks compare both controls against a score-grouping oracle and exercise
ties, extreme scores, full replacements, interleaved instances and saved answers.
