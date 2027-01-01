# How much can a smaller first import save?

[Answer and limits](RESULTS.md) · [Short account](SUMMARY.md) · [Tables](TABLES.md) · [Plan](PLAN.md)

This macOS ARM64 experiment puts two files side by side. The small extension retains the parser, interpreter and proof routines from [FirstStep 0.3.0](../patchwork/README.md). The complete released module is copied byte for byte under a private file name. If the first engine cannot answer, a [native bridge](defer.h) opens that fixed sibling and restarts the request using the complete engine. All arithmetic checks remain in force. No calculation is shared with a later request.

## Reproduce the comparison

Use a complete checkout, a trusted fresh local directory, the [matching Mac module](../patchwork/USAGE.md) in `full` and the locked Rust dependencies from the [build guide](../patchwork/README.md) in `target`. The comparison pins the module to the binary recorded in the Mac timings. Build the dependencies separately if needed. All commands below start in this directory.

~~~sh
python3 -IBS -bb build.py target split full
python3 -IBS -bb ../patchwork/check.py split --quick
python3 -IBS -bb paired.py 1 full split local-data
python3 -IBS -bb paired.py 2 full split local-data
~~~

[The runner](paired.py) expects a new destination file per pass. It checks source digests and the earlier measurement files. A third copy of the small module in a private directory **without** the companion independently reveals which cases need it. This probe sits outside every measurement. The timed path always has access to the complete engine.

~~~sh
python3 -IBS -bb audit.py verify
~~~

This regenerates the comparison from the [recorded timings](measurements). Add `--modules full split` only with the exact measured binaries. The audit then replays all diagnostics and the isolated check.

## Scope

This is a test with a trusted immutable directory and native code. Both files must be from the same build family. The loader uses an absolute path next to the first module and keeps the companion loaded for the lifetime of the process. A missing companion can turn a legitimate failure into an import error. Use a GIL-enabled CPython with a single interpreter. Do not substitute this experimental pair for a released installation.
