# Repeat after a compatibility fix

The [first comparison](../TABLES.md) met the timing criteria in the [plan](../PLAN.md). It also passed the recorded compatibility examples and giant witnesses. A separate check of the complete loop suite then exposed a failure. In [test_unknown_instruction_layout_costs_only_an_extra_check](../../../../../tests/test_loop_small.py) the runtime loop marker is explicitly disabled after the templates are built. The initial candidate still attempted to count that marker and raised `TypeError`. We rejected that candidate for release.

The [revised helper](count.py) checks whether the marker is disabled at call time. The other difference is a comment explaining when to try the decision. The package test that found the failure now passes, along with the 99 other loop tests on each of CPython 3.10–3.15.

## Decision before the repeat

Repeat the full comparison, including all 384 cases and the 31 selected launch programs, with the same methods, arguments, timing boundaries, order and thresholds. Keep the original observations. A repeat on the same inputs tests the corrected implementation and does not provide a new independent sample. Only the corrected result is eligible for a release. All compatibility checks still apply.

The [revised file list](frozen.sha256) uses paths in the staged study. Start from the [fixed recorder](https://github.com/hugolikesC/speedups/tree/b7da7148791261dc4b6c755a360e183db6c2fb21) and replace only the study's `count.py` and `frozen.sha256` with the files here. The hashes in each log bind the exact helper and recorder. The timing harness builds both engines from 0.43. It inserts the revised helper only in the trial.
