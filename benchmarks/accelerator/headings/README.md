# First-use Markdown heading scanners

This experiment measures one general text operation. Each arm starts with source bytes and the same in-memory strings, then builds a complete heading index for each page. The [registered plan](PLAN.md) defines the task, split and decision rule. [Reference](reference.py) contains only the scanner, marker expression and required import from [the earlier study](../real-docs/workload.py). The [literal oracle](oracle.py) uses a separate line scan.

The two panels come from the [pinned manifest](../real-docs/corpus.json). They contain 980 development and 2,003 held-out pages. Neither timing panel is a sample of unseen repositories. An advantage here would apply to the stated grammar, measurement boundary and host.

## Verify an archive

Run from this directory in an exported source tree that also contains `../real-docs/`. These checks need standard Python 3.10 or later. They work offline without a local Git history or corpus checkout. No submitted code runs during verification.

```sh
python3 -IBS check.py
python3 -IBS driver.py verify
python3 -IBS tables.py dev --check DEVELOPMENT.md
python3 -IBS tables.py confirm --check RESULTS.md
```

For a partial archive use `driver.py verify --through register`, `probe`, `dev` or `select`. The checker verifies the source and manifest fingerprints, assignment of page paths, ordered per-page answer digests, record seals, required omissions, timing fields, ranking and frozen choice. It cannot recover the page texts or authenticate a measurement from a checksum. The [synthetic checks](check.py) use artificial durations and disposable fixture entries. Fresh child smoke tests run on Python 3.11 and newer.

## Reproduce from reviewed sources

Measurement and replay execute code. Inspect every candidate first and run only trusted code. A five-second deadline limits stalled children. It does not isolate an untrusted program from the host. Each [entry](entries/) supplies `candidate.py`, `check.py` and `README.md`. The harness hashes all three. Only `candidate.py` is passed to the measured interpreter.

Use a separate clean copy of the study without generated records or reports. Keep the prior study beside it. Set `SNAPSHOT` to the root of an unmodified export of speedups revision `c6df6b581edf1bdd4b9f9fbedf5dd04d752cb649`. Alternatively replace each `--tree "$SNAPSHOT"` with `--repository "$CLONE"` for a local clone already containing all pinned objects. The [reader](../real-docs/corpus.py) disables Git transports and lazy fetches. It reads the pinned Markdown blobs only.

Set `P313` and `P315` to regular GIL CPython 3.13 and 3.15 on the same arm64 Mac. Each JSON record is created once. Retain the source registration before any timed operation.

```sh
"$P313" -IBS driver.py register --tree "$SNAPSHOT"
"$P313" -IBS driver.py verify --through register
"$P313" -IBS driver.py probe
"$P315" -IBS driver.py probe
"$P313" -IBS driver.py verify --through probe
"$P313" -IBS driver.py dev --tree "$SNAPSHOT"
"$P315" -IBS driver.py dev --tree "$SNAPSHOT"
"$P313" -IBS driver.py select
"$P313" -IBS tables.py dev --out DEVELOPMENT.md
"$P313" -IBS driver.py verify --through select
```

Publish `selection.json` together with the registration, probe records, development records and report before confirmation. If no entry qualifies, stop there. Otherwise preserve the frozen selection even when the finalist loses.

```sh
"$P313" -IBS driver.py confirm --tree "$SNAPSHOT"
"$P315" -IBS driver.py confirm --tree "$SNAPSHOT"
"$P313" -IBS tables.py confirm --out RESULTS.md
"$P313" -IBS driver.py verify
"$P313" -IBS tables.py dev --check DEVELOPMENT.md
"$P313" -IBS tables.py confirm --check RESULTS.md
```

## Replay answers without a clock

On the matching host and interpreter builds, replay runs each eligible arm once per requested panel, in a fresh child with no elapsed reading. It reconstructs all answers independently and compares every ordered tuple. Replaying development does not open confirmation texts in any child. Replaying confirmation requires a matching selection.

```sh
for py in "$P313" "$P315"; do
    "$py" -IBS driver.py replay --stage probe
    "$py" -IBS driver.py replay --stage dev --tree "$SNAPSHOT"
    "$py" -IBS driver.py replay --stage confirm --tree "$SNAPSHOT"
done
```

The [driver](driver.py) writes a temporary input tuple for its own children, then removes it. The [child](worker.py) starts with no `re` import. It compiles a fresh module from the supplied bytes and maps its scanner once over the whole input. Output validation, transport and the external safety deadline are outside the measured call.

`registration.json` stores ordered rows of UTF-8 byte count, heading count and heading-list digest for each panel in manifest path order. Each trial carries its arm, zero-based round, status, integer nanoseconds where measured and answer digest when available. `excluded` follows failed qualification on either interpreter. `stopped` marks remaining scheduled positions after a failure on that build. All recorded calls, including losses, remain in the JSON files.
