# First reply immediately after a local wheel installation

## Decision and comparisons

Suppose the caller has an ordinary direct loop and a trusted local Speedups 0.21.0 native wheel. Does paying for an offline package install and serving one batch take less time than simply running the loop? For each interpreter, size and shape, compare **Bare launch to reply** with **pip install plus first launch to reply** for Portable and Bundled. Bare uses the same direct calculation in an empty environment without pip or Speedups. This primary comparison assumes an available Python environment and installer. Separately charge creation of every environment and bootstrapping of pip to the arms that use them.

Also compare initial launches after installation with new interpreters reading the same batch a second time. Report the installed Direct and Keys controls even though neither needs the package. This separates time spent installing the wheel from first use of a particular API. No arm may import or test the installed package before the first launch.

## Jobs

A catalogue export contains distinct product records. On each decoded line, `prepare` takes the product label before a tab, dropping the unique record identifier. `finish` applies Unicode NFKC normalization, case folding and whitespace cleanup to the label. Every method returns one complete ordered tuple of canonical strings.

Use 256 and 131,072 records. Run two shapes at each size. Unique uses one different label per line. Shared uses `min(128, n // 16)` distinct labels at equal frequency. Shuffle records deterministically for each size, shape and seed. Use seeds 16934147, 242908577, 379147891, 659172481 and 926351761. Prepare the UTF-8 files, compute the independent expected values and register the input and answer SHA-256 digests outside all clocks.

| Arm | Environment | Work on the first and second launch |
| --- | --- | --- |
| Bare | No pip, no package | `tuple(map(finish, map(prepare, items)))` |
| Direct | Fresh native wheel installation | Same direct expression, no package import |
| Keys | Fresh native wheel installation | Map prepare, build `dict.fromkeys` over prepared values, finish each unique key and expand the ordered tuple |
| Portable | Fresh native wheel installation | Import and call `speedups.first.map_stages` |
| Bundled | Fresh native wheel installation | Import and call `speedups.first.map_stages_bundled` |

Use regular GIL CPython 3.13 and 3.15 on the same arm64 Mac. Record on a quiet host, sequentially, with automatic garbage collection enabled. For each seed shuffle the four jobs by a registered digest. For each size and shape permute arm labels by SHA-256 and use positions 0, 1, 4, 2 and 3. Add the zero-based seed index modulo five. Reverse the resulting order on 3.15. Every arm visits every position once per size, shape and interpreter. This gives 20 paired blocks, 100 new environments, **80 separate wheel installs** and 200 fresh application launches per interpreter.

## Timing boundaries

1. Time `python -I -B -m venv --without-pip` in a new empty location. For each installed arm, independently time that environment's `python -I -m ensurepip --default-pip`. Neither command is part of the pip install interval.
2. Time the environment's entire pip subprocess for the trusted local wheel using isolated mode, no package index, no dependencies, no pip cache, no version check and package bytecode compilation enabled. Include installer startup, copying and compiling the package, and process exit. Use a fresh temporary home and disable pip configuration. Charge zero for bootstrap and wheel installation on Bare.
3. Immediately launch the application using that environment's interpreter without a package probe, import, bytecode inspection or warm-up. Use ordinary environment site initialization, no user site, no bytecode writes, UTF-8 mode and `PYTHONHASHSEED=821731`. The parent starts a clock immediately before creating the child. Record receipt of an early signal after the worker script starts as a **startup marker**. It includes script parsing, initial harness imports, scheduling and pipe overhead. Do not interpret it as a pure interpreter cost.
4. The child imports common application dependencies, reads and decodes the input, then imports any required package method and serves the whole job. Record an inner interval from just before the method import or control computation to the complete result. Stop the launch clock on receipt of a ready byte. The startup marker and inner interval are contained in launch time. Do not add them again.
5. The child keeps the entire reply live and waits for the parent's acknowledgment before validation. Check plain tuple and string types, length, order, values, input identity and loaded module origins. Exclude validation, transfer of diagnostics, reply disposal and process exit from launch. Run exactly one further fresh interpreter on the same job in the same environment, with identical boundaries. Only afterward inspect installed files and compare their hashes with the wheel.

Use `perf_counter_ns` and preserve all successful raw durations as integer nanoseconds. Fail the recording on child, setup, clock, source, environment or result errors. Keep diagnostics free of private paths. Register the code, package source revision, Python and C content, wheel basenames and SHA-256 digests, extension digests, inputs, expected replies and schedule before recording.

## Reporting and limits

Show median time per arm across five seeds, the ratio of unrounded reference and method medians and paired wins, ties and losses. For combined costs add the relevant durations within each observation **before** taking medians. Show the primary choice, totals including environment creation and bootstrap, first and second launches, startup markers, inner intervals and installation components. Preserve all losses. No trimming, calibration or best-run selection.

A new environment is not a cold machine. The local wheel, Python executable, installer, standard library, extension code and data can benefit from shared operating-system caches, previously executed copies, signing checks and CPU state. The binary may have run before. This design cannot reproduce a guarantee of first-ever execution. It excludes downloading the wheel, building Python or native code, creating the study inputs and transferring the full reply elsewhere. The archive verifier checks consistency. A matching replay checks functionality without timing. Neither can authenticate the elapsed times.
