# Reuse nested answers as inputs change

[Results](RESULTS.md) · [Choice before test](CHOICE.md) · [Plan](PLAN.md) · [Selected algorithm](F/README.md) · [Read dependency checks](verification/README.md) · [Source history fixture](project/README.md)

A calculation can read an input and ask a lower-numbered question. The answer can determine which other inputs and questions it needs. The caller supplies only the initial input values, a count of possible questions, the calculation function, edits to inputs and the questions for each frame. The evaluator receives no dependency graph and no version IDs.

## What transferred?

The subsequent [native experiment](native/README.md) saves checking costs and retains answers across longer gaps. It cut the checked Python time by 5.79× and 5.64× on 22 known streams. A simpler native method won two of those streams. All available custom calculations still won.

**The choice of comparison changes the answer.** The [stronger controls](transfer/RESULTS.md) use the same local loop and can retain an entire memo over unchanged states. With that comparison the trusted package won 14 of the original 24 streams on CPython 3.13 and 15 on 3.15. In 22 new streams it won 11 and 12 respectively. The default checked mode won only four new streams on each runtime. Each new application’s custom method beat both package modes. The [history experiment](history/RESULTS.md) counts the costs and potential savings of keeping several past paths.

We selected F from six methods on ten development streams, then kept it fixed on 24 more. It beat the faster of the two [per-frame memoization controls](direct.py) by median on all 24 streams in both Python versions. The sum of whole-stream medians improved by 1.50× on CPython 3.13 and 1.44× on CPython 3.15. F was the fastest candidate for 12 streams on each version. Alternative methods won some of the largest individual improvements. Both versions ran the same examples on one computer. The 24 test streams come from six synthetic application families, two scenarios and two seeds each.

F records input reads in a bit mask. Asking another question incorporates the child's mask. A group shared by many stored answers remembers which inputs changed since those answers were checked. When a question returns, F tests the bits before deciding whether to run its calculation. During periods of heavy change it switches to a less expensive direct evaluator. This makes the cost of its direct loop an important control. A win can reflect faster memoization as well as doing less work.

## Try the research code

From this directory, use Python 3.10 or later. Read the [callback contract](F/README.md) first. The research method assumes valid callbacks, inputs and updates.

~~~python
from F.candidate import make

def compute(q, read, ask):
    if q == 0:
        return read(0) * 2
    if q == 1:
        return read(1) + 1
    return ask(read(2))

engine = make((2, 7, 0), 3, compute)
assert engine.apply({}, (2, 2)) == (4, 4)
assert engine.apply({1: 11}, ()) == ()
assert engine.apply({2: 1}, (2, 0)) == (12, 4)
~~~

## Verify

~~~sh
python3 -B -bb compare.py --audit
python3 -B -bb verification/review.py F/candidate.py
python3 -B tables.py
PYTHONHASHSEED=280173 python3 -B compare.py --replay test
~~~

The [table generator](tables.py) verifies the saved source digests, case signatures, ordered answers, exact types, callback counts, schedules and selection. Each replay evaluates all eight methods. For new measurements start a fresh interpreter with the same hash seed and use `compare.py --measure test --out new.json`. Timings include constructing the engine, all edits and answers and release. We supply the edits ahead of time. The clock excludes generating the data and checking answers.
