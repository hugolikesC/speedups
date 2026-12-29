# Two-stage qualification examples

Run `python -I -B -S -bb check_probes.py` to exercise the suite on synthetic implementations. It uses the standard library, no timers and no application data.

Pass a reviewed `run(prepare, finish, items)` function to `probes.probe`. The result contains each name in `CASES`, in order. Every pass is JSON `null`. A failure is a short string from `FAILURES`. The report includes no values, exception text, file names or object identifiers.

The observer records positive event codes for prepare and negative codes for finish. It compares the trace with the required input order. A previous equal key of the same exact primitive type can explain a skipped calculation. The observer permits complete input hits, reuse of prepared values and reuse of final calculations independently. Calling directly is always valid. Cases with distinct raw inputs ensure that repeated ineligible intermediates each reach finish. Opaque values have identity labels internal to the observer. Hostile examples also flag attempted comparisons, hashing and coercion even if the implementation catches an exception.

| Failure | Meaning |
| --- | --- |
| `touched` | A protected user operation was attempted. |
| `foreign`, `continued` | The implementation passed an unknown argument or invoked another callback after failure. |
| `raised`, `error` | An unexpected exception occurred, or the expected exception did not propagate correctly. |
| `order`, `extra` | The trace lacks a required callback in order, or callbacks remain after all available positions. |
| `container`, `length`, `type`, `value` | The result differs in tuple type, size, element type or ordered answer. |

Ordinary callback errors must propagate. A callback's `StopIteration` must become `RuntimeError`. Batches crossing 4,096 keys test output and ordering around possible table resets. The suite cannot prove a memory bound, detect every form of retained state or certify general correctness. Source review is still needed.
