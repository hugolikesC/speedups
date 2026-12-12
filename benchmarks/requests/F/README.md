# Reusing answers to conditional queries

An application can supply ordinary Python code that reads input slots and
asks smaller questions. The engine discovers the inputs each answer depends
on as the code runs. The caller supplies neither a graph nor a fixed list
of top-level questions. Python 3.10+ and the standard library are sufficient.

```python
from candidate import make

def compute(q, read, ask):
    if q == 0:
        return 2 * read(0)
    if q == 1:
        return 1 + read(1)
    return ask(read(2))

engine = make((2, 7, 0), 3, compute)
assert engine.apply({}, (2,)) == (4,)
assert engine.apply({0: 6}, ()) == ()
assert engine.apply({2: 1}, (2, 0, 2)) == (8, 12, 8)
assert engine.apply({2: 0}, (2,)) == (12,)
```

Each call applies every edit before answering the request tuple, including
duplicates in their original positions. Empty requests still commit edits.
A question may ask only lower-numbered questions. The callback must be
pure, deterministic and total, with at most 24 nested calls on any live
path. It must release both callbacks when it returns. Values are plain
integers of magnitude at most `10**18`, strings, bytes or `None`. Booleans
are excluded. The engine checks types before comparing values.

## Sparse changes

A read sets a bit in the current question's mask. Asking a child includes
the child's whole mask, even on a cache hit. When the child runs, it gets
its own accumulator so that its mask includes only its own dependencies.
Each recomputation replaces the mask, even if the answer stays equal.

Answers validated together share a small mutable record. It accumulates
the union of input changes since validation. An answer can be reused when
this union misses its mask. Every value read on the old path is then
unchanged. By induction on question number the child answers agree too.
Determinism gives the same branch choices, reads and final value. This
argument also covers a parent whose choice of child depends on an earlier
answer.

The engine updates at most 12 such records per batch. It marks older ones
fully dirty, so a dormant answer can require an extra evaluation. An empty
dependency mask is always safe. Masks use one bit per input up to 1,024
slots. Larger inputs fold onto those same bits. Collisions cause extra
work only. Edits to bits outside all observed dependencies can be ignored
for validation because the physical input slots are already up to date.

## Broad changes

Tracking every read can be expensive. When many observed inputs change
or a sample of current requests looks heavily affected, the engine can
switch to direct per-frame memoization. It first saves a **seed** of
answers whose masks pass the full validation test, including edits that
arrived with empty requests.

A set of physical input indices guards the seed, including every alias
of a protected bit. When a guarded input is edited, all affected seed
answers are removed. Each fresh memo starts with a copy of the surviving
entries. Answers computed without tracking stay in that working memo
only until the next effective edit. No new seed entries are added in
direct mode. The engine returns to tracking after four consecutive light
updates or after its bounded trial. Switching strategies can change the
cost, never the validity test.

## Costs and checks

For fixed mask width, storage is linear in inputs and possible questions.
Tracking pays for edits, requests and computations reached on misses.
A mode switch can scan all input and question slots. Direct evaluation
copies a question-sized table on a changed, requested frame and can
scan all protected entries on a guard hit. Very cheap callbacks, frequently
changing branches and alternating bursts can favor plain per-frame
memoization. An unchanged intermediate result may still cause a parent
to run again.

Run `python3 -B -bb check.py` from this directory. A separate evaluator
starts with a fresh memo each frame and checks exact types, values and
order. Tests cover branch switches with equal answers, silent edits,
folded bits, dormant paths, deep live and historical chains, broad rewrites,
independent engines and immediate callback release on CPython.
