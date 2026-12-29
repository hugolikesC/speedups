# Indexing a released vault from a new process

This measures a complete job with existing scanner modules. Each child loads one scanner, reads the notes, returns an ordered JSON heading index and exits. The [fixed plan](PLAN.md) defines all comparisons. The [result tables](RESULTS.md) include the slower cases. The [script](index.py) implements the same deliberately limited Markdown grammar as the earlier studies. It is independent of the Obsidian editor.

## Check the archive offline

From this directory in a full source snapshot, run with Python 3.10 or newer. These commands use the locked records and their checksums and never open the vault or load a compiled extension.

```sh
python3 -IBS check.py
python3 -IBS driver.py verify
python3 -IBS tables.py --check RESULTS.md
```

The check reconstructs the run order, source fingerprints, complete-output signatures, pairings, status and all report values. It rejects altered archives, invalid rows, retries after a failed arm, missing calls and reordered trials. No check on stored numbers can prove how long a past call really took.

## Run a fresh comparison without a clock

Use a trusted clone, the original [Speedups-Galaxy.zip](https://github.com/hugolikesC/speedups/releases/download/galaxy-v1.0.0/Speedups-Galaxy.zip) and the toolchain for the [earlier native batch study](../native-headings/README.md). Pass the unchanged ZIP path as `ZIP`, and regular arm64 release builds of CPython 3.13.18 and 3.15.3 as `P313` and `P315`. Supply the two exact module directories from that study or let replay rebuild them into fresh directories. A changed compiler, OS or header set can produce a different binary. The script requires matching bytes. The separately distributed wheels target a different minimum OS and do not replace the measured binaries.

```sh
M313=$(mktemp -d)
M315=$(mktemp -d)
"$P313" -IBS driver.py replay --zip "$ZIP" --modules "$M313" --rebuild
"$P315" -IBS driver.py replay --zip "$ZIP" --modules "$M315" --rebuild
```

Omit `--rebuild` when using the exact installed directories. A replay performs nine launches per build without timing. An independent line parser calculates the expected ordered JSON bytes from the pinned files. Both full tasks return exactly the same 103,220 bytes. The single-page task returns 78. Reading and decoding the inputs inside a child remain part of the measured command, as does loading the JSON module, which brings in the regular expression library. The parent checks answers after each child exits.

## Collect fresh measurements

Work in a disposable source copy. Keep the earlier scanner study, its fixed records and its two qualification files intact. In the new `vault-launch` directory, set aside the existing `registration.json`, `probe313.json`, `probe315.json`, `py313.json`, `py315.json` and `RESULTS.md`. Supply the paths to the modules checked in replay above. Registration checks the exact ZIP. Each live series verifies it again before extraction. The new directory used during a launch series lives only for that series.

```sh
"$P313" -IBS driver.py register --zip "$ZIP"
"$P313" -IBS driver.py probe --zip "$ZIP" --modules "$M313"
"$P315" -IBS driver.py probe --zip "$ZIP" --modules "$M315"
"$P313" -IBS driver.py verify --through probe
```

Preserve the registration and probes before timing. Stop other measurements and run the builds serially.

```sh
"$P313" -IBS driver.py run --zip "$ZIP" --modules "$M313"
"$P315" -IBS driver.py run --zip "$ZIP" --modules "$M315"
"$P313" -IBS driver.py verify
"$P313" -IBS tables.py --out RESULTS.md
"$P315" -IBS tables.py --check RESULTS.md
```

The task does not measure download or installation, a first disk read with cold OS caches or the time to open an editor. It tests the one-shot index with an interpreter and modules already available.
