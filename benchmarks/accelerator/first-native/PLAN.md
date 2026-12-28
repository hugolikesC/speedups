# First frame and complete job with no training

## Question and primary comparison

Can the new checked native integer method deliver a complete first result sooner than the direct Python control, including all job-specific setup? The primary comparison is the **first observed call on one frame, Native against Direct**, reported separately for ordinary and adverse inputs on each interpreter. For each traffic kind there are 198 cases per build. Preserve wins, ties, regressions and failures. Show both individual outcomes and the ratio of sums. Report the five-observation medians alongside them.

The primary comparison starts with imported libraries and loaded extensions. Also charge for loading a prebuilt extension and for building and loading one locally. State explicitly that all timings exclude starting Python and importing the library. These are synthetic jobs in previously studied applications. New seeds test other inputs to those applications. They cannot show how often a new application would benefit.

## Inputs and answers

Keep all 99 applications from the [original suite](../PLAN.md), including 33 PLAIN maps, 33 WATCH calculations and 33 RANK jobs. Reuse the [generators and evaluator](../oracle.py), [direct control](../controls.py) and every application-specific implementation unchanged. Use seeds `41257369` and `91586033` in that order, ordinary then adverse per seed. For each job use two scopes, the first frame only and then all frames. Both start from the original initial state. The full job includes the same first frame. This gives 792 cases per interpreter.

Generate twice and require stable descriptors and inputs. Require distinct whole jobs between seeds within each traffic kind. A first frame may recur. Recompute all scores and transformed values per request with the independent evaluator. Rank by descending value and then ascending position. Use the corresponding prefix of this full answer for the one-frame job. Register each input and answer hash, dimensions, source hashes and package versions before collecting timings.

## Five calls being compared

| Code | Procedure |
| --- | --- |
| D | Run the earlier Direct function. Recalculate each position and use a heap for ranking. |
| S | Run the same application's Special function. It can exploit facts unavailable to the general methods. |
| O | With v0.19.0, convert initial pairs to a dictionary where needed, build a new native integer program and call `apply(items, dict(changes))` on each frame. |
| P | Call `first_integers` with a portable accelerator on the original payload. |
| N | Call the same API with a native accelerator on the original payload. |

Use the default automatic strategy, capacity 4,096 and verification off in the package methods. P and N accept exactly the same pair of initial assignments and frames. D and S assume valid inputs. Every timed method receives its own fresh tuple containers, preserving sharing within the job, with immutable scalar leaves retained. It must include its own argument conversions, per-job data structures, score and transformation calls, ranking and full return. Never carry a program, result cache, field state or learned choice between calls.

O uses `cf4c1469c532f4f8c9d19a4b9643ad40b4b1e4a1`. P and N use `ac923cb370af26421de7d023cfd53dedbc154448`. Import the seven relevant files from each snapshot under separate package names after checking their hashes. Preload Python dependencies of the integer API. Build and load only the integer extension for each revision using fresh private paths. Do N first, then O, then configure P. These are separate one-time observations of each build and load, including accelerator configuration in the load. Earlier compiler, file-system and loader activity may affect the next observation.

## Timing boundaries

Use regular GIL CPython 3.13 and 3.15 on the same quiet host, one process per version, automatic garbage collection enabled and `PYTHONHASHSEED=691817`. Follow the original application order. Each method gets a separately compiled copy of the application module for each case. An additional copy provides generated inputs and oracle answers. In particular, the timing copies do not run their score and post callbacks on a calibration job. Application import, shared interpreter state, hardware caches, library code, helper modules and immutable values can still benefit from earlier work.

Within each case use five rounds. Each contains one call per method. Apply the five cyclic shifts of 0, 1, 4, 2, 3 with separate deterministic permutations of method labels and rounds derived from the case tag by [the protocol](protocol.py). Each method appears in each position once. This design does not fully balance neighboring methods. Keep the first round with no unrecorded warm-up. Each method's first observation can be anywhere in that round. Later rounds reuse that method's application code but start every job again from its original inputs.

Recreate inputs and collect generation zero outside each interval. Use `perf_counter_ns` on the bound call. Stop with the complete result live. Immediate destruction of method-local objects is inside the interval. Later garbage collection can occur in another call. Input generation, copying, explicit collection, oracle checks, output comparison and final reply disposal are outside. Require the input hash to stay unchanged. Compare every answer with exact tuple and integer types. Store method order, positive integer nanoseconds for each successful call and bounded errors for failed calls. A failed first observation leaves its first-call comparison missing. A failure in any round leaves the median missing. Retain the other methods, scopes and jobs. No replacement runs based on outcomes.

## Reading the tables

For each method retain the first observation and the middle of the five sorted observations. Compare methods on identical cases with both values present. B is a hindsight control, the smallest cost among D, S and O for the same case and statistic. It requires all three. Sum exact unrounded nanoseconds, divide the comparator sum by the candidate sum and report the geometric mean, extremes and strict wins, ties and losses. A ratio above one favors the candidate. A repeated application win requires four strict wins for the given traffic, covering both seeds on both builds. The combined column requires all eight.

For each panel, add the recorded load once to the native total for the prebuilt projection. Add the recorded build as well for the local-build projection. P pays its configuration charge once in both projections. Also count cases that individually beat D after bearing the whole one-time charge. The full experiment projection adds overlapping prefix and complete jobs. These projections assume the observed costs would carry over. They do not measure a fresh process or an end-to-end installation.
