# First complete report with no prepared stream

The [last comparison](../baseline/PLAN.md) charged the planner for training before four new jobs. Here the question concerns **one new job starting before program construction**. Compare `jobs.first(job)` with calling the identical handwritten function directly, including every case where the direct call wins. The applications are known from earlier work. This is a new set of synthetic jobs from the same generators.

## What the three methods pay for

All methods use [these five tasks](../streams/examples.py) and package commit `1e8057bac7ec49e118de3ab4432e325310bd142d`. Use the original eight-frame outputs in order, with stable position ties and exact JSON bytes when required.

| Arm | Timed work for each observation |
| --- | --- |
| H | Call `task.hand(job)` on valid data. No framework work. |
| F | Construct the complete calculation, bind `streams(baseline=task.hand, ...)` and call `jobs.first(job)`. No previous observations or training. |
| T | Bind a separate fresh copy exactly as in F. Generate all four training jobs, call `jobs.tune(samples, group=group)` and run the resulting plan on the single held job. |

H and F are the primary comparison. Use T to measure what is saved by skipping training, and H to find out whether that saving puts F ahead of the existing code. Preserve every individual comparison against both. No later jobs repay any part of setup here.

Use the prior integer and finite-range declarations. The portable section covers label cleanup, shipping, restocking, event naming and the dashboard. Repeat shipping, restocking and the dashboard with the native integer extension enabled. Keep the engine configuration and imported implementation modules available before the trial. The engine owns no job state. Each F and T call constructs its own program, transformations, ranking, writer specification and stream binding as applicable. Compilation and loading of the native module are separate charges. Exclude them from the primary results and show how paying them once affects a single native job. This study excludes Python startup and import costs.

## New inputs and timing

Use training seeds 17296351 and 41859707. Use held seeds 29501743 and 80731639. For each seed generate the local and high-turnover (churn) cases in that order. Use the original five-position `group` rule for T, with no supplied traffic label. Keep its actual result even if it disagrees with the load name. Use the default 10% minimum gain and 20% maximum loss guards. The original tuner compares complete calibration answers and uses its own balanced rounds. T trains every time it is measured. F and H never train.

For each held job, run all six permutations of H, F and T in a deterministic SHA-256 order. Each method appears twice in each position. Each ordered pair occurs twice in adjacent positions. There is no warm-up on a held job. Construct a new held input before every call outside the timer. Keep automatic garbage collection on and collect generation zero immediately before timing. Use regular GIL CPython 3.13 followed by 3.15 on the same host with hash seed 591703. Do not run concurrent benchmarks.

Use `perf_counter_ns` from immediately before the first charged operation to the complete reply. Keep the result and live objects until that reading. Keep intermediate readings for F binding and for T binding, generating training jobs and tuning. Include dispatch and output. Exclude checks of the reply, extraction of diagnostic details, verification of training input identity and final disposal. The first job of each observation starts with no program state. Interpreter and system caches can be warm.

## Checks and report

Lock all sources, methods, scheduling, inputs, groups and oracle answers before timing. Compare complete answers against independent per-position evaluation and full sorting. Check input identity, ordered types, training receipts, decisions, dispatch and profiles. Check F's route after the timed calls in a separate run with a counted wrapper on the same baseline. The timed calls always use `task.hand` itself. If a check fails, abort that recording. Replaying the same observations uses the logged training intervals to check the original decisions with no new timings.

For each held job and each method use the unrounded median of its six total times. Calculate medians and compare ties with doubled integer nanoseconds. Report H/F and T/F. Values above one favor F. Report wins, ties and losses across jobs and totals of paired medians for the local and churn cases separately and together. Show all four jobs of every application as well as the component times and every native build and load charge. Individual component medians need not sum to a total median. Small differences can reflect noise. These repeated synthetic jobs do not establish speedups on other traffic or machines.
