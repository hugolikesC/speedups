# Speedups Prefix

[Download 1.0.0](https://github.com/hugolikesC/speedups/releases/tag/prefix-v1.0.0) · [Short report](SUMMARY.md) · [Results and losses](RESULTS.md) · [Plan](PLAN.md)

**Use this optional extension to rank a tuple of records by two keys.** It can be especially useful for short byte labels. It has its own import, `speedups_prefix`. It works alone or alongside [Speedups 0.23.0](../../../docs/columns.md). Installing it leaves the existing package’s routing decisions unchanged.

## Try it

The wheels target Apple Silicon macOS 11 or later and regular GIL-enabled CPython 3.10 through 3.15. Choose the wheel matching the Python version. For example, these commands install the 3.13 wheel after checking it against the downloaded `SHA256SUMS`.

```sh
file=speedups_prefix-1.0.0-cp313-cp313-macosx_11_0_arm64.whl
grep -F "  $file" SHA256SUMS | shasum -a 256 -c -
python3.13 -m pip install --no-index --no-deps "./$file"
```

```python
from speedups_prefix import rank

jobs = ((b"NE", 7, "A"), (b"NW", 2, "B"), (b"NE", 3, "C"),
        (b"NE", 3, "D"), (b"NW", 1, "E"))
top = rank(jobs, 0, 1, limit=2)
assert top[0] is jobs[2] and top[1] is jobs[3]
```

The [runnable example](example.py) also combines a callback with a field number. This is a native extension. Its embedded code signature is ad hoc. No Apple notarization is claimed.

## Contract

`rank(rows, primary, secondary, limit=None)` returns a plain tuple of the original rows. It orders them by ascending primary key, then ascending secondary key, then arrival order. The input must be a plain tuple. Each key source is a nonnegative integer field position for plain tuple rows or a pure, total one-argument function. Each column must produce one exact type throughout, `int`, `str` or `bytes`. Use the same immutable data and fixed environment for the whole call.

An omitted limit returns all rows. A nonnegative integer limit caps the output. Empty and singleton inputs and zero limits skip key evaluation. For longer inputs the primary source is read once per row. Secondary evaluation is needed only for nontrivial ties that could affect the output. All competitors in the last eligible tie must participate even when the list ends partway through it. Evaluation order can change. Never rely on side effects or use these selective calls to validate records.

A short prefix of a label can settle the order when two encoded words differ. Tied words sometimes need an exact comparison of the original keys. The [engine](fanout.c) uses additional memory to distribute entries and to visit only the ranges needed for the result. Space can include two full arrays of entries, up to eight levels of counters, the materialized keys and the output. It retains no index or training data across calls.

## What was faster?

The [locked study](https://github.com/hugolikesC/speedups/commit/9f54e7d9550664b8437df291a2e3a6ef46a7f13c) evaluated 24 new synthetic applications at 1,024, 4,096 and 8,192 rows. At five intermediate limits, the sum of medians favored Fanout over the fastest single alternative by 1.1385× and 1.1706× on CPython 3.13 and 3.15. It won 302 of 360 comparisons against that fixed control per build. The byte-key subset gave 1.2622× and 1.3173×. Integer gains against the best fixed integer control were below half a percent.

A reverse-ordered rail archive took more than twice as long as the earlier [Width prototype](../rank-width/README.md). Normalized component paths also lost consistently to Getters. Compare on your own production ordering, limits, ties and key costs. Inputs were already in memory on a single Mac. Import, launch and installation are outside these timings.

## Reproduce the tables

From this folder in the full repository with Python 3.10 or later, the following commands use only the standard library. They rebuild every input, canonical answer and schedule, verify both archives, regenerate the tables and run two sets of tests against reference implementations.

```sh
python3 -IBS driver.py verify
python3 -IBS tables.py --check RESULTS.md
python3 -IBS stress.py
python3 -IBS edges.py
```

Each job in [the manifest](jobs.json) has twelve method orders. Read the matching matrices in [3.13](py313.json) and [3.15](py315.json) in that order, in nanoseconds. Verifying internal agreement does not establish that a clock is accurate.

## Check an extension or wheel

To test locally on a regular GIL-enabled CPython with headers and a compiler on macOS or Linux, use a fresh output directory.

```sh
out=$(mktemp -d)
python3 -IBS build.py --out "$out"
python3 -IBS -X dev -bb stress.py "$out"/_fanout*.so
python3 -IBS -X dev -bb edges.py "$out"/_fanout*.so
```

The [macOS arm64 packager](pack.py) builds twice, compares the archives and checks their metadata, contents and native image. To check a matching prebuilt wheel use `python3 -IBS pack.py --check WHEEL` in this directory. Add `--registered` with the released 3.13 or 3.15 wheel to require the exact binary from the trial. To test after installing in a fresh environment, run `python -IB -bb -X dev installed.py WHEEL` with that environment’s interpreter. The [installation checks](installed.py) include 7,068 matrix cases, 1,272 boundary checks and 1,680 additional comparisons per Python version.

## Collect another session

Use a separate checkout, the original 0.23.0 environments and the build procedure in the [preceding study](../rank-width/README.md). Put the matching `_width` and `_fanout` images for an interpreter in the same directory. Move this study’s module records, jobs file and timing records out of the copy before registration. Leave the previous study unchanged. The original package images and their registered hashes must match.

For each interpreter, run `python -IB driver.py register --bin DIR`. Once both are registered, run `python3 -IBS driver.py freeze`. Use `python -IB driver.py rehearse --bin DIR` on both versions before timing. Preserve the new plan. Use `python -IB driver.py trial --bin DIR` for one version at a time. Verify and generate a fresh report with `python3 -IBS tables.py > RESULTS.md`. A rerun on these inputs is a repeat, even if the algorithm changes.
