# Ranking with explicit tuple fields

[Read the explanation](SUMMARY.md) · [Compare all 129 jobs](RESULTS.md) · [Build the engine](engine/README.md) · [Install the public API](../../../docs/columns.md)

A caller can supply a column number when a key is just a tuple field. For example, `rank(rows, 0, 1, 16)` takes the first 16 rows ordered by fields zero and one. A function can still supply either key. The implementation keeps all rows tied for the last place until it can settle that tie. A shorter output can therefore take just as many second-key checks as a longer one.

The [protocol and trial binary identities](https://github.com/hugolikesC/speedups/commit/ebd911bdb64fef73f39c693f75c51423628926d6) were fixed before the 15 new generators were commissioned. The [second lock](https://github.com/hugolikesC/speedups/commit/00b68244ab060c5b993e51579f2c890b699327ef) added their source and the exact inputs, answer positions and trial orders. The 99 other workloads use previously seen generators with new seeds. That separate group requests exactly 16 rows each.

**Read the two panels separately.** Columns missed the 1.10× target on both builds for the new jobs. It beat the strongest fixed alternative on all 99 familiar short requests. That does not establish a benefit on full lists. [The subsequent package trial](../rank-route/PLAN.md) tests a different decision rule.

## Verify locally

From this directory on a full checkout, use CPython 3.10 or later. The offline replay validates both records and recreates the examples from the published generator sources. It does not need a compiled extension.

```sh
python3 -IBS driver.py verify
python3 -IBS tables.py --check RESULTS.md
```

## Collect fresh timings

Make a separate copy of the checkout. In this directory of the copy, move `jobs.json`, `modules313.json`, `modules315.json`, `py313.json` and `py315.json` to a safe archive before starting. Choose a new absolute scratch directory for `WORK` and set `PY313` and `PY315` to the matching CPython 3.13.18 and 3.15.3 builds on Apple Silicon.

```sh
build_methods() {
    py="$1"
    dest="$2"
    "$py" -IBS ../native-ties/compile_rank.py "$dest"
    "$py" -IBS engine/build.py --out "$dest"
    "$py" -IBS -bb engine/check.py --out "$dest"
    "$py" -IBS driver.py register --bin "$dest"
}
build_methods "$PY313" "$WORK/313"
build_methods "$PY315" "$WORK/315"
python3 -IBS driver.py freeze
"$PY313" -IBS driver.py rehearse --bin "$WORK/313"
"$PY315" -IBS driver.py rehearse --bin "$WORK/315"
```

The driver requires the two binaries from the [earlier comparison](../native-ties/README.md) to match their original fingerprints. The new engine is registered for each trial. A compiler or SDK change can affect the image. The original Frontier images used the test host's macOS 27.2 target. The release builds target macOS 11, with the same C source. Preserve these distinctions when reporting results.

Freeze the scratch files before collecting times. Keep the two sessions separate.

```sh
"$PY313" -IBS driver.py trial --bin "$WORK/313"
"$PY315" -IBS driver.py trial --bin "$WORK/315"
python3 -IBS driver.py verify
python3 -IBS tables.py > RESULTS.md
```

The [job file](jobs.json) records which keys can be specified by column. For each job, duration lists in [the 3.13 archive](py313.json) and [the 3.15 archive](py315.json) follow its method order for that round. The units are nanoseconds.
