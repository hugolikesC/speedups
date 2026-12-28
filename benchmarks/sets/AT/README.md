# Exact top-k reference and sample validator

`reference(spec, requests)` accepts valid streams of any length, including zero.
The spec is `(initial, k)`. The tuple `initial` contains N scores, one per
zero-based ID, with 1 ≤ N ≤ 2³¹ and 1 ≤ k ≤ N. Scores are integers from
−10¹² through 10¹². Each batch is a tuple of distinct-ID `(id, newscore)`
pairs. Unchanged scores, empty batches and full replacements are legal.

The reference copies the scores and applies each complete batch before
sorting all IDs by descending score. Python's stable sort retains ascending
ID order for ties. Each reply is a fresh tuple of the first k IDs.

```python
from validate import reference

spec = ((5, 5, -2), 2)
batches = [(), ((1, 0), (2, 6)), ((2, 5),)]
assert reference(spec, batches) == [(0, 1), (2, 0), (0, 2)]
```

`validate((spec, requests))` checks a generated sample and returns the same
list of replies. Invalid samples raise `ValueError`. The outer pair, spec,
initial scores, batches and update pairs must be plain tuples. Requests must
be a plain list. All numbers must be plain integers, excluding booleans.

- N ranges from 2,048 to 12,288 and k from 1 to 1,024.
- The 64 to 100 batches contain at most 160,000 pairs, counting unchanged writes.
- At least one batch is empty and at least one write changes a score.
- Two distinct IDs must share a score initially or after a complete batch.
  The tie can occur anywhere in the ranking.

A single sample cannot establish case naming, realism, repeatability or
variation across seeds. The reference assumes valid inputs and sufficient
memory for the score copy, full ordering and returned replies.

For B batches and U writes, the reference takes O(N + U + B N log(N+1))
time in the worst case. Validation adds O(N + U + B N) expected time using
sets to check uniqueness and ties. Both use O(N) working space plus O(B k)
for the result.

Run `python3 -B check.py` from this directory with Python 3.10 or newer.
The checks compare small streams against pairwise rank counts and cover
generator limits, malformed inputs and saved replies.
