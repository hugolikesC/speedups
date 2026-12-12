# Faster complete JSON with a fixed set of fields

[New application results](RESULTS.md) · [Complete programs and project data](TRANSFER.md) · [Fresh interpreter costs](startup/RESULTS.md) · [Design](PLAN.md)

On 44 new input streams, a checked CPython extension took **11.39 ms** in total on CPython 3.13.18. The best direct alternative per stream took **17.83 ms**. On CPython 3.15.3 those times were **11.81 and 18.16 ms**. The comparison uses sums of per-stream medians, with the extension already loaded. We measured one Apple silicon computer. The extension won 34 of 44 streams on each interpreter. The 44 streams come from eleven application families with two scenarios and two seeds each.

The [extension](native/README.md) checks types, keeps the last validated tuple and complete reply, and copies unchanged spans between replacements. The [Python prototype](template/README.md) and [existing package](../../../docs/fixed.md) do less work than a full dump on many inputs, but their checked interfaces both lost to the specialized writers on **all 44** streams. The [terminal example](N/README.md) shows why. Its input is guaranteed to use safe ASCII, so a single join goes a long way. The [replica example](S/README.md) can place one digit per field at regular byte intervals.

## What the times include

Each stream needs a new writer. Every input is a complete tuple and every result is the full immutable sorted document. The clock includes setup and release. Each specialist knows its schema and may also use previous answers. All cases were released to the comparison after the [method fingerprints](sources.json) were frozen. See the [audit](audit/README.md) for the rejection tests and [independent validator](H/README.md) for the output check.

The new trials measure the writer alone. The [earlier applications](../README.md) include calculation as well. On those familiar inputs, changing just the writer on the hand-coded calculators won all 22 streams on each interpreter. The Git dashboard comparison starts with the values already available. It excludes obtaining the source files and computing the values.

A separate [fresh-process test](startup/PLAN.md) includes interpreter startup, imports, reading the prepared file, writing every byte to a regular file and shutting down. It uses direct import of the prebuilt extension. A single export won five of eight rounds on each interpreter. Thirty-two consecutive exports won all eight on each. The same four histories are reused on each pass. No speed claim here includes building the extension for each request.

The [original startup recording](startup/RESULTS.md) used the package's earlier eager imports. The initializer is [preserved here](../../imports/eager.py). Use commit `7e662046378221b46f9f9d6d8a91b28c13257fb9` for the same Python sources. A [new six-way trial](startup/PACKAGE.md) compares both package initializers in matched rounds, adds the explicit native loader and keeps both direct controls. From this directory run `python3 -B startup/package.py --report` to verify it or `python3 -B startup/package.py --out my-processes.json` for new data on the tested source revision.

## Reproduce

Run the following in this directory. Python 3.10+ can verify results offline without a compiler.

~~~sh
python3 -I -B -S compare.py --verify test-313.json test-315.json
python3 -B tables.py
python3 -B tables.py --transfer
python3 -I -B -S startup/trial.py --report startup/py313.json startup/py315.json
~~~

For new runs or full replays use a regular GIL-enabled CPython with headers and a C11 compiler on macOS or Linux. Only macOS arm64 was measured here. Start from this same directory. Choose a new output file for each run.

~~~sh
python3 -I -B -S -bb compare.py --audit
python3 -I -B -S compare.py --replay test-313.json test-315.json apps-313.json apps-315.json views-313.json views-315.json
PYTHONHASHSEED=280173 python3 -B compare.py --measure test --out my-test.json
~~~

Use the group names `apps` and `views` to repeat the two earlier comparisons. The [raw records](test-313.json) include all warmups, round order, first-response readings, full clocks, output digests, build observations and source fingerprints. Replaying can check results and inputs. It does not recreate historical time readings.
