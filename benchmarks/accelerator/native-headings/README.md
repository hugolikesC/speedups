# Native heading extraction on first use

The [registered comparison](PLAN.md) asks how quickly three already available implementations can return the complete heading index for a batch of strings. [Reference](../headings/reference.py) and [DL](../headings/entries/DL/candidate.py) import cached Python bytecode. [Native](native-method.md) imports a prebuilt local extension and can scan an entire batch in C. All three start from the same in-memory strings. First charges the selected module import and the full answer. Prepared pays only for one full batch after import, with no warmup.

The primary panel uses the 2,003 previously seen pages from the earlier heading study. The other panels stress different grammars and batch sizes. The [results](RESULTS.md) report both controls separately. The experiment excludes installation. It gives no prediction about build time on another machine or speed on unrelated documents.

For use in a separate project, see the [wheel downloads and installation checks](WHEELS.md). The [complete launch study](../vault-launch/RESULTS.md) shows how much of the batch gain survived process startup, input reads and full output on another collection.

## Check an existing archive

Run from this directory in an exported tree with `../headings/`, `../heading-cases/` and `../real-docs/` alongside it. Python 3.10 or later suffices for these offline checks. No compiler, binary, Git history, third-party package or downloaded corpus is required.

```sh
python3 -IBS check.py
python3 -IBS driver.py verify
python3 -IBS tables.py --check RESULTS.md
```

The [data reader](dataset.py) verifies the archived transfer panel against the prior manifest, regenerates the stress inputs and compares all 95 supplied corner answers with the independent oracle. The [verifier](protocol.py) checks original source fingerprints, both build receipts, file inventories, scheduled order, omissions and recorded answer digests. The table generator recomputes paired medians, wins, ties and losses without reading rounded values. These checks cannot authenticate a clock or inspect an absent binary. For partial archives use `verify --through register` or `verify --through probe`.

## Reproduce from source

Use a separate fresh copy without generated study records or reports. Leave all prior study files in place. Inspect the sources before compiling and running them. Use regular GIL CPython 3.13 and 3.15 on the same arm64 Mac with a C11 toolchain and macOS SDK. Set `P313` and `P315` to the matching interpreters. Set `SNAPSHOT` to an unmodified local export of speedups revision `c6df6b581edf1bdd4b9f9fbedf5dd04d752cb649`.

Alternatively replace each `--tree "$SNAPSHOT"` with `--repository "$CLONE"` for a local clone containing the pinned objects. The [reader](../real-docs/corpus.py) disables Git transports and lazy fetches. No network service is needed.

```sh
"$P313" -IBS check.py
"$P313" -IBS driver.py register --tree "$SNAPSHOT"
"$P313" -IBS driver.py verify --through register
```

Freeze the source files, case files and `registration.json` first. Keep two fresh module directories outside the study. Each probe runs the exact [builder](build.py) once and records this separate subprocess cost. It also installs the Python sources with timestamp caches and qualifies all arms in separate processes. The additional native API checks exercise malformed inputs and error recovery.

```sh
M313=$(mktemp -d)
M315=$(mktemp -d)
"$P313" -IBS driver.py probe --modules "$M313"
"$P315" -IBS driver.py probe --modules "$M315"
"$P313" -IBS check_native.py "$M313"
"$P315" -IBS check_native.py "$M315"
"$P313" -IBS driver.py verify --through probe
```

Preserve the two probe receipts before running either build. Each timing run requires its own unchanged file inventory. Run one build at a time. Records and reports are created exclusively, so a second invocation cannot overwrite observations.

```sh
"$P313" -IBS driver.py run --modules "$M313" --tree "$SNAPSHOT"
"$P315" -IBS driver.py run --modules "$M315" --tree "$SNAPSHOT"
"$P313" -IBS driver.py verify
"$P313" -IBS tables.py --out RESULTS.md
"$P313" -IBS tables.py --check RESULTS.md
```

## Replay without timings

With matching local interpreters and the original module directories, replay checks qualification and every panel, condition and arm once. It reconstructs the actual Transfer pages, compares all individual page fingerprints with the earlier registration and validates every ordered answer. It writes no records.

```sh
"$P313" -IBS driver.py replay --modules "$M313" --tree "$SNAPSHOT"
"$P315" -IBS driver.py replay --modules "$M315" --tree "$SNAPSHOT"
```

If the original binaries are unavailable, add `--rebuild` to each replay command and supply new empty module directories. This performs a source-level replay. It prints whether all rebuilt bytes matched the original receipt. A toolchain change can produce a different binary. A rebuild never replaces the timing archive.

## Evidence layout

`registration.json` binds the programs, previous studies, fifteen local case files and ordered input and answer identities. `probe313.json` and `probe315.json` bind interpreter versions, the one-off build interval, extension and Python cache fingerprints, and qualification checks for 2,348 pages. `py313.json` and `py315.json` each contain 216 scheduled positions. Each row identifies the zero-based round, panel, condition, arm, outcome, elapsed nanoseconds where available, observed import of `re` and the answer digest for completed comparisons.

The [child process](worker.py) checks that neither a scanner nor `re` has loaded before dispatch. At the end it confirms the selected module origin and import state. It validates exact output types before sending the answer for comparison. A failed observation stops only its arm in that panel, condition and build. Remaining positions are marked `stopped`. The records keep every loss.
