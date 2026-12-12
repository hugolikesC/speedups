# Do the gains survive faster controls?

The [initial comparison](../RESULTS.md) used two per-frame memoizers. F beat both by median on every held-back stream. F's fallback also uses a different inner loop. We now give direct evaluation a similar local recursive closure, indexed storage and a loop for top-level requests. Test whether tracking dependencies still helps. Measure the cost of validating the public API separately.

## Comparisons

Every timing starts with a new engine, pays for all edits and ordered answers, and releases the engine before stopping the clock. The data, questions, calculation function and input edits are already available. Retain replies through each pass and check every value, type and position. Count calls to the opaque calculation in separate replays. The specialist implementations can bypass it completely. Their work cannot be compared by counting these calls.

Use the same [eight-way balanced schedule](../../sequence_trials.py) as before, with one excluded warmup, eight scored rounds and PYTHONHASHSEED=280173. Use medians per complete stream and compare their sums. Hold the selected [algorithm](../F/README.md) fixed. Include both the checked and trusted modes of the packaged version. The main general control is the fastest per stream among the two original direct controls and the [two new ones](README.md). Give this control hindsight. Report comparisons to the application-specific alternatives separately, even where they win.

## Three groups

1. Repeat the original 24 test streams. They are now known. The eighth method is A, the original invalidation control.
2. Use the [public history fixture](../project/README.md) with seeds 613939 and 928817. The two reporting modes share source data. Include two application-specific controls, one fresh and one updated. Drop the original dictionary memoizer to fit eight methods. Compare with the best of the three remaining general controls here. Parsing source, preparing the snapshot facts and deriving edits remain outside timing.
3. Eleven application authors each supply one new scenario and a specialist. Run each on seeds 367183 and 706213 for 22 streams. These scenarios include inexpensive callbacks, bursty edits and changing request sets. They are designed to challenge reuse. The specialist is the eighth method. Freeze the tested implementations and the driver before opening their generators. Do not use these timings to tune the selected algorithm or choose the comparison controls.

Run on the same macOS arm64 host with CPython 3.13 and 3.15. A failure of correctness disqualifies the affected method. Preserve a reproducer. All inputs are generated locally. The third group uses independent designs by teams that also supplied earlier applications. The two seeds within each design and the two runtimes are repeated observations of those eleven application families.
