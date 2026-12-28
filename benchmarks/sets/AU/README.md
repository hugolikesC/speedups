# Exact top-k audit

Pass a factory to `audit.exercise(make)`. Each call to `make((initial, k))` must
create an independent engine. The tuple `initial` holds N integer scores in
[−10¹², 10¹²], with 1 ≤ k ≤ N ≤ 2³¹. An ID is a zero-based position.
`engine.apply(batch)` assigns every `(ID, score)` in a tuple of edits with
distinct IDs. Empty batches query the current state. Return the first k IDs
by descending score, breaking ties by smaller ID. All tuples and integers must
be exact built-ins.

For example, with a candidate factory in scope, run

```python
from audit import exercise

engine = make(((7, -3, 7), 2))
old = engine.apply(())               # (0, 2)
new = engine.apply(((1, 8),))        # (1, 0), old remains (0, 2)
counts = exercise(make)
```

The oracle updates a separate score list and stably sorts increasing IDs by
descending score after every batch. It checks exact types, length and each
rank. It retains up to five replies with independent expected tuples and
checks them again after later calls and after dropping its engine references.
A mismatch raises `audit.Mismatch` with a one-based call number and, when
applicable, a zero-based rank. Candidate exceptions propagate.

- For N from 1 to 3 and every k, try all 2,358 ordered transitions between
  score vectors over {−1, 0, 1}. Apply changed IDs in descending order, repeat
  the batch, then restore all IDs in ascending order.
- Rewrite a losing score repeatedly, then demote a winner to expose the last
  write. Test ties, full replacements, adjacent extreme scores and swaps at
  the cutoff around powers of two and at N = 12,288.
- Interleave four engines, including two built from the same spec. Release
  and recreate one while the others continue. Local `Random` instances with
  seeds 1 and 2 drive sizes, scores, engine choices and edits. Batch IDs are
  sampled without replacement using only `random()` and index arithmetic.

On success the returned dictionary counts engines, calls, edits (including
unchanged assignments), empty and full batches, and saved reply checks.
For a batch of m edits the oracle uses O(m + N log N + k) worst-case work.
Storage is linear in the live input sizes plus the bounded reply sample.
These finite cases check observable behavior. They cannot certify all sizes,
memory bounds, or whether a candidate retains references internally.

## Replay

Run `python3 -B check.py` from this directory with CPython 3.10 or later.
The check validates generated inputs, compares against lexicographically
sorted pairs of negated scores and IDs, verifies coverage counts, and
requires rejection of twelve faulty factories.
