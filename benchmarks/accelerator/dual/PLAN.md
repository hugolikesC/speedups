# Can portable composition stay cheap when there is little to share?

The [two-stage study](../stages/PLAN.md) compares fixed package APIs with simpler controls. This follow-up tests 99 independently written portable strategies. It uses the same application authors and families, including code that contributors have seen. The verification split protects selection from seeing confirmation times. It cannot turn related submissions into a random sample of independent applications.

## Contract

Implement `run(prepare, finish, items)` and return the exact ordered tuple of `finish(prepare(x))` for a plain tuple of items. Both callbacks are pure and independent of identity. Answers are immutable. A callback can raise, and evaluation must stop at that item before starting the next one. Convert a callback's `StopIteration` to `RuntimeError` and propagate other application failures. Skip work only on equal values of the same exact primitive type among int, str and bytes. Reuse is optional for both original and intermediate keys. Do not hash, compare or coerce other values. Use at most 4,096 retained reuse keys per stage. No training, clock access, hidden state, reflection, workload identification or fixtures. The standard library entry has at most 105 lines, plain function definitions and an optional docstring at module level. Local imports may use itertools, operator and functools.

Before timings, freeze submitted code, all measurement sources, the reference applications, the original portable method and the identifiers for all jobs. Keep submitted slots in spreadsheet order A through CU. Record missing or rejected entries and reasons. Reject a method from both builds after a failed deterministic probe on either build. Any failure of the complete call on a timed input removes that entry from both builds of the corresponding phase. A control failure makes its own comparison incomplete. Keep failures visible. Probe coverage does not prove every property of arbitrary code.

## Inputs

Use the [stage applications](../stages/README.md) with distinct raw records. Number the eleven successive groups of nine applications starting from one. Groups 3, 7 and 11 supply development tasks. Each group has each ordered combination of the three raw and three intermediate types once. Hold the other 72 applications back for confirmation. Use seed 186293741 for development and seeds 319749151, 470161211 and 812845909 for confirmation.

For each application and seed take lengths 24, 384 and 3,072 in that order and the following shapes at each length in the listed order. `n` is the number of input records.

| Shape | Distinct intermediate values | Occurrences per value |
| --- | --- | --- |
| Unique | n | 1 |
| Pairs | n / 2 | 2 |
| Shared | n / 6 | 6 |
| Dense | n / 24 | 24 |

Check count, types, residue classes and correct complete outputs. Shuffle aligned inputs, intermediates and reference answers with the deterministic permutation specified in `execution.py`. No method receives a seed, shape, requested cardinality or precomputed intermediate. Keep all 324 development and 2,592 confirmation jobs per interpreter. Compare with Direct, the nested map expression, Keys, a dictionary built from the complete intermediate tuple, Map, the frozen portable `speedups.first.map_stages` from 0.21.0, and Author, each application's own complete `fast` function. Direct and Keys know the allowed workload types. Keys can compute every intermediate before any finish call because these generated inputs have valid, total callbacks.

## Execution

Use standard GIL CPython 3.13 and 3.15 on the same arm64 Mac with garbage collection enabled and `PYTHONHASHSEED=804731`. Use separate processes for the builds, sequentially on a quiet host. Order calls by a digest of the job identifiers and method label, reversing the order on 3.15. Each observation gets fresh application and implementation code objects, namespaces and an equal caller tuple. Rebuild text and bytes without examining their hashes before use. The same interpreter may share singleton values, standard library state, processor caches and allocation history.

Bind the callable and collect generation zero before each observation. Time only the complete first invocation through the full returned tuple, including all strategy choices, per-call imports, lookup structures and output assembly. Exclude process launch, loading code, making caller data, building the reference, checking values and disposing of the returned result. Verify the exact length, order, types and values of every answer after the clock. Keep every complete call. No calibration, warm-up, outlier removal or repeated search for favorable observations.

## Decision

Rank eligible candidates by total elapsed nanoseconds summed over every development job on both builds. Use spreadsheet position for ties. Archive the first five in that order along with both development recordings before confirmation. **The primary comparison** divides the sum of Map times by that of the first pick across all confirmation jobs, separately by build. If the first pick fails, report that outcome. No promotion or retuning is allowed. Also report each shape, wins, ties, losses and the largest regressions against all four controls. A ratio above one favors the candidate. A small number of long calls can dominate the result. A favorable aggregate alone cannot justify replacing the library default.
