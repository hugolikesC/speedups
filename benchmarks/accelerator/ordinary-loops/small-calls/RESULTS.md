# Skipping analysis on short calls

**A new engine took 71 to 79 microseconds per job on average at size eight. The previous version took 198 to 220. Direct calls averaged less than one microsecond.** People who know that a job is tiny should call the function directly. The improvement helps someone who cannot tell in advance which calls are worth analysing.

[Plan](PLAN.md) · [Tables, counts and worst cases](TABLES.md) · [Short account](SUMMARY.md) · [Raw samples](measurements) · [How to use the engine](../../../../docs/loops.md)

## What changed

The engine already refuses to replace a loop with at most 384 visits and at most 384 outer iterations. Previously it could read and compile the source before reaching that decision. Version 0.40 checks the arguments and function metadata first. If the supported loop shapes cannot exceed those limits, it goes straight to the original Python function.

This test can only turn optimisation **off**. An uncertain result leaves the complete reader in charge. The mathematical rules and the reusable decorator are unchanged. The decorator has no call arguments when it first sees a function.

## First call in a running interpreter

The seven [previously studied collections](PLAN.md#costs) each have 24 programs. They cover expressions, remainders, two sets of route problems, combined calculations and two wider sets of programs. They helped develop the reader. Their composition and differing loop lengths influence every aggregate.

| CPython | Size | Immediate small exits | Shortcuts | Plain | 0.39 | 0.40 | 0.39 / 0.40 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 3.13.18 | 8 | 94–97 | 0 | 0.92–0.97 µs | 197.64–209.86 µs | 71.07–71.68 µs | 2.78–2.93× |
| 3.15.3 | 8 | 93–95 | 0 | 0.91 µs | 216.86–219.53 µs | 75.43–79.17 µs | 2.77–2.87× |
| 3.13.18 | 100,000 | 2 | 133 | 13.03–13.97 ms | 2.57–2.62 ms | 2.59–2.60 ms | 0.99–1.01× |
| 3.15.3 | 100,000 | 2 | 133 | 12.13–12.26 ms | 2.49–2.60 ms | 2.55–2.61 ms | 0.98–0.99× |

The times are means of per-job medians across 168 jobs. Ranges show two passes. Construction, planning, checking and the call are charged each time. Imports are ready. Size means the input to the generator. Some grids have an additional dimension and an arbitrary function may do something other than walking a range of that size.

At eight, 27 functions already missed the initial check for a supported set of names. Both versions called them normally. The new check let 93 to 97 more functions bypass the reader. Those calls averaged **3.68–4.06 µs** instead of 231–259 µs, a 60.35–69.58× reduction in elapsed time relative to 0.39. All of them lost to direct calls. In the 44 to 48 jobs still sent to the reader, the new check added 1.29 to 4.11 µs on average. The most expensive decision is still the one that reads the source and then declines.

At 100,000 the calculation chosen for each function stayed the same. Plain Python took 4.64 to 5.37 times as long in total as the new engine. Both versions already captured that gain. The aggregate change from 0.39 ranged from saving 17.7 µs to adding 60.0 µs per job. Individual results moved further. In the second 3.15 pass the alternative route set fell to 0.6112×, with [two cameras](../routes/transfer/R/workload.py) at 0.4414×. In the first pass the same set reached 1.0199×. Two short measurements cannot isolate a cause.

## Starting a fresh process

Measure a new process through output and exit. On the targeted set at eight, 16 of 24 jobs bypassed the reader through the new check. At 64 on the additional questions only six did. Neither process comparison met the planned 1.10× threshold on both passes of either interpreter.

| Collection | Bytecode | 0.39 / 0.40 | Plain / 0.40 |
| --- | --- | ---: | ---: |
| Combined calculations at 8 | Empty | 1.038–1.052× | 0.897–0.918× |
| Combined calculations at 8 | Prepared | 1.013–1.078× | 0.932–0.993× |
| Additional questions at 64 | Empty | 0.998–1.028× | 0.890–0.924× |
| Additional questions at 64 | Prepared | 0.978–1.025× | 0.909–0.953× |

These comparisons come from one Apple Silicon Mac. An empty bytecode directory still allows the operating system to keep files in memory. The machine starts Python for every sample. An improvement of a few hundred microseconds in an existing interpreter does little for a command that takes tens of milliseconds.

## Why the check is conservative

Every accepted range endpoint is a literal or an argument, possibly through a simple alias. Include zero, every exact scalar argument, any potentially active defaults and visible integer constants in the span from lowest to highest. Lists and tuples used by the supported table operations supply no range endpoints. Other argument types defeat the test. For current CPython versions that can encode a small integer in an instruction, include the whole interval 0 through 255 as well.

For one axis the span bounds the length of a nonzero integer stride in either direction. Two axes can multiply that amount. A span of 19 gives at most 361 visits. Beyond 19 the test needs evidence for one axis. For a statement loop it counts ordinary `FOR_ITER` instructions in the unmodified CPython code, on known versions with a matching two-loop check. An unknown format disables this test. With a generator, a second range can occur inside the child code. Uncertain children enter the normal reader. Never use this shortcut to infer that an arbitrary Python program terminates quickly.

Each tested version from CPython 3.10 through 3.15 agreed with 0.39 on all 4,258 compatibility cases. These included 610 arithmetic selections and 855 exceptions. The [178 long examples](witnesses) kept their original decisions. For 156 shortcuts the independent arithmetic agreed with the supplied answers. Both versions declined 22. No long ordinary loop was needed to check a refusal. The [boundary cases](cases) cover signed spans, default changes, generator internals and more.

## Replay

Use the version 0.40.0 tree for standalone checksums. The readers for [0.39](../release039) and [0.40](../release040) are preserved beside this study. From the repository root run the following with assertions enabled.

~~~sh
dir=benchmarks/accelerator/ordinary-loops/small-calls
python3 -IBS -bb "$dir/audit.py" verify
python3 -IBS -bb "$dir/measure.py" --turn 1 --dest /tmp/short-results
python3 -IBS -bb "$dir/measure.py" --turn 2 --dest /tmp/short-results
~~~

Only the first command is needed to verify the existing records. Run it on both measured Python versions to match their bytecode-dependent early decisions. The last two commands take new measurements. Use a new output directory. The audit checks source and input fingerprints, decisions, expected answers and sample counts. It reconstructs shuffled blocks and the reversed second pass. It cannot independently recreate past elapsed times.

Each block visits every method once. Divide sums of three-sample job medians at a fixed size and boundary. A win requires at least 1.10 before rounding on both passes for that Python version. A total of 12,096 in-memory samples and 3,456 launches excludes setup, generating arguments, priming the separate prepared directory and checking answers after the timer stops.
