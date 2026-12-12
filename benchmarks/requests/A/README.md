# Reusing answers to conditional queries

`make(initial, count, compute)` creates an independent engine. Each call to
`apply(edits, requests)` applies all input replacements and returns an immutable
tuple in request order. An empty request still applies edits. The engine learns
dependencies during execution, so the caller supplies no graph.

```python
from candidate import make

def compute(q, read, ask):
    if q == 0:
        return read(0) * 2
    if q == 1:
        return read(1) + 1
    return ask(read(2))

engine = make((2, 7, 0), 3, compute)
assert engine.apply({}, (2,)) == (4,)
assert engine.apply({0: 6}, ()) == ()
assert engine.apply({2: 1}, (2, 0, 2)) == (8, 12, 8)
assert engine.apply({2: 0}, (2,)) == (12,)
```

## Contract

Use Python 3.10 or later. Supply a tuple of input values, a fixed number of
questions and a total, deterministic, pure callback. Questions start at zero.
A question may read any input and ask any strictly lower question, including
repeated or conditional calls. Each active path has at most 24 calls to
`compute`. The callback must release `read` and `ask` when it returns.

Values are exact built-in integers of magnitude at most 10¹⁸, strings, bytes
or `None`. Booleans are excluded. Equal values of the same type must be
interchangeable. Use one caller per engine and update it only through `apply`,
passing an edit dictionary and a tuple of question IDs.

## How reuse works

A dictionary holds valid answers, including `None`. On a miss, the engine
records each distinct input read and each child asked, even when the child
answer is already cached. A nested miss temporarily takes over recording and
restores the caller's record on return. The engine stores no bound method
pointing back to itself.

Each source holds a list of its direct users. Each user records its position
in each such list. When an input changes type or value, the engine detaches
its list and adds the users to a pending set. It follows the same rule for
each invalidated question. To remove a single user from a list that stays
live, it moves the final entry into the gap and updates that entry's position.
This avoids searching a long list on every removal.

All pending questions are cached. Once processed, a question no longer appears
in any live list, so overlapping paths cannot invalidate it twice. If every
remaining answer is pending, the engine can clear the whole index. It uses
this shortcut only when there are at most eight possible source slots per
pending question, bounding the cost of allocating fresh arrays.

Any surviving question still observes the same direct inputs and child
answers. Induction on question number and determinism give the same branches
and result. Discarded answers are computed only when demanded. They acquire
fresh dependencies even if the result happens to equal the previous answer.

## Costs and limits

Construction is linear in inputs plus possible questions and invokes no
callbacks. Storage adds one record per live dependency and the current values.
The engine keeps no old frames or answer histories.

With ordinary amortized dictionary and list costs, frame work is linear in
the edits, invalidated questions and their discarded links, requests, cache
misses and calls to `read` and `ask`. Add scalar comparison and callback costs.
A widely used input can invalidate many answers before a small request. Even
a child that ultimately returns the same value can invalidate its callers.
Cheap queries with little reuse may favor a fresh per-frame memo.

## Verification

Run `python3 -B -bb check.py`. A fresh memo checks every frame. Independently,
transitive input sets predict the expected callbacks. The tests check both
directions of the index, 3,840 subscriber removal cases, 324 ordered branch
transitions, 400 seeded frames, maximum nesting and object release.

In the six-frame fan-out test the engine called `compute` 204 times. A fresh
memo called it 392 times. Those counts include the initial requests. They
measure callback work only. Index maintenance also takes time.
