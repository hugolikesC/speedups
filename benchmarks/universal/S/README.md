# Audit a batch runner

`check.py` exports `audit(run)`. Pass a callable with the signature `run(fn, items, key=None)`. The audit raises on a detected violation and returns a dictionary of integer counts on success. It uses Python 3.10 or newer and the standard library. No timing threshold affects the result.

~~~python
from check import audit

def direct(fn, items, key=None):
    return [fn(x) for x in items], len(items)

print(audit(direct))
~~~

Run `python3 -B check.py` for a self-test. It accepts direct execution, dictionary reuse and partial reuse. It also checks that four deliberately faulty examples fail. They truncate on `StopIteration`, reverse callback order, return a Boolean count or choose the last equal representative.

Each audit submits 247 batches containing 16,324 positions. The totals include 55 projected batches, 73 expected failures and three empty batches. These categories overlap. Positions include ignored suffixes. The call count includes callbacks that raise, and varies with legal reuse decisions.

## What is checked

A successful result is a pair containing an exact list of answers in input order and an exact integer matching the observed calls. The inputs cover collisions, falsey values and callables, cached `None`, shared objects, equal but distinct items, unhashable records, nested mutable data and changing patterns of repetition.

Each first dictionary key requires a call on its original item. Later occurrences may be evaluated again or skipped. The audit matches the call trace to increasing positions by object identity. It uses the earliest matching position because a later occurrence of the same object already has a prior matching key. Moving a match earlier therefore cannot uncover a required first occurrence.

The audit permits eager, repeated or omitted projections. Once a callback fails, the failing call must end the trace and later rows must be ignored. Ordinary exceptions must propagate as the original exception. A callback's `StopIteration` can also become `RuntimeError`.

Snapshots check input identity and contents at batch boundaries and during callbacks. Earlier batches are rechecked for changed answers, altered inputs and late calls. A finite audit cannot detect every possible fault. For instance, dormant retained state and edits restored between observations can be invisible. When two positions contain the very same object, a trace can establish only that a legal assignment to positions exists.
