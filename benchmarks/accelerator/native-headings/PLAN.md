# First import of an already-built heading scanner

Does a local CPython extension return a complete heading index sooner on its first use than **both** previously studied Python implementations? Charge import, dispatch and the full ordered batch. Separate the cost of building the extension. This experiment cannot establish an installation or download gain.

## Fixed arms and outcome

Use exactly three arms. Reference is the [original regex scanner](../headings/reference.py). DL is the [previous development choice](../headings/entries/DL/candidate.py). Both return `tuple(map(headings, pages))`. Native calls `_fastheadings.batch(pages)` on the identical tuple of ordinary strings. The [native implementation](fastheadings.c) also exposes `headings(text)` for qualification. Performance concerns the batch API, including its opportunity to avoid Python dispatch on each page.

The contract is the [previous heading subset](../headings/PLAN.md). Preserve the outer tuple, each page tuple and every ordered pair with an exact integer level and exact string title. Preserve duplicates and empty pages. The independent [literal-line oracle](../headings/oracle.py) computes all answers outside the clock. Validate exact types and every ordered value after each observation. Neither the expected results nor workload labels are available to the scanner.

**Primary decision.** On Transfer in First, divide each control time by Native time within the same round. Take the median of all six ratios on each build, averaging the two central fractions exactly. Record a first-use win only if all four medians are strictly above one, covering Reference and DL on CPython 3.13 and 3.15. Any missing primary observation makes the decision inconclusive. No pooling, alternate candidate, outlier removal or change to this rule after seeing timings. Every other comparison is secondary.

## Frozen panels

* **Transfer** is the previously seen 2,003-page confirmation panel from [the earlier study](../headings/registration.json). From [the manifest](../real-docs/corpus.json) at revision `c6df6b581edf1bdd4b9f9fbedf5dd04d752cb649` take each path whose SHA-256 of the original bytes, interpreted as a big-endian integer, has nonzero remainder modulo three. Sort paths lexically and decode exact UTF-8 bytes without line-ending conversion. Recheck all page and answer identities. The panel contains 10,231,623 bytes and 7,584 headings, including two pages without headings. This is transfer to an existing comparison, not independent confirmation on unseen files.
* **Stress** contains the fifteen [designed strings](../heading-cases/PLAN.md) in DA through DO order. Repeat each entire cycle enough times to reach at least 65,536 UTF-8 cycle bytes before adding its prefix and suffix. Keep each expanded string as a separate page, including all duplicates.
* **Corners** contains 95 short examples from `cases/DA.json` through `cases/DO.json` in alphabetical file order and original within-file order. Check each supplied answer against the oracle. JSON escapes, Unicode, control characters and line endings remain part of the decoded text.
* **DA**, **DF** and **DM** are three additional singleton tuples containing those individual Stress pages. They exercise inline hash and fence markers, near-miss fence closers and dense empty headings. They are repeated views of the same data. Do not combine them into an aggregate.

Before measurement freeze the plan, programs, build and native sources, both Python controls, all case files and the input and answer fingerprints. A separate process for each arm on each build must pass the existing 2,253 synthetic qualification pages and all 95 Corners before timing. Exercise both native entry points. Qualification does not use the timing processes. A failed qualification blocks timing. Preserve failure information.

## Build and import boundary

Run on one arm64 Mac with regular GIL CPython 3.13 and 3.15. For each build invoke the pinned `python -IBS build.py DEST` once in a fresh empty destination outside this study. Record that one-off subprocess wall interval separately, including compiler launch and any checks performed by the builder. Exclude it from both batch conditions. Prepare ordinary source modules for Reference and DL alongside the binary with valid CPython timestamp bytecode caches using the same interpreter. Fingerprint the extension, both sources and both bytecode files. Require the registered module set before and after a timing run.

For every observation run one fresh isolated child with `PYTHONHASHSEED=419627`, GC enabled, no site processing, no bytecode writes and no working-directory imports. Load the decoded page tuple and put the module directory on the import path first. Check that none of the three modules or `re` has loaded. The interpreter and operating system may already have library and file caches. No warmup call or prior scan occurs in the child.

* **First** starts `perf_counter_ns` before importing the selected module and resolving its callable. Include loading cached Python bytecode or the built extension, any first imports including `re`, regex compilation, dispatch and construction of the complete result.
* **Prepared** imports the selected module and resolves its callable before the clock. Time one full batch without calling the implementation in advance. This is a single batch with code ready, not a throughput loop.

Collect garbage before the timed operation. Stop immediately after the ordered tuple is complete. Check module origin, import state, exact result types and every value outside the interval. Exclude interpreter startup, obtaining and decoding data, input transport, validation, output transport, process exit, compiler setup and building the files. The outcome describes this host and these workloads.

## Schedule, failures and reporting

For each build take six rounds. Rotate the panel order Transfer, Stress, Corners, DA, DF, DM to the left by the zero-based round number. Alternate First then Prepared in even rounds and the opposite order in odd rounds. In round `r` rotate Reference, DL, Native left by `r // 2`. Reverse that triple in odd rounds and reverse it again on 3.15. Within every panel and condition this uses all six permutations, with each arm twice per position and each pair three times in each order. Each build schedules 216 separate timing children.

Use a ten-second external deadline per child including transport. Report timeouts, worker faults, exceptions, wrong imports and wrong answers. Stop only the failing arm for the rest of that panel, condition and build, keeping explicit omissions. Never replace a failed or slow observation. Keep all other observations. Withhold a comparison if either arm is incomplete.

Publish raw integer intervals, median and range for each complete arm, paired median and range for both controls against Native, and counts of Native wins, ties and losses before rounding. Above one favors Native. Show all six panels and both conditions, including losses and failures. An offline check reconstructs the locks, schedules, comparisons and tables without Git or an installed extension. A separate no-clock replay uses matching local sources to validate the complete ordered outputs. These checks cannot authenticate clock values or establish a gain on unrelated text.
