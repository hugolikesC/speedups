# A first call on public documentation

A link checker needs the heading list for every linked Markdown page. The [source audit](AUDIT.md) found 4,224 resolved link occurrences pointing to 1,633 pages. **All** keeps them in reading order. **Unique** keeps one per page to show what happens without repeated target paths.

The [measurements](RESULTS.md) include the full range and all six observations per method and task. The [plan](PLAN.md) specifies exactly which links count, how headings are parsed and where the clock starts. Compare both two-stage maps with the one-pass dictionary, `functools.cache` and a specialized indexer as well as direct computation. The checks use only the standard library and local files.

## Verify the archive

Run these commands in `benchmarks/accelerator/real-docs/` with Python 3.10 or later. The synthetic self-test uses artificial clocks. Checking the recorded evidence and regenerating tables requires neither Git nor release wheels.

~~~sh
python -I -B -S -bb check.py
python -I -B -S driver.py --verify
python -I -B -S tables.py --audit --check AUDIT.md
python -I -B -S driver.py --verify py313.json py315.json
python -I -B -S tables.py --check RESULTS.md
~~~

The first verification binds this directory's study code and plan to the [registration](registration.json) and [corpus manifest](corpus.json). Each registered span contains the source path, one-based ordinal among inline matches, zero-based start and exclusive end, literal destination and resolved path. A path absent from the target inventory was excluded. Each target records UTF-8 size, heading count and a digest of its ordered headings.

The second verification also checks each interpreter, wheel pin, task, observation order, elapsed-time format, failure category and answer fingerprint. A verified record can contain failures. Inspect the counts and report. These checks cannot establish the physical accuracy of a clock reading.

## Recreate the inputs

Use either a trusted checkout with the [pinned commit](https://github.com/hugolikesC/speedups/tree/c6df6b581edf1bdd4b9f9fbedf5dd04d752cb649) already present or a local export of that revision. Use `--repository PATH` for local Git objects or `--tree PATH` for the root of the exported tree. Neither route fetches files. The tree route reads only named Markdown files and checks every byte. A different working copy can have changed documents even when it contains all the original file names.

To regenerate the registration, use a fresh copy of this study directory without `registration.json`. The command creates a new file exclusively. Check the result before measuring.

~~~sh
python -I -B -S driver.py --register --tree "$SNAPSHOT"
python -I -B -S tables.py --audit --check AUDIT.md
~~~

## Run or replay the two builds

Use regular GIL CPython 3.13 and 3.15 on the same Apple Silicon Mac. Set `WHEEL313` and `WHEEL315` to the local paths of the matching [0.21.0 native release archives](https://github.com/hugolikesC/speedups/releases/tag/v0.21.0). The driver verifies each archive's SHA-256, unpacks its package into a temporary directory and prepares timestamp bytecode for the imported Python modules. No package installation or compilation of native code is needed.

An optional `check.py --wheel "$WHEEL313"` under Python 3.13 exercises all six arms on synthetic documents without timing. For a full replay, set `SNAPSHOT` to the matching exported root and use the existing recordings.

~~~sh
python3.13 -I -B -S driver.py --replay py313.json --wheel "$WHEEL313" --tree "$SNAPSHOT"
python3.15 -I -B -S driver.py --replay py315.json --wheel "$WHEEL315" --tree "$SNAPSHOT"
~~~

To collect new timings, run one build at a time. Use new output names. These examples use the current repository's local object database.

~~~sh
python3.13 -I -B -S driver.py --measure --wheel "$WHEEL313" --repository . --out new313.json
python3.15 -I -B -S driver.py --measure --wheel "$WHEEL315" --repository . --out new315.json
python -I -B -S driver.py --verify new313.json new315.json
python -I -B -S tables.py --records new313.json new315.json --out NEW.md
~~~

Add `--portable-only` to both measurement commands to omit the native arm. The wheel pin and host restrictions remain the same. Each fresh child gets the same serialized input for its task and a fixed hash seed. It runs once, checks the exact reply types and sends the full ordered result to the parent for comparison with the independent answer. The clock excludes result transmission and checking. Replay repeats the calls and checks their outcomes without measuring. Raw files retain positive integer nanoseconds for calls that reached the clock, with separate status and answer fields.
