# Ranking a file from a fresh process

[What happened](SUMMARY.md) · [All medians](RESULTS.md) · [Lighter Python repeat](REPEAT.md) · [Test plan](PLAN.md) · [Startup repeat](REPEAT-PLAN.md) · [Standalone program](executable/README.md) · [CPython extension](scan/README.md)

Each line contains an integer priority, a compact JSON pair of strings and an identifier. Lower priorities come first. Within a priority, order by the first string using Unicode case folding. Leave exact ties in original order. Return each selected line unchanged.

All commands in this guide start in `benchmarks/accelerator/rank-launch`.

## Try three lines

With a local Rust compiler and CPython 3.10 or newer, pick a new output directory. The build generates a table for the Unicode version of that interpreter. Run the example with default selection and with eager sorting.

```sh
python3 -IBS executable/build.py --out bin
python3 -IBS executable/check.py --binary bin/sortfile --oracle reference.py
printf '2\t["Moss","blue"]\tA\n1\t["Elm","green"]\tB\n2\t["fern","red"]\tC\n' > example.tsv
bin/sortfile 2 example.tsv
bin/sortfile --eager 2 example.tsv
```

Both commands emit Elm then fern. Elm is alone at priority one. At priority two, lowercase fern sorts before the folded form of Moss. The output keeps the original spelling. Use `all` instead of `2` for a full order. Keep the output path separate from the input. Each command reads the complete file into memory.

For a dependency-free Python comparison, use `python3 -IB rank.py Inline labels 2 example.tsv` with CPython. Its fast string path trusts the file format and skips validation. [The strict reference](reference.py) checks the input and computes an independent answer. The two JSON strings must decode to Unicode scalars. Each identifier is one to 40 printable ASCII bytes. Preserve the final LF.

## Verify the archive without compiling

```sh
python3 -IBS reference.py
python3 -IBS check.py
python3 -IBS driver.py verify
python3 -IBS tables.py --check RESULTS.md
```

[The original source, method order and answer hashes](https://github.com/hugolikesC/speedups/commit/a7af0e1482047cf6f0add521a4acc02a0de7914d) were public before measurement. Each row of durations in [py313.json](py313.json) or [py315.json](py315.json) follows that round's method sequence in [jobs.json](jobs.json). Times are in nanoseconds. Offline verification regenerates the inputs and the reference bytes, checks the locked sources and schedules, and rebuilds the tables from the recorded times. That does not repeat the original clock.

## Collect a new session

Use a clean copy of the entire repository. In the copy, move `jobs.json`, `binaries313.json`, `binaries315.json`, `py313.json` and `py315.json` into a separate evidence folder before starting. Leave the application specifications in `inputs`. Set `PY313` and `PY315` to fresh standard CPython 3.13.18 and 3.15.3 environments with the matching [Apple Silicon wheels](https://github.com/hugolikesC/speedups/releases/tag/v0.22.0) installed. The driver verifies the compiled ranking code against the earlier experiment. It expects those exact builds. The standalone executable and the Python controls can be tried independently on other machines.

Set `WORK` to a new absolute scratch path. The recorded standalone builds used rustc 1.100.1. They used Unicode 15.1.0 for Python 3.13.18 and Unicode 17.0.0 for 3.15.3. No Python installation is needed when running a built standalone command.

```sh
prepare_build() {
    py="$1"
    dest="$2"
    mkdir -p "$dest"
    cp scan/build.py scan/check.py scan/rankfile.c "$dest/"
    "$py" -IBS "$dest/build.py"
    "$py" -IBS -bb -X dev "$dest/check.py"
    "$py" -IBS executable/build.py --out "$dest"
    "$py" -IBS executable/check.py --binary "$dest/sortfile" --oracle reference.py
    "$py" -IB check.py --bin "$dest"
    "$py" -IB driver.py register --bin "$dest"
}
prepare_build "$PY313" "$WORK/313"
prepare_build "$PY315" "$WORK/315"
python3 -IBS driver.py freeze
"$PY315" -IB driver.py rehearse --bin "$WORK/315"
"$PY313" -IB driver.py rehearse --bin "$WORK/313"
```

Preserve the new plan, binaries and job manifest. Run each trial separately. The runner checks every output, including every byte in the full results, after the timer stops.

```sh
"$PY315" -IB driver.py trial --bin "$WORK/315"
"$PY313" -IB driver.py trial --bin "$WORK/313"
python3 -IBS driver.py verify
python3 -IBS tables.py > RESULTS.md
```

The independent room-staffing requests use the format described in the [plan](PLAN.md). The standalone label command does not accept room records.
