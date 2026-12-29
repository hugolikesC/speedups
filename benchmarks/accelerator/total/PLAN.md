# First calls with total functions and homogeneous keys

## Question

Can any of 99 portable two-stage strategies beat a straightforward `functools.cache` on fresh jobs when the caller promises total functions and homogeneous keys? Choose one strategy using development data. The primary outcome is **sum of Cache nanoseconds divided by sum of first-pick nanoseconds on all confirmation jobs**, separately on CPython 3.13 and 3.15. Above one favors the selected strategy. Keep every adverse job. Report the analogous comparison with Keys, a fresh two-pass dictionary, alongside it.

The [prior applications](../stages/README.md) are known. The split protects confirmation measurements from selection. It cannot establish independent sampling from deployments or guarantee that a contributor has never seen a task.

## Contract and review

Each `run(prepare, finish, items)` returns exactly `tuple(map(finish, map(prepare, items)))`. Inputs are plain tuples with 0 through 131,072 homogeneous plain integers, strings or bytes. Prepared keys are also homogeneous within a call and may have another one of the three types. Results may be arbitrary deeply immutable values. Both functions are pure, independent of object identity and return normally for the supplied values. Reordering and reuse are allowed. Neither callback may see an invented argument or be called more often for any value than in the direct pipeline. No cross-job state, training, callable inspection, workload recognition, timing, compilation, external data or parallel work. Expected time and auxiliary space must be at most linear in input length.

Register slots A through CU in spreadsheet order. Each candidate may have at most 72 Python lines, an optional module docstring and plain module-level function definitions without decorators, annotations or default arguments. Only local imports of functools, itertools and operator are allowed. Require a matching reviewed source hash and a pass from reviewer `(i + 37) % 99` for zero-based candidate index `i`. Record absent, rejected, malformed or mismatched submissions and reviews before running candidates. Restrict execution to manually inspected code.

Before measuring, freeze the scripts, all entry files, validated reviews, application sources and the portable control. Probe each reviewed strategy on both builds for structure, exact outputs and callback arguments and budgets, including false-valued answers and boundaries. Any failure excludes it on both builds. Checks cannot prove arbitrary implementations safe or correct. Keep all failure categories visible.

## Fixed split and workloads

Use the exact 99 stage applications and the 0.21.0 `map_stages` source pinned by [their registry](../stages/sources.json). Number successive groups of nine applications from one. Groups 3, 7 and 11 supply 27 development applications. The remaining 72 are held back for confirmation. Each group covers all nine ordered pairs of raw and prepared types. Development uses seed 193462909. Confirmation uses seeds 376041023, 568742651 and 941573401 in order.

In spreadsheet order, for each application and seed take lengths `n` of 16, 256 and 2,048, in that order. For each length use these shapes in order. Call `make(seed, r, k)` to create `r` distinct raw values and `k` distinct prepared keys. Repeat the resulting pool `n/r` times, then independently shuffle the aligned raw items, prepared values and reference replies. Only the raw tuple reaches a method.

| Shape | Distinct raw r | Distinct prepared k | Raw multiplicity | Raw values per key |
| --- | --- | --- | --- | --- |
| Unique | n | n | 1 | 1 |
| Raw | n / 8 | n / 8 | 8 | 1 |
| Intermediate | n | n / 8 | 1 | 8 |
| Both | n / 2 | n / 8 | 2 | 4 |

Thus every repeated shape has eight occurrences per prepared key while the amount of repeated first-stage work varies. Unique offers no key reuse. Check exact types, counts, the prepared residue rule across sizes and the complete ordered reply. Fingerprint all three tuples. Register the 324 development jobs per build before measuring development. Register the 2,592 confirmation jobs per build only after freezing selection.

## Controls and clocks

| Control | First-call operation |
| --- | --- |
| Direct | `tuple(map(finish, map(prepare, items)))` |
| Keys | Materialize the prepared tuple, build `dict.fromkeys`, apply finish once per key and expand results in order. |
| Cache | Import `cache` locally and return `tuple(map(cache(finish), map(prepare, items)))` with a fresh wrapper. |
| Map | The frozen portable `speedups.first.map_stages` from 0.21.0, without compilation of native code or package installation. |

Use regular GIL-enabled arm64 macOS CPython 3.13 and 3.15 sequentially on one quiet machine with `-B -S -bb`, `PYTHONHASHSEED=952731`, garbage collection enabled and no optimization flag. For every job order method labels by SHA-256 of the job identifier and label, reversing the order on 3.15. Make fresh application and implementation code objects and globals, bind the callables, copy all raw strings and bytes without hashing them and collect generation zero before each observation. Retain every caller tuple for that job until its last observation and check that all string and bytes objects are separate.

Use `perf_counter_ns` immediately before and after one complete invocation with the two callbacks and plain tuple. Include all choices, local imports, table and wrapper construction and materialization of the entire reply. Retain the answer through the second reading. Exclude interpreter launch, module loading, binding, input and reference construction, checking and later disposal. Earlier imports, shared standard library state, allocation history and operating-system caches can persist. No warm-up, training, discarded samples or outlier trimming. A broken clock, invalid input or lost isolation invalidates the recording.

## Selection and reporting

A candidate import, call, input-integrity or answer failure disqualifies it on both builds for that phase. A failed control makes its affected comparison incomplete. Keep the raw attempts. Rank eligible methods by total integer nanoseconds across every development job on **both** interpreters together. Break ties by spreadsheet position. Bind the two development recordings and the ordered first five eligible entries to a selection file. If fewer qualify, retain all of them. If none qualify, stop without a performance claim.

Run only the selected entries and controls on confirmation. The first pick remains primary even if a later pick measures better. If it fails, report the primary outcome unavailable. No promotion, substitution or further tuning. Report all finalists against every control, including strict paired wins, ties and losses, total times, ratios, adverse shapes and the largest absolute and relative regressions. Separately show the strongest single control by aggregate time on each interpreter and the per-job minimum of all four successful controls. These are descriptive hindsight comparisons. A few expensive jobs can dominate a sum. Neither the sum nor individual win counts establish a general speed guarantee.
