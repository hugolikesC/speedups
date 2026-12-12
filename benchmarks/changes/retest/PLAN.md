# A fresh test of adaptive updates

We chose **E** after inspecting the [initial study](../README.md). Its
reverse index can be switched off when the cost of maintenance looks high.
The initial twelve application streams and the two source streams are now
development data for this and all further comparisons. No claim about E is
based on selecting it and evaluating it on the same application streams.

## Lock the decision before the next inputs

Use the exact [original protocol](../PLAN.md) for permitted data, edits,
evaluation and outputs. E is the [already published implementation](../E/candidate.py)
pinned in the [original manifest](../sources.json). Its source will remain
unchanged. Record the results even if the method loses. If it fails an
independent correctness test, report the failure and make no replacement.

The original controls are direct, flush and validate. Continue to report the
original reverse index, A, B and the history trie. Three new fixed methods
target faster validation (V), reverse indexing (W) and whole groups of
requests (X). Two additional policies Y and Z are exploratory. Their authors
may use the initial workloads. No method may see any new input before the
source freeze. Run the original two eligibility checks and a third independent
check on all methods. Exclude failures and publish the reasons. If a new method
is unavailable at the freeze, list the omission. Never replace a method after
the applications have been opened.

Six independent contributors C, D, K, L, M and R will each provide two
applications. A separate pair from N uses this project's published Git
history. Keep the generator hashes and method hashes on file before opening
the workloads. Only a source digest needs to be visible at registration.
The contributors share the project and model family. They supply internal
holdouts. They do not represent a probability sample of other software.

## Score

* On CPython 3.15 use seeds 451719 and 894631, with Python hash seed 280173.
  Use the original balanced order with two warmups and two timed appearances
  per position. Run every stream cold from setup to the final materialized
  output. Compare answers against direct execution, including exact types.
  Check calls and reads in a separate pass. Timing-based decisions can change
  when instrumented.
* The primary number is the geometric mean, over 24 observations, of the
  fastest original control median on that observation divided by the median
  for E. Higher than one favors E. Each case and seed gets equal weight.
  The identity of the fastest control may vary even between seeds.
  Also report direct ratios, wins, ratios strictly above 1.10, worst losses,
  sums of case medians and the best single control by total elapsed time.
* Report the minimum per observation from direct, flush, validate, indexed
  and all eligible new fixed methods separately. Use this stronger comparison
  to distinguish the value of adapting from implementation costs. Display all
  eligible methods and all observations. Scores on the supplemental Git
  pair and the Python 3.10 and 3.13 runs are separate from the primary result.
  Do not pool across platforms or use the new inputs to tune a reported method.
