# A complete heading index in one command

This experiment tests a narrow first-run question. With the programs already available, how soon does a caller receive the complete ordered index after launching a new process? The [registered plan](PLAN.md) fixes the methods and comparisons. The [results](RESULTS.md) retain each control and task.

## Repeat at normal priority

The [second session](REPEAT.md) used the exact downloaded binary and reversed the order of the Python versions. All 16 primary comparisons passed again. The speed ratios against the fastest Python control in the extracted folder were 2.06× and 2.01×. One 141 ms launch lost to all four controls. Read the [second plan](REPEAT-PLAN.md) for what changed. The original and repeat results are separate measurements on one Mac.

## Try the command

[Get the Apple Silicon executable and SHA-256 manifest](https://github.com/hugolikesC/speedups/releases/tag/speedindex-v1.0.0), or follow the [offline Go build guide](METHOD.md). The published build targets arm64 macOS 13.0. The executable is ad hoc signed and has no Apple notarization. Check the release file against a trusted source before running it. Build locally if your system requires it. The commands below assume the executable is called `speedindex` in the current directory.

```sh
./speedindex Folder "Speedups Galaxy" > folder.json
./speedindex Zip Speedups-Galaxy.zip > zip.json
./speedindex Home "Speedups Galaxy" > home.json
cmp folder.json zip.json
```

The first two commands should agree for the original, unchanged extracted vault and its ZIP. The third reads just `Start Here.md`. Output consists of a UTF-8 JSON array of pairs. Each pair contains a relative pathname and the ordered heading levels and titles, including duplicates and empty titles. This is a limited grammar. The tool understands one to six heading markers with up to three leading spaces, plus fenced examples. See the [exact reference](../headings/reference.py).

Use trusted, unchanged files with UTF-8 content and NFC filenames. The [command guide](METHOD.md) gives limits and path assumptions. The command reads the selected files and writes to standard output. It has no service, cache of saved answers or access to a running editor. The [Lean control](LEAN.md) has a narrower ZIP contract and is an experimental comparison.

## Check the observations offline

From this directory in a complete source snapshot, run with Python 3.10 or later. These commands need no history, network, Go toolchain, executable or vault files.

```sh
python3 -IBS check.py
python3 -IBS driver.py verify
python3 -IBS tables.py --check RESULTS.md
python3 -IBS repeat.py verify
```

These checks reconstruct all 150 generated files from [the templates](inputs/), obtain the expected output from the prior line parser, check the locked vault and installed module identities, validate call positions, recompute the paired statistics and compare the report bytes. Live execution is needed to verify that a command still computes the right answers. Neither a source lock nor replay can authenticate a past clock.

## Check live behavior without timing

Use a trusted clone, Go 1.27.5, the [exact initial vault ZIP](https://github.com/hugolikesC/speedups/releases/download/galaxy-v1.0.0/Speedups-Galaxy.zip), the registered Apple Silicon CPython builds 3.13.18 and 3.15.3, and the same native toolchain as [the scanner study](../native-headings/README.md). Set `P313` and `P315` to those Python executables and `ZIP` to the original ZIP path. The live test refuses changed artifacts. These comparisons use the earlier local extension binaries, whose deployment target differs from the released wheels.

```sh
root=$(mktemp -d)
"$P313" -IBS driver.py replay --rebuild --zip "$ZIP" --modules "$root/m313" --binary "$root/speedindex313"
"$P315" -IBS driver.py replay --rebuild --zip "$ZIP" --modules "$root/m315" --binary "$root/speedindex315"
```

This rebuilds both command types in separate destinations. Omit `--rebuild` when the exact artifacts are available. The driver first runs the [independent command checks](QUALIFY.md) on six other generated vaults. Then it exercises all 20 combinations once per build, without taking any elapsed-time readings. Use `python3 -IBS check_lean.py` on each of the measured Python versions for the separate Python checks. See [the Go tests](speedindex_test.go) for command-specific checks.

## Collect new measurements

Use a disposable source copy on a matching system and keep all earlier study files unchanged. In the new `one-shot` directory, set aside `build.json`, `registration.json`, `probe313.json`, `probe315.json`, `py313.json`, `py315.json` and `RESULTS.md`. Use the matching `m313` and `m315` modules just prepared by replay or the exact two original module directories. The registration below builds the executable into a new file, with the one-time local build duration recorded separately.

```sh
bin="$root/speedindex"
"$P313" -IBS driver.py register --zip "$ZIP" --binary "$bin"
"$P313" -IBS driver.py probe --zip "$ZIP" --binary "$bin" --modules "$root/m313"
"$P315" -IBS driver.py probe --zip "$ZIP" --binary "$bin" --modules "$root/m315"
"$P313" -IBS driver.py verify --through probe
```

Keep the registration and the two qualification records before collecting timings. Stop other project measurements and run the builds in sequence.

```sh
"$P313" -IBS driver.py run --zip "$ZIP" --binary "$bin" --modules "$root/m313"
"$P315" -IBS driver.py run --zip "$ZIP" --binary "$bin" --modules "$root/m315"
"$P313" -IBS driver.py verify
"$P313" -IBS tables.py --out RESULTS.md
"$P315" -IBS tables.py --check RESULTS.md
```

The [first panel](../vault-launch/PLAN.md) is an existing project workload. The new input templates were supplied separately from the implementations. Both programs were [committed](https://github.com/hugolikesC/speedups/commit/30bf8f3e92ccc47b9735a0a9980318c85db5fc0d) before the [template integration](https://github.com/hugolikesC/speedups/commit/e07060bc7d13760daa24258be8352ca80f945d2e). The [qualification records](https://github.com/hugolikesC/speedups/commit/d005f1357d34274073a46efc5d5122f5565129b0) freeze the executable, the schedules and the qualification outputs before timings. The inputs do not represent a statistical sample of other organizations or systems.
