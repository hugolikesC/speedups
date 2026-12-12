# Reusing conditional queries after edits

An application supplies a computation and chooses the questions to ask on
each call. The evaluator learns dependencies from actual reads and nested
questions. It can switch to direct evaluation when too much cached work
would be lost.

```python
from candidate import make

def compute(q, read, ask):
    if q == 0:
        return 2 * read(0)
    if q == 1:
        return read(1) + 1
    return ask(read(2))

engine = make((2, 7, 0), 3, compute)
first = engine.apply({}, (2,))
assert engine.apply({0: 6}, ()) == ()
assert engine.apply({2: 1}, (2, 0, 2)) == (8, 12, 8)
assert engine.apply({2: 0}, (2,)) == (12,)
assert first == (4,)
```

## Contract

Python 3.10+ and the standard library are sufficient. Give `make` an initial
tuple of input values, the number of questions and a pure, deterministic,
total `compute(q, read, ask)`. Input and question indices start at zero.
The function can read any input and ask any smaller question, repeatedly or
conditionally. Each path has at most 24 calls including the root. The
function must not retain either callback.

Use only exact built-in integers from −10¹⁸ to 10¹⁸, strings, bytes and
`None`. Booleans are excluded. Equal values of the same type must be
interchangeable. Call `apply(edits, requests)` sequentially with a plain
dictionary of input replacements and a tuple of question IDs. Edits take
effect even with no requests. Results are immutable tuples in request order.

## Why reuse is safe

In direct mode a memo shares duplicate and nested calls while the inputs
stay unchanged. It is cleared before answering after an actual edit.
Each switch between modes also starts with an empty memo, so an answer
computed without tracing can never hide a dependency.

In tracking mode a question records the slots it reads and the union of
its children's observations, including children answered from cache.
A group of entries validated together shares a cell. That cell accumulates
the set of changed input slots since validation. If no recorded slot was
touched, the computation must take the same branches and give the same
answer. This follows inductively because every child question is smaller.
A miss records the new path even if the scalar answer stays equal.

The trace reserves one low bit per input up to 1,024. Larger input
indices wrap around. A collision can force an unnecessary miss but cannot
hide an edit. At most 16 cells receive updates. Before retiring a cell the
engine marks all its input bits dirty. Entries still pointing to it must
then recompute on demand unless they depend on no inputs.

## When to track

A cold request with fewer than eight IDs starts direct. Repeated demand,
a larger request or a substantial previous sparse memo can start tracking.
Changing at least three quarters of the inputs selects direct evaluation.
For smaller edits, a hit on a bit common to every recorded question also
discards the cache. Missing all observed dependencies leaves it intact.

For intermediate cases, separate high bits record the questions reached
under each root. The union counts distinct calls a fresh per-frame memo
would make, without executing them again. It is exact through 2,048
questions. Beyond that point collisions can undercount and affect only the
mode decision. The evaluator skips the union when first visits already
show enough savings.

If more than a third of that work is recomputed twice in succession,
similar edits trigger a direct interval. The engine can retry after 24
further edited requests, earlier if the edit size drops below a third
of its former size or a shared invalidating slot stops changing. These
thresholds estimate work in calls. They cannot know callback expense.

## Cost and check

The cache holds input scalars and at most one record per question.
Small demands over large question spaces use a dictionary. A tracked
transition processes the changed slots and up to 16 bounded masks.
Lookups and recording add overhead to each reached question, read and
nested call. Every result still needs all requested positions. Constantly
changing cheap computations can run faster with a plain per-frame memo.

Run `python3 -B -bb check.py` in this directory. The checks exercise
switches, delayed requests, conditional reads, colliding masks, repeated
children, exact types, independent streams, maximum depth and release of
the engine. In a separate counted example, 32 chains of four questions
run over 32 frames. One changed input per edit takes **252 calls** including
the first frame. Full memoized replay takes **4,096**. With every input
changing, both take **4,096**. These are callback counts. Wall time also
includes bookkeeping and the work performed inside each call.
