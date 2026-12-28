# One batch with the first-call map

Read the [registered plan](PLAN.md) first. The input classes are integers, text and bytes. Each of the 99 slots supplies a transformation and a handwritten batch implementation. The fixed [Map adapter](frozen/first.py) receives only the per-item transformation and the supplied tuple. [Direct and Keys](methods.py) use that same transformation. The Author method can exploit any structure of the application. No candidate sees the seed, shape or assignment label.

**Read the sum against Direct first.** A ratio above one favors Map. Look separately at Unique and Reverse, where inspecting the batch can cost more than it saves. Each observation includes that decision and all per-call work up to the full result. It excludes Python startup, imports, caller input creation and result checks.

## Check a copy

Run from `benchmarks/accelerator/first-maps/` in a trusted source tree with Python 3.10 or later. There are no third-party dependencies. The synthetic tests use artificial clock values and local example functions.

~~~sh
python3 -I -B -S -bb check.py
python3 -I -B -S driver.py --verify py313.json py315.json
python3 -I -B -S tables.py --check RESULTS.md
~~~

Verification reads the original source lock, registrations and observations. It checks file hashes, admission status, shape counts, input and answer identities, schedules, duration format and failure classes. Regenerating the report also checks the paired builds. To see all four raw times on every batch of an eligible application, use `python3 -I -B -S tables.py --jobs A`, replacing A with the slot.

Replay runs trusted code on newly generated inputs. It checks registration, the full ordered tuple, output types, answer fingerprints and matching outcomes. It does not remeasure elapsed times. Use the original interpreter builds if investigating a difference across versions.

~~~sh
python3.13 -I -B -S driver.py --replay py313.json
python3.15 -I -B -S driver.py --replay py315.json
~~~

## Reproduce a recording

Start with a copy of this study where the recording filenames are unused. Review the entries before importing any code. The lock covers the protocol sources, the original copy of `first.py` and all measured `application.py` sources. To exclude unsafe or inapplicable code, add `--reject "CODE=reason"` when freezing. Missing and excluded slots remain in the evidence.

~~~sh
python3 -I -B -S driver.py --freeze
python3.13 -I -B -S driver.py --register
~~~

Publish `sources.json` and `admission.json` before timing. Record on regular GIL CPython 3.13 and 3.15 on the same arm64 Mac, sequentially. The timing commands rely on the environment, so omit `-I` and `-E`.

~~~sh
export PYTHONHASHSEED=280173
python3.13 -B -S driver.py --measure --out py313.json
python3.15 -B -S driver.py --measure --out py315.json
python3 -I -B -S driver.py --verify py313.json py315.json
python3 -I -B -S tables.py py313.json py315.json --out RESULTS.md
~~~

## Inspect a job

Job IDs start at zero within each application. The 48 admission rows use the four seeds in order. Each seed supplies three lengths. Each length has Repeat, Unique, Change and Reverse in that order. See [the generator](study.py) for the seed and permutation rules. Ordered tuples of plain input and output values are fingerprinted with SHA-256 over their ASCII Python representations.

Each measured row repeats the input and expected answer hashes. Positive integers in `ns` are raw nanoseconds in the recorded `order`. A string identifies a failure. If the generated registration changes on a build, the entry reports drift before collecting any calls for it. Any failure removes the application from analysis on both builds. The record hashes check file consistency. They do not authenticate clocks, establish that a transform fits a specific workload or imply that other machines will make the same tradeoff.
