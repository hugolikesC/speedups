# Choose how to run a whole stream

Suppose each report starts with the same warehouse settings. Within a report, settings change and product IDs repeat. The result is a complete sequence of JSON replies. Describe the calculation once, then use `streams()` to compare ways to run independent reports.

~~~python
from speedups.accelerator import Accelerator

def units(product, read):
    return read("oak" if product == 0 else "pine")

display = (Accelerator().watch(units, {"oak": 42, "pine": 26})
           .then(lambda n: n // 10)
           .top(2)
           .emit(("first", "second"), style="object"))

# Products 0 and 1 are both valid at every step. All calculations use integers.
jobs = display.streams(integers=True, size=2)
items = (0, 1, 0)
report = ((items, None), (items, {"pine": 60}))
expected = (b'{"first":0,"second":2}', b'{"first":1,"second":0}')
assert jobs(report) == jobs.reference(report) == expected
assert jobs(((items, None),)) == expected[:1]     # pine starts at 26 again
assert all(jobs.run(name, report) == expected for name in jobs.methods)

samples = (report, ((items, {"oak": 50}),) * 12)
def band(job):
    return len(job) >= 8

plan = jobs.tune(samples, group=band)
assert plan(report) == expected
saved = plan.profile("warehouse-v1")
later = jobs.restore(saved, revision="warehouse-v1", group=band)
assert later(report) == expected
~~~

Run `python3 -m speedups plan` for a complete [command-line example](command-line.md) with separate training and test reports. The [99-application check](../benchmarks/accelerator/STREAMS.md) verifies whole jobs and restored plans against an independent evaluator.

## Serve the first job without training

Use `jobs.first(job)` for an independent job when you have no earlier examples or do not want to pay for calibration. The caller can supply a complete existing function as a baseline. The following example uses it for a short report and checks a longer one with repeated inputs.

~~~python
from speedups.accelerator import Accelerator

def old(job):
    return tuple(tuple(x.strip().casefold() for x in batch) for batch in job)

jobs = Accelerator().map(str.strip).then(str.casefold).streams(baseline=old)
short = ((" OAK ", "pine"),)
long = ((" Fir ", "oak", " Fir ", "pine") * 200,) * 4
assert jobs.first(short) == old(short)
assert jobs.first(long) == old(long)
~~~

A single call inspects at most 64 positions from the first and last batches, or just one prefix if there is one batch. It never runs your callback as a timing probe. It uses the reference for a sample below 32 positions, unsupported or mixed sampled types, or over 75% distinct sampled values. Direct mode and zero capacity always use the reference.

* Plain maps with no key projections, ranking, output or domain declarations can share the **final** answer for identical plain integer, string or byte values across the job. The full input must be homogeneous, and the distinct keys must fit the accelerator's capacity. A late fallback calls the reference before any callback has run.
* If `integers=True` and a matching [native integer engine](first-integers.md) is loaded, jobs with at least 2,048 slots of capacity can use its single-call implementation. Declared ranges, updates, ranking and the exact output still count. A watched program without starting fields uses the reference.
* All other shapes use the reference. When supplied, your existing function owns validation on that route. Verification mode checks accelerated results against the reference. A disagreement or exception stops the call.

This is a fixed heuristic. It can lose on cheap calculations, changes in distribution or expensive conversions. It builds no profile, retains no job state and performs no calibration. To process a single tuple without defining a stream, see [one batch](first.md). To reuse a measured choice over many future jobs, use `tune` and `restore` as above.

## Jobs and methods

Start from a [map or watch program](accelerator.md), including any `then` stages, optional `top(k)` and optional [JSON output](accelerated-output.md). Call `program.streams(*, integers=False, size=None, baseline=None)` after committing any common updates. It captures the current fields and calculation. Later calls on the source, including resets, do not affect the plan.

A job is a plain tuple of frames. A map frame is the plain tuple of items itself, so `((3, 1), (2,))` gives two batches. A watch frame is a plain `(items, changes)` pair. Use a plain dictionary of absolute changes or `None`. Each change takes effect before its batch. The reply is a tuple containing each frame's full result in order. An empty job returns `()`. Ranking returns positions, with smaller positions winning ties.

* By default, `jobs.reference(job)` computes every requested position and every transform directly, with a fresh ranking. No key projection is needed.
* `jobs(job)` runs the configured program from scratch, with the original strategy, capacity, verification and optional native engines.
* `jobs.methods` lists `"reference"` and `"configured"` followed by any enabled `"integers"` and `"table"` methods. `jobs.run(name, job)` selects one explicitly. Declaring a method makes it available for tuning. It does not change which method `jobs(job)` runs.

Each built-in method starts with empty computation caches. A JSON program uses a fresh writer per job on each built-in route, including the default reference. The usual writer can reuse row fragments within that job. A failure propagates and no partial answer or state carries into another call. Jobs retain their full output until return. For a single continuing stream, keep using `program.apply`.

## Compare against a function you already use

The default reference pays for general input handling. An existing loop may be cheaper. Pass `baseline=` so that the original code sets the threshold for accepting each alternative and remains the fallback for unfamiliar groups.

~~~python
from speedups.accelerator import Accelerator

def old_reports(job):
    return tuple(tuple(abs(n) * 2 for n in row) for row in job)

program = Accelerator().map(abs).then(lambda n: n * 2)
jobs = program.streams(integers=True, baseline=old_reports)
samples = (((-1, 3, 5),), ((4, -2, 4) * 200,) * 5)
plan = jobs.tune(samples, group=len)
unseen = ((9, -3), (4, 0))
assert plan.name_for(unseen) == "reference"
assert plan(unseen) == old_reports(unseen)
assert jobs.reference(unseen) == ((18, 6), (8, 0))
~~~

The custom reference takes a complete job and replaces the built-in direct route. Its name stays `reference`. It must return the same immutable answers, including empty jobs, starting fields, stable ranking, and exact JSON bytes where applicable. It owns its validation, computation and output. The library requires a plain tuple for the outer job and calls your function directly. All calls must satisfy the contracts of the enabled alternatives. Use only pure deterministic functions with no external side effects. An exception propagates. A disagreement during tuning stops calibration.

Recreate the same baseline before restoring a profile. Use a new revision when changing the baseline, starting fields, grouping or any implementation. Saved names cannot detect a different function. A selector always adds dispatch work. If it repeatedly picks the existing function, calling that function directly can save time.

The [paired trial](../benchmarks/accelerator/baseline/README.md) compares both planners with the same function called directly. On those small jobs the direct function won every first cycle. Check the [projected repeat counts](../benchmarks/accelerator/baseline/POOLED.md) before paying to train a plan. The [runnable label example](../examples/payback.md) also charges for validation and returns the original function if the gain would fall short.

## Declare only guarantees you have

All methods require pure deterministic callbacks, stable inputs and immutable results. For `key=` projections, equal keys must imply interchangeable results in every reachable state. The tuner checks full outputs using the accelerator's typed value rules.

* `integers=True` requires exactly one `then`, no projections, plain integer items and results at both stages, and a fixed set of nonempty plain string names with plain integer values. A failed field read must propagate. See [integer pipelines](integers.md).
* `size=N` enables a [table](tables.md) for plain integer IDs in `range(N)`. Use a trusted positive size that fits memory. Every code must be valid in every reachable state, including unused codes and states reached by an empty batch. Building a table takes space proportional to N and can invoke the whole pipeline across the domain. Emission encodes the selected results after gathering or ranking.

Both options can be enabled together. Declared input restrictions apply to **all** methods. Range and integer checks can add a pass over requested IDs or changed fields, even on the default reference. A direct run cannot certify unused codes or every callback guarantee. The library does not infer either contract from samples. An error in a declared alternative stops calibration.

## Calibration and reuse

`jobs.tune(samples, *, group=None, rounds=None, min_gain=10, max_loss=20)` uses [the regular tuner](tuning.md). It includes new per-job state, any table construction, writer setup and full replies in the comparison. The selected method must pass the training guards. Unknown groups use Reference. Check `plan.decisions`, `plan.name_for(job)`, `plan.timings` and `plan.elapsed_ns`. Cheap callbacks, large sparse domains or a few short jobs can favor direct execution. Measure separate jobs and include calibration and live dispatch before expecting savings.

Only restore trusted local profiles. The saved bytes record choices and labels. Recreate the program, settings and grouping rule yourself. Change the revision and retune when those assumptions or the execution environment change.
