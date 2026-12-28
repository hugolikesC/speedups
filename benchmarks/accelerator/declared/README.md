# Check a declared range before timing it

The [declarations](contracts.json) record 99 manual reviews. A positive size says that the entire score and post pipeline works on every code in that range. A domain can contain values absent from a given frame or from the whole sample. The [plan](PLAN.md) requires evaluating them too. The same positional tuple API is used for every measured case, even if the final values fit in bytes.

Run from this directory using a trusted local repository containing commit `940c2f9eafeca5cba0f15d1fde9f8440626867d4`. If needed, pass `--repo PATH` to each command. Git reads named source files with `git archive`. Object replacement and lazy fetching are disabled. The scripts use the archived workloads, controls, oracle and package, with the separately pinned declaration file. The Python working copy of the package is never imported.

The [initial survey](SURVEY.md) checked visible seeds. On two fresh seeds, the [coverage report](COVERAGE.md) found no violation in 33 submitted ranges, including on more than 2.7 million frame and key combinations absent from requests. Sixty-six applications declined to make this promise. The companion [byte and table comparison](../domains/RESULTS.md) checks different synthetic jobs.

## What happened on complete streams

[Results](RESULTS.md) · [CPython 3.13 times](py313.json) · [CPython 3.15 times](py315.json)

The tables returned the right answers. They lost every timing comparison against the native integer program and every comparison against the specialists in this panel. They beat direct calculation on 34 and 35 of the 66 ordinary streams on the two builds. Large losses on sparse domains outweighed those gains. The [integer API](../../../docs/integers.md) can retain only the requested keys and is a better starting point here. Byte translation has a different output representation and separate evidence.

## Check admission without a compiler

```sh
set -e
export PYTHONHASHSEED=280173
python3.13 -B -S driver.py --freeze
python3.13 -B -S driver.py --check
python3.15 -B -S driver.py --check
python3.13 -B -S tables.py --coverage > COVERAGE.md
```

The freeze computes hashes without running application code. Admission runs all offered domains for both seeds and both traffic types. Repeating either command verifies the saved file byte for byte. Admissions are stored in `admission.json`. The coverage report lists each decline by reason and records failed offers with counts and zero-based witnesses. An unused pair is a frame and ID where no position in that frame asks for that ID. A key requested ten times in a frame still contributes one used pair.

For each successful job, `info` contains the original oracle’s payload and complete answer digests. `domain.trace` covers every ordered score and post output pair, frame by frame, with any failed evaluation replaced by its error class. `domain.errors` maps violation classes to `[count, first frame, first ID]`. An octet claim is checked only when present. The sweep does not infer a universally valid bound from a few seeds.

## Test the harness

This command uses CPython 3.10+ with Python headers and a local C11 compiler on macOS or Linux. It compiles a temporary extension and exercises synthetic stand-ins, including bad unused keys, out-of-range requests, false byte claims, both position and rank output, every schedule, tamper checks and replay. A counter supplies simulated readings.

```sh
python3 -I -B -S check.py
```

## Verify or replay existing records

Verification and rendering require only the standard library, Git and the pinned local sources. Replay runs the original applications and compiles the native extension afresh without reading the clock. Use matching interpreters. The script never loads a binary from the JSON record.

```sh
python3 -I -B -S driver.py --verify py313.json py315.json
python3 -I -B -S tables.py --coverage --check COVERAGE.md
python3 -I -B -S tables.py --check RESULTS.md
PYTHONHASHSEED=280173 python3.13 -B -S driver.py --replay py313.json
PYTHONHASHSEED=280173 python3.15 -B -S driver.py --replay py315.json
```

## New paired recording

Use a clean copy with the original lock, admission and contract files. Preserve existing records elsewhere. Run serially on the same quiet arm64 Mac with regular GIL CPython 3.13 and 3.15, their headers and the local compiler. Each command builds one temporary native extension. Recorded setup durations cover compilation, the one-time native binding and portable configuration. Stream timings include creation of the per-stream program and construction of every lookup table.

```sh
set -e
export PYTHONHASHSEED=280173
python3.13 -B -S driver.py --measure --out py313.json
python3.15 -B -S driver.py --measure --out py315.json
python3.13 -B -S driver.py --verify py313.json py315.json
python3.13 -B -S tables.py > RESULTS.md
```

Each record wraps canonical `data` with its SHA-256. Read a successful slot’s job `ns` rows in the corresponding `order`. Digits 0–5 mean Direct, Across, Special, Program, Native and Table. Row zero warms the process. For each method the median of rows one through six is the average of the middle two sorted readings. A completed job has 42 whole-stream calls including warm-up. A fully admitted panel would have 132 jobs per build.

The fastest comparison median can come from a different method on every stream. It includes the authored specialist and the compiled integer backend. This hindsight threshold helps locate cases where a table adds work. It does not supply a free way to choose a method in advance.
