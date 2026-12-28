# Importing the accelerator before the first calculation

The accelerator exposes named tuples for diagnostics. Callers that never read those counters can avoid loading `typing`. The candidate keeps counters in private tuples, materializes the original named records on first access and preserves their import and pickle names. Reading the first record can therefore move the import cost to that point. Include the `stats` row when deciding whether this helps your application.

[The probe](probe.py) compares the pre-change source at `1e8057bac7ec49e118de3ab4432e325310bd142d` with the revision supplied by `--after`. For the [recorded runs](RESULTS.md), `AFTER` was `ed21621173a04a92318cf02b3a8c7692710fdfc1`. The direct comparison concerns the package's own prior implementation. It does not compare the library with calling a Python function directly.

| Task | Included in each interval |
| --- | --- |
| import | `from speedups.accelerator import Accelerator` |
| map | The import, default configuration, `map(abs)` and the first result for `(1, -2, 1)` |
| integers | The import, default configuration and one `first_integers(abs, abs, ...)` job with those items |
| stats | The map case and the first read of the resulting batch statistics |

## Method

Use a new child process for each task and revision. Disable site imports and bytecode writes. Begin `perf_counter_ns` immediately before the import and stop once the requested result is available. This interval excludes interpreter launch and the child's initial imports of `sys` and `time`. Check values and collect the set of newly loaded modules after stopping. Module counts measure dependency loading. They cannot establish elapsed time.

First use fresh directories containing only the registered Python package sources. Then repeat with normal timestamp-based package bytecode compiled outside the clock. Both conditions can use warm operating system caches and standard library bytecode. Do not interpret either as a first boot or package installation.

Each task runs in eight pairs per condition. Rotate the task list and alternate whether the old or new method goes first for each task. Retain every pair. Report each median, the old median divided by the new median and the number of pairs where the new version is strictly faster. Values near one can reflect noise. The four tasks represent different uses of the library and should be compared individually.

## Run it

Use a trusted local Git checkout containing both revisions, on a quiet machine with regular GIL CPython. Supply the complete commit ID as `AFTER`. From this directory run the following commands in sequence.

~~~sh
python3 -I -B -S probe.py --repo ../../.. --after "$AFTER" --graphs
python3.13 -I -B -S probe.py --repo ../../.. --after "$AFTER" --measure --out local313.json
python3.15 -I -B -S probe.py --repo ../../.. --after "$AFTER" --measure --out local315.json
python3 -I -B -S probe.py --verify local313.json local315.json
python3 -I -B -S probe.py --tables local313.json local315.json
~~~

The graph command disables timing. Each recording includes both Git revisions, fingerprints of the probe and package Python files, the module sets and raw paired times. Verification checks the envelope, probe identity, recorded graph conditions and trial schedule. It cannot authenticate clock readings. The tables require the same revisions, package fingerprints, operating system family and machine architecture on both builds.
