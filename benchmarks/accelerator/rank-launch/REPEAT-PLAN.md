# What if Python skips normal site startup?

The [original session](RESULTS.md) ran the same Python script with `-IB` for every Python method. A faster way to start the specialized Python extension could change the comparison. This follow-up asks whether Sortfile still meets **both** original thresholds on **each** CPython build, with lighter controls.

1. Require at least **1.50×** versus the fastest fixed choice among File, LeanFile and Inline in this session.
2. Require at least **1.10×** versus EagerCLI, which shares the standalone executable and reads the same file.

The contender, files and thresholds are fixed. Use all 15 original labeled files and their original output counts, in reverse file order from DO to DA. Run CPython 3.13.18 first and 3.15.3 second. The original measurements were available during design. This is a repeat on the same synthetic applications, with no new holdout or claim of independent hardware.

## Commands

- **File** uses the [original script](rank.py) with `-IB` and its registered `rankfile` extension.
- **LeanFile** runs the same interpreter with `-IBS -c`. It imports `sys`, inserts the build directory, imports the identical `rankfile` binary, reads the file, calls `rankfile.rank` and writes the bytes. This changes site initialization and the Python entry point together.
- **Inline** uses `-IBS` with the original script and its inline dictionary grouping. It avoids loading the installed package.
- **Sortfile** uses the original executable with its normal tie refinement. **EagerCLI** uses the same executable with `--eager`. Each build uses the folding table generated for its matching Python.

Use [the follow-up driver](repeat.py) beside the unchanged [original driver](driver.py). The repeat locks its own sources, [the original input manifest](jobs.json) and the complete method schedule before timing. The first manifest in turn binds the source and binary records. Each live session checks the two interpreter environments separately against their own recorded identities. All primary inputs and expected answers are regenerated and checked against the original byte counts and hashes. Files are trusted and fit in memory.

## Order and clock

For each file code, order the five names by ascending SHA-256 of the ASCII string `repeat-1/CODE/METHOD` with the corresponding code and method substituted. Index this list from zero. Add 0 through 4 modulo five to the pattern (0, 1, 4, 2, 3), then do the same for its reversal. This gives ten rounds, with each method twice in every position and every ordered pair twice as consecutive methods within rounds.

Each observation starts a fresh child. Start `perf_counter_ns` just before `subprocess.run` and stop on return after exit and collection of both pipes. Require status zero, empty stderr, exact output bytes and the expected output digest outside the timer. Input generation, writing, reference computation, checks, building and installation are separate. Keep every duration. Run one reduced-priority session at a time and record its nice value. The file is freshly written per job. Operating system caches can stay warm.

After the 750 primary observations in each build, record ten rounds of two diagnostics with alternating order, starting with Python. Run `-IBS -c pass` and run Sortfile with `all` on an empty file. Both must return zero bytes. The two diagnostics do different work. Do not subtract either from other times or include them in the decision.

Use the median of ten times per method and file. Sum the fifteen unrounded medians, select each build's lowest Python total and divide each baseline total by the Sortfile total. Check the two thresholds before rounding. Also report full-output and prefix subtotals, file wins, ties, losses and the weakest ratio for each comparison. No trimming, retuning or replacement of a failed contender. Report any interrupted trial separately.

## Reproduction

For an offline check in this directory run `python3 -IBS repeat.py verify`. This regenerates the inputs and reference outputs, checks both records including the link from the second to the first, and compares the regenerated report byte for byte. It cannot authenticate past elapsed time.

For live work use the exact installed environments and build directories described in the [original guide](README.md). Keep the original job and binary records. In a fresh copy with no repeat JSON files or generated repeat report, set `PY313` and `PY315` to those interpreters and `WORK` to the parent of the two build directories. Preserve the new schedule before timing.

```sh
python3 -IBS repeat.py freeze
"$PY313" -IB repeat.py rehearse --bin "$WORK/313"
"$PY315" -IB repeat.py rehearse --bin "$WORK/315"
"$PY313" -IB repeat.py trial --bin "$WORK/313"
"$PY315" -IB repeat.py trial --bin "$WORK/315"
python3 -IBS repeat.py tables > REPEAT.md
python3 -IBS repeat.py verify
```

Each rehearsal checks one untimed round on each input, including the empty file. The repeat records use nanoseconds in each round's scheduled order. Both trials must finish for the report to render.
