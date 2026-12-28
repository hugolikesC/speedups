# Rebinding a saved selector between independent jobs

## Question

When is saving a learned choice worthwhile? Measure serialization and loading separately. Then compare whole jobs with and without fresh plan construction. The primary result is how many independent calls are needed for one initial fit and capture followed by repeated Reload calls to recover their cost against Reference. Also show the cost of keeping a plan live and of recalibrating for every job.

This is an in-process experiment with trusted functions already imported and the profile in memory. Exclude interpreter and process startup, file operations, transport and deployment. A saved profile contains choices. Each invocation still pays for its own computation and any accelerated stream or table construction.

## Fixed tasks

Use the [self-contained jobs](cases.py) on regular GIL CPython 3.13 and 3.15 on the same quiet machine. Use the 42 Python sources from commit `be1db0b9b3d4fd107815440a4cdd51e8c06e6c3d`. Lock all source hashes, job dimensions and complete input and reference answer hashes before timing. Use a fresh, deterministic random stream per case, training status and index. Verify distinct inputs within each case. No method or threshold changes, exclusions or performance-based reruns.

| Case | Reference and alternative | Training jobs | New held jobs |
| --- | --- | --- | --- |
| headers | Built-in ASCII lowercase versus a compiled byte map | 24 and 64 uppercase bytes | 40 and 96 bytes |
| sensor | Offset and quadratic response using maps versus a byte pipeline. Delete marker 255 | 24, 6144, 64 and 8192 bytes | 32, 96, 7168 and 16384 bytes |
| pricing | Per-item price adjustment and tax versus watched integer callbacks | Two streams with repeat demand | Two repeat streams then two with high turnover |

Sensor uses one choice for packets below 1024 bytes and another for blocks. The feature runs inside dispatch. The other cases use one choice each. Pricing recalculates prices under changing fees in eight zones. Each independent stream has eight frames of 256 requests. Repeat draws use 24 keys. Turnover draws use fresh ranges of 65536 possible keys per frame, exercising a change from the training distribution.

The small header case deliberately gives the reference a strong built-in path. Keep every job even if the selector always keeps the reference. Check every answer against a separate formula, preserving exact bytes or complete plain integer tuples.

## Sequence and costs

Set `PYTHONHASHSEED=970133` and leave automatic GC enabled. Import the package and codec before timing. Prepare the training jobs once and record generation time separately. Check both functions on every training example. Fit once with `Accelerator().tune` and one alternative called accelerated. Use four rounds, minimum gain 10% and maximum loss 20%. Each sample gets a warm-up per method and four measured pairs with alternating order. Keep all measured durations, sample labels, decisions and internal elapsed time for every fit. Within each group require a total no greater than 90% of the reference sum of medians and no individual median above 120% of reference.

Time the first complete fit including configuration, warm-ups, comparisons and selection. Immediately time `plan.profile(revision)` and retain its exact ASCII bytes. Use a fixed nonempty application revision per case. Measure eight additional pairs of standalone saves and loads, saving first on even zero-based pairs and loading first otherwise. Each load uses a fresh configured accelerator and the same trusted functions, revision, grouping and immutable bytes. Stop with the returned object alive. Check deterministic serialization, restored choices, empty timing history and zero calibration time. These probes do not enter projected deployment cost.

Use all four methods for every held input.

* **Reference** runs the original function.
* **Live** invokes the initially fitted plan.
* **Reload** constructs a fresh accelerator, restores the profile and executes the job.
* **Retune** constructs a fresh accelerator, trains again from the same prepared examples and executes the job. Its choice may differ on each repetition.

Before timing a held job, check the accelerated path against the independent formula. Each method receives the same immutable input, with no stream-specific state carried across calls. Record one excluded warm-up per arm then four cyclic relabelings of `0 1 3 2`. Use SHA-256 of case, job, role and candidate to permute arm labels, warm order and row order independently. Across scored rounds every arm occupies every position once and every ordered pair occurs as neighbors once within a round. Use identical schedules on both builds.

Use `perf_counter_ns` and collect generation zero before calls outside the timer. Measure from method dispatch through all output and immediate release of local computation state. Keep replies live through the stop. Read new choices, validate output and copy logs outside the clock. Separately measure disposal of each temporary Reload or Retune plan and add it to that call before computing medians. Retain the initial plan. Exclude answer disposal, diagnostics, imports and fixture generation from the four method times. Deferred GC may run later.

## Evidence and arithmetic

Require exact matching lock and profile bytes. Verify choices independently from the saved inner timings. For replay feed those durations back through the pinned calibration clock in original call order. Recompute inputs, answers, decisions and captured bytes, then load the recorded profiles. Replay checks reproducible behavior without expecting time measurements or choices from new training to be identical.

Drop the warm-up and sum the middle two sorted durations for twice each median. Let R be twice the reference median and B twice the Reload median. Let C be first fit plus first save. If R ≤ B there is no projected break-even. Otherwise the first independent repetition at or below reference cost is `ceil(2C / (R − B))`. For whole cycles sum R and B across one of each held job. Also count training example generation once in a sensitivity column. Compare to fresh Retune using its own median as the baseline, and charge only first fit for Live.

These projections assume stationary medians and the declared mix. They do not measure future savings. If a profile retains the reference, loading it adds work to the same calculation. Small apparent gains there can be noise. Changing jobs, implementations or machines can make a saved choice unsuitable.
