# Checking a single program across 99 applications

The [planner](../../docs/streams.md) builds multiple ways to run a complete report. The [differential check](../../tools/check_streams.py) applies it to the original 99 application generators with seed `197234029`. It compares each result with an independent calculation for every item, frame and rank. Choices may vary with timings. There is no speed estimate in this check.

## What is covered

| Quantity | Count |
| --- | ---: |
| Applications | 99 |
| Ordinary and adverse jobs combined | 198 |
| Frames in the input jobs | 6,181 |
| Requested positions in those frames | 1,043,319 |
| Additional complete ranked JSON jobs | 66 |
| Independent stream plans | 264 |
| Checks of the direct, configured and integer methods | 792 |
| Additional checks of a complete table | 98 |
| Calls through a calibrated or restored plan | 528 |
| Complete comparisons | **1,418** |

Each application provides an integer score and a transformation. Thirty-three only map items. Thirty-three also observe editable fields. The other 33 rank positions after evaluating the fields. Each produces an ordinary and an adverse job. The [oracle](oracle.py) recalculates every position, rejects invalid field reads and breaks ties by ascending position. The extra ranking checks use UTF-8 labels with quotes and a star. The expected bytes come from Python's JSON encoder.

The check requests tables only for the 33 previously [declared ranges](declared/contracts.json). Sixteen of these are ranking applications, so 32 of the 98 table checks return JSON. Other applications can have large or invalid gaps in their domains.

Each comparison checks that the original program's fields and the caller's input remain unchanged. Calibration uses the first two frames of the job to exercise the tuner. The full job is then run from the original fields twice, once with the live choice and once after reloading it. This overlap is intentional for testing correctness. A speed comparison requires separate training and test inputs.

## Run it

Use Python 3.10 or later from the root of a trusted checkout. The package under test is the current working source by default. The original application files, independent evaluator and range declarations must match their source locks.

~~~sh
python3 -I -B -S tools/check_streams.py --only A B C
python3 -I -B -S tools/check_streams.py
python3 -I -B -S tools/check_streams.py --native
python3 -I -B -S tools/check_streams.py --baseline
python3 -I -B -S tools/check_streams.py --baseline --native
~~~

With `--baseline`, each plan uses the [earlier direct control](controls.py) as a caller-supplied reference. The control evaluates each position and selects ranks with a heap. The independent oracle continues to use a full sort. The same 1,418 comparisons must succeed in each run. The option can change which implementation wins calibration without changing the expected answers.

To check a trusted local wheel in the same source checkout, pass `--wheel path/to/file.whl`. Add `--native` to build and load the seven bundled CPython extensions in a fresh temporary directory. See the [build requirements](../../docs/command-line.md). The script imports this package from the selected source or wheel and rejects a different origin.

The full run checks the input and answer digest below. This SHA-256 covers the application and load, size declaration, independently computed job evidence, and hashes of the expected JSON bytes. The comparison of actual answers happens before updating the digest. The digest excludes runtime-dependent choices and times.

~~~text
5db53225c941c24d0252d4ec4fef9b1e2a7d28c48a02e2e5a0a890bc234c1d2a
~~~

A matching run tests this finite panel. It cannot prove a caller's purity, the validity of a different range declaration or the performance of any future program.
